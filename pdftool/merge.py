"""Merge tab: two PDFs side by side, the pages to keep, a swap button."""

from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import (
    QColor,
    QFontDatabase,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from . import style
from .core import format_pages, merge_pdfs, parse_pages
from .widgets import (
    PageDelegate,
    PdfPanel,
    Spine,
    ask_output,
    named,
    plural,
    repolish,
    tab_button,
)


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


class KeptDelegate(PageDelegate):
    """One page: framed in gold when kept, dimmed and struck through when dropped."""

    def draw(self, painter, option, index, page, number):
        kept = bool(option.state & QStyle.StateFlag.State_Selected)
        painter.setOpacity(1.0 if kept else 0.3)
        painter.drawPixmap(page, index.data(Qt.ItemDataRole.DecorationRole))
        if kept:
            self.gilt(painter, page)
        else:
            painter.setOpacity(0.8)
            painter.setPen(QPen(QColor(style.INK), 1))
            painter.drawLine(page.bottomLeft(), page.topRight())
        painter.setOpacity(1.0)
        self.ring(painter, option, page)
        painter.setPen(QColor(style.GOLD if kept else style.MUTED))
        painter.drawText(number, Qt.AlignmentFlag.AlignHCenter, index.data())


class RangePanel(PdfPanel):
    """A panel whose selected pages can also be typed, as in ``1-3, 5, 8-``."""

    def __init__(self, role, label, example):
        super().__init__(role)
        self.valid = True  # False while the typed range is rejected
        self.grid.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        self.grid.itemSelectionChanged.connect(self.selection_changed)
        self.range = QLineEdit()
        self.range.setPlaceholderText(f"e.g. {example}")
        self.range.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.range.editingFinished.connect(self.text_to_selection)
        self.range.textEdited.connect(self.clear_error)
        self.footer.addWidget(QLabel(label))
        self.footer.addWidget(self.range, 1)

    def selected(self):
        """0-based indices of the selected pages, in document order."""
        return [i for i in range(self.grid.count()) if self.grid.item(i).isSelected()]

    def select(self, wanted):
        self.grid.blockSignals(True)
        for i in range(self.grid.count()):
            self.grid.item(i).setSelected(i in wanted)
        self.grid.blockSignals(False)
        self.grid.viewport().update()
        self.selection_changed()

    def selection_changed(self):
        self.range.setText(format_pages(self.selected()))
        self.clear_error()

    def text_to_selection(self):
        """Apply the typed range; False when it is rejected."""
        if self.document is None:
            return True
        try:
            wanted = set(parse_pages(self.range.text(), self.grid.count()))
        except ValueError as error:
            self.error.setText(str(error))
            self.valid = False
            repolish(self.range, bad=True)
            self.changed.emit()
            return False
        if wanted != set(self.selected()):
            self.select(wanted)
        else:
            self.range.setText(format_pages(wanted))
        return True

    def clear_error(self):
        self.error.clear()
        self.valid = True
        repolish(self.range, bad=False)
        self.changed.emit()


class MergePanel(RangePanel):
    delegate = KeptDelegate

    def __init__(self, role):
        super().__init__(role, "Pages", "1-3, 5, 8-")
        self.footer.addWidget(tab_button("All", self.grid.selectAll))
        self.footer.addWidget(tab_button("None", self.grid.clearSelection))
        self.set_role(role)

    def loaded(self):
        self.select(range(self.grid.count()))

    def set_role(self, role):
        """Rename after a swap ("First PDF" / "Second PDF")."""
        self.role = role
        self.grid.setAccessibleName(f"Pages of the {role}")
        self.range.setAccessibleName(f"Pages to keep from the {role}")
        if self.document is None:
            self.title.setText(role)


class MergePage(QWidget):
    def __init__(self):
        super().__init__()
        self.panels = [MergePanel("First PDF"), MergePanel("Second PDF")]
        for panel in self.panels:
            panel.changed.connect(self.update_summary)
        swap = named(tab_button("", self.swap), "swap")
        swap.setToolTip("Swap the two PDFs")
        swap.setIcon(swap_icon())
        swap.setIconSize(QSize(18, 18))
        swap.setAccessibleName("Swap the two PDFs")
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
        self.spine = Spine("Merge and save…", self.save)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(self.row, 1)
        layout.addWidget(self.spine)
        self.update_summary()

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
        opened = [p for p in self.panels if p.document]
        if not opened:
            self.spine.show_summary("Open or drop two PDFs", "", False)
            return
        counts = [len(p.selected()) for p in opened]
        total = sum(counts)
        self.spine.show_summary(
            " + ".join(map(str, counts)) if len(counts) > 1 else "",
            plural(total, "page"),
            total > 0 and all(p.valid for p in opened),
        )

    def save(self):
        if not all([p.text_to_selection() for p in self.panels]):
            return
        parts = [(p.document, p.selected()) for p in self.panels if p.document]
        parts = [(document, pages) for document, pages in parts if pages]
        if not parts:
            return
        first = parts[0][0].path
        output = ask_output(
            self, "Save merged PDF", first.with_name(f"{first.stem}_merged.pdf")
        )
        if not output:
            return
        try:
            count = merge_pdfs([(d.file(), pages) for d, pages in parts], output)
        except Exception as error:  # show any pypdf or file error to the user
            QMessageBox.critical(self, "Merge failed", str(error))
            return
        self.spine.show_saved(
            f"Saved {plural(count, 'page')} to {Path(output).name}", output
        )
