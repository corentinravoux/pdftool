"""Parts shared by the three tabs: the open document, its thumbnails, the spine bar."""

from io import BytesIO
from pathlib import Path

from PySide6.QtCore import QBuffer, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen, QPixmap
from PySide6.QtPdf import QPdfDocument, QPdfDocumentRenderOptions
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListView,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSizePolicy,
    QStyle,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)

from . import style

PAGE_BOX = QSize(96, 136)  # every thumbnail fits in this box
CELL = QSize(112, 176)  # grid cell: page, gap, page number
SCROLLBAR_ROOM = 14  # kept free on the right of the grid
PAGE_TOP = 10  # space above the page box inside a cell
RENDER_BATCH = 2  # pages rendered per turn of the event loop
DECORATION = Qt.ItemDataRole.DecorationRole


class Document:
    """A PDF read in memory, so that its file can be overwritten while it is open."""

    def __init__(self, path):
        self.path = Path(path)
        self.data = self.path.read_bytes()
        self.pdf = QPdfDocument()
        device = QBuffer(self.pdf)  # child of the document: deleted after it
        device.setData(self.data)
        device.open(QBuffer.OpenModeFlag.ReadOnly)
        self.pdf.load(device)
        if self.pdf.status() != QPdfDocument.Status.Ready:
            raise ValueError("not a readable PDF")

    def file(self):
        """The PDF as a binary file, for pypdf."""
        return BytesIO(self.data)


def page_size(doc, index):
    """Thumbnail size of one page, its aspect ratio kept inside PAGE_BOX."""
    size = doc.pagePointSize(index).toSize()
    if size.isEmpty():
        size = QSize(210, 297)
    return size.scaled(PAGE_BOX, Qt.AspectRatioMode.KeepAspectRatio)


def blank_page(size, dpr):
    pixmap = QPixmap(size * dpr)
    pixmap.setDevicePixelRatio(dpr)
    pixmap.fill(Qt.GlobalColor.white)
    return pixmap


def render_page(doc, index, size, dpr):
    """Render a page on white at the screen's pixel density."""
    image = QImage(size * dpr, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.white)
    painter = QPainter(image)
    options = QPdfDocumentRenderOptions()
    options.setRenderFlags(QPdfDocumentRenderOptions.RenderFlag.Annotations)
    painter.drawImage(0, 0, doc.render(index, size * dpr, options))
    painter.end()
    pixmap = QPixmap.fromImage(image)
    pixmap.setDevicePixelRatio(dpr)
    return pixmap


def pdf_from(mime):
    """First local PDF path in drag-and-drop data, or None."""
    for url in mime.urls():
        if url.isLocalFile() and url.toLocalFile().lower().endswith(".pdf"):
            return url.toLocalFile()
    return None


def repolish(widget, **properties):
    """Set dynamic properties and re-apply the stylesheet rules that test them."""
    for name, value in properties.items():
        widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def named(widget, name):
    """Give a widget the object name its stylesheet rules select on."""
    widget.setObjectName(name)
    return widget


def plural(count, word):
    return f"{count} {word}{'' if count == 1 else 's'}"


def tab_button(text, action):
    """A button that takes the keyboard focus with Tab only, not with a click."""
    button = QPushButton(text)
    button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
    button.clicked.connect(action)
    return button


def ask_output(parent, title, path):
    """Native save dialog; a path ending in .pdf, or None when cancelled."""
    output, _ = QFileDialog.getSaveFileName(
        parent, title, str(path), "PDF files (*.pdf)"
    )
    if output and not output.lower().endswith(".pdf"):
        output += ".pdf"
    return output or None


