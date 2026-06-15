from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from citywalk_backend.services.collection_service import CollectionService
from citywalk_backend.services.route_service import RouteService
from client.widgets.themed_message_box import ThemedMessageBox as QMessageBox


class HomePage(QWidget):
    explore_requested = pyqtSignal()
    route_selected = pyqtSignal(int)
    collections_requested = pyqtSignal()

    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self.route_service = RouteService()
        self.collection_service = CollectionService()
        self.route_cards = []
        self.collection_cards = []
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        header = QFrame()
        header.setObjectName("homeHero")

        greeting = QLabel(f"你好，{self.current_user['username']}")
        greeting.setObjectName("pageEyebrow")

        title = QLabel("今天，也去读一段城市。")
        title.setObjectName("pageTitle")

        subtitle = QLabel("从一条安静的路线开始，把街道、脚步和故事慢慢连起来。")
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)

        explore_button = QPushButton("开始探索")
        explore_button.setObjectName("primaryButton")
        explore_button.clicked.connect(self.explore_requested.emit)

        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(24, 22, 24, 22)
        header_layout.setSpacing(10)
        header_layout.addWidget(greeting)
        header_layout.addWidget(title)
        header_layout.addWidget(subtitle)
        header_layout.addSpacing(8)
        header_layout.addWidget(explore_button, alignment=Qt.AlignmentFlag.AlignLeft)

        hot_title = QLabel("热门路线")
        hot_title.setObjectName("sectionTitle")

        self.hot_routes_layout = QHBoxLayout()
        self.hot_routes_layout.setSpacing(12)

        recent_title = QLabel("最近收藏")
        recent_title.setObjectName("sectionTitle")

        self.recent_collections_layout = QHBoxLayout()
        self.recent_collections_layout.setSpacing(12)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(16)
        layout.addWidget(header)
        layout.addWidget(hot_title)
        layout.addLayout(self.hot_routes_layout)
        layout.addSpacing(6)
        layout.addWidget(recent_title)
        layout.addLayout(self.recent_collections_layout)
        layout.addStretch()

    def refresh(self):
        self._clear_cards(self.hot_routes_layout, self.route_cards)
        self._clear_cards(self.recent_collections_layout, self.collection_cards)

        try:
            hot_routes = self.route_service.list_routes(sort_by="hot")[:3]
            collections = self.collection_service.list_user_collections(self.current_user["user_id"])[:3]
        except Exception as exc:
            QMessageBox.warning(self, "首页加载失败", str(exc))
            hot_routes = []
            collections = []

        if hot_routes:
            for route in hot_routes:
                card = self._route_card(
                    title=route["route_name"],
                    meta=f"{route['city_name']} · {route['theme_name']}",
                    foot=f"{route['total_distance']} km · {route['estimated_duration']} min · {route['avg_rating']} 分",
                    route_id=route["route_id"],
                )
                self.route_cards.append(card)
                self.hot_routes_layout.addWidget(card)
        else:
            card = self._empty_card("还没有可展示的热门路线。")
            self.route_cards.append(card)
            self.hot_routes_layout.addWidget(card)

        if collections:
            for route in collections:
                card = self._route_card(
                    title=route["route_name"],
                    meta=f"{route['city_name']} · {route['theme_name']}",
                    foot=f"评分 {route['avg_rating']}",
                    route_id=route["route_id"],
                )
                self.collection_cards.append(card)
                self.recent_collections_layout.addWidget(card)
        else:
            card = self._empty_card("收藏一条路线后，它会出现在这里。")
            self.collection_cards.append(card)
            self.recent_collections_layout.addWidget(card)

        self.hot_routes_layout.addStretch()
        self.recent_collections_layout.addStretch()

    def _route_card(self, title, meta, foot, route_id):
        card = QFrame()
        card.setObjectName("routeCard")
        card.setMinimumWidth(230)

        name_label = QLabel(title)
        name_label.setObjectName("routeCardTitle")
        name_label.setWordWrap(True)

        meta_label = QLabel(meta)
        meta_label.setObjectName("routeCardMeta")

        foot_label = QLabel(foot)
        foot_label.setObjectName("routeCardFoot")

        button = QPushButton("查看路线")
        button.setObjectName("linkButton")
        button.clicked.connect(lambda: self.route_selected.emit(route_id))

        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)
        layout.addWidget(name_label)
        layout.addWidget(meta_label)
        layout.addStretch()
        layout.addWidget(foot_label)
        layout.addWidget(button, alignment=Qt.AlignmentFlag.AlignLeft)
        return card

    def _empty_card(self, text):
        card = QFrame()
        card.setObjectName("routeCard")
        card.setMinimumWidth(230)
        label = QLabel(text)
        label.setObjectName("mutedText")
        label.setWordWrap(True)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.addWidget(label)
        return card

    def _clear_cards(self, layout, cards):
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        cards.clear()
