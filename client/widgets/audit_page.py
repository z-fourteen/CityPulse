from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from citywalk_backend.services.route_service import RouteService
from client.widgets.themed_message_box import ThemedMessageBox as QMessageBox


class AuditPage(QWidget):
    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self.route_service = RouteService()
        self.routes = []
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        eyebrow = QLabel("管理员")
        eyebrow.setObjectName("pageEyebrow")

        title = QLabel("路线审核")
        title.setObjectName("pageTitle")

        subtitle = QLabel("审核用户提交的路线；如果使用了自定义主题，通过审核时会自动写入主题库。")
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)

        panel = QFrame()
        panel.setObjectName("softPanel")

        self.summary = QLabel("正在加载待审核路线...")
        self.summary.setObjectName("pageSubtitle")
        self.summary.setWordWrap(True)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["ID", "路线", "主题", "城市", "作者", "提交时间"])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self._update_actions)
        self.table.horizontalHeader().setStretchLastSection(True)

        self.refresh_button = QPushButton("刷新待审核路线")
        self.refresh_button.clicked.connect(self.refresh)

        self.approve_button = QPushButton("通过")
        self.approve_button.clicked.connect(lambda: self._audit_selected(True))
        self.approve_button.setEnabled(False)

        self.reject_button = QPushButton("驳回")
        self.reject_button.clicked.connect(lambda: self._audit_selected(False))
        self.reject_button.setEnabled(False)

        actions = QHBoxLayout()
        actions.addWidget(self.refresh_button)
        actions.addStretch()
        actions.addWidget(self.reject_button)
        actions.addWidget(self.approve_button)

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(18, 16, 18, 16)
        panel_layout.setSpacing(12)
        panel_layout.addWidget(self.summary)
        panel_layout.addWidget(self.table)
        panel_layout.addLayout(actions)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(12)
        layout.addWidget(eyebrow)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(panel)
        layout.addStretch()

    def refresh(self):
        try:
            self.routes = self.route_service.list_pending_routes(self.current_user)
        except Exception as exc:
            QMessageBox.critical(self, "加载待审核路线失败", str(exc))
            self.routes = []
        self._fill_table()
        self._update_actions()

    def _fill_table(self):
        self.table.setRowCount(len(self.routes))
        for row, route in enumerate(self.routes):
            values = [
                route["route_id"],
                route["route_name"],
                route.get("theme_name") or "未分类",
                route.get("city_name") or "-",
                route.get("creator_name") or "-",
                str(route.get("create_time") or ""),
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if col == 0:
                    item.setData(0x0100, route["route_id"])
                self.table.setItem(row, col, item)
        self.table.resizeColumnsToContents()
        self.summary.setText(
            "当前共有 {count} 条待审核路线。".format(count=len(self.routes))
            if self.routes
            else "当前没有待审核路线。"
        )

    def _selected_route_id(self):
        selected = self.table.selectedItems()
        if not selected:
            return None
        return selected[0].data(0x0100)

    def _update_actions(self):
        enabled = self._selected_route_id() is not None
        self.approve_button.setEnabled(enabled)
        self.reject_button.setEnabled(enabled)

    def _audit_selected(self, approved):
        route_id = self._selected_route_id()
        if route_id is None:
            return
        try:
            self.route_service.audit_route(self.current_user, route_id, approved=approved)
        except Exception as exc:
            QMessageBox.critical(self, "审核失败", str(exc))
            return
        QMessageBox.information(
            self,
            "审核完成",
            "路线已通过审核。" if approved else "路线已驳回，状态已退回为草稿。",
        )
        self.refresh()
