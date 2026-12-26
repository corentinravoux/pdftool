"""Desktop window: the three tabs Merge, Split and Edit."""

import sys
from pathlib import Path

from PySide6.QtGui import QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from . import look
from .edit import EditPage
from .merge import MergePage
from .split import SplitPage
from .widgets import tab_button

ICON = str(Path(__file__).with_name("icon.svg"))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("pdftool")
        self.merge, self.split, self.edit = MergePage(), SplitPage(), EditPage()
        self.stack = QStackedWidget()
        self.tabs = QButtonGroup(self)
        logo = QLabel()
        logo.setPixmap(QIcon(ICON).pixmap(28, 28))
        frame = look.role(QFrame(), "bar")
        bar = QHBoxLayout(frame)
        bar.setContentsMargins(24, 0, look.SPACE["xl"], 0)
        bar.setSpacing(look.SPACE["m"])
        bar.addWidget(logo)
        bar.addWidget(look.role(QLabel("pdftool"), "name"))
        bar.addSpacing(14)
        tabs = QHBoxLayout()
        tabs.setSpacing(2)
        bar.addLayout(tabs)
        actions = QHBoxLayout()
        actions.setSpacing(look.SPACE["s"])
        actions.addStretch(1)
        bar.addLayout(actions, 1)
        self.pages = [self.merge, self.split, self.edit]
        for i, (name, page) in enumerate(zip(("Merge", "Split", "Edit"), self.pages)):
            self.stack.addWidget(page)
            for each in page.bar_parts:
                actions.addWidget(each)
            tab = look.role(tab_button(name, lambda _, i=i: self.show_tab(i)), "tab")
            tab.setCheckable(True)
            tab.setToolTip(f"Ctrl+{i + 1}")
            self.tabs.addButton(tab, i)
            tabs.addWidget(tab)
            shortcut = QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self)
            shortcut.activated.connect(lambda i=i: self.show_tab(i))
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(frame)
        layout.addWidget(self.stack, 1)
        self.setCentralWidget(central)
        self.setMinimumSize(820, 560)
        self.resize(1240, 800)
        self.show_tab(0)

    def show_tab(self, index):
        self.tabs.button(index).setChecked(True)
        self.stack.setCurrentIndex(index)
        for i, page in enumerate(self.pages):
            for each in page.bar_parts:
                each.setVisible(i == index)
        if self.focusWidget() not in self.tabs.buttons():
            self.pages[index].first.setFocus()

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
    app.setWindowIcon(QIcon(ICON))
    look.apply(app)
    app.styleHints().colorSchemeChanged.connect(lambda: look.apply(app))
    window = MainWindow()
    window.show()
    window.open_paths(sys.argv[1:3])
    sys.exit(app.exec())
