"""Parts shared by the three tabs: the look of the app, the open document, its thumbnails."""

from io import BytesIO
from pathlib import Path

from PySide6.QtCore import QBuffer, QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PySide6.QtPdf import QPdfDocument, QPdfDocumentRenderOptions
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListView,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QStyle,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)

from . import look

PAGE_BOX = QSize(86, 120)  # every thumbnail fits in this box
CELL = QSize(104, 157)  # grid cell: page, gap, page number
PAGE_LEFT = 12  # in a cell; the mark of a cut has its place there
PAGE_TOP = 10
NUMBER_TOP = 5  # between a page and its number
SCROLLBAR_ROOM = 14  # kept free on the right of the grid
MARK = QSize(5, 136)  # the bar where two files meet
RENDER_BATCH = 2  # pages rendered per turn of the event loop
DECORATION = Qt.ItemDataRole.DecorationRole


# --- the look -------------------------------------------------------------------
def draw_mark(painter, x, y):
    """The bar where two files meet, or where one is cut."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(look.color("mark")))
    painter.drawRoundedRect(QRectF(x, y, MARK.width(), MARK.height()), 2.5, 2.5)
    painter.restore()


def outline(painter, rect, colour, width, corner=2):
    """A line around a rectangle, outside it."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor(look.color(colour)), width))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    half = width / 2
    painter.drawRoundedRect(
        QRectF(rect).adjusted(-half, -half, half, half), corner, corner
    )
    painter.restore()


# --- documents and pages ----------------------------------------------------------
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
    # onelook: ok, white paper
    pixmap.fill(Qt.GlobalColor.white)
    return pixmap


def render_page(doc, index, size, dpr):
    """Render a page on white at the screen's pixel density."""
    image = QImage(size * dpr, QImage.Format.Format_ARGB32_Premultiplied)
    # onelook: ok, white paper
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


def plural(count, word):
    return f"{count} {word}{'' if count == 1 else 's'}"


def tab_button(text, action):
    """A button that takes the keyboard focus with Tab only, not with a click."""
    button = QPushButton(text)
    button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
    button.clicked.connect(action)
    return button


class ShortLabel(QLabel):
    """A label of one line that shortens a long name instead of widening the window."""

    def __init__(self, text=""):
        super().__init__()
        self.full = ""
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        self.setText(text)

    def setText(self, text):
        self.full = text
        self.shorten()
        self.updateGeometry()

    def sizeHint(self):
        self.ensurePolished()
        width = self.fontMetrics().horizontalAdvance(self.full) + 2
        return QSize(width, super().sizeHint().height())

    def minimumSizeHint(self):
        hint = self.sizeHint()
        return QSize(min(hint.width(), 20), hint.height())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.shorten()

    def shorten(self):
        middle = Qt.TextElideMode.ElideMiddle
        text = self.fontMetrics().elidedText(self.full, middle, self.width())
        if text != self.text():
            super().setText(text)


