from PyQt6.QtCore import QEasingCurve, QPropertyAnimation, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from citywalk_backend.services.auth_service import AuthService


class LoginWindow(QDialog):
    login_success = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.auth_service = AuthService()
        self.setWindowTitle("CityPulse")
        self.setMinimumSize(880, 560)
        self._build_ui()

    def _build_ui(self):
        shell = QFrame()
        shell.setObjectName("authShell")

        brand_panel = self._build_brand_panel()
        form_panel = self._build_form_panel()

        shell_layout = QHBoxLayout(shell)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.setSpacing(0)
        shell_layout.addWidget(brand_panel, 5)
        shell_layout.addWidget(form_panel, 4)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 28)
        layout.addWidget(shell)

    def _build_brand_panel(self):
        panel = QFrame()
        panel.setObjectName("authBrandPanel")

        title = QLabel("CityPulse")
        title.setObjectName("loginTitle")

        slogan = QLabel("在街角、书页与咖啡香里，读懂一座城市。")
        slogan.setObjectName("loginSlogan")

        map_card = QFrame()
        map_card.setObjectName("authMapCard")
        map_layout = QVBoxLayout(map_card)
        map_layout.setContentsMargins(24, 22, 24, 22)
        map_layout.setSpacing(10)

        route_label = QLabel("今日漫游")
        route_label.setObjectName("authMapEyebrow")

        route_title = QLabel("旧书店 - 梧桐路 - 黄昏咖啡馆")
        route_title.setObjectName("authMapTitle")
        route_title.setWordWrap(True)

        route_hint = QLabel("慢下来，城市会把故事递给你。")
        route_hint.setObjectName("authMapHint")
        route_hint.setWordWrap(True)

        map_layout.addWidget(route_label)
        map_layout.addWidget(route_title)
        map_layout.addStretch()
        map_layout.addWidget(route_hint)

        footnote = QLabel("City Walk / Local Stories / Hidden Corners")
        footnote.setObjectName("authFootnote")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(42, 44, 42, 36)
        layout.setSpacing(18)
        layout.addWidget(title)
        layout.addWidget(slogan)
        layout.addStretch()
        layout.addWidget(map_card)
        layout.addStretch()
        layout.addWidget(footnote)
        return panel

    def _build_form_panel(self):
        panel = QFrame()
        panel.setObjectName("authFormPanel")

        self.stack = QStackedWidget()
        self.stack.setObjectName("authStack")
        self.stack.addWidget(self._build_login_page())
        self.stack.addWidget(self._build_register_page())

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(46, 44, 46, 44)
        layout.addWidget(self.stack)
        return panel

    def _build_login_page(self):
        page = QWidget()

        eyebrow = QLabel("欢迎回来")
        eyebrow.setObjectName("authEyebrow")

        heading = QLabel("继续你的城市漫游")
        heading.setObjectName("authHeading")

        subheading = QLabel("登录后收藏路线、记录足迹，发现更多带着生活气息的地点。")
        subheading.setObjectName("authSubheading")
        subheading.setWordWrap(True)

        self.username_input = QLineEdit()
        self.username_input.setObjectName("authInput")
        self.username_input.setPlaceholderText("用户名")
        self.username_input.setText("alice")

        self.password_input = QLineEdit()
        self.password_input.setObjectName("authInput")
        self.password_input.setPlaceholderText("密码")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)

        self.login_button = QPushButton("登录")
        self.login_button.setObjectName("primaryButton")
        self.login_button.clicked.connect(self._login)

        forgot_button = QPushButton("忘记密码？")
        forgot_button.setObjectName("linkButtonMuted")
        forgot_button.clicked.connect(self._forgot_password)

        switch_hint = QLabel("还没有账号？")
        switch_hint.setObjectName("authInlineText")

        register_button = QPushButton("立即注册，开启探索")
        register_button.setObjectName("linkButton")
        register_button.clicked.connect(self._show_register)

        switch_row = QHBoxLayout()
        switch_row.setContentsMargins(0, 0, 0, 0)
        switch_row.setSpacing(4)
        switch_row.addStretch()
        switch_row.addWidget(switch_hint)
        switch_row.addWidget(register_button)
        switch_row.addStretch()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        layout.addStretch()
        layout.addWidget(eyebrow)
        layout.addWidget(heading)
        layout.addWidget(subheading)
        layout.addSpacing(14)
        layout.addWidget(self.username_input)
        layout.addWidget(self.password_input)
        layout.addWidget(forgot_button, alignment=Qt.AlignmentFlag.AlignRight)
        layout.addSpacing(6)
        layout.addWidget(self.login_button)
        layout.addSpacing(10)
        layout.addLayout(switch_row)
        layout.addStretch()
        return page

    def _build_register_page(self):
        page = QWidget()

        eyebrow = QLabel("创建账号")
        eyebrow.setObjectName("authEyebrow")

        heading = QLabel("记录你的第一段城市故事")
        heading.setObjectName("authHeading")

        subheading = QLabel("只需要基础信息，就可以开始收藏 City Walk 路线。")
        subheading.setObjectName("authSubheading")
        subheading.setWordWrap(True)

        self.register_username_input = QLineEdit()
        self.register_username_input.setObjectName("authInput")
        self.register_username_input.setPlaceholderText("用户名")

        self.phone_input = QLineEdit()
        self.phone_input.setObjectName("authInput")
        self.phone_input.setPlaceholderText("手机号")

        self.register_password_input = QLineEdit()
        self.register_password_input.setObjectName("authInput")
        self.register_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.register_password_input.setPlaceholderText("密码（至少 6 位）")

        self.confirm_password_input = QLineEdit()
        self.confirm_password_input.setObjectName("authInput")
        self.confirm_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_password_input.setPlaceholderText("再次输入密码")

        self.register_submit_button = QPushButton("注册")
        self.register_submit_button.setObjectName("primaryButton")
        self.register_submit_button.clicked.connect(self._register)

        switch_hint = QLabel("已有账号？")
        switch_hint.setObjectName("authInlineText")

        login_button = QPushButton("返回登录")
        login_button.setObjectName("linkButton")
        login_button.clicked.connect(self._show_login)

        switch_row = QHBoxLayout()
        switch_row.setContentsMargins(0, 0, 0, 0)
        switch_row.setSpacing(4)
        switch_row.addStretch()
        switch_row.addWidget(switch_hint)
        switch_row.addWidget(login_button)
        switch_row.addStretch()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        layout.addStretch()
        layout.addWidget(eyebrow)
        layout.addWidget(heading)
        layout.addWidget(subheading)
        layout.addSpacing(14)
        layout.addWidget(self.register_username_input)
        layout.addWidget(self.phone_input)
        layout.addWidget(self.register_password_input)
        layout.addWidget(self.confirm_password_input)
        layout.addSpacing(6)
        layout.addWidget(self.register_submit_button)
        layout.addSpacing(10)
        layout.addLayout(switch_row)
        layout.addStretch()
        return page

    def _switch_page(self, index):
        if self.stack.currentIndex() == index:
            return
        self.stack.setCurrentIndex(index)
        effect = QGraphicsOpacityEffect(self.stack.currentWidget())
        self.stack.currentWidget().setGraphicsEffect(effect)
        animation = QPropertyAnimation(effect, b"opacity", self)
        animation.setDuration(280)
        animation.setStartValue(0.0)
        animation.setEndValue(1.0)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        animation.finished.connect(lambda: self.stack.currentWidget().setGraphicsEffect(None))
        self._page_animation = animation
        animation.start()

    def _show_register(self):
        self._switch_page(1)
        self.register_username_input.setFocus()

    def _show_login(self):
        self._switch_page(0)
        self.username_input.setFocus()

    def _login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text()
        if not username or not password:
            QMessageBox.warning(self, "登录失败", "请输入用户名和密码。")
            return

        self.login_button.setEnabled(False)
        self.login_button.setText("正在进入...")
        try:
            current_user = self.auth_service.login(username, password)
        except Exception as exc:
            QMessageBox.warning(self, "登录失败", str(exc))
            self.login_button.setEnabled(True)
            self.login_button.setText("登录")
            return

        self.login_button.setText("欢迎回来")
        self.login_success.emit(current_user)
        self.accept()

    def _register(self):
        username = self.register_username_input.text().strip()
        phone = self.phone_input.text().strip()
        password = self.register_password_input.text()
        confirm_password = self.confirm_password_input.text()

        if not username or not phone or not password:
            QMessageBox.warning(self, "注册失败", "用户名、手机号和密码不能为空。")
            return
        if password != confirm_password:
            QMessageBox.warning(self, "注册失败", "两次输入的密码不一致。")
            return

        self.register_submit_button.setEnabled(False)
        self.register_submit_button.setText("正在创建...")
        try:
            self.auth_service.register(username, password, phone)
        except Exception as exc:
            QMessageBox.warning(self, "注册失败", str(exc))
            self.register_submit_button.setEnabled(True)
            self.register_submit_button.setText("注册")
            return

        QMessageBox.information(self, "注册成功", "账号已创建，可以登录了。")
        self._fill_registered_username(username)
        self.register_submit_button.setEnabled(True)
        self.register_submit_button.setText("注册")
        self._show_login()

    def _forgot_password(self):
        QMessageBox.information(self, "忘记密码", "请联系管理员重置密码。")

    def _fill_registered_username(self, username):
        self.username_input.setText(username)
        self.password_input.clear()
        self.password_input.setFocus()
