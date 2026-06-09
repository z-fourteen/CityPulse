from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from citywalk_backend.repositories.user_repository import UserRepository


class LoginWindow(QDialog):
    login_success = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.user_repository = UserRepository()
        self.setWindowTitle("CITYWALK Login")
        self.setMinimumWidth(360)
        self._build_ui()

    def _build_ui(self):
        title = QLabel("CITYWALK")
        title.setObjectName("appTitle")
        title.setStyleSheet("color: #111827;")

        subtitle = QLabel("Select a demo user to enter the C/S client.")
        subtitle.setObjectName("mutedText")

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("alice / bob_editor / admin")
        self.username_input.setText("alice")

        self.quick_user = QComboBox()
        self.quick_user.addItems(["alice", "bob_editor", "admin"])
        self.quick_user.currentTextChanged.connect(self.username_input.setText)

        form = QFormLayout()
        form.addRow("Demo user", self.quick_user)
        form.addRow("Username", self.username_input)

        login_button = QPushButton("Login")
        login_button.setObjectName("primaryButton")
        login_button.clicked.connect(self._login)

        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(login_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.setSpacing(14)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addLayout(form)
        layout.addLayout(actions)

    def _login(self):
        username = self.username_input.text().strip()
        if not username:
            QMessageBox.warning(self, "Login failed", "Please enter a username.")
            return

        user = self.user_repository.get_by_username(username)
        if not user:
            QMessageBox.warning(self, "Login failed", "User not found.")
            return

        current_user = {
            "user_id": user["user_id"],
            "username": user["username"],
            "role": user["role"],
        }
        self.login_success.emit(current_user)
        self.accept()
