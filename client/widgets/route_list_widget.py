from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from citywalk_backend.services.route_service import RouteService
from citywalk_backend.services.collection_service import CollectionService
from citywalk_backend.services.review_service import ReviewService

from client.widgets.combo_box_utils import polish_combo_popup
from client.widgets.route_detail_widget import RouteDetailWidget
from client.widgets.themed_message_box import ThemedMessageBox as QMessageBox


class RouteListWidget(QWidget):
    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self.route_service = RouteService()
        self.collection_service = CollectionService()
        self.review_service = ReviewService()
        self.routes = []
        self.current_route_id = None
        self._build_ui()
        self.load_routes()

    def _build_ui(self):
        header = QLabel("探索路线")
        header.setObjectName("pageTitle")

        self.sort_combo = QComboBox()
        polish_combo_popup(self.sort_combo)
        self.sort_combo.addItem("热门", "hot")
        self.sort_combo.addItem("最新", "latest")
        self.sort_combo.addItem("评分", "rating")
        self.sort_combo.currentIndexChanged.connect(self.load_routes)

        refresh_button = QPushButton("刷新")
        refresh_button.clicked.connect(self.load_routes)

        controls = QHBoxLayout()
        controls.addWidget(QLabel("排序"))
        controls.addWidget(self.sort_combo)
        controls.addStretch()
        controls.addWidget(refresh_button)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([
            "ID",
            "路线",
            "城市",
            "主题",
            "评分",
            "收藏",
            "热度",
        ])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self._show_selected_route)
        self.table.horizontalHeader().setStretchLastSection(True)

        self.detail = RouteDetailWidget()
        self.detail.favorite_toggled.connect(self._toggle_favorite)
        self.detail.review_submitted.connect(self._submit_review)
        self.detail.refresh_requested.connect(self._refresh_current_route)
        self.detail.comments_requested.connect(self._load_route_reviews)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(self.table)
        splitter.addWidget(left)
        splitter.addWidget(self.detail)
        splitter.setSizes([520, 580])

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)
        layout.addWidget(header)
        layout.addLayout(controls)
        layout.addWidget(splitter, 1)

    def load_routes(self):
        sort_by = self.sort_combo.currentData()
        try:
            self.routes = self.route_service.list_routes(
                sort_by=sort_by,
                limit=100,
                offset=0,
            )
        except Exception as exc:
            QMessageBox.critical(self, "Load failed", str(exc))
            return

        self.table.setRowCount(len(self.routes))
        for row, route in enumerate(self.routes):
            values = [
                route["route_id"],
                route["route_name"],
                route["city_name"],
                route["theme_name"],
                route["avg_rating"],
                route["collect_count"],
                route["popularity_score"],
            ]
            for col, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                if col == 0:
                    item.setData(Qt.ItemDataRole.UserRole, route["route_id"])
                self.table.setItem(row, col, item)
        self.table.resizeColumnsToContents()

    def _show_selected_route(self):
        selected = self.table.selectedItems()
        if not selected:
            return
        row = selected[0].row()
        route_id = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        self.current_route_id = route_id
        self._load_route_detail(route_id)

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

    def open_route(self, route_id):
        self.current_route_id = route_id
        found = False
        self.table.blockSignals(True)
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item and item.data(Qt.ItemDataRole.UserRole) == route_id:
                self.table.selectRow(row)
                found = True
                break
        self.table.blockSignals(False)
        self._load_route_detail(route_id)
        if not found:
            self.table.clearSelection()

    def _refresh_current_route(self):
        if self.current_route_id is None:
            return
        self._load_route_detail(self.current_route_id)
        self.load_routes()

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
