"""Black buckram theme: flat black cloth, white pages, foil gold for what is kept."""

from PySide6.QtGui import QColor, QFont, QPalette

BUCKRAM = "#17171A"  # window ground
CLOTH = "#202024"  # work areas, fields
RULE = "#2A2A2F"  # separators, pressed
LINE = "#3A3A40"  # control outlines
HOVER = "#55535A"  # hover outlines, scrollbar hover
INK = "#E9E6DE"  # text
MUTED = "#8A877F"  # secondary text
DISABLED = "#5C5A55"
GOLD = "#C9A54E"  # kept pages and the one primary action, nothing else
GOLD_LIGHT = "#D7B866"
GOLD_DARK = "#B08F3F"
ALERT = "#E5604A"  # a bad page range or an unreadable file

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
QPushButton#merge {{
    color: {BUCKRAM}; background: {GOLD}; border: 1px solid {GOLD};
    padding: 0 24px; min-height: 38px; font-weight: 700;
}}
QPushButton#merge:hover {{ background: {GOLD_LIGHT}; border-color: {GOLD_LIGHT}; }}
QPushButton#merge:pressed {{ background: {GOLD_DARK}; border-color: {GOLD_DARK}; }}
QPushButton#merge:focus {{ border-color: {INK}; }}
QPushButton#merge:disabled {{ color: {MUTED}; background: {LINE}; border-color: {LINE}; }}
QPushButton#swap {{
    border-radius: 17px; padding: 0;
    min-width: 34px; max-width: 34px; min-height: 34px; max-height: 34px;
}}
QLineEdit {{
    color: {INK}; background: {CLOTH}; border: 1px solid {LINE}; border-radius: 5px;
    padding: 5px 8px; selection-color: {INK}; selection-background-color: {HOVER};
}}
QLineEdit:focus {{ border-color: {MUTED}; }}
QLineEdit[bad="true"] {{ border-color: {ALERT}; }}
QLineEdit:disabled {{ color: {DISABLED}; border-color: {RULE}; }}
QListView {{
    background: {CLOTH}; border: 1px solid {CLOTH}; border-radius: 4px;
}}
QListView[drop="true"] {{ border-color: {GOLD}; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 4px 2px 4px 0; }}
QScrollBar::handle:vertical {{ background: {LINE}; border-radius: 4px; min-height: 32px; }}
QScrollBar::handle:vertical:hover {{ background: {HOVER}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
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
    app.setPalette(palette())
    app.setStyleSheet(STYLESHEET)
