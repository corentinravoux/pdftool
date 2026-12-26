"""Desktop window: the three tabs Merge, Split and Edit."""

import sys
from pathlib import Path

from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QHBoxLayout,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from . import style
from .edit import EditPage
from .merge import MergePage
from .split import SplitPage
from .widgets import named, tab_button


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("pdftool")
        self.merge, self.split, self.edit = MergePage(), SplitPage(), EditPage()
        self.stack = QStackedWidget()
        self.tabs = QButtonGroup(self)
        bar = QHBoxLayout()
        bar.setContentsMargins(20, 10, 20, 0)
        bar.setSpacing(22)
        pages = [("Merge", self.merge), ("Split", self.split), ("Edit", self.edit)]
        for i, (name, page) in enumerate(pages):
            self.stack.addWidget(page)
            tab = named(tab_button(name, lambda _, i=i: self.show_tab(i)), "tab")
            tab.setCheckable(True)
            tab.setToolTip(f"Ctrl+{i + 1}")
            self.tabs.addButton(tab, i)
            bar.addWidget(tab)
            shortcut = QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self)
            shortcut.activated.connect(lambda i=i: self.show_tab(i))
        bar.addStretch(1)
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(bar)
        layout.addWidget(self.stack, 1)
        self.setCentralWidget(central)
        self.setMinimumSize(820, 560)
        self.resize(1100, 740)
        self.show_tab(0)

    def show_tab(self, index):
        self.tabs.button(index).setChecked(True)
        self.stack.setCurrentIndex(index)

    def open_paths(self, paths):
        """Two PDFs are to be merged; a single one is ready in the three tabs."""
        for panel, path in zip(self.merge.panels, paths):
            panel.load(path)
        if len(paths) == 1:
            self.split.panel.load(paths[0])
            self.edit.panel.load(paths[0])
            self.show_tab(2)

    def closeEvent(self, event):
        if self.edit.panel.may_discard():
            event.accept()
        else:
            event.ignore()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("pdftool")
    app.setDesktopFileName("pdftool")
    app.setWindowIcon(QIcon(str(Path(__file__).with_name("icon.png"))))
    style.apply(app)
    window = MainWindow()
    window.show()
    window.open_paths(sys.argv[1:3])
    sys.exit(app.exec())
