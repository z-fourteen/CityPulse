from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from client.widgets.collection_widget import CollectionWidget


class ProfilePage(QWidget):
    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self._build_ui()

    def _build_ui(self):
        header = QFrame()
        header.setObjectName("profileHeader")

        eyebrow = QLabel("我的")
        eyebrow.setObjectName("pageEyebrow")

        title = QLabel(f"{self.current_user['username']} 的城市手账")
        title.setObjectName("pageTitle")

        role = QLabel(f"当前身份：{self.current_user['role']}")
        role.setObjectName("pageSubtitle")

        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(22, 18, 22, 18)
        header_layout.setSpacing(8)
        header_layout.addWidget(eyebrow)
        header_layout.addWidget(title)
        header_layout.addWidget(role)

        tabs = QTabWidget()
        tabs.setObjectName("profileTabs")
        tabs.addTab(CollectionWidget(self.current_user), "我的收藏")
        tabs.addTab(MyFootprintsSection(self.current_user), "我的足迹")
        tabs.addTab(AccountSection(self.current_user), "账号")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)
        layout.addWidget(header)
        layout.addWidget(tabs, 1)


class MyFootprintsSection(QWidget):
    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self._build_ui()

    def _build_ui(self):
        title = QLabel("我的足迹")
        title.setObjectName("sectionTitle")

        if self.current_user["role"] in {"editor", "admin"}:
            body = QLabel(
                "这里将承载你创建的路线、草稿、待审核内容和已发布路线。"
                "下一步可接入 RouteService.create_route / edit_route / submit_route_for_audit。"
            )
            action = QPushButton("新建路线")
            action.setObjectName("primaryButton")
            action.setEnabled(False)
        else:
            body = QLabel("这里会逐步记录你收藏、评价和浏览过的城市漫游。")
            action = QPushButton("从探索开始")
            action.setEnabled(False)

        body.setObjectName("pageSubtitle")
        body.setWordWrap(True)

        hint = QFrame()
        hint.setObjectName("softPanel")
        hint_layout = QVBoxLayout(hint)
        hint_layout.setContentsMargins(18, 16, 18, 16)
        hint_layout.setSpacing(10)
        hint_layout.addWidget(body)
        hint_layout.addWidget(action)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)
        layout.addWidget(title)
        layout.addWidget(hint)
        layout.addStretch()


class AccountSection(QWidget):
    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self._build_ui()

    def _build_ui(self):
        title = QLabel("账号信息")
        title.setObjectName("sectionTitle")

        user_id = QLabel(f"用户 ID：{self.current_user['user_id']}")
        username = QLabel(f"用户名：{self.current_user['username']}")
        role = QLabel(f"角色：{self.current_user['role']}")

        for label in (user_id, username, role):
            label.setObjectName("pageSubtitle")

        panel = QFrame()
        panel.setObjectName("softPanel")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(18, 16, 18, 16)
        panel_layout.setSpacing(8)
        panel_layout.addWidget(user_id)
        panel_layout.addWidget(username)
        panel_layout.addWidget(role)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)
        layout.addWidget(title)
        layout.addWidget(panel)
        layout.addStretch()
