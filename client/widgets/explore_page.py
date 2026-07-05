from pathlib import Path

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPixmap
from PyQt6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedLayout,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from citywalk_backend.services.collection_service import CollectionService
from citywalk_backend.services.review_service import ReviewService
from citywalk_backend.services.route_service import RouteService
from client.api import get_api_client, unwrap_data
from client.widgets.explore_map_view import ExploreMapView
from client.widgets.route_detail_widget import RouteDetailWidget
from client.widgets.explore_utils import normalize_heat_percent
from client.widgets.themed_message_box import ThemedMessageBox as QMessageBox


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _asset_path(raw_path):
    if not raw_path:
        return None
    cleaned = str(raw_path).replace("\\", "/").lstrip("/")
    candidate = PROJECT_ROOT / cleaned
    return candidate if candidate.exists() else None


class MoodFilterBar(QFrame):
    mood_changed = pyqtSignal(str)

    MOODS = [
        ("all", "全部"),
        ("culture", "建筑人文"),
        ("coffee", "书店咖啡"),
        ("green", "公园绿地"),
        ("food", "街巷餐饮"),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("moodFilterBar")
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(8)

        for key, label in self.MOODS:
            button = QToolButton()
            button.setObjectName("moodChip")
            button.setText(label)
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda checked=False, key=key: self.mood_changed.emit(key))
            self.group.addButton(button)
            layout.addWidget(button)
            if key == "all":
                button.setChecked(True)


class HeatModePanel(QFrame):
    heat_mode_changed = pyqtSignal(str)
    zoom_in_requested = pyqtSignal()
    zoom_out_requested = pyqtSignal()
    reset_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("heatModePanel")

        self.hot_button = QToolButton()
        self.hot_button.setObjectName("heatModeButton")
        self.hot_button.setText("街头热力")
        self.hot_button.setCheckable(True)
        self.hot_button.setChecked(True)
        self.hot_button.clicked.connect(lambda: self._set_mode("hot"))

        self.hidden_button = QToolButton()
        self.hidden_button.setObjectName("heatModeButton")
        self.hidden_button.setText("隐秘角落")
        self.hidden_button.setCheckable(True)
        self.hidden_button.clicked.connect(lambda: self._set_mode("hidden"))

        zoom_in = QPushButton("+")
        zoom_in.setObjectName("mapRoundButton")
        zoom_in.clicked.connect(self.zoom_in_requested.emit)

        zoom_out = QPushButton("-")
        zoom_out.setObjectName("mapRoundButton")
        zoom_out.clicked.connect(self.zoom_out_requested.emit)

        reset = QPushButton("N")
        reset.setObjectName("mapRoundButton")
        reset.clicked.connect(self.reset_requested.emit)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        layout.addWidget(reset)
        layout.addWidget(zoom_in)
        layout.addWidget(zoom_out)
        layout.addSpacing(6)
        layout.addWidget(self.hot_button)
        layout.addWidget(self.hidden_button)

    def _set_mode(self, mode):
        self.hot_button.setChecked(mode == "hot")
        self.hidden_button.setChecked(mode == "hidden")
        self.heat_mode_changed.emit(mode)


class RouteMiniCard(QFrame):
    clicked = pyqtSignal(int)

    def __init__(self, route, parent=None):
        super().__init__(parent)
        self.route = route
        self.setObjectName("exploreRouteMiniCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        title = QLabel(route.get("route_name", "未命名路线"))
        title.setObjectName("exploreRouteTitle")
        title.setWordWrap(True)

        meta = QLabel(
            f"{route.get('city_name', '城市')} · {route.get('theme_name', '主题')} · "
            f"{route.get('total_distance', 0)} km · {route.get('estimated_duration', 0)} min"
        )
        meta.setObjectName("exploreRouteMeta")
        meta.setWordWrap(True)

        score = QLabel(f"热议度 {route.get('popularity_score', 0)}")
        score.setObjectName("exploreRouteScore")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(5)
        layout.addWidget(title)
        layout.addWidget(meta)
        layout.addWidget(score)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.route["route_id"])
        super().mousePressEvent(event)


