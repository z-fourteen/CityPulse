from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QMessageBox as QtMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class ThemedMessageBox(QDialog):
    def __init__(self, parent, title, message, kind="information"):
        super().__init__(parent)
        self._drag_position = QPoint()
        self.setWindowTitle(title)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)
        self.setMinimumWidth(390)

        shell = QFrame()
        shell.setObjectName("themedMessageShell")

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(30)
        shadow.setOffset(0, 10)
        shadow.setColor(QColor(54, 40, 25, 90))
        shell.setGraphicsEffect(shadow)

        title_label = QLabel(title)
        title_label.setObjectName("themedMessageTitle")

        close_button = QPushButton("x")
        close_button.setObjectName("themedMessageCloseButton")
        close_button.setFixedSize(32, 32)
        close_button.clicked.connect(self.accept)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.addWidget(title_label)
        header.addStretch()
        header.addWidget(close_button)

        icon = QLabel(self._icon_text(kind))
        icon.setObjectName(f"themedMessageIcon_{kind}")
        icon.setFixedSize(42, 42)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)

        body = QLabel(message)
        body.setObjectName("themedMessageBody")
        body.setWordWrap(True)
        body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        content = QHBoxLayout()
        content.setContentsMargins(0, 6, 0, 4)
        content.setSpacing(14)
        content.addWidget(icon, alignment=Qt.AlignmentFlag.AlignTop)
        content.addWidget(body, 1)

        ok_button = QPushButton("确定")
        ok_button.setObjectName("themedMessagePrimaryButton")
        ok_button.clicked.connect(self.accept)
        ok_button.setDefault(True)

        actions = QHBoxLayout()
        actions.setContentsMargins(0, 8, 0, 0)
        actions.addStretch()
        actions.addWidget(ok_button)

        shell_layout = QVBoxLayout(shell)
        shell_layout.setContentsMargins(26, 22, 26, 22)
        shell_layout.setSpacing(12)
        shell_layout.addLayout(header)
        shell_layout.addLayout(content)
        shell_layout.addLayout(actions)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 22)
        layout.addWidget(shell)

    @staticmethod
    def information(parent, title, message):
        return ThemedMessageBox._show(parent, title, message, "information")

    @staticmethod
    def warning(parent, title, message):
        return ThemedMessageBox._show(parent, title, message, "warning")

    @staticmethod
    def critical(parent, title, message):
        return ThemedMessageBox._show(parent, title, message, "critical")

    @staticmethod
    def _show(parent, title, message, kind):
        dialog = ThemedMessageBox(parent, title, message, kind)
        dialog.exec()
        return QtMessageBox.StandardButton.Ok

    @staticmethod
    def _icon_text(kind):
        if kind == "warning":
            return "!"
        if kind == "critical":
            return "x"
        return "i"

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_position = (
                event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            )
            event.accept()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_position)
            event.accept()
        super().mouseMoveEvent(event)
