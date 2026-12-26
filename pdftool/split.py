"""Split tab: one PDF, cut into files at the pages where a new one starts."""

from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QFileDialog,
    QLabel,
    QSpinBox,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from . import look
from .core import split_paths, split_pdf, split_ranges
from .merge import SIDE, RangePanel
from .widgets import (
    DECORATION,
    PAGE_LEFT,
    PAGE_TOP,
    Page,
    PageDelegate,
    Result,
    ask,
    draw_mark,
    plural,
    tab_button,
    tell_failure,
)

STARTS = Qt.ItemDataRole.UserRole  # number of the file a page starts, or None


class CutDelegate(PageDelegate):
    """A mark stands before the page where a new file starts; its number says which."""

    def draw(self, painter, option, index, page, number):
        starts = index.data(STARTS)
        painter.drawPixmap(page, index.data(DECORATION))
        x, y = option.rect.x() + 0.5, option.rect.y() + PAGE_TOP - 8
        if starts and starts > 1:
            draw_mark(painter, x, y)
        elif index.row() and option.state & QStyle.StateFlag.State_MouseOver:
            bar = QRectF(x + 1.5, y + 8, 2, 120)  # where the cut would be
            painter.fillRect(bar, QColor(look.color("muted")))
        if not option.state & QStyle.StateFlag.State_MouseOver:
            self.ring(painter, option, page)
        strong = f"file {starts}" if starts else ""
        self.write(painter, option, number, index.data(), strong)


class SplitPanel(RangePanel):
    """The selected pages are those where a new file starts."""

    delegate = CutDelegate
    FIELD = (130, 340)

    def __init__(self):
        super().__init__("PDF to split", "New file at pages", "4, 9")
        self.grid.setAccessibleName("Pages of the PDF; select where a new file starts")
        self.range.setAccessibleName("Pages where a new file starts")
        self.every = look.role(QSpinBox(), "small")
        self.every.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.every.setRange(1, 9999)
        self.every.setFixedWidth(56)
        self.every.setAccessibleName("Number of pages per file")
        self.footer.addSpacing(look.SPACE["l"])
        self.footer.addWidget(QLabel("or every"))
        self.footer.addWidget(self.every)
        self.footer.addWidget(QLabel("pages"))
        self.footer.addWidget(look.role(tab_button("Cut", self.cut_every), "small"))
        self.footer.addStretch(1)
        clear = tab_button("Remove the cuts", self.grid.clearSelection)
        self.footer.addWidget(look.role(clear, "link"))

    def loaded(self):
        # The first page always starts a file: there is nothing to choose.
        first = self.grid.item(0)
        first.setFlags(first.flags() & ~Qt.ItemFlag.ItemIsSelectable)
        pages = plural(self.grid.count(), "page")
        self.count.setText(f"{pages}. Click each page where a new file starts.")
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
        self.grid.blockSignals(False)
        super().selection_changed()


class NewFiles(QWidget):
    """The names of the new files with their number of pages; the last one always."""

    GAP = 36
    WIDEST = 220

    def __init__(self):
        super().__init__()
        self.files = []  # name and number of pages
        self.setFixedHeight(48)

    def show_files(self, files):
        self.files = files
        self.setToolTip("\n".join(f"{name}: {pages}" for name, pages in files[:40]))
        self.update()

    def paintEvent(self, event):
        if not self.files:
            return
        painter = QPainter(self)
        painter.setPen(QColor(look.color("ink")))
        metrics = self.fontMetrics()
        widest = max(metrics.horizontalAdvance(name) for name, _ in self.files)
        width = min(max(widest, 60), self.WIDEST) + 2
        room = max(1, (self.width() + self.GAP) // (width + self.GAP))
        shown = list(self.files)
        if len(shown) > room:  # the last column but one says "…"
            head = max(0, room - 2)
            dots = [("…", "")] if room > 1 else []
            shown = [*shown[:head], *dots, shown[-1]]
        for i, (name, pages) in enumerate(shown):
            x = i * (width + self.GAP)
            name = metrics.elidedText(name, Qt.TextElideMode.ElideMiddle, width)
            painter.setFont(self.font())
            painter.drawText(QRect(x, 8, width, 20), Qt.AlignmentFlag.AlignLeft, name)
            painter.setFont(look.font("small"))
            painter.drawText(QRect(x, 28, width, 20), Qt.AlignmentFlag.AlignLeft, pages)


class SplitPage(Page):
    def __init__(self):
        super().__init__("Split and save…")
        self.panel = SplitPanel()
        self.panel.changed.connect(self.update_summary)
        self.new_files = NewFiles()
        self.result = Result("The new files", self.new_files)
        row = QVBoxLayout()
        row.setContentsMargins(SIDE - PAGE_LEFT, 0, SIDE, 0)
        row.addWidget(self.panel)
        self.column.addLayout(row, 1)
        self.column.addWidget(self.result)
        self.first = self.panel.grid  # gets the keyboard with the tab
        self.update_summary()

    def update_summary(self):
        sizes = [len(p) for p in self.panel.ranges()] if self.panel.document else []
        if len(sizes) < 2:
            self.result.title.setText("The new files")
            self.result.note.setText("No cut yet." if sizes else "Open or drop a PDF.")
            self.new_files.show_files([])
            self.set_ready(False)
            return
        source = self.panel.document.path
        names = [path.name for path in split_paths("", source.stem, len(sizes))]
        self.result.title.setText(f"{len(sizes)} new files")
        self.result.note.clear()
        self.new_files.show_files(
            [(name, plural(size, "page")) for name, size in zip(names, sizes)]
        )
        self.set_ready(self.panel.valid)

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
            if not ask(
                self,
                "Replace the files?",
                f"{plural(len(existing), 'file')} already in this folder "
                f"would be replaced: {names}",
                "Replace",
                "Keep them",
            ):
                return
        try:
            split_pdf(self.panel.document.file(), ranges, outputs)
        except Exception as error:  # show any pypdf or file error to the user
            tell_failure(self, "The new files could not be written", error)
            return
        self.show_saved(
            f"Saved {outputs[0].name} to {outputs[-1].name}", outputs[0].parent
        )