class PlaceBottomSheet(QFrame):
    route_requested = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("placeBottomSheet")
        self.current_point = None
        self._build_ui()

    def _build_ui(self):
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(30)
        shadow.setOffset(0, -8)
        shadow.setColor(QColor(70, 45, 22, 54))
        self.setGraphicsEffect(shadow)

        self.image = QLabel()
        self.image.setObjectName("placeImage")
        self.image.setFixedSize(138, 92)
        self.image.setScaledContents(True)

        self.name = QLabel("选择一个地点")
        self.name.setObjectName("placeName")
        self.name.setWordWrap(True)

        self.tags = QLabel("在地图上点击气泡，查看它的城市气息。")
        self.tags.setObjectName("placeTags")
        self.tags.setWordWrap(True)

        self.route_button = QPushButton("看经过此地的路线")
        self.route_button.setObjectName("footstepRouteButton")
        self.route_button.setEnabled(False)
        self.route_button.clicked.connect(self._emit_route)

        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(6)
        right.addWidget(self.name)
        right.addWidget(self.tags)
        right.addStretch()
        right.addWidget(self.route_button, alignment=Qt.AlignmentFlag.AlignRight)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(16)
        layout.addWidget(self.image)
        layout.addLayout(right, 1)

    def show_point(self, point):
        self.current_point = point
        self.name.setText(point.get("display_name") or point.get("poi_name", "城市角落"))
        heat = int(point.get("heat_percent") or 0)
        tags = point.get("tags") or []
        self.tags.setText(" | ".join(tags + [f"热度 {heat}%"]))
        self.route_button.setEnabled(bool(point.get("related_routes")))

        pixmap = QPixmap()
        image_path = _asset_path(point.get("image_url"))
        if image_path:
            pixmap = QPixmap(str(image_path))
        if pixmap.isNull():
            pixmap = QPixmap(self.image.size())
            pixmap.fill(QColor("#c8b58d"))
        self.image.setPixmap(pixmap)

    def _emit_route(self):
        if not self.current_point:
            return
        routes = self.current_point.get("related_routes") or []
        if routes:
            self.route_requested.emit(routes[0]["route_id"])


class RelatedRoutePanel(QFrame):
    route_selected = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("relatedRoutePanel")
        self._build_ui()

    def _build_ui(self):
        title = QLabel("经过此地的路线")
        title.setObjectName("relatedRoutePanelTitle")
        self.list_body = QWidget()
        self.list_layout = QVBoxLayout(self.list_body)
        self.list_layout.setContentsMargins(0, 0, 0, 0)
        self.list_layout.setSpacing(8)

        scroll = QScrollArea()
        scroll.setObjectName("relatedRouteScroll")
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.list_body)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(scroll, 1)

    def set_routes(self, routes):
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        if not routes:
            empty = QLabel("还没有路线经过这里。")
            empty.setObjectName("exploreEmptyText")
            empty.setWordWrap(True)
            self.list_layout.addWidget(empty)
        else:
            for route in routes:
                card = RouteMiniCard(route)
                card.clicked.connect(self.route_selected.emit)
                self.list_layout.addWidget(card)
        self.list_layout.addStretch()