def ask(parent, title, text, yes, no):
    """A question whose two answers are named; True for the first one."""
    box = QMessageBox(parent)
    box.setWindowTitle("pdftool")
    box.setText(title)
    box.setInformativeText(text)
    accept = box.addButton(yes, QMessageBox.ButtonRole.DestructiveRole)
    look.role(accept, "bad")
    repolish(accept)  # the box had already given it its style
    refuse = box.addButton(no, QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(refuse)
    box.setEscapeButton(refuse)
    box.exec()
    return box.clickedButton() is accept


def tell_failure(parent, title, error):
    """A file could not be written: what happened, and what to do."""
    box = QMessageBox(parent)
    box.setWindowTitle("pdftool")
    box.setText(title)
    box.setInformativeText(f"{error}\n\nTry again with another name or folder.")
    box.exec()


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
        box = QRect(option.rect.topLeft(), PAGE_BOX).translated(PAGE_LEFT, PAGE_TOP)
        page = QRect(box.topLeft(), size)
        page.moveCenter(box.center())
        number = QRect(box.x() - 9, box.bottom() + 1 + NUMBER_TOP, CELL.width(), 18)
        painter.save()
        painter.setFont(look.font("small"))
        self.draw(painter, option, index, page, number)
        painter.restore()

    def draw(self, painter, option, index, page, number):
        raise NotImplementedError

    @staticmethod
    def write(painter, option, number, text, strong=""):
        """The page number, and after it what is worth saying of this page."""
        plain, bold = look.font("small"), look.font("small", "strong")
        text = f"{text}, " if strong else text
        painter.setFont(plain)
        first = painter.fontMetrics().horizontalAdvance(text)
        painter.setFont(bold)
        width = first + painter.fontMetrics().horizontalAdvance(strong)
        flags = Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextDontClip
        at = QRect(number)
        at.setLeft(number.center().x() - width // 2 + 1)
        painter.setPen(QColor(look.color("ink")))
        painter.drawText(at.translated(first, 0), flags, strong)
        painter.setFont(plain)
        painter.setPen(QColor(look.color("muted")))
        painter.drawText(at, flags, text)

    @staticmethod
    def ring(painter, option, page):
        """Outline of the page under the mouse or the keyboard."""
        around = page.adjusted(-3, -3, 3, 3)
        focus = option.state & QStyle.StateFlag.State_HasFocus
        if focus and option.widget.by_keyboard:
            outline(painter, around, "select", 2, 4)
        elif option.state & QStyle.StateFlag.State_MouseOver:
            outline(painter, around, "disabled", 1, 4)


class PageGrid(QListWidget):
    """Thumbnail grid; a click selects a page. Says how to open a file when empty."""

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
        self.dropping = False
        self.by_keyboard = False  # the ring is for the keyboard, not for a click

    def focusInEvent(self, event):
        reasons = Qt.FocusReason
        self.by_keyboard = event.reason() in (
            reasons.TabFocusReason,
            reasons.BacktabFocusReason,
        )
        super().focusInEvent(event)

    def keyPressEvent(self, event):
        self.by_keyboard = True
        super().keyPressEvent(event)
        self.viewport().update()

    def mousePressEvent(self, event):
        self.by_keyboard = False
        super().mousePressEvent(event)

    def set_dropping(self, dropping):
        self.dropping = dropping
        self.viewport().update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self.viewport())
        area = self.viewport().rect().adjusted(PAGE_LEFT, 2, -2, -2)
        if self.dropping:
            outline(painter, area.adjusted(2, 2, -2, -2), "select", 2, 7)
        if self.count():
            return
        painter.setPen(QColor(look.color("muted")))
        painter.drawText(
            area,
            Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
            "Drop a PDF here, or use Open…",
        )


class PdfPanel(QWidget):
    """One open PDF: its name, its page thumbnails, a row of tools, a line for errors.

    Each tab lays them out.
    """

    changed = Signal()
    delegate = PageDelegate

    def __init__(self, name):
        super().__init__()
        self.name = name
        self.document = None
        self.pending = []
        self.timer = QTimer(self)
        self.timer.setInterval(0)
        self.timer.timeout.connect(self.render_some)
        self.setAcceptDrops(True)
        self.title = look.role(ShortLabel(name), "section")
        self.count = look.role(QLabel(), "muted")
        self.count.setFont(look.font())
        self.grid = PageGrid(self.delegate)
        self.error = look.role(ShortLabel(), "error")
        self.tools = look.role(QFrame(), "clear")  # disabled as long as no PDF is open
        self.tools.setEnabled(False)

    # --- file ---------------------------------------------------------------
    def choose(self):
        start = str(self.document.path.parent) if self.document else ""
        path, _ = QFileDialog.getOpenFileName(
            self, f"Open the {self.name}", start, "PDF files (*.pdf)"
        )
        if path:
            self.load(path)

    def load(self, path):
        """Show the pages of ``path``; thumbnails fill in progressively."""
        try:
            document = Document(path)
        except (OSError, ValueError):
            self.show_error(f"Cannot read {Path(path).name}. Open another PDF.")
            return
        self.timer.stop()
        self.document = document
        pages = document.pdf.pageCount()
        self.title.setText(document.path.name)
        self.title.setToolTip(str(document.path))
        self.count.setText(plural(pages, "page"))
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

    def show_error(self, text):
        self.error.setText(text)
        self.error.setToolTip(text)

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
            self.grid.set_dropping(True)

    def dragLeaveEvent(self, event):
        self.grid.set_dropping(False)

    def dropEvent(self, event):
        self.grid.set_dropping(False)
        path = pdf_from(event.mimeData())
        if path:
            event.acceptProposedAction()
            self.load(path)


# --- a tab ------------------------------------------------------------------------
class Page(QFrame):
    """A tab: a desk, and what it puts at the right of the bar."""

    def __init__(self, action):
        super().__init__()
        look.role(self, "desk")
        self.status = look.role(ShortLabel(), "muted")
        self.button = look.role(tab_button(action, self.save), "main")
        self.bar_parts = [self.status, self.button]
        self.column = QVBoxLayout(self)
        self.column.setContentsMargins(0, 0, 0, 0)
        self.column.setSpacing(0)

    def save(self):
        raise NotImplementedError

    def set_ready(self, ready):
        """`ready` is False while there is nothing (valid) to write."""
        self.status.setText("")
        self.button.setEnabled(ready)

    def show_saved(self, text, path):
        self.status.setText(text)
        self.status.setToolTip(str(path))


class Result(QFrame):
    """Below the desk: what will be written."""

    LOW = 620  # height of the tab below which only the title is shown

    def __init__(self, title, body):
        super().__init__()
        look.role(self, "result")
        self.title = look.role(QLabel(title), "section")
        self.note = QLabel()
        self.note.setFont(look.font())
        self.body = body
        header = QHBoxLayout()
        header.setSpacing(look.SPACE["m"])
        header.addWidget(self.title)
        header.addWidget(self.note, 1)
        column = QVBoxLayout(self)
        column.setContentsMargins(
            look.SIZE["page_side"], 18, look.SIZE["page_side"], 18
        )
        column.setSpacing(0)
        column.addLayout(header)
        column.addWidget(body)

    def fit(self, height):
        self.body.setVisible(height >= self.LOW)