class PageDelegate(QStyledItemDelegate):
    """Lays out one cell; each tab draws the state of the page in `draw`."""

    def sizeHint(self, option, index):
        return CELL

    def paint(self, painter, option, index):
        pixmap = index.data(DECORATION)
        size = pixmap.deviceIndependentSize().toSize()
        cell = option.rect
        page = QRect(
            cell.x() + (cell.width() - size.width()) // 2,
            cell.y() + PAGE_TOP + (PAGE_BOX.height() - size.height()) // 2,
            size.width(),
            size.height(),
        )
        number = QRect(
            cell.x(), cell.y() + PAGE_TOP + PAGE_BOX.height() + 8, cell.width(), 20
        )
        painter.save()
        painter.setFont(style.tabular(option.font))
        self.draw(painter, option, index, page, number)
        painter.restore()

    def draw(self, painter, option, index, page, number):
        raise NotImplementedError

    @staticmethod
    def gilt(painter, page):
        painter.setPen(QPen(QColor(style.GOLD), 2))
        painter.drawRect(QRectF(page).adjusted(-1, -1, 1, 1))

    @staticmethod
    def ring(painter, option, page):
        """Outline of the page under the mouse or the keyboard."""
        focus = option.state & QStyle.StateFlag.State_HasFocus
        if focus or option.state & QStyle.StateFlag.State_MouseOver:
            painter.setPen(QPen(QColor(style.MUTED if focus else style.HOVER), 1))
            painter.drawRect(QRectF(page).adjusted(-5.5, -5.5, 5.5, 5.5))


