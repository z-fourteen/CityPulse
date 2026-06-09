from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from citywalk_backend.services.auth_service import AuthService

from client.widgets.register_dialog import RegisterDialog


class LoginWindow(QDialog):
    login_success = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.auth_service = AuthService()
        self.setWindowTitle("CityPulse Login")
        self.setMinimumWidth(420)
        self._build_ui()

    def _build_ui(self):
        title = QLabel("CityPulse")
        title.setObjectName("loginTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        slogan = QLabel("A city is best read on foot.")
        slogan.setObjectName("loginSlogan")
        slogan.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")
        self.username_input.setText("alice")

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)

        login_button = QPushButton("Login")
        login_button.setObjectName("primaryButton")
        login_button.clicked.connect(self._login)

        register_button = QPushButton("Register")
        register_button.clicked.connect(self._open_register)

        actions = QHBoxLayout()
        actions.addWidget(register_button)
        actions.addWidget(login_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(36, 36, 36, 36)
        layout.setSpacing(16)
        layout.addWidget(title)
        layout.addWidget(slogan)
        layout.addSpacing(8)
        layout.addWidget(self.username_input)
        layout.addWidget(self.password_input)
        layout.addLayout(actions)

    def _login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text()
        if not username or not password:
            QMessageBox.warning(self, "Login failed", "Please enter username and password.")
            return

        try:
            current_user = self.auth_service.login(username, password)
        except Exception as exc:
            QMessageBox.warning(self, "Login failed", str(exc))
            return

        self.login_success.emit(current_user)
        self.accept()

    def _open_register(self):
        dialog = RegisterDialog(self)
        dialog.registered.connect(self._fill_registered_username)
        dialog.exec()

    def _fill_registered_username(self, username):
        self.username_input.setText(username)
        self.password_input.clear()
        self.password_input.setFocus()
