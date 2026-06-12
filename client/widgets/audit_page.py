from PyQt6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout, QWidget


class AuditPage(QWidget):
    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self._build_ui()

    def _build_ui(self):
        eyebrow = QLabel("管理员")
        eyebrow.setObjectName("pageEyebrow")

        title = QLabel("路线审核")
        title.setObjectName("pageTitle")

        subtitle = QLabel("这里将展示待审核路线，并支持批准或驳回。")
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)

        panel = QFrame()
        panel.setObjectName("softPanel")

        body = QLabel(
            "接口预留：后续补充 pending 路线查询后，可在这里接入 "
            "RouteService.audit_route(admin_user, route_id, approved)。"
        )
        body.setObjectName("pageSubtitle")
        body.setWordWrap(True)

        refresh_button = QPushButton("刷新待审核路线")
        refresh_button.setEnabled(False)

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(18, 16, 18, 16)
        panel_layout.setSpacing(12)
        panel_layout.addWidget(body)
        panel_layout.addWidget(refresh_button)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(12)
        layout.addWidget(eyebrow)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(panel)
        layout.addStretch()
