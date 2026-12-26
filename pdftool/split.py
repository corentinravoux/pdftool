"""Split tab: one PDF, cut into files at the pages where a new one starts."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import (
    QFileDialog,
    QLabel,
    QMessageBox,
    QSpinBox,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from . import style
from .core import split_paths, split_pdf, split_ranges
from .merge import RangePanel
from .widgets import PageDelegate, Spine, plural, tab_button

STARTS = Qt.ItemDataRole.UserRole  # number of the file a page starts, or None
ENDS = Qt.ItemDataRole.UserRole + 1  # True on the last page of a file


class CutDelegate(PageDelegate):
    """The pages of one file lie on one slab; its first page carries its name."""

    def draw(self, painter, option, index, page, number):
        starts, ends = index.data(STARTS), index.data(ENDS)
        cell = QRectF(option.rect)
        slab = cell.adjusted(4 if starts else 0, 1, -4 if ends else 0, -3)
        # Rounded only at the two ends of a file: elsewhere the slab runs on.
        shape = QPainterPath()
        shape.setFillRule(Qt.FillRule.WindingFill)
        shape.addRoundedRect(slab, 5, 5)
        if not starts:
            shape.addRect(slab.adjusted(0, 0, -slab.width() / 2, 0))
        if not ends:
            shape.addRect(slab.adjusted(slab.width() / 2, 0, 0, 0))
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillPath(shape.simplified(), QColor(style.LINE))
        painter.drawPixmap(page, index.data(Qt.ItemDataRole.DecorationRole))
        if starts:
            painter.fillRect(
                QRectF(slab.x(), slab.y() + 5, 2, slab.height() - 10),
                QColor(style.GOLD),
            )
        elif option.state & QStyle.StateFlag.State_MouseOver:
            painter.fillRect(
                QRectF(cell.x(), cell.y() + 6, 2, cell.height() - 14),
                QColor(style.MUTED),
            )
        if option.state & QStyle.StateFlag.State_HasFocus:
            self.ring(painter, option, page)
        painter.setPen(QColor(style.GOLD if starts else style.INK))
        text = f"File {starts}  ·  {index.data()}" if starts else index.data()
        painter.drawText(number, Qt.AlignmentFlag.AlignHCenter, text)


class SplitPanel(RangePanel):
    """The selected pages are those where a new file starts."""

    delegate = CutDelegate

    def __init__(self):
        super().__init__("PDF to split", "New file at pages", "4, 9")
        self.grid.setAccessibleName("Pages of the PDF; select where a new file starts")
        self.range.setAccessibleName("Pages where a new file starts")
        self.every = QSpinBox()
        self.every.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.every.setRange(1, 9999)
        self.every.setFixedWidth(52)
        self.every.setAccessibleName("Number of pages per file")
        self.footer.addSpacing(12)
        self.footer.addWidget(QLabel("or every"))
        self.footer.addWidget(self.every)
        self.footer.addWidget(QLabel("pages"))
        self.footer.addWidget(tab_button("Cut", self.cut_every))
        self.footer.addSpacing(12)
        self.footer.addWidget(tab_button("No cut", self.grid.clearSelection))

    def loaded(self):
        # The first page always starts a file: there is nothing to choose.
        first = self.grid.item(0)
        first.setFlags(first.flags() & ~Qt.ItemFlag.ItemIsSelectable)
        self.select([])

    def cut_every(self):
        self.select(range(self.every.value(), self.grid.count(), self.every.value()))

    def ranges(self):
        return split_ranges(self.selected(), self.grid.count())

    def text_to_selection(self):
        text = self.range.text()
        if not super().text_to_selection():
            return False
        if text != self.range.text():  # page 1 was typed: it is not a cut
            self.selection_changed()
        return True

    def selection_changed(self):
        self.grid.blockSignals(True)
        for number, pages in enumerate(self.ranges(), 1):
            for i in pages:
                item = self.grid.item(i)
                item.setData(STARTS, number if i == pages[0] else None)
                item.setData(ENDS, i == pages[-1])
        self.grid.blockSignals(False)
        super().selection_changed()


class SplitPage(QWidget):
    def __init__(self):
        super().__init__()
        self.panel = SplitPanel()
        self.panel.changed.connect(self.update_summary)
        self.spine = Spine("Split and save…", self.save)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        row = QVBoxLayout()
        row.setContentsMargins(20, 0, 20, 0)
        row.addWidget(self.panel)
        layout.addLayout(row, 1)
        layout.addWidget(self.spine)
        self.update_summary()

    def update_summary(self):
        if not self.panel.document:
            self.spine.show_summary("Open or drop a PDF", "", False)
            return
        sizes = [len(pages) for pages in self.panel.ranges()]
        if len(sizes) == 1:
            self.spine.show_summary("Click the page where a new file starts", "", False)
            return
        shown = " + ".join(map(str, sizes[:8])) + (" + …" if len(sizes) > 8 else "")
        self.spine.show_summary(shown, plural(len(sizes), "file"), self.panel.valid)

    def save(self):
        if not self.panel.text_to_selection():
            return
        ranges = self.panel.ranges()
        if len(ranges) == 1:
            return
        source = self.panel.document.path
        folder = QFileDialog.getExistingDirectory(
            self, f"Folder for the {len(ranges)} files", str(source.parent)
        )
        if not folder:
            return
        outputs = split_paths(folder, source.stem, len(ranges))
        existing = [path.name for path in outputs if path.exists()]
        if existing:
            names = ", ".join(existing[:5]) + ("…" if len(existing) > 5 else "")
            answer = QMessageBox.question(
                self,
                "Replace files?",
                f"{plural(len(existing), 'file')} already in this folder "
                f"will be replaced: {names}",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
        try:
            split_pdf(self.panel.document.file(), ranges, outputs)
        except Exception as error:  # show any pypdf or file error to the user
            QMessageBox.critical(self, "Split failed", str(error))
            return
        self.spine.show_saved(
            f"Saved {outputs[0].name} to {outputs[-1].name}", outputs[0].parent
        )
