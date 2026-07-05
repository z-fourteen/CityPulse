from PyQt6.QtCore import QTimer, Qt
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
from client.widgets.amap_web_view import warm_up_web_engine
from client.widgets.audit_page import AuditPage
from client.widgets.explore_page import ExplorePage
from client.widgets.home_page import HomePage
from client.widgets.profile_page import ProfilePage
from client.widgets.publish_route_page import PublishRoutePage


class MainWindow(QMainWindow):
    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self.setWindowTitle("CityPulse Client")
        self.setMinimumSize(960, 620)
        self.home_page = None
        self.explore_page = None
        self.publish_route_page = None
        self.profile_page = None
        self.audit_page = None
        self._build_ui()
        self._bind_shortcuts()
        self._fit_to_screen()
        QTimer.singleShot(0, self._bootstrap_initial_pages)

    def _build_ui(self):
        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.stack = QStackedWidget()

        self.home_index = self.stack.count()
        self.stack.addWidget(self._build_loading_page("首页加载中..."))
        self.explore_index = self.stack.count()
        self.stack.addWidget(self._build_loading_page("探索页加载中..."))
        self.publish_index = self.stack.count()
        self.stack.addWidget(self._build_loading_page("发布页加载中..."))
        self.profile_index = self.stack.count()
        self.stack.addWidget(self._build_loading_page("个人页加载中..."))

        self.audit_index = None
        if self.current_user["role"] == "admin":
            self.audit_index = self.stack.count()
            self.stack.addWidget(self._build_loading_page("审核页加载中..."))

        root_layout.addWidget(self._build_sidebar())
        root_layout.addWidget(self.stack, 1)

        self.setCentralWidget(root)
        self.statusBar().showMessage("准备开始城市漫游")

    def _build_loading_page(self, text):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 32, 32, 32)
        label = QLabel(text)
        label.setObjectName("pageSubtitle")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addStretch()
        layout.addWidget(label)
        layout.addStretch()
        return page

    def _bootstrap_initial_pages(self):
        self._ensure_home_page(load=False)
        self.stack.setCurrentIndex(self.home_index)
        QTimer.singleShot(0, lambda: warm_up_web_engine(self))
        QTimer.singleShot(0, self._load_visible_home_page)

    def _bind_shortcuts(self):
        reload_style_action = QAction("Reload Style", self)
        reload_style_action.setShortcut(QKeySequence("Ctrl+R"))
        reload_style_action.triggered.connect(self.reload_styles)
        self.addAction(reload_style_action)

    def _fit_to_screen(self):
        screen = QApplication.primaryScreen()
        if screen is None:
            self.resize(1180, 760)
            return

        available = screen.availableGeometry()
        width = min(1180, max(960, int(available.width() * 0.86)))
        height = min(760, max(620, int(available.height() * 0.86)))
        self.resize(width, height)
        frame = self.frameGeometry()
        frame.moveCenter(available.center())
        self.move(frame.topLeft())

    def reload_styles(self):
        loaded = load_styles(QApplication.instance())
        if loaded:
            self.statusBar().showMessage("Style reloaded", 1800)
        else:
            self.statusBar().showMessage("Style file not found", 1800)

    def switch_page(self, index):
        self._ensure_page(index)
        self.stack.setCurrentIndex(index)
        self._activate_current_page(index)
        page_names = {
            self.home_index: "首页",
            self.explore_index: "探索地点",
            self.publish_index: "发布路线",
            self.profile_index: "我的",
        }
        if self.audit_index is not None:
            page_names[self.audit_index] = "审核"
        self.statusBar().showMessage(page_names.get(index, "CityPulse"), 1200)

    def open_explore(self):
        self._ensure_explore_page()
        self.explore_page.map.ensure_web_map_loaded()
        self.explore_page.show_map()
        self.switch_page(self.explore_index)

    def open_route(self, route_id, return_target="home"):
        self._ensure_explore_page()
        self.switch_page(self.explore_index)
        self.explore_page.open_route(route_id, return_target=return_target)

    def _route_submitted(self, route_id):
        self._ensure_profile_page()
        self.profile_page.mark_footprints_dirty()
        self.statusBar().showMessage(f"路线 #{route_id} 已提交审核", 2400)

    def _route_collection_changed(self):
        if self.profile_page is None:
            return
        self.profile_page.mark_collections_dirty()
        if self.stack.currentIndex() == self.profile_index:
            self.profile_page.ensure_loaded()

    def _load_visible_home_page(self):
        if self.home_page is not None:
            self.home_page.ensure_loaded()

    def _ensure_page(self, index):
        if index == self.home_index:
            self._ensure_home_page()
        elif index == self.explore_index:
            self._ensure_explore_page()
        elif index == self.publish_index:
            self._ensure_publish_page()
        elif index == self.profile_index:
            self._ensure_profile_page()
        elif self.audit_index is not None and index == self.audit_index:
            self._ensure_audit_page()

    def _replace_page(self, index, widget):
        placeholder = self.stack.widget(index)
        self.stack.removeWidget(placeholder)
        placeholder.deleteLater()
        self.stack.insertWidget(index, widget)

    def _ensure_home_page(self, load=True):
        if self.home_page is not None:
            if load:
                self.home_page.ensure_loaded()
            return
        self.home_page = HomePage(self.current_user, auto_load=False)
        self.home_page.explore_requested.connect(self.open_explore)
        self.home_page.publish_requested.connect(lambda: self.switch_page(self.publish_index))
        self.home_page.route_selected.connect(
            lambda route_id: self.open_route(route_id, return_target="home")
        )
        self._replace_page(self.home_index, self.home_page)
        if load:
            self.home_page.ensure_loaded()

    def _ensure_explore_page(self):
        if self.explore_page is not None:
            self.explore_page.ensure_loaded()
            return
        self.explore_page = ExplorePage(self.current_user, auto_load=False)
        self.explore_page.home_requested.connect(
            lambda: self.switch_page(self.home_index)
        )
        self.explore_page.collection_changed.connect(self._route_collection_changed)
        self._replace_page(self.explore_index, self.explore_page)
        self.explore_page.ensure_loaded()

    def _ensure_publish_page(self):
        if self.publish_route_page is not None:
            self.publish_route_page.ensure_loaded()
            return
        self.publish_route_page = PublishRoutePage(self.current_user, auto_load=False)
        self.publish_route_page.route_submitted.connect(self._route_submitted)
        self._replace_page(self.publish_index, self.publish_route_page)
        self.publish_route_page.ensure_loaded()

    def _activate_current_page(self, index):
        if index == self.explore_index and self.explore_page is not None:
            self.explore_page.map.ensure_web_map_loaded()
        elif index == self.publish_index and self.publish_route_page is not None:
            self.publish_route_page.activate_map()

    def _ensure_profile_page(self):
        if self.profile_page is not None:
            self.profile_page.ensure_loaded()
            return
        self.profile_page = ProfilePage(self.current_user, auto_load=False)
        self.profile_page.route_selected.connect(
            lambda route_id: self.open_route(route_id, return_target="home")
        )
        self._replace_page(self.profile_index, self.profile_page)
        self.profile_page.ensure_loaded()

    def _ensure_audit_page(self):
        if self.audit_index is None:
            return
        if self.audit_page is not None:
            self.audit_page.ensure_loaded()
            return
        self.audit_page = AuditPage(self.current_user, auto_load=False)
        self._replace_page(self.audit_index, self.audit_page)
        self.audit_page.ensure_loaded()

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
        home_button.clicked.connect(lambda: self.switch_page(self.home_index))

        explore_button = QPushButton("探索地点")
        explore_button.setObjectName("navButton")
        explore_button.clicked.connect(self.open_explore)

        publish_button = QPushButton("发布路线")
        publish_button.setObjectName("navButton")
        publish_button.clicked.connect(lambda: self.switch_page(self.publish_index))

        profile_button = QPushButton("我的")
        profile_button.setObjectName("navButton")
        profile_button.clicked.connect(lambda: self.switch_page(self.profile_index))

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 22, 18, 22)
        layout.setSpacing(12)
        layout.addWidget(title)
        layout.addWidget(user)
        layout.addSpacing(18)
        layout.addWidget(home_button)
        layout.addWidget(explore_button)
        layout.addWidget(publish_button)
        layout.addWidget(profile_button)
        if self.current_user["role"] == "admin":
            audit_button = QPushButton("审核")
            audit_button.setObjectName("navButton")
            audit_button.clicked.connect(lambda: self.switch_page(self.audit_index))
            layout.addWidget(audit_button)
        layout.addStretch()

        return sidebar
