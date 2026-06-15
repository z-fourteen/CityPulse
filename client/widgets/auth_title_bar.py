from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QWidget


class AuthTitleBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._drag_position = QPoint()
        self.setObjectName("authTitleBar")
        self.setFixedHeight(58)
        self._build_ui()

    def _build_ui(self):
        self.close_button = QPushButton("×")
        self.close_button.setObjectName("authCloseButton")
        self.close_button.setFixedSize(42, 42)
        self.close_button.clicked.connect(lambda: self.window().close())

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 12, 16, 0)
        layout.addStretch()
        layout.addWidget(self.close_button)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_position = event.globalPosition().toPoint() - self.window().frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self.window().move(event.globalPosition().toPoint() - self._drag_position)
            event.accept()
