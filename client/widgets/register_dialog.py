from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from citywalk_backend.services.auth_service import AuthService
from client.widgets.themed_message_box import ThemedMessageBox as QMessageBox


class RegisterDialog(QDialog):
    registered = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.auth_service = AuthService()
        self.setWindowTitle("Register CityPulse Account")
        self.setMinimumWidth(380)
        self._build_ui()

    def _build_ui(self):
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Choose a username")

        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("Phone number")

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setPlaceholderText("At least 6 characters")

        self.confirm_password_input = QLineEdit()
        self.confirm_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_password_input.setPlaceholderText("Repeat password")

        form = QFormLayout()
        form.addRow("Username", self.username_input)
        form.addRow("Phone", self.phone_input)
        form.addRow("Password", self.password_input)
        form.addRow("Confirm", self.confirm_password_input)

        register_button = QPushButton("Register")
        register_button.setObjectName("primaryButton")
        register_button.clicked.connect(self._register)

        cancel_button = QPushButton("Cancel")
        cancel_button.clicked.connect(self.reject)

        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(cancel_button)
        actions.addWidget(register_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)
        layout.addLayout(form)
        layout.addLayout(actions)

    def _register(self):
        username = self.username_input.text().strip()
        phone = self.phone_input.text().strip()
        password = self.password_input.text()
        confirm_password = self.confirm_password_input.text()

        if not username or not phone or not password:
            QMessageBox.warning(self, "Register failed", "Username, phone, and password are required.")
            return
        if password != confirm_password:
            QMessageBox.warning(self, "Register failed", "Passwords do not match.")
            return

        try:
            self.auth_service.register(username, password, phone)
        except Exception as exc:
            QMessageBox.warning(self, "Register failed", str(exc))
            return

        QMessageBox.information(self, "Register", "Account created. You can log in now.")
        self.registered.emit(username)
        self.accept()
