"""Desktop window: two columns of page thumbnails, a swap button and a spine bar."""

import sys
from pathlib import Path

from PySide6.QtCore import QRect, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QIcon,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtPdf import QPdfDocument
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QStyle,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)

from . import style
from .core import format_pages, merge_pdfs, parse_pages

PAGE_BOX = QSize(96, 136)  # every thumbnail fits in this box
CELL = QSize(112, 176)  # grid cell: page, gap, page number
SCROLLBAR_ROOM = 14  # kept free on the right of the grid
PAGE_TOP = 10  # space above the page box inside a cell
RENDER_BATCH = 2  # pages rendered per turn of the event loop
DECORATION = Qt.ItemDataRole.DecorationRole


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
    painter.drawImage(0, 0, doc.render(index, size * dpr))
    painter.end()
    pixmap = QPixmap.fromImage(image)
    pixmap.setDevicePixelRatio(dpr)
    return pixmap


def swap_icon():
    """Two opposed arrows, drawn in the ink colour."""
    pixmap = QPixmap(QSize(18, 18) * 3)
    pixmap.setDevicePixelRatio(3)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(style.INK), 1.5)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    path = QPainterPath()
    for start, end, head in (((3, 6), (15, 6), -3.5), ((15, 12), (3, 12), 3.5)):
        path.moveTo(*start)
        path.lineTo(*end)
        path.moveTo(end[0] + head, end[1] - 3.5)
        path.lineTo(*end)
        path.lineTo(end[0] + head, end[1] + 3.5)
    painter.drawPath(path)
    painter.end()
    return QIcon(pixmap)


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


class PageDelegate(QStyledItemDelegate):
    """One page: framed in gold when kept, dimmed and struck through when dropped."""

    def sizeHint(self, option, index):
        return CELL

    def paint(self, painter, option, index):
        state = option.state
        kept = bool(state & QStyle.StateFlag.State_Selected)
        pixmap = index.data(DECORATION)
        size = pixmap.deviceIndependentSize().toSize()
        cell = option.rect
        page = QRect(
            cell.x() + (cell.width() - size.width()) // 2,
            cell.y() + PAGE_TOP + (PAGE_BOX.height() - size.height()) // 2,
            size.width(),
            size.height(),
        )
        painter.save()
        painter.setOpacity(1.0 if kept else 0.3)
        painter.drawPixmap(page, pixmap)
        if kept:
            painter.setOpacity(1.0)
            painter.setPen(QPen(QColor(style.GOLD), 2))
            painter.drawRect(QRectF(page).adjusted(-1, -1, 1, 1))
        else:
            painter.setOpacity(0.8)
            painter.setPen(QPen(QColor(style.INK), 1))
            painter.drawLine(page.bottomLeft(), page.topRight())
        painter.setOpacity(1.0)
        if state & (QStyle.StateFlag.State_MouseOver | QStyle.StateFlag.State_HasFocus):
            focus = state & QStyle.StateFlag.State_HasFocus
            painter.setPen(QPen(QColor(style.MUTED if focus else style.HOVER), 1))
            painter.drawRect(QRectF(page).adjusted(-5.5, -5.5, 5.5, 5.5))
        painter.setPen(QColor(style.GOLD if kept else style.MUTED))
        painter.setFont(style.tabular(option.font))
        number = QRect(
            cell.x(), cell.y() + PAGE_TOP + PAGE_BOX.height() + 8, cell.width(), 20
        )
        painter.drawText(number, Qt.AlignmentFlag.AlignHCenter, index.data())
        painter.restore()


