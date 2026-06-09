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
from client.widgets.collection_widget import CollectionWidget
from client.widgets.route_list_widget import RouteListWidget
from client.widgets.stats_widget import StatsWidget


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

        self.route_list_widget = RouteListWidget(self.current_user)
        self.collection_widget = CollectionWidget(self.current_user)
        self.stats_widget = StatsWidget()

        self.stack.addWidget(self.route_list_widget)
        self.stack.addWidget(self.collection_widget)
        self.stack.addWidget(self.stats_widget)

        root_layout.addWidget(sidebar)
        root_layout.addWidget(self.stack, 1)

        self.setCentralWidget(root)
        self.statusBar().showMessage("Ready")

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

    def _build_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)

        title = QLabel("CityPulse")
        title.setObjectName("appTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignLeft)

        user = QLabel(f"{self.current_user['username']} ({self.current_user['role']})")
        user.setStyleSheet("color: #d1d5db;")

        route_button = QPushButton("Route Browser")
        route_button.setObjectName("navButton")
        route_button.clicked.connect(lambda: self.stack.setCurrentIndex(0))

        collection_button = QPushButton("My Collections")
        collection_button.setObjectName("navButton")
        collection_button.clicked.connect(lambda: self.stack.setCurrentIndex(1))

        stats_button = QPushButton("Hot Stats")
        stats_button.setObjectName("navButton")
        stats_button.clicked.connect(lambda: self.stack.setCurrentIndex(2))

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 22, 18, 22)
        layout.setSpacing(12)
        layout.addWidget(title)
        layout.addWidget(user)
        layout.addSpacing(18)
        layout.addWidget(route_button)
        layout.addWidget(collection_button)
        layout.addWidget(stats_button)
        layout.addStretch()

        return sidebar
