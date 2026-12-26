"""Merge tab: two PDFs side by side, the pages to keep, and the new file below."""

from pathlib import Path

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from . import look
from .core import format_pages, merge_pdfs, parse_pages
from .widgets import (
    DECORATION,
    MARK,
    PAGE_BOX,
    PAGE_LEFT,
    Page,
    PageDelegate,
    PdfPanel,
    Result,
    ask_output,
    draw_mark,
    plural,
    repolish,
    tab_button,
    tell_failure,
)

GAP = look.SPACE["m"]  # between two pages of the new file
DOTS = 34  # width of the "…" that stands for the pages between
SIDE = look.SIZE["page_side"]


class KeptDelegate(PageDelegate):
    """One page: pale, its number struck, when it is left out."""

    def draw(self, painter, option, index, page, number):
        kept = bool(option.state & QStyle.StateFlag.State_Selected)
        painter.setOpacity(1.0 if kept else 0.38)
        painter.drawPixmap(page, index.data(DECORATION))
        painter.setOpacity(1.0)
        self.ring(painter, option, page)
        font = look.font("small")
        font.setStrikeOut(not kept)
        painter.setFont(font)
        painter.setPen(QColor(look.color("muted")))
        painter.drawText(number, Qt.AlignmentFlag.AlignHCenter, index.data())


