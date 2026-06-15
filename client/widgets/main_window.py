from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QKeySequence
from PyQt6.QtWidgets import QApplication
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from client.style_loader import load_styles
from client.widgets.audit_page import AuditPage
from client.widgets.home_page import HomePage
from client.widgets.profile_page import ProfilePage
from client.widgets.route_list_widget import RouteListWidget


class MainWindow(QMainWindow):
    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self.setWindowTitle("CityPulse Client")
        self.resize(1180, 760)
        self._build_ui()
        self._bind_shortcuts()

    def _build_ui(self):
        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        sidebar = self._build_sidebar()
        self.stack = QStackedWidget()

        self.home_page = HomePage(self.current_user)
        self.route_list_widget = RouteListWidget(self.current_user)
        self.profile_page = ProfilePage(self.current_user)

        self.stack.addWidget(self.home_page)
        self.stack.addWidget(self.route_list_widget)
        self.stack.addWidget(self.profile_page)

        self.audit_page = None
        if self.current_user["role"] == "admin":
            self.audit_page = AuditPage(self.current_user)
            self.stack.addWidget(self.audit_page)

        self.home_page.explore_requested.connect(lambda: self.switch_page(1))
        self.home_page.route_selected.connect(self.open_route)
        self.profile_page.route_selected.connect(self.open_route)

        root_layout.addWidget(sidebar)
        root_layout.addWidget(self.stack, 1)

        self.setCentralWidget(root)
        self.statusBar().showMessage("准备开始城市漫游")

    def _bind_shortcuts(self):
        reload_style_action = QAction("Reload Style", self)
        reload_style_action.setShortcut(QKeySequence("Ctrl+R"))
        reload_style_action.triggered.connect(self.reload_styles)
        self.addAction(reload_style_action)

    def reload_styles(self):
        loaded = load_styles(QApplication.instance())
        if loaded:
            self.statusBar().showMessage("Style reloaded", 1800)
        else:
            self.statusBar().showMessage("Style file not found", 1800)

    def switch_page(self, index):
        self.stack.setCurrentIndex(index)
        page_names = {
            0: "首页",
            1: "探索",
            2: "我的",
            3: "审核",
        }
        self.statusBar().showMessage(page_names.get(index, "CityPulse"), 1200)

    def open_route(self, route_id):
        self.switch_page(1)
        self.route_list_widget.open_route(route_id)

    def _build_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)

        title = QLabel("CityPulse")
        title.setObjectName("appTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignLeft)

        user = QLabel(f"{self.current_user['username']} · {self.current_user['role']}")
        user.setObjectName("sidebarUser")

        home_button = QPushButton("首页")
        home_button.setObjectName("navButton")
        home_button.clicked.connect(lambda: self.switch_page(0))

        explore_button = QPushButton("探索")
        explore_button.setObjectName("navButton")
        explore_button.clicked.connect(lambda: self.switch_page(1))

        profile_button = QPushButton("我的")
        profile_button.setObjectName("navButton")
        profile_button.clicked.connect(lambda: self.switch_page(2))

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 22, 18, 22)
        layout.setSpacing(12)
        layout.addWidget(title)
        layout.addWidget(user)
        layout.addSpacing(18)
        layout.addWidget(home_button)
        layout.addWidget(explore_button)
        layout.addWidget(profile_button)
        if self.current_user["role"] == "admin":
            audit_button = QPushButton("审核")
            audit_button.setObjectName("navButton")
            audit_button.clicked.connect(lambda: self.switch_page(3))
            layout.addWidget(audit_button)
        layout.addStretch()

        return sidebar
