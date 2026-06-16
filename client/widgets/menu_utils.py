from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QMenu


_MENU_STYLE = """
QMenu {
    background: #fffaf1;
    border: 1px solid #d8c6ad;
    border-radius: 10px;
    padding: 6px;
}

QMenu::item {
    color: #2f2a24;
    padding: 8px 28px 8px 12px;
    border-radius: 6px;
    background: transparent;
}

QMenu::item:selected {
    background: #f2e4cf;
    color: #71320d;
}

QMenu::separator {
    height: 1px;
    background: #e3d4be;
    margin: 5px 8px;
}
"""


def polish_menu_popup(menu: QMenu) -> None:
    menu.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    menu.setAutoFillBackground(True)
    menu.setStyleSheet(_MENU_STYLE)

    palette = menu.palette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#fffaf1"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#fffaf1"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#fffaf1"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#2f2a24"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#2f2a24"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#f2e4cf"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#71320d"))
    menu.setPalette(palette)
