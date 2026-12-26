"""Black buckram theme: flat black cloth, white pages, foil gold for what is kept."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPalette

BUCKRAM = "#0F0F0F"  # window ground
CLOTH = "#1A1A1A"  # work areas, fields
RULE = "#383838"  # separators, pressed
LINE = "#4C4C4C"  # control outlines
HOVER = "#666666"  # hover outlines, scrollbar hover
INK = "#F0EFEC"  # text
MUTED = "#A5A49F"  # secondary text
DISABLED = "#7C7C79"
GOLD = "#C9A54E"  # what will be written and the one primary action, nothing else
GOLD_LIGHT = "#D7B866"
GOLD_DARK = "#B08F3F"
ALERT = "#FF7A6E"  # a bad page range or an unreadable file

STYLESHEET = f"""
QToolTip {{ color: {INK}; background: {CLOTH}; border: 1px solid {LINE}; padding: 4px 6px; }}
QLabel#muted {{ color: {MUTED}; }}
QLabel#error {{ color: {ALERT}; }}
QLabel#title[empty="true"] {{ color: {MUTED}; }}
QLabel#total {{ color: {GOLD}; }}
QLabel#total[none="true"] {{ color: {MUTED}; }}
QPushButton {{
    color: {INK}; background: transparent; border: 1px solid {LINE};
    border-radius: 5px; padding: 5px 12px; min-height: 20px;
}}
QPushButton:hover {{ background: {CLOTH}; border-color: {HOVER}; }}
QPushButton:pressed {{ background: {RULE}; }}
QPushButton:focus {{ border-color: {MUTED}; }}
QPushButton:disabled {{ color: {DISABLED}; border-color: {RULE}; }}
QPushButton#primary {{
    color: {BUCKRAM}; background: {GOLD}; border: 1px solid {GOLD};
    padding: 0 24px; min-height: 38px; font-weight: 700;
}}
QPushButton#primary:hover {{ background: {GOLD_LIGHT}; border-color: {GOLD_LIGHT}; }}
QPushButton#primary:pressed {{ background: {GOLD_DARK}; border-color: {GOLD_DARK}; }}
QPushButton#primary:focus {{ border-color: {INK}; }}
QPushButton#primary:disabled {{ color: {MUTED}; background: {LINE}; border-color: {LINE}; }}
QPushButton#swap {{
    border-radius: 17px; padding: 0;
    min-width: 34px; max-width: 34px; min-height: 34px; max-height: 34px;
}}
QPushButton:checked {{ background: {LINE}; border-color: {MUTED}; }}
QPushButton#tab {{
    color: {MUTED}; background: transparent; border: none; border-radius: 0;
    border-bottom: 2px solid transparent; padding: 5px 1px;
}}
QPushButton#tab:hover, QPushButton#tab:focus {{ color: {INK}; }}
QPushButton#tab:checked {{ color: {INK}; border-bottom-color: {INK}; }}
QPushButton#ink {{
    border: 2px solid {LINE}; border-radius: 11px; padding: 0;
    min-width: 18px; max-width: 18px; min-height: 18px; max-height: 18px;
}}
QPushButton#ink:hover, QPushButton#ink:focus {{ border-color: {MUTED}; }}
QPushButton#ink:checked {{ border-color: {INK}; }}
QLineEdit, QSpinBox {{
    color: {INK}; background: {CLOTH}; border: 1px solid {LINE}; border-radius: 5px;
    padding: 5px 8px; selection-color: {INK}; selection-background-color: {HOVER};
}}
QLineEdit:focus, QSpinBox:focus {{ border-color: {MUTED}; }}
QLineEdit[bad="true"] {{ border-color: {ALERT}; }}
QLineEdit:disabled, QSpinBox:disabled {{ color: {DISABLED}; border-color: {RULE}; }}
QListView, QGraphicsView {{
    background: {CLOTH}; border: 1px solid {CLOTH}; border-radius: 4px;
}}
QListView[drop="true"] {{ border-color: {GOLD}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 4px 2px 4px 0; }}
QScrollBar::handle:vertical {{ background: {LINE}; border-radius: 4px; min-height: 32px; }}
QScrollBar::handle:vertical:hover {{ background: {HOVER}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 0 4px 2px 4px; }}
QScrollBar::handle:horizontal {{ background: {LINE}; border-radius: 4px; min-width: 32px; }}
QScrollBar::handle:horizontal:hover {{ background: {HOVER}; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: none; }}
QFrame#spine {{ border-top: 1px solid {RULE}; }}
"""


def palette():
    """Palette for the parts the stylesheet does not reach (menus, dialogs, caret)."""
    p = QPalette()
    roles = QPalette.ColorRole
    for role, colour in [
        (roles.Window, BUCKRAM),
        (roles.WindowText, INK),
        (roles.Base, CLOTH),
        (roles.AlternateBase, CLOTH),
        (roles.Text, INK),
        (roles.PlaceholderText, MUTED),
        (roles.Button, CLOTH),
        (roles.ButtonText, INK),
        (roles.Highlight, HOVER),
        (roles.HighlightedText, INK),
        (roles.ToolTipBase, CLOTH),
        (roles.ToolTipText, INK),
        (roles.Link, GOLD),
    ]:
        p.setColor(role, QColor(colour))
    for role in (roles.Text, roles.WindowText, roles.ButtonText):
        p.setColor(QPalette.ColorGroup.Disabled, role, QColor(DISABLED))
    return p


def tabular(font):
    """Same font with tabular figures, so counts do not jitter (Qt >= 6.7)."""
    font = QFont(font)
    if hasattr(QFont, "Tag"):
        font.setFeature(QFont.Tag("tnum"), 1)
    return font


def apply(app):
    app.setStyle("Fusion")
    if hasattr(app.styleHints(), "setColorScheme"):  # dark title bar on Windows
        app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    for file in (Path(__file__).parent / "fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(file))
    font = app.font()
    font.setFamilies(["Barlow", *font.families()])
    app.setFont(font)
    app.setPalette(palette())
    app.setStyleSheet(STYLESHEET)
