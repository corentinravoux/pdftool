"""Desktop window: two PDF panels with page thumbnails and a merge button."""

import sys
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon, QImage, QPainter, QPixmap
from PySide6.QtPdf import QPdfDocument
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .core import format_pages, merge_pdfs, parse_pages

THUMB = 130  # thumbnail bounding box, pixels


def thumbnail(doc, page):
    """Render one page on a white background, scaled into THUMB x THUMB."""
    size = doc.pagePointSize(page).toSize()
    if size.isEmpty():
        size = QSize(210, 297)
    size = size.scaled(THUMB, THUMB, Qt.AspectRatioMode.KeepAspectRatio)
    image = QImage(size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.white)
    painter = QPainter(image)
    painter.drawImage(0, 0, doc.render(page, size))
    painter.end()
    return QIcon(QPixmap.fromImage(image))


class PdfPanel(QGroupBox):
    """One input PDF: open button, clickable page thumbnails, page-range field."""

    def __init__(self, title):
        super().__init__(title)
        self.path = None
        self.doc = QPdfDocument(self)

        open_button = QPushButton("Open PDF…")
        open_button.clicked.connect(self.choose)
        self.name = QLabel("No file")
        self.name.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.pages = QListWidget()
        self.pages.setViewMode(QListWidget.ViewMode.IconMode)
        self.pages.setIconSize(QSize(THUMB, THUMB))
        self.pages.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.pages.setMovement(QListWidget.Movement.Static)
        self.pages.setSpacing(6)
        self.pages.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        self.pages.itemSelectionChanged.connect(self.selection_to_text)

        self.range = QLineEdit()
        self.range.setPlaceholderText("Pages, e.g. 1-3, 5, 8-")
        self.range.editingFinished.connect(self.text_to_selection)
        all_button = QPushButton("All")
        all_button.clicked.connect(self.pages.selectAll)
        none_button = QPushButton("None")
        none_button.clicked.connect(self.pages.clearSelection)

        top = QHBoxLayout()
        top.addWidget(open_button)
        top.addWidget(self.name, 1)
        bottom = QHBoxLayout()
        bottom.addWidget(QLabel("Pages:"))
        bottom.addWidget(self.range, 1)
        bottom.addWidget(all_button)
        bottom.addWidget(none_button)
        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.pages, 1)
        layout.addLayout(bottom)

    def choose(self):
        start = str(self.path.parent) if self.path else ""
        path, _ = QFileDialog.getOpenFileName(
            self, "Open PDF", start, "PDF files (*.pdf)"
        )
        if path:
            self.load(path)

    def load(self, path):
        """Show the pages of ``path``, all selected."""
        doc = QPdfDocument(self)
        doc.load(str(path))
        if doc.status() != QPdfDocument.Status.Ready:
            QMessageBox.critical(self, "Cannot open", f"Cannot read {path}")
            return
        self.doc, self.path = doc, Path(path)
        self.name.setText(f"{self.path.name} ({doc.pageCount()} pages)")
        self.name.setToolTip(str(self.path))
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            self.pages.clear()
            for i in range(doc.pageCount()):
                item = QListWidgetItem(thumbnail(doc, i), str(i + 1))
                item.setTextAlignment(Qt.AlignmentFlag.AlignHCenter)
                self.pages.addItem(item)
        finally:
            QApplication.restoreOverrideCursor()
        self.pages.selectAll()

    def selected(self):
        """0-based indices of the selected pages, in document order."""
        return [i for i in range(self.pages.count()) if self.pages.item(i).isSelected()]

    def selection_to_text(self):
        self.range.setText(format_pages(self.selected()))

    def text_to_selection(self):
        try:
            wanted = set(parse_pages(self.range.text(), self.pages.count()))
        except ValueError as error:
            QMessageBox.warning(self, "Page selection", str(error))
            self.selection_to_text()
            return
        self.pages.blockSignals(True)
        for i in range(self.pages.count()):
            self.pages.item(i).setSelected(i in wanted)
        self.pages.blockSignals(False)
        self.selection_to_text()


class MainWindow(QMainWindow):
    def __init__(self, paths=()):
        super().__init__()
        self.setWindowTitle("mergepdf")
        self.panels = [PdfPanel("First PDF"), PdfPanel("Second PDF")]
        merge_button = QPushButton("Merge and save…")
        merge_button.clicked.connect(self.merge)

        row = QHBoxLayout()
        for panel in self.panels:
            row.addWidget(panel, 1)
        layout = QVBoxLayout()
        layout.addLayout(row, 1)
        layout.addWidget(merge_button, 0, Qt.AlignmentFlag.AlignRight)
        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)
        self.resize(1100, 700)
        self.statusBar().showMessage(
            "Click pages to select or deselect them; the first PDF comes first."
        )
        for panel, path in zip(self.panels, paths):
            panel.load(path)

    def merge(self):
        parts = [(p.path, p.selected()) for p in self.panels if p.path]
        parts = [(path, pages) for path, pages in parts if pages]
        if not parts:
            QMessageBox.warning(self, "Nothing to merge", "Select at least one page.")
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
        except Exception as error:  # show any pypdf/IO error to the user
            QMessageBox.critical(self, "Merge failed", str(error))
            return
        self.statusBar().showMessage(f"Saved {count} pages to {output}")


def main():
    app = QApplication(sys.argv)
    window = MainWindow(sys.argv[1:3])
    window.show()
    sys.exit(app.exec())
