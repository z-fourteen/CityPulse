from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from citywalk_backend.services.collection_service import CollectionService
from citywalk_backend.services.review_service import ReviewService
from citywalk_backend.services.route_service import RouteService

from client.widgets.route_detail_widget import RouteDetailWidget
from client.widgets.themed_message_box import ThemedMessageBox as QMessageBox


class CollectionWidget(QWidget):
    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self.collection_service = CollectionService()
        self.route_service = RouteService()
        self.review_service = ReviewService()
        self.current_route_id = None
        self._build_ui()
        self.load_collections()

    def _build_ui(self):
        header = QLabel("My Collections")
        header.setStyleSheet("font-size: 22px; font-weight: 700;")

        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.load_collections)

        top_bar = QHBoxLayout()
        top_bar.addWidget(header)
        top_bar.addStretch()
        top_bar.addWidget(refresh_button)

        self.list_widget = QListWidget()
        self.list_widget.currentItemChanged.connect(self._show_selected_route)

        self.detail = RouteDetailWidget()
        self.detail.favorite_toggled.connect(self._toggle_favorite)
        self.detail.review_submitted.connect(self._submit_review)
        self.detail.refresh_requested.connect(self._refresh_current_route)
        self.detail.comments_requested.connect(self._load_route_reviews)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.list_widget)
        splitter.addWidget(self.detail)
        splitter.setSizes([360, 720])

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)
        layout.addLayout(top_bar)
        layout.addWidget(splitter, 1)

    def load_collections(self):
        try:
            collections = self.collection_service.list_user_collections(self.current_user["user_id"])
        except Exception as exc:
            QMessageBox.critical(self, "Load collections failed", str(exc))
            return

        self.list_widget.clear()
        for item in collections:
            list_item = QListWidgetItem(
                f"{item['route_name']} | {item['city_name']} | {item['theme_name']} | {item['avg_rating']}"
            )
            list_item.setData(Qt.ItemDataRole.UserRole, item["route_id"])
            self.list_widget.addItem(list_item)

    def _show_selected_route(self, current, previous=None):
        if current is None:
            return
        self.current_route_id = current.data(Qt.ItemDataRole.UserRole)
        self._load_route_detail(self.current_route_id)

    def _load_route_detail(self, route_id):
        try:
            route = self.route_service.get_route_detail_base(
                route_id,
                user_id=self.current_user["user_id"],
                ip_address="127.0.0.1",
                record_view=True,
            )
            pois = self.route_service.get_route_pois(route_id)
            is_collected = self.collection_service.is_collected(self.current_user["user_id"], route_id)
            self.detail.show_route(
                {"route": route, "pois": pois, "reviews": []},
                is_collected=is_collected,
            )
        except Exception as exc:
            QMessageBox.critical(self, "Load detail failed", str(exc))

    def _load_route_reviews(self, route_id):
        try:
            reviews = self.review_service.list_route_reviews(route_id, limit=20, offset=0)
            if self.current_route_id == route_id:
                self.detail.set_reviews(reviews)
        except Exception as exc:
            QMessageBox.critical(self, "Load review failed", str(exc))

    def _refresh_current_route(self):
        if self.current_route_id is not None:
            self._load_route_detail(self.current_route_id)
        self.load_collections()

    def _toggle_favorite(self):
        if self.current_route_id is None:
            return
        try:
            if self.detail.is_collected:
                affected = self.collection_service.cancel_collection(
                    self.current_user["user_id"],
                    self.current_route_id,
                )
                message = "Favorite canceled." if affected else "This route was not in favorites."
            else:
                affected = self.collection_service.collect_route(
                    self.current_user["user_id"],
                    self.current_route_id,
                )
                message = "Route favorited." if affected else "This route is already in favorites."
            QMessageBox.information(self, "Favorite", message)
            self._refresh_current_route()
        except Exception as exc:
            QMessageBox.critical(self, "Favorite failed", str(exc))

    def _submit_review(self, rating, comment):
        if self.current_route_id is None:
            return
        try:
            self.review_service.submit_review(
                self.current_user["user_id"],
                self.current_route_id,
                rating,
                comment,
            )
            QMessageBox.information(self, "Review", "Review submitted.")
            self._refresh_current_route()
        except Exception as exc:
            QMessageBox.critical(self, "Review failed", str(exc))