class PageGrid(QListWidget):
    """Thumbnail grid; a click selects a page. Shows a drop zone when empty."""

    def __init__(self, delegate):
        super().__init__()
        self.setViewMode(QListView.ViewMode.IconMode)
        self.setMovement(QListView.Movement.Static)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setUniformItemSizes(True)
        self.setGridSize(CELL)
        self.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        self.setSelectionRectVisible(False)
        self.setVerticalScrollMode(QListView.ScrollMode.ScrollPerPixel)
        self.setDragDropMode(QListWidget.DragDropMode.NoDragDrop)
        self.setAcceptDrops(False)
        self.viewport().setAcceptDrops(False)
        self.setMouseTracking(True)
        self.viewport().setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setItemDelegate(delegate(self))

    def resizeEvent(self, event):
        """Centre the columns by giving the spare width to the left margin."""
        room = self.width() - SCROLLBAR_ROOM
        columns = max(1, room // CELL.width())
        self.setViewportMargins(max(0, (room - columns * CELL.width()) // 2), 12, 0, 0)
        super().resizeEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.count():
            return
        painter = QPainter(self.viewport())
        middle = self.viewport().rect().center().y() - 12
        width = self.viewport().width()
        font = QFont(self.font())
        font.setPointSizeF(font.pointSizeF() * 1.15)
        painter.setFont(font)
        painter.setPen(QColor(style.INK))
        painter.drawText(
            QRect(0, middle - 22, width, 24),
            Qt.AlignmentFlag.AlignCenter,
            "Drop a PDF here",
        )
        painter.setFont(self.font())
        painter.setPen(QColor(style.MUTED))
        painter.drawText(
            QRect(0, middle + 6, width, 22),
            Qt.AlignmentFlag.AlignCenter,
            "or use Open…",
        )


class PdfPanel(QWidget):
    """One open PDF: header, page thumbnails, a row of tools, a line for errors."""

    changed = Signal()
    delegate = PageDelegate

    def __init__(self, role):
        super().__init__()
        self.role = role
        self.document = None
        self.pending = []
        self.timer = QTimer(self)
        self.timer.setInterval(0)
        self.timer.timeout.connect(self.render_some)
        self.setAcceptDrops(True)

        self.title = named(QLabel(role), "title")
        title_font = self.title.font()
        title_font.setBold(True)
        title_font.setPointSizeF(title_font.pointSizeF() + 1)
        self.title.setFont(title_font)
        self.count = named(QLabel(), "muted")
        self.grid = PageGrid(self.delegate)
        self.error = named(QLabel(), "error")
        self.error.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.error.setFixedHeight(18)

        header = QHBoxLayout()
        header.setContentsMargins(2, 16, 0, 12)
        header.setSpacing(10)
        header.addWidget(self.title)
        header.addWidget(self.count)
        header.addStretch(1)
        header.addWidget(tab_button("Open…", self.choose))
        self.body = QHBoxLayout()
        self.body.setSpacing(12)
        self.body.addWidget(self.grid, 1)
        self.tools = QWidget()  # disabled as long as no PDF is open
        self.tools.setEnabled(False)
        self.footer = QHBoxLayout(self.tools)
        self.footer.setContentsMargins(2, 12, 0, 2)
        self.footer.setSpacing(8)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(header)
        layout.addLayout(self.body, 1)
        layout.addWidget(self.tools)
        # This line is always reserved: an error never moves the grid.
        layout.addWidget(self.error)
        layout.addSpacing(4)
        repolish(self.title, empty=True)

    # --- file ---------------------------------------------------------------
    def choose(self):
        start = str(self.document.path.parent) if self.document else ""
        path, _ = QFileDialog.getOpenFileName(
            self, f"Open the {self.role}", start, "PDF files (*.pdf)"
        )
        if path:
            self.load(path)

    def load(self, path):
        """Show the pages of ``path``; thumbnails fill in progressively."""
        try:
            document = Document(path)
        except (OSError, ValueError):
            self.error.setText(f"Cannot read {Path(path).name}")
            return
        self.timer.stop()
        self.document = document
        pages = document.pdf.pageCount()
        self.title.setText(document.path.name)
        self.title.setToolTip(str(document.path))
        self.count.setText(plural(pages, "page"))
        repolish(self.title, empty=False)
        dpr = self.devicePixelRatioF()
        self.grid.blockSignals(True)
        self.grid.clear()
        for i in range(pages):
            item = QListWidgetItem(str(i + 1))
            item.setData(DECORATION, blank_page(page_size(document.pdf, i), dpr))
            self.grid.addItem(item)
        self.grid.blockSignals(False)
        self.tools.setEnabled(True)
        self.pending = list(range(pages))
        self.timer.start()
        self.loaded()

    def loaded(self):
        """Called once a new document is shown."""
        raise NotImplementedError

    def render_some(self):
        dpr = self.devicePixelRatioF()
        for _ in range(RENDER_BATCH):
            if not self.pending:
                self.timer.stop()
                return
            i = self.pending.pop(0)
            item = self.grid.item(i)
            size = item.data(DECORATION).deviceIndependentSize().toSize()
            item.setData(DECORATION, render_page(self.document.pdf, i, size, dpr))

    # --- drag and drop --------------------------------------------------------
    def dragEnterEvent(self, event):
        if pdf_from(event.mimeData()):
            event.acceptProposedAction()
            repolish(self.grid, drop=True)

    def dragLeaveEvent(self, event):
        repolish(self.grid, drop=False)

    def dropEvent(self, event):
        repolish(self.grid, drop=False)
        path = pdf_from(event.mimeData())
        if path:
            event.acceptProposedAction()
            self.load(path)


class Spine(QFrame):
    """The bar at the bottom: what will be written, and the button that writes it."""

    def __init__(self, action, slot):
        super().__init__()
        self.setObjectName("spine")
        self.setFixedHeight(66)
        self.counts = named(QLabel(), "muted")
        font = style.tabular(self.counts.font())
        font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1)
        self.counts.setFont(font)
        self.total = named(QLabel(), "total")
        font = style.tabular(self.total.font())
        font.setPixelSize(22)
        font.setBold(True)
        self.total.setFont(font)
        self.status = named(QLabel(), "muted")
        self.button = named(tab_button(action, slot), "primary")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(22, 12, 20, 12)
        layout.setSpacing(14)
        layout.addWidget(self.counts)
        layout.addWidget(self.total)
        layout.addStretch(1)
        layout.addWidget(self.status)
        layout.addWidget(self.button)

    def show_summary(self, counts, total, ready):
        """`ready` is False while there is nothing (valid) to write."""
        self.status.clear()
        self.counts.setText(counts)
        self.counts.setVisible(bool(counts))
        self.total.setText(total)
        repolish(self.total, none=not ready)
        self.button.setEnabled(ready)

    def show_saved(self, text, path):
        self.status.setText(text)
        self.status.setToolTip(str(path))
