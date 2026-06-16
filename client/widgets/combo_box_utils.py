from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QComboBox, QListView


_POPUP_VIEW_STYLE = """
QListView {
    background: #fffaf1;
    border: none;
    color: #2f2a24;
    outline: none;
    padding: 6px;
}

QListView::item {
    background: #fffaf1;
    color: #2f2a24;
    padding: 7px 24px 7px 12px;
    border-radius: 5px;
}

QListView::item:selected {
    background: #f2e4cf;
    color: #71320d;
}
"""

_POPUP_CONTAINER_STYLE = """
QFrame {
    background: #fffaf1;
    border: 1px solid #d8c6ad;
    border-radius: 10px;
}
"""


def polish_combo_popup(combo: QComboBox) -> None:
    popup_view = QListView(combo)
    combo.setView(popup_view)
    popup_view.setStyleSheet(_POPUP_VIEW_STYLE)
    popup_view.setAutoFillBackground(True)

    popup_palette = popup_view.palette()
    popup_palette.setColor(QPalette.ColorRole.Base, QColor("#fffaf1"))
    popup_palette.setColor(QPalette.ColorRole.Window, QColor("#fffaf1"))
    popup_palette.setColor(QPalette.ColorRole.Text, QColor("#2f2a24"))
    popup_palette.setColor(QPalette.ColorRole.Highlight, QColor("#f2e4cf"))
    popup_palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#71320d"))
    popup_view.setPalette(popup_palette)

    viewport = popup_view.viewport()
    viewport.setAutoFillBackground(True)
    viewport.setPalette(popup_palette)
    viewport.setStyleSheet("background: #fffaf1;")

    popup_window = popup_view.window()
    popup_window.setAutoFillBackground(True)
    popup_window.setPalette(popup_palette)
    popup_window.setStyleSheet(_POPUP_CONTAINER_STYLE)