class PageGrid(QListWidget):
    """Thumbnail grid; click a page to keep or drop it. Shows a drop zone when empty."""

    def __init__(self, name):
        super().__init__()
        self.setAccessibleName(name)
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
        self.setItemDelegate(PageDelegate(self))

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
    """One input PDF: header, thumbnail grid, page-range field."""

    changed = Signal()

    def __init__(self, role):
        super().__init__()
        self.role = role
        self.path = None
        self.doc = None
        self.pending = []
        self.valid = True  # False while the typed range is rejected
        self.timer = QTimer(self)
        self.timer.setInterval(0)
        self.timer.timeout.connect(self.render_some)
        self.setAcceptDrops(True)

        self.title = named(QLabel(), "title")
        title_font = self.title.font()
        title_font.setBold(True)
        title_font.setPointSizeF(title_font.pointSizeF() + 1)
        self.title.setFont(title_font)
        self.count = named(QLabel(), "muted")
        open_button = QPushButton("Open…")
        open_button.clicked.connect(self.choose)

        self.grid = PageGrid(f"Pages of the {role.lower()}")
        self.grid.itemSelectionChanged.connect(self.selection_changed)

        self.range = QLineEdit()
        self.range.setPlaceholderText("e.g. 1-3, 5, 8-")
        self.range.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.range.setAccessibleName(f"Pages to keep from the {role.lower()}")
        self.range.editingFinished.connect(self.text_to_selection)
        self.range.textEdited.connect(self.clear_error)
        self.error = named(QLabel(), "error")
        self.error.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.error.setFixedHeight(18)
        self.all_button = QPushButton("All")
        self.all_button.clicked.connect(self.grid.selectAll)
        self.none_button = QPushButton("None")
        self.none_button.clicked.connect(self.grid.clearSelection)
        for button in (open_button, self.all_button, self.none_button):
            button.setFocusPolicy(Qt.FocusPolicy.TabFocus)

        header = QHBoxLayout()
        header.setContentsMargins(2, 16, 0, 12)
        header.setSpacing(10)
        header.addWidget(self.title)
        header.addWidget(self.count)
        header.addStretch(1)
        header.addWidget(open_button)
        footer = QHBoxLayout()
        footer.setContentsMargins(2, 12, 0, 2)
        footer.setSpacing(8)
        footer.addWidget(QLabel("Pages"))
        footer.addWidget(self.range, 1)
        footer.addWidget(self.all_button)
        footer.addWidget(self.none_button)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(header)
        layout.addWidget(self.grid, 1)
        layout.addLayout(footer)
        layout.addWidget(
            self.error
        )  # line always reserved: an error never moves the grid
        layout.addSpacing(4)
        self.show_empty()

    # --- file ---------------------------------------------------------------
    def choose(self):
        start = str(self.path.parent) if self.path else ""
        path, _ = QFileDialog.getOpenFileName(
            self, f"Open the {self.role.lower()}", start, "PDF files (*.pdf)"
        )
        if path:
            self.load(path)

    def load(self, path):
        """Show the pages of ``path``, all kept; thumbnails fill in progressively."""
        doc = QPdfDocument(self)
        doc.load(str(path))
        if doc.status() != QPdfDocument.Status.Ready:
            doc.deleteLater()
            self.error.setText(f"Cannot read {Path(path).name}")
            return
        self.timer.stop()
        if self.doc is not None:
            self.doc.deleteLater()
        self.doc, self.path = doc, Path(path)
        self.title.setText(self.path.name)
        self.title.setToolTip(str(self.path))
        self.count.setText(plural(doc.pageCount(), "page"))
        repolish(self.title, empty=False)
        dpr = self.devicePixelRatioF()
        self.grid.blockSignals(True)
        self.grid.clear()
        for i in range(doc.pageCount()):
            item = QListWidgetItem(str(i + 1))
            item.setData(DECORATION, blank_page(page_size(doc, i), dpr))
            self.grid.addItem(item)
        self.grid.selectAll()
        self.grid.blockSignals(False)
        for widget in (self.range, self.all_button, self.none_button):
            widget.setEnabled(True)
        self.pending = list(range(doc.pageCount()))
        self.timer.start()
        self.selection_changed()

    def render_some(self):
        dpr = self.devicePixelRatioF()
        for _ in range(RENDER_BATCH):
            if not self.pending:
                self.timer.stop()
                return
            i = self.pending.pop(0)
            item = self.grid.item(i)
            size = item.data(DECORATION).deviceIndependentSize().toSize()
            item.setData(DECORATION, render_page(self.doc, i, size, dpr))

    def show_empty(self):
        self.title.setText(self.role)
        repolish(self.title, empty=True)
        for widget in (self.range, self.all_button, self.none_button):
            widget.setEnabled(False)

    def set_role(self, role):
        """Rename after a swap ("First PDF" / "Second PDF")."""
        self.role = role
        self.grid.setAccessibleName(f"Pages of the {role.lower()}")
        self.range.setAccessibleName(f"Pages to keep from the {role.lower()}")
        if self.path is None:
            self.title.setText(role)

    # --- selection ------------------------------------------------------------
    def selected(self):
        """0-based indices of the kept pages, in document order."""
        return [i for i in range(self.grid.count()) if self.grid.item(i).isSelected()]

    def selection_changed(self):
        self.range.setText(format_pages(self.selected()))
        self.clear_error()

    def text_to_selection(self):
        if self.path is None:
            return
        try:
            wanted = set(parse_pages(self.range.text(), self.grid.count()))
        except ValueError as error:
            self.show_error(str(error))
            return
        self.grid.blockSignals(True)
        for i in range(self.grid.count()):
            self.grid.item(i).setSelected(i in wanted)
        self.grid.blockSignals(False)
        self.grid.viewport().update()
        self.selection_changed()

    def show_error(self, message):
        self.error.setText(message)
        self.valid = False
        repolish(self.range, bad=True)
        self.changed.emit()

    def clear_error(self):
        self.error.clear()
        self.valid = True
        repolish(self.range, bad=False)
        self.changed.emit()

    # --- drag and drop ----------------------------------------------------------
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


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("mergepdf")
        self.panels = [PdfPanel("First PDF"), PdfPanel("Second PDF")]
        for panel in self.panels:
            panel.changed.connect(self.update_summary)

        swap = named(QPushButton(), "swap")
        swap.setToolTip("Swap the two PDFs")
        swap.setIcon(swap_icon())
        swap.setIconSize(QSize(18, 18))
        swap.setAccessibleName("Swap the two PDFs")
        swap.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        swap.clicked.connect(self.swap)
        rail = QWidget()
        rail.setFixedWidth(52)
        rail_layout = QVBoxLayout(rail)
        rail_layout.setContentsMargins(0, 0, 0, 0)
        rail_layout.addWidget(swap, 0, Qt.AlignmentFlag.AlignCenter)

        self.row = QHBoxLayout()
        self.row.setContentsMargins(20, 0, 20, 0)
        self.row.setSpacing(0)
        self.row.addWidget(self.panels[0], 1)
        self.row.addWidget(rail)
        self.row.addWidget(self.panels[1], 1)

        self.counts = named(QLabel(), "muted")
        counts_font = style.tabular(self.counts.font())
        counts_font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 1)
        self.counts.setFont(counts_font)
        self.total = named(QLabel(), "total")
        total_font = style.tabular(self.total.font())
        total_font.setPixelSize(22)
        total_font.setBold(True)
        self.total.setFont(total_font)
        self.status = named(QLabel(), "muted")
        self.merge_button = named(QPushButton("Merge and save…"), "merge")
        self.merge_button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.merge_button.clicked.connect(self.merge)
        spine = named(QFrame(), "spine")
        spine.setFixedHeight(66)
        spine_layout = QHBoxLayout(spine)
        spine_layout.setContentsMargins(22, 12, 20, 12)
        spine_layout.setSpacing(14)
        spine_layout.addWidget(self.counts)
        spine_layout.addWidget(self.total)
        spine_layout.addStretch(1)
        spine_layout.addWidget(self.status)
        spine_layout.addWidget(self.merge_button)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(self.row, 1)
        layout.addWidget(spine)
        self.setCentralWidget(central)
        self.setMinimumSize(760, 520)
        self.resize(1100, 700)
        self.update_summary()

    def open_paths(self, paths):
        for panel, path in zip(self.panels, paths):
            panel.load(path)

    def swap(self):
        first, second = self.panels
        self.row.removeWidget(first)
        self.row.removeWidget(second)
        self.row.insertWidget(0, second, 1)
        self.row.addWidget(first, 1)
        self.panels = [second, first]
        second.set_role("First PDF")
        first.set_role("Second PDF")
        self.update_summary()

    def update_summary(self):
        counts = [len(p.selected()) for p in self.panels if p.path]
        total = sum(counts)
        self.status.clear()
        if not counts:
            self.counts.setText("Open or drop two PDFs")
            self.total.clear()
        else:
            self.counts.setText(" + ".join(map(str, counts)) if len(counts) > 1 else "")
            self.total.setText(plural(total, "page"))
        valid = all(p.valid for p in self.panels if p.path)
        repolish(self.total, none=total == 0 or not valid)
        self.merge_button.setEnabled(total > 0 and valid)

    def merge(self):
        for panel in self.panels:
            panel.text_to_selection()
        if not all(p.valid for p in self.panels if p.path):
            return
        parts = [(p.path, p.selected()) for p in self.panels if p.path]
        parts = [(path, pages) for path, pages in parts if pages]
        if not parts:
            return
        first = parts[0][0]
        output, _ = QFileDialog.getSaveFileName(
            self,
            "Save merged PDF",
            str(first.with_name(f"{first.stem}_merged.pdf")),
            "PDF files (*.pdf)",
        )
        if not output:
            return
        if not output.lower().endswith(".pdf"):
            output += ".pdf"
        try:
            count = merge_pdfs(parts, output)
        except Exception as error:  # show any pypdf or file error to the user
            QMessageBox.critical(self, "Merge failed", str(error))
            return
        self.status.setText(f"Saved {plural(count, 'page')} to {Path(output).name}")
        self.status.setToolTip(output)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("mergepdf")
    app.setDesktopFileName("mergepdf")
    app.setWindowIcon(QIcon.fromTheme("application-pdf"))
    style.apply(app)
    window = MainWindow()
    window.show()
    window.open_paths(sys.argv[1:3])
    sys.exit(app.exec())