class RangePanel(PdfPanel):
    """A panel whose selected pages can also be typed, as in ``1-3, 5, 8-``."""

    FIELD = (150, 340)  # the field follows its text between these widths

    def __init__(self, name, label, example):
        super().__init__(name)
        self.valid = True  # False while the typed range is rejected
        self.grid.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        self.grid.itemSelectionChanged.connect(self.selection_changed)
        self.range = look.role(QLineEdit(), "small")
        self.range.setPlaceholderText(f"e.g. {example}")
        self.range.editingFinished.connect(self.text_to_selection)
        self.range.textEdited.connect(self.clear_error)
        self.range.textChanged.connect(self.fit_field)

        header = QHBoxLayout()
        header.setContentsMargins(PAGE_LEFT, 20, 0, 4)
        header.setSpacing(look.SPACE["m"])
        self.title.setFixedHeight(look.SIZE["control_small"])
        header.addWidget(self.title)
        header.addWidget(self.count)
        header.addStretch(1)
        header.addWidget(look.role(tab_button("Open…", self.choose), "link"))
        tools = QGridLayout(self.tools)
        tools.setContentsMargins(PAGE_LEFT, 14, 0, 0)
        tools.setHorizontalSpacing(look.SPACE["m"])
        tools.setVerticalSpacing(0)
        self.footer = QHBoxLayout()  # what is at the right of the field
        self.footer.setSpacing(look.SPACE["m"])
        self.label = QLabel(label)
        tools.addWidget(self.label, 0, 0)
        tools.addWidget(self.range, 0, 1)
        tools.addLayout(self.footer, 0, 2)
        tools.setColumnStretch(2, 1)
        # This line is always reserved: an error never moves the pages.
        self.error.setFixedHeight(18)
        self.tools.setFixedHeight(14 + look.SIZE["control_small"] + 26)
        tools.addWidget(self.error, 1, 1, 1, 2)
        tools.setRowStretch(2, 1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(header)
        layout.addWidget(self.grid, 1)
        layout.addWidget(self.tools)

    def fit_field(self):
        self.range.ensurePolished()
        text = self.range.fontMetrics().horizontalAdvance(self.range.text()) + 30
        rest = self.label.sizeHint().width() + self.footer.minimumSize().width()
        room = self.tools.width() - PAGE_LEFT - 2 * look.SPACE["m"] - rest
        least, most = self.FIELD
        self.range.setFixedWidth(max(least, min(text, most, room)))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_field()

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
            self.show_error(str(error))
            self.valid = False
            repolish(self.range, wrong="true")
            self.changed.emit()
            return False
        if wanted != set(self.selected()):
            self.select(wanted)
        else:
            self.range.setText(format_pages(wanted))
        return True

    def clear_error(self):
        self.show_error("")
        self.valid = True
        repolish(self.range, wrong="false")
        self.changed.emit()


class MergePanel(RangePanel):
    delegate = KeptDelegate

    def __init__(self, name):
        super().__init__(name, "Pages", "1-3, 5, 8-")
        for text, action in (
            ("All", self.grid.selectAll),
            ("None", self.grid.clearSelection),
        ):
            self.footer.addWidget(look.role(tab_button(text, action), "link"))
        self.footer.addStretch(1)
        self.set_name(name)

    def loaded(self):
        self.select(range(self.grid.count()))

    def selection_changed(self):
        super().selection_changed()
        kept, pages = len(self.selected()), self.grid.count()
        self.count.setText(f"{kept} of {plural(pages, 'page')}")

    def set_name(self, name):
        """Rename after a swap ("First PDF" / "Second PDF")."""
        self.name = name
        self.grid.setAccessibleName(f"Pages of the {name}")
        self.range.setAccessibleName(f"Pages to keep from the {name}")
        if self.document is None:
            self.title.setText(name)


class NewFile(QWidget):
    """The pages of the new file: its two ends, and where the two PDFs meet."""

    def __init__(self):
        super().__init__()
        self.parts = []  # for each PDF: its grid and the pages kept
        self.setFixedHeight(8 + PAGE_BOX.height() + 28)

    def show_parts(self, parts):
        self.parts = [(grid, pages) for grid, pages in parts if pages]
        self.update()

    def shown(self):
        """For each PDF, how many pages have room."""
        totals = [len(pages) for _, pages in self.parts]
        room = self.width() - (GAP + 2 * 4 + MARK.width()) * (len(totals) - 1)

        def width(counts):
            pages = sum(counts) * (PAGE_BOX.width() + GAP) - GAP
            cut = sum(n < total for n, total in zip(counts, totals))
            return pages + cut * (DOTS + GAP)

        counts = [1] * len(totals)
        grown = True
        while grown:
            grown = False
            for i, total in enumerate(totals):
                more = [n + (j == i) for j, n in enumerate(counts)]
                # The last page takes the place of the dots: it may fit alone.
                if counts[i] < total and width(more) <= room:
                    counts, grown = more, True
        return counts

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setPen(QColor(look.color("ink")))
        x, before = 0, 0
        for i, ((grid, pages), count) in enumerate(zip(self.parts, self.shown())):
            if i:
                draw_mark(painter, x + 4, 0)
                x += 2 * 4 + MARK.width() + GAP
            # More pages are shown on the side where the two PDFs meet.
            near = (count + 1) // 2
            head = near if i else count - near
            places = [*range(head), *range(len(pages) - count + head, len(pages))]
            if count < len(pages):
                places.insert(head, None)
            for place in places:
                if place is None:
                    self.draw_dots(painter, x)
                    x += DOTS + GAP
                    continue
                item = grid.item(pages[place])
                self.draw_page(painter, x, item, before + place + 1)
                x += PAGE_BOX.width() + GAP
            before += len(pages)

    def draw_page(self, painter, x, item, number):
        pixmap = item.data(DECORATION)
        box = QRect(x, 8, PAGE_BOX.width(), PAGE_BOX.height())
        page = QRect(box.topLeft(), pixmap.deviceIndependentSize().toSize())
        page.moveCenter(box.center())
        painter.drawPixmap(page, pixmap)
        painter.setFont(look.font("small"))
        under = QRect(x, box.bottom() + 6, box.width(), 18)
        painter.drawText(under, Qt.AlignmentFlag.AlignHCenter, str(number))

    def draw_dots(self, painter, x):
        font = QFont(self.font())
        font.setPixelSize(look.TEXT["lead"])
        painter.setFont(font)
        middle = QRect(x, 8, DOTS, PAGE_BOX.height())
        painter.drawText(middle, Qt.AlignmentFlag.AlignCenter, "…")


class MergePage(Page):
    def __init__(self):
        super().__init__("Merge and save…")
        self.bar_parts.insert(1, tab_button("Swap the two files", self.swap))
        self.panels = [MergePanel("First PDF"), MergePanel("Second PDF")]
        self.new_file = NewFile()
        self.result = Result("The new file", self.new_file)
        for panel in self.panels:
            panel.changed.connect(self.update_summary)
            panel.grid.itemChanged.connect(lambda _: self.new_file.update())
        self.row = QHBoxLayout()
        self.row.setContentsMargins(SIDE - PAGE_LEFT, 0, SIDE, 0)
        self.row.setSpacing(56 - PAGE_LEFT)
        for panel in self.panels:
            self.row.addWidget(panel, 1)
        self.column.addLayout(self.row, 1)
        self.column.addWidget(self.result)
        self.first = self.panels[0].grid  # gets the keyboard with the tab
        self.update_summary()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.result.fit(self.height())

    def swap(self):
        first, second = self.panels
        self.row.removeWidget(first)
        self.row.insertWidget(1, first, 1)
        self.panels = [second, first]
        second.set_name("First PDF")
        first.set_name("Second PDF")
        self.update_summary()

    def update_summary(self):
        opened = [p for p in self.panels if p.document]
        counts = [len(p.selected()) for p in opened]
        total = sum(counts)
        self.new_file.show_parts([(p.grid, p.selected()) for p in opened])
        if not opened:
            note = "Open or drop two PDFs."
        elif not total:
            note = "No page is kept."
        elif len(counts) > 1:
            note = f"{' + '.join(map(str, counts))}, {plural(total, 'page')}"
        else:
            note = plural(total, "page")
        self.result.note.setText(note)
        self.set_ready(total > 0 and all(p.valid for p in opened))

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
            tell_failure(self, "The new file could not be written", error)
            return
        self.show_saved(f"Saved {plural(count, 'page')} to {Path(output).name}", output)