class ExploreMapStage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.map = ExploreMapView(self)
        self.mood_bar = MoodFilterBar(self)
        self.heat_panel = HeatModePanel(self)
        self.bottom_sheet = PlaceBottomSheet(self)
        self.related_panel = RelatedRoutePanel(self)
        self.related_panel.hide()

    def resizeEvent(self, event):
        self.layout_controls()
        super().resizeEvent(event)

    def layout_controls(self):
        self.map.setGeometry(self.rect())

        mood_width = min(560, max(420, self.width() - 360))
        self.mood_bar.setGeometry((self.width() - mood_width) // 2, 20, mood_width, 52)

        self.heat_panel.adjustSize()
        self.heat_panel.setGeometry(self.width() - 176, 92, 134, 220)

        bottom_margin = 24
        sheet_height = 124
        if self.related_panel.isVisible():
            panel_width = min(330, max(260, self.width() // 3))
            self.related_panel.setGeometry(
                self.width() - panel_width - 24,
                self.height() - 270 - bottom_margin,
                panel_width,
                270,
            )
            sheet_right = panel_width + 42
        else:
            sheet_right = 24

        self.bottom_sheet.setGeometry(
            24,
            self.height() - sheet_height - bottom_margin,
            max(420, self.width() - 24 - sheet_right),
            sheet_height,
        )

        for widget in (self.mood_bar, self.heat_panel, self.bottom_sheet, self.related_panel):
            widget.raise_()


class ExplorePage(QWidget):
    home_requested = pyqtSignal()
    collection_changed = pyqtSignal()

    def __init__(self, current_user, parent=None, auto_load=True):
        super().__init__(parent)
        self.current_user = current_user
        self.api_client = get_api_client()
        self.route_service = RouteService()
        self.collection_service = CollectionService()
        self.review_service = ReviewService()
        self.routes = []
        self.route_pois = {}
        self.points = []
        self.filtered_points = []
        self.current_route_id = None
        self.current_mood = "all"
        self.heat_mode = "hot"
        self.is_collected = False
        self.return_target = "map"
        self._loaded = False
        self._map_dirty = False
        self._build_ui()
        if auto_load:
            self.ensure_loaded()

    def _build_ui(self):
        self.setObjectName("explorePage")

        self.stage = ExploreMapStage()
        self.map = self.stage.map
        self.mood_bar = self.stage.mood_bar
        self.heat_panel = self.stage.heat_panel
        self.bottom_sheet = self.stage.bottom_sheet
        self.related_panel = self.stage.related_panel

        self.map.point_selected.connect(self._select_point)
        self.mood_bar.mood_changed.connect(self._set_mood)
        self.heat_panel.heat_mode_changed.connect(self._set_heat_mode)
        self.heat_panel.zoom_in_requested.connect(self.map.zoom_in)
        self.heat_panel.zoom_out_requested.connect(self.map.zoom_out)
        self.heat_panel.reset_requested.connect(self.map.reset_view)
        self.bottom_sheet.route_requested.connect(self._show_related_routes_for_route)
        self.related_panel.route_selected.connect(self.open_route)

        self.detail = RouteDetailWidget()
        self.detail.back_requested.connect(self._return_from_detail)
        self.detail.favorite_toggled.connect(self._toggle_favorite)
        self.detail.review_submitted.connect(self._submit_review)
        self.detail.refresh_requested.connect(self._refresh_current_route)
        self.detail.comments_requested.connect(self._load_route_reviews_into_panel)

        detail_shell = QWidget()
        detail_layout = QVBoxLayout(detail_shell)
        detail_layout.setContentsMargins(24, 20, 24, 24)
        detail_layout.setSpacing(10)
        back_button = QPushButton("返回")
        back_button.setObjectName("linkButton")
        back_button.clicked.connect(self._return_from_detail)
        self.back_button = back_button
        detail_layout.addWidget(back_button, alignment=Qt.AlignmentFlag.AlignLeft)
        detail_layout.addWidget(self.detail, 1)
        self.detail_shell = detail_shell

        self.pages = QStackedLayout(self)
        self.pages.setContentsMargins(0, 0, 0, 0)
        self.pages.addWidget(self.stage)
        self.pages.addWidget(self.detail_shell)

    def refresh(self):
        try:
            data = unwrap_data(
                self.api_client.get_explore_bootstrap(
                    {
                        "sort_by": "updated",
                        "limit": 80,
                        "offset": 0,
                    }
                )
            )
            self.routes = list(data.get("routes") or [])
            self.route_pois = data.get("route_pois") or {}
            self._build_points()
            self._apply_filters()
        except Exception as exc:
            QMessageBox.warning(self, "探索页加载失败", str(exc))
            self.routes = []
            self.route_pois = {}
            self.points = []
            self.filtered_points = []
            self.related_panel.hide()
            self.map.set_points([])
        self._loaded = True

    def ensure_loaded(self, force=False):
        if self._loaded and not force:
            return
        self.refresh()

    def open_route(self, route_id, return_target="map"):
        self.current_route_id = route_id
        self.return_target = return_target
        self._update_back_label()
        self.pages.setCurrentWidget(self.detail_shell)
        self._load_route_detail_into_panel(route_id)

    def show_map(self):
        self.return_target = "map"
        self.map.ensure_web_map_loaded()
        self.pages.setCurrentWidget(self.stage)

    def _return_from_detail(self):
        if self.return_target == "home":
            self.home_requested.emit()
        else:
            self.pages.setCurrentWidget(self.stage)

    def _update_back_label(self):
        if self.return_target == "home":
            self.back_button.setText("返回首页")
            self.detail.set_back_tooltip("返回首页")
        else:
            self.back_button.setText("返回探索地图")
            self.detail.set_back_tooltip("返回探索地图")

    def _load_route_pois(self):
        route_ids = [route["route_id"] for route in self.routes]
        if not route_ids:
            self.route_pois = {}
            return
        self.route_pois = self.route_service.list_route_pois_for_routes(route_ids)

    def _build_points(self):
        by_poi = {}
        route_lookup = {route["route_id"]: route for route in self.routes}
        for route_id, pois in self.route_pois.items():
            route = route_lookup.get(route_id, {})
            for poi in pois:
                poi_id = poi["poi_id"]
                point = by_poi.setdefault(
                    poi_id,
                    {
                        **poi,
                        "route_count": 0,
                        "score": 0.0,
                        "related_routes": None,
                        "theme_names": [],
                    },
                )
                point["route_count"] += 1
                point["score"] += float(route.get("popularity_score") or 0)
                theme_name = route.get("theme_name")
                if theme_name and theme_name not in point["theme_names"]:
                    point["theme_names"].append(theme_name)

        max_score = max([point["score"] for point in by_poi.values()] or [0])
        for point in by_poi.values():
            point["heat_percent"] = normalize_heat_percent(
                point.get("score"),
                max_score,
            )
            point["is_hidden"] = point["route_count"] <= 1 and point["heat_percent"] < 78
            point["place_type"] = self._place_type_for_point(point)
            point["tags"] = self._tags_for_point(point)
            point["display_name"] = self._display_name(point)
        self.points = list(by_poi.values())

    def _display_name(self, point):
        name = point.get("poi_name", "城市角落")
        if point.get("is_hidden"):
            return f"{name} · 小众宝藏"
        return f"{name} · 城市脉搏"

    def _place_type_for_point(self, point):
        fields = ("poi_name", "category_name", "description", "address", "theme_name")
        text = " ".join(str(point.get(field) or "") for field in fields)
        text = f"{text} {' '.join(str(theme) for theme in point.get('theme_names') or [])}"
        if any(token in text for token in ("咖啡", "书店", "茶", "文创", "创意", "艺术", "展览", "画廊")):
            return "coffee"
        if any(token in text for token in ("公园", "湖", "园林", "绿地", "滨江", "湿地", "山", "树", "西湖", "景山")):
            return "green"
        if any(token in text for token in ("餐", "饭", "小吃", "美食", "市场", "夜市", "街", "巷", "胡同", "坊", "里弄")):
            return "food"
        if any(token in text for token in ("建筑", "古建", "历史", "纪念", "会址", "博物馆", "美术馆", "大楼", "故宫", "文化", "寺", "塔")):
            return "culture"
        return "culture"

    def _tags_for_point(self, point):
        category = point.get("category_name") or "城市角落"
        type_labels = {
            "culture": "建筑人文",
            "coffee": "书店咖啡",
            "green": "公园绿地",
            "food": "街巷餐饮",
        }
        route_count = int(point.get("route_count") or 0)
        place_type = point.get("place_type") or self._place_type_for_point(point)
        return [f"#{type_labels.get(place_type, '城市探索')}", f"#{category}", f"{route_count} 条路线经过"]

    def _apply_filters(self):
        if self.current_mood == "all":
            points = self.points
        else:
            points = [point for point in self.points if point.get("place_type") == self.current_mood]

        if self.heat_mode == "hidden":
            points = sorted(points, key=lambda item: (item.get("route_count", 0), -item.get("heat_percent", 0)))
        else:
            points = sorted(points, key=lambda item: item.get("score", 0), reverse=True)

        self.filtered_points = points
        self.map.set_heat_mode(self.heat_mode)
        self.map.set_points(points)

    def _set_mood(self, mood):
        self.current_mood = mood
        self.related_panel.hide()
        self.stage.layout_controls()
        self._apply_filters()

    def _set_heat_mode(self, mode):
        self.heat_mode = mode
        self.related_panel.hide()
        self.stage.layout_controls()
        self._apply_filters()

    def _select_point(self, point):
        self.map.ensure_web_map_loaded()
        poi_id = point.get("poi_id")
        marker_key = point.get("marker_key") or (f"poi:{poi_id}" if poi_id is not None else None)
        if poi_id is not None and point.get("related_routes") is None:
            try:
                point["related_routes"] = self.route_service.list_routes_by_poi(
                    poi_id,
                    limit=12,
                )
            except Exception:
                point["related_routes"] = []
        elif poi_id is None:
            point["related_routes"] = []
        self.bottom_sheet.show_point(point)
        if poi_id is not None:
            self.related_panel.set_routes(point.get("related_routes") or [])
            self.related_panel.show()
        else:
            self.related_panel.hide()
        self.stage.layout_controls()
        if marker_key:
            self.map.select_poi(marker_key)

    def _show_related_routes_for_route(self, route_id):
        self.open_route(route_id)

    def _load_route_detail_into_panel(self, route_id):
        try:
            route = self.route_service.get_route_detail_base(
                route_id,
                user_id=self.current_user["user_id"],
                ip_address="127.0.0.1",
                record_view=True,
            )
            pois = self.route_service.get_route_pois(route_id)
            self.is_collected = self.collection_service.is_collected(
                self.current_user["user_id"], route_id
            )
            self.detail.show_route(
                {"route": route, "pois": pois, "reviews": []},
                is_collected=self.is_collected,
            )
            self.map.set_route_points(pois or [])
        except Exception as exc:
            self.map.set_route_points([])
            QMessageBox.critical(self, "路线加载失败", str(exc))

    def _refresh_current_route(self):
        if self.current_route_id is None:
            return
        self._load_route_detail_into_panel(self.current_route_id)
        if self._map_dirty:
            self.refresh()
            self._map_dirty = False

    def _load_route_reviews_into_panel(self, route_id):
        try:
            reviews = self.review_service.list_route_reviews(
                route_id,
                limit=20,
                offset=0,
            )
            if self.current_route_id == route_id:
                self.detail.set_reviews(reviews)
        except Exception as exc:
            QMessageBox.critical(self, "评论加载失败", str(exc))

    def _toggle_favorite(self):
        if self.current_route_id is None:
            return
        try:
            if self.detail.is_collected:
                self.collection_service.cancel_collection(self.current_user["user_id"], self.current_route_id)
                QMessageBox.information(self, "收藏", "已取消收藏。")
            else:
                self.collection_service.collect_route(self.current_user["user_id"], self.current_route_id)
                QMessageBox.information(self, "收藏", "已收藏这条路线。")
            self.collection_changed.emit()
            self._map_dirty = True
            self._refresh_current_route()
        except Exception as exc:
            QMessageBox.critical(self, "收藏失败", str(exc))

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
            QMessageBox.information(self, "评价", "已写下你的感受。")
            self._refresh_current_route()
        except Exception as exc:
            QMessageBox.critical(self, "评价失败", str(exc))
