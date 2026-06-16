from pathlib import Path

from PyQt6.QtCore import (
    QEasingCurve,
    QEvent,
    QPoint,
    QPropertyAnimation,
    QRectF,
    QSettings,
    Qt,
    pyqtSignal,
)
from PyQt6.QtGui import QAction, QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QCheckBox,
    QLineEdit,
    QPushButton,
    QSizeGrip,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from client.api import get_api_client, unwrap_data
from client.widgets.footstep_button import FootstepButton
from client.widgets.rounded_image_widget import RoundedImageWidget
from client.widgets.themed_message_box import ThemedMessageBox as QMessageBox

try:
    import keyring
    from keyring.errors import KeyringError, PasswordDeleteError
except ImportError:
    keyring = None
    KeyringError = PasswordDeleteError = Exception

RESOURCE_DIR = Path(__file__).resolve().parents[1] / "resources" / "auth"
SETTINGS_ORG = "CityPulse"
SETTINGS_APP = "CityPulseClient"
KEYRING_SERVICE = "CityPulse"


class LoginWindow(QDialog):
    login_success = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.api_client = get_api_client()
        self.settings = QSettings(SETTINGS_ORG, SETTINGS_APP)
        self.setWindowTitle("CityPulse")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMinimumSize(940, 620)
        self._drag_position = QPoint()
        self._build_ui()
        self._load_saved_credentials()

    def _build_ui(self):
        outer_frame = QFrame()
        outer_frame.setObjectName("authOuterFrame")

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(34)
        shadow.setOffset(0, 10)
        shadow.setColor(QColor(54, 40, 25, 90))

        inner_frame = QFrame()
        inner_frame.setObjectName("authInnerFrame")
        inner_frame.setGraphicsEffect(shadow)
        self.auth_frame = inner_frame

        brand_panel = self._build_brand_panel()
        form_panel = self._build_form_panel()
        self.form_panel = form_panel
        brand_panel.setMinimumWidth(460)
        form_panel.setMinimumWidth(460)

        content_layout = QHBoxLayout(inner_frame)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        content_layout.addWidget(brand_panel, 1)
        content_layout.addWidget(form_panel, 1)

        outer_layout = QVBoxLayout(outer_frame)
        outer_layout.setContentsMargins(22, 22, 25, 25)
        outer_layout.addWidget(inner_frame)

        self.close_button = QPushButton("×", form_panel)
        self.close_button.setObjectName("authCloseButton")
        self.close_button.setFixedSize(48, 48)
        self.close_button.clicked.connect(self.close)
        self.close_button.raise_()
        form_panel.installEventFilter(self)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 16)
        layout.addWidget(outer_frame)

        self.resize_grip = QSizeGrip(self)
        self.resize_grip.setObjectName("authResizeGrip")
        self.resize_grip.setFixedSize(24, 24)
        self.resize_grip.raise_()

    def _build_brand_panel(self):
        panel = QFrame()
        panel.setObjectName("authBrandPanel")

        shadow_layer = QLabel(panel)
        shadow_layer.setObjectName("authBrandLeafShadow")
        shadow_layer.setPixmap(QPixmap(str(RESOURCE_DIR / "leaf_shadow_left.png")))
        shadow_layer.setScaledContents(True)
        shadow_effect = QGraphicsOpacityEffect(shadow_layer)
        shadow_effect.setOpacity(0.34)
        shadow_layer.setGraphicsEffect(shadow_effect)
        shadow_layer.lower()

        title = QLabel("CityPulse")
        title.setObjectName("loginTitle")

        slogan = QLabel("用脚步读懂一座城市。")
        slogan.setObjectName("loginSlogan")

        quote = QLabel("A city is best read on foot.")
        quote.setObjectName("authQuote")

        self.auth_illustration = RoundedImageWidget(
            RESOURCE_DIR / "street_illustration.png"
        )
        self.auth_illustration.setObjectName("authIllustration")
        self.auth_illustration.setMinimumSize(260, 260)

        footnote = QLabel("City Walk / Local Stories / Hidden Corners")
        footnote.setObjectName("authFootnote")

        content = QWidget(panel)
        content.setObjectName("authBrandContent")
        content.raise_()

        layout = QVBoxLayout(content)
        layout.setContentsMargins(64, 34, 64, 46)
        layout.setSpacing(12)
        layout.addWidget(title)
        layout.addWidget(quote)
        layout.addWidget(slogan)
        layout.addSpacing(18)
        layout.addWidget(self.auth_illustration, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addSpacing(14)
        layout.addWidget(footnote)

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(0, 0, 0, 0)
        panel_layout.addWidget(content)
        return panel

    def _build_form_panel(self):
        panel = QFrame()
        panel.setObjectName("authFormPanel")

        shadow_layer = QLabel(panel)
        shadow_layer.setObjectName("authLeafShadow")
        shadow_layer.setPixmap(QPixmap(str(RESOURCE_DIR / "leaf_shadow_right.png")))
        shadow_layer.setScaledContents(True)
        shadow_effect = QGraphicsOpacityEffect(shadow_layer)
        shadow_effect.setOpacity(0.42)
        shadow_layer.setGraphicsEffect(shadow_effect)
        shadow_layer.lower()

        self.stack = QStackedWidget()
        self.stack.setObjectName("authStack")
        self.stack.addWidget(self._build_login_page())
        self.stack.addWidget(self._build_register_page())

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(54, 64, 54, 54)
        layout.addWidget(self.stack)
        self.stack.raise_()
        return panel

    def resizeEvent(self, event):
        super().resizeEvent(event)
        for panel in self.findChildren(QFrame, "authFormPanel"):
            for shadow_layer in panel.findChildren(QLabel, "authLeafShadow"):
                width = max(panel.width(), 1)
                height = max(panel.height(), 1)
                shadow_layer.setGeometry(
                    int(width * 0.02),
                    -int(height * 0.03),
                    int(width * 1.02),
                    int(height * 1.05),
                )
        for panel in self.findChildren(QFrame, "authBrandPanel"):
            for shadow_layer in panel.findChildren(QLabel, "authBrandLeafShadow"):
                width = max(panel.width(), 1)
                height = max(panel.height(), 1)
                shadow_layer.setGeometry(
                    -int(width * 0.08),
                    int(height * 0.34),
                    int(width * 0.96),
                    int(height * 0.70),
                )
            for content in panel.findChildren(QWidget, "authBrandContent"):
                content.setGeometry(panel.rect())
            if hasattr(self, "auth_illustration"):
                side = min(
                    max(panel.width() - 128, 260),
                    max(panel.height() - 310, 260),
                    360,
                )
                self.auth_illustration.setFixedSize(side, side)
        self._position_close_button()
        self._position_resize_grip()

    def eventFilter(self, watched, event):
        if (
            hasattr(self, "form_panel")
            and watched is self.form_panel
            and event.type() == QEvent.Type.Resize
        ):
            self._position_close_button()
        return super().eventFilter(watched, event)

    def _position_close_button(self):
        if hasattr(self, "close_button") and hasattr(self, "form_panel"):
            self.close_button.move(
                max(16, self.form_panel.width() - self.close_button.width() - 16), 16
            )
            self.close_button.raise_()

    def _position_resize_grip(self):
        if hasattr(self, "resize_grip"):
            margin = 18
            self.resize_grip.move(
                max(0, self.width() - self.resize_grip.width() - margin),
                max(0, self.height() - self.resize_grip.height() - margin),
            )
            self.resize_grip.raise_()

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

    def _build_login_page(self):
        page = QWidget()

        eyebrow = QLabel("欢迎回来")
        eyebrow.setObjectName("authEyebrow")

        heading = QLabel("今天去哪里漫游？")
        heading.setObjectName("authHeading")

        subheading = QLabel("登录以同步你的城市足迹。")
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
        self._add_password_visibility_toggle(self.password_input)

        self.remember_password_checkbox = QCheckBox("记住密码")
        self.remember_password_checkbox.setObjectName("authRememberPassword")

        self.login_button = FootstepButton("登录")
        self.login_button.setObjectName("primaryButton")
        self.login_button.clicked.connect(self._login)

        forgot_button = QPushButton("忘记密码？")
        forgot_button.setObjectName("linkButtonMuted")
        forgot_button.clicked.connect(self._forgot_password)

        password_options = QHBoxLayout()
        password_options.setContentsMargins(0, 0, 0, 0)
        password_options.addWidget(self.remember_password_checkbox)
        password_options.addStretch()
        password_options.addWidget(forgot_button)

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
        layout.addLayout(password_options)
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
        self._add_password_visibility_toggle(self.register_password_input)

        self.confirm_password_input = QLineEdit()
        self.confirm_password_input.setObjectName("authInput")
        self.confirm_password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_password_input.setPlaceholderText("再次输入密码")
        self._add_password_visibility_toggle(self.confirm_password_input)

        self.register_submit_button = FootstepButton("注册")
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

    def _add_password_visibility_toggle(self, line_edit):
        visible_icon = self._make_eye_icon(is_visible=True)
        hidden_icon = self._make_eye_icon(is_visible=False)
        action = QAction(hidden_icon, "显示密码", line_edit)
        action.setCheckable(True)
        line_edit.addAction(action, QLineEdit.ActionPosition.TrailingPosition)

        def toggle_visibility(checked):
            line_edit.setEchoMode(
                QLineEdit.EchoMode.Normal
                if checked
                else QLineEdit.EchoMode.Password
            )
            action.setIcon(visible_icon if checked else hidden_icon)
            action.setText("隐藏密码" if checked else "显示密码")

        action.toggled.connect(toggle_visibility)

    def _make_eye_icon(self, is_visible):
        pixmap = QPixmap(24, 24)
        pixmap.fill(Qt.GlobalColor.transparent)

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        color = QColor("#b8a182")
        pen = QPen(color, 2.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        eye_path = QPainterPath()
        eye_path.moveTo(3, 12)
        eye_path.cubicTo(6.5, 6.8, 17.5, 6.8, 21, 12)
        eye_path.cubicTo(17.5, 17.2, 6.5, 17.2, 3, 12)
        painter.drawPath(eye_path)

        if is_visible:
            painter.setBrush(color)
            painter.drawEllipse(QRectF(9, 9, 6, 6))
        else:
            painter.drawLine(5, 19, 19, 5)

        painter.end()
        return QIcon(pixmap)

    def _load_saved_credentials(self):
        saved_username = self.settings.value("auth/username", "", type=str)
        remember_password = self.settings.value(
            "auth/remember_password", False, type=bool
        )

        if saved_username:
            self.username_input.setText(saved_username)
        self.remember_password_checkbox.setChecked(remember_password)

        if not remember_password or not saved_username or keyring is None:
            return

        try:
            saved_password = keyring.get_password(KEYRING_SERVICE, saved_username)
        except KeyringError:
            saved_password = None

        if saved_password:
            self.password_input.setText(saved_password)

    def _save_login_preferences(self, username, password):
        self.settings.setValue("auth/username", username)
        remember_password = self.remember_password_checkbox.isChecked()
        self.settings.setValue("auth/remember_password", remember_password)

        if keyring is None:
            if remember_password:
                self.settings.setValue("auth/remember_password", False)
                self.remember_password_checkbox.setChecked(False)
                QMessageBox.warning(
                    self,
                    "无法记住密码",
                    "当前环境未安装 keyring，密码不会被保存。",
                )
            return

        try:
            if remember_password:
                keyring.set_password(KEYRING_SERVICE, username, password)
            else:
                self._delete_saved_password(username)
        except KeyringError as exc:
            self.settings.setValue("auth/remember_password", False)
            self.remember_password_checkbox.setChecked(False)
            QMessageBox.warning(self, "无法记住密码", str(exc))

    def _delete_saved_password(self, username):
        if not username or keyring is None:
            return
        try:
            keyring.delete_password(KEYRING_SERVICE, username)
        except PasswordDeleteError:
            pass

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
        animation.finished.connect(
            lambda: self.stack.currentWidget().setGraphicsEffect(None)
        )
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
            current_user = unwrap_data(
                self.api_client.post_auth_login(
                    {"username": username, "password": password}
                )
            )
        except Exception as exc:
            QMessageBox.warning(self, "登录失败", str(exc))
            self.login_button.setEnabled(True)
            self.login_button.setText("登录")
            return

        self.login_button.setText("欢迎回来")
        self._save_login_preferences(username, password)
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
            unwrap_data(
                self.api_client.post_auth_register(
                    {
                        "username": username,
                        "password": password,
                        "phone_number": phone,
                    }
                )
            )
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
