from pathlib import Path
import json
import shutil
import time

from PyQt6.QtCore import (
    QEasingCurve,
    QPointF,
    QRectF,
    Qt,
    QUrl,
    QVariantAnimation,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PyQt6.QtWidgets import (
    QFrame,
    QDialog,
    QFileDialog,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from citywalk_backend.services.auth_service import AuthService
from citywalk_backend.services.collection_service import CollectionService
from citywalk_backend.services.route_service import RouteService

from client.map.static_amap_provider import StaticAMapProvider
from client.widgets.themed_message_box import ThemedMessageBox as QMessageBox


PROJECT_ROOT = Path(__file__).resolve().parents[2]
AVATAR_DIR = PROJECT_ROOT / "client" / "resources" / "avatars"
ALLOWED_AVATAR_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def _asset_path(raw_path):
    if not raw_path:
        return None
    cleaned = str(raw_path).replace("\\", "/").lstrip("/")
    candidate = PROJECT_ROOT / cleaned
    return candidate if candidate.exists() else None


def _route_nodes(pois):
    names = [poi.get("poi_name") for poi in pois if poi.get("poi_name")]
    if len(names) <= 3:
        return names or ["起点街角", "在地小店", "终点街区"]
    return [names[0], names[len(names) // 2], names[-1]]


def _format_distance(value):
    try:
        return f"{float(value):.1f} km"
    except (TypeError, ValueError):
        return "距离待补"


def _format_duration(value):
    try:
        minutes = int(value)
    except (TypeError, ValueError):
        return "时长待补"
    if minutes >= 60:
        return f"{minutes // 60} 小时 {minutes % 60} 分钟" if minutes % 60 else f"{minutes // 60} 小时"
    return f"{minutes} 分钟"


def _format_date(value):
    if value is None:
        return "尚未记录"
    return value.strftime("%Y.%m.%d") if hasattr(value, "strftime") else str(value).split(" ")[0].replace("-", ".")


def _bulk_route_pois(route_service, routes):
    route_ids = [
        route.get("route_id") for route in routes if route.get("route_id") is not None
    ]
    if not route_ids:
        return {}
    try:
        return route_service.list_route_pois_for_routes(route_ids)
    except Exception:
        return {route_id: [] for route_id in route_ids}


class ProfilePaperCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.texture = QPixmap(str(PROJECT_ROOT / "client" / "resources" / "auth" / "paper_texture.png"))
        self.setObjectName("profilePaperCanvas")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#E7DBC2"))

        if not self.texture.isNull():
            painter.setOpacity(0.30)
            painter.drawTiledPixmap(self.rect(), self.texture)
            painter.setOpacity(1)

        painter.setPen(QPen(QColor(255, 255, 255, 30), 1))
        for y in range(28, self.height(), 36):
            painter.drawLine(0, y, self.width(), y)

        super().paintEvent(event)


class AvatarBadge(QWidget):
    clicked = pyqtSignal()

    def __init__(self, username, avatar_url=None, parent=None):
        super().__init__(parent)
        self.username = username or "U"
        self.avatar_pixmap = QPixmap()
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.set_avatar(avatar_url)
        self.setFixedSize(94, 94)

    def set_avatar(self, avatar_url):
        self.avatar_pixmap = QPixmap()
        image_path = _asset_path(avatar_url)
        if image_path:
            self.avatar_pixmap = QPixmap(str(image_path))
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(2, 2, -2, -2)

        if not self.avatar_pixmap.isNull():
            path = QPainterPath()
            path.addRoundedRect(rect, 22, 22)
            painter.setClipPath(path)
            scaled = self.avatar_pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            painter.drawPixmap((self.width() - scaled.width()) // 2, (self.height() - scaled.height()) // 2, scaled)
            painter.setClipping(False)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#D6C5AA"), 1.2))
            painter.drawRoundedRect(rect, 22, 22)
            return

        shadow = QLinearGradient(rect.topLeft(), rect.bottomRight())
        shadow.setColorAt(0, QColor("#F8EAD2"))
        shadow.setColorAt(1, QColor("#d9b37b"))
        painter.setBrush(shadow)
        painter.setPen(QPen(QColor("#D6C5AA"), 1.2))
        painter.drawRoundedRect(rect, 22, 22)

        painter.setPen(QPen(QColor("#944717"), 2.2))
        painter.drawArc(rect.adjusted(14, 14, -14, -14), 35 * 16, 210 * 16)

        painter.setPen(QColor("#2F2A24"))
        font = QFont(self.font())
        font.setPointSize(28)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.username[:1].upper())


class MilestoneChip(QFrame):
    def __init__(self, number, label, parent=None):
        super().__init__(parent)
        self.setObjectName("profileMilestoneChip")

        number_label = QLabel(str(number))
        number_label.setObjectName("profileMilestoneNumber")
        text_label = QLabel(label)
        text_label.setObjectName("profileMilestoneText")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 7, 12, 7)
        layout.setSpacing(5)
        layout.addWidget(number_label)
        layout.addWidget(text_label)


class ProfileHeader(QWidget):
    avatar_clicked = pyqtSignal()

    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self.city_count = 0
        self.route_hours = 0
        self.poi_count = 0
        self._build_ui()

    def _build_ui(self):
        self.avatar = AvatarBadge(
            self.current_user.get("username", "U"),
            self.current_user.get("avatar_url"),
        )
        self.avatar.clicked.connect(self.avatar_clicked.emit)

        eyebrow = QLabel("我的")
        eyebrow.setObjectName("pageEyebrow")

        title = QLabel(f"{self.current_user.get('username', '漫游者')} 的城市手账")
        title.setObjectName("profileName")

        motto = QLabel("正在读取这条街道的下一页。")
        motto.setObjectName("profileMotto")

        self.city_chip = MilestoneChip("0", "城市")
        self.hour_chip = MilestoneChip("0", "小时")
        self.poi_chip = MilestoneChip("0", "足迹")

        chips = QHBoxLayout()
        chips.setContentsMargins(0, 0, 0, 0)
        chips.setSpacing(8)
        chips.addWidget(self.city_chip)
        chips.addWidget(self.hour_chip)
        chips.addWidget(self.poi_chip)
        chips.addStretch()

        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(7)
        text_layout.addWidget(eyebrow)
        text_layout.addWidget(title)
        text_layout.addWidget(motto)
        text_layout.addLayout(chips)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(4, 8, 4, 10)
        layout.setSpacing(18)
        layout.addWidget(self.avatar, alignment=Qt.AlignmentFlag.AlignTop)
        layout.addLayout(text_layout, 1)

    def set_avatar(self, avatar_url):
        self.avatar.set_avatar(avatar_url)

    def set_stats(self, city_count, route_hours, poi_count):
        self._set_chip_text(self.city_chip, city_count)
        self._set_chip_text(self.hour_chip, route_hours)
        self._set_chip_text(self.poi_chip, poi_count)

    def _set_chip_text(self, chip, value):
        label = chip.findChild(QLabel, "profileMilestoneNumber")
        if label:
            label.setText(str(value))


class ProfileTabBar(QWidget):
    tab_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_index = 0
        self.indicator_x = 0.0
        self.indicator_w = 0.0
        self.setObjectName("profileTabBar")

        self.buttons = [
            QPushButton("路线收藏"),
            QPushButton("漫游足迹"),
        ]
        for index, button in enumerate(self.buttons):
            button.setObjectName("profileTabButton")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda checked=False, i=index: self.set_current_index(i))

        self.buttons[0].setChecked(True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        for button in self.buttons:
            layout.addWidget(button, 1)

        self.animation = QVariantAnimation(self)
        self.animation.setDuration(240)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.valueChanged.connect(self._set_indicator_progress)
        self._anim_start = (0.0, 0.0)
        self._anim_end = (0.0, 0.0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._sync_indicator()

    def set_current_index(self, index):
        if index == self.current_index and self.indicator_w:
            return

        old_x = self.indicator_x
        old_w = self.indicator_w
        self.current_index = index
        for i, button in enumerate(self.buttons):
            button.setChecked(i == index)

        target = self.buttons[index].geometry()
        self.animation.stop()
        self._anim_start = (old_x, old_w)
        self._anim_end = (float(target.x()), float(target.width()))
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.start()
        self.tab_changed.emit(index)

    def _sync_indicator(self):
        target = self.buttons[self.current_index].geometry()
        self.indicator_x = float(target.x())
        self.indicator_w = float(target.width())
        self.update()

    def _set_indicator_progress(self, value):
        progress = float(value)
        start_x, start_w = self._anim_start
        end_x, end_w = self._anim_end
        self.indicator_x = start_x + (end_x - start_x) * progress
        self.indicator_w = start_w + (end_w - start_w) * progress
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.indicator_w <= 0:
            self._sync_indicator()

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        y = self.height() - 7
        rect = QRectF(self.indicator_x + 12, y, max(0, self.indicator_w - 24), 3)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#944717"))
        painter.drawRoundedRect(rect, 1.5, 1.5)


class RouteFlowWidget(QWidget):
    def __init__(self, nodes, parent=None):
        super().__init__(parent)
        self.nodes = nodes[:4]
        self.setMinimumHeight(48)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(7, 4, -7, -4)
        count = max(1, len(self.nodes))
        y = rect.top() + 14

        points = []
        if count == 1:
            points = [QPointF(rect.center().x(), y)]
        else:
            points = [QPointF(rect.left() + i * rect.width() / (count - 1), y) for i in range(count)]

        painter.setPen(QPen(QColor("#944717"), 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for start, end in zip(points, points[1:]):
            painter.drawLine(start, end)

        font = QFont(self.font())
        font.setPointSize(8)
        painter.setFont(font)

        for index, point in enumerate(points):
            painter.setBrush(QColor("#FFF9EC"))
            painter.setPen(QPen(QColor("#944717"), 1.6))
            painter.drawEllipse(point, 5, 5)

            text = self.nodes[index]
            clipped = painter.fontMetrics().elidedText(text, Qt.TextElideMode.ElideRight, 72)
            text_rect = QRectF(point.x() - 44, y + 9, 88, 22)
            painter.setPen(QColor("#665D52"))
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, clipped)


class RouteCover(QWidget):
    def __init__(self, route, parent=None):
        super().__init__(parent)
        self.route = route
        self.pixmap = QPixmap()
        image_path = _asset_path(route.get("cover_image_url"))
        if image_path:
            self.pixmap = QPixmap(str(image_path))
        self.setFixedHeight(128)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect())
        path = QPainterPath()
        path.addRoundedRect(rect, 8, 8)
        painter.setClipPath(path)

        if not self.pixmap.isNull():
            scaled = self.pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            painter.drawPixmap((self.width() - scaled.width()) // 2, (self.height() - scaled.height()) // 2, scaled)
        else:
            gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
            gradient.setColorAt(0, QColor("#D8C49E"))
            gradient.setColorAt(0.50, QColor("#c99b61"))
            gradient.setColorAt(1, QColor("#944717"))
            painter.fillRect(rect, gradient)

            painter.setPen(QPen(QColor(255, 250, 240, 78), 1))
            for y in (32, 58, 86):
                painter.drawLine(QPointF(22, y), QPointF(self.width() - 20, y + 16))

            painter.setBrush(QColor(250, 241, 222, 120))
            painter.setPen(Qt.PenStyle.NoPen)
            for i, x in enumerate((32, 86, 140, 194, 248)):
                painter.drawRoundedRect(QRectF(x, 42 + (i % 2) * 14, 30, 58), 3, 3)

        shade = QLinearGradient(rect.bottomLeft(), rect.topLeft())
        shade.setColorAt(0, QColor(42, 36, 28, 120))
        shade.setColorAt(0.66, QColor(42, 36, 28, 10))
        painter.fillRect(rect, shade)


class ShelfRouteCard(QFrame):
    clicked = pyqtSignal(int)

    def __init__(self, route, nodes, parent=None):
        super().__init__(parent)
        self.route = route
        self.route_id = route["route_id"]
        self.setObjectName("shelfRouteCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(276)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(18)
        shadow.setOffset(0, 7)
        shadow.setColor(QColor(118, 82, 42, 30))
        self.setGraphicsEffect(shadow)

        cover = RouteCover(route)

        title = QLabel(route.get("route_name", "未命名路线"))
        title.setObjectName("shelfRouteTitle")
        title.setWordWrap(True)
        title.setMaximumHeight(46)

        city = route.get("city_name", "未知城市")
        theme = route.get("theme_name", "未分类")
        meta = QLabel(f"{city} | {theme} | {_format_duration(route.get('estimated_duration'))}")
        meta.setObjectName("shelfRouteMeta")

        flow = RouteFlowWidget(nodes)

        collected = route.get("collect_time")
        date = QLabel(f"收录于 {_format_date(collected)}")
        date.setObjectName("shelfRouteDate")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 13, 13, 13)
        layout.setSpacing(8)
        layout.addWidget(cover)
        layout.addWidget(title)
        layout.addWidget(meta)
        layout.addWidget(flow)
        layout.addWidget(date)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.route_id)
        super().mousePressEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#B89B72"), 1.2))
        x = 8
        painter.drawLine(x, 14, x, self.height() - 14)
        painter.setBrush(QColor("#EFE3CF"))
        painter.setPen(QPen(QColor("#CBB38E"), 1))
        for y in range(34, self.height() - 20, 42):
            painter.drawEllipse(QPointF(x, y), 3.4, 3.4)


class CollectionsShelf(QWidget):
    route_selected = pyqtSignal(int)
    stats_changed = pyqtSignal(int, int, int)

    def __init__(self, current_user, parent=None, auto_load=True):
        super().__init__(parent)
        self.current_user = current_user
        self.collection_service = CollectionService()
        self.route_service = RouteService()
        self._loaded = False
        self._dirty = False
        self._build_ui()
        if auto_load:
            self.ensure_loaded()

    def _build_ui(self):
        title = QLabel("路线收藏")
        title.setObjectName("sectionTitle")
        subtitle = QLabel("首页收进来的路线，会在这里像一本本手账一样排进书架。")
        subtitle.setObjectName("profileSectionHint")
        subtitle.setWordWrap(True)

        heading = QVBoxLayout()
        heading.setContentsMargins(0, 0, 0, 0)
        heading.setSpacing(4)
        heading.addWidget(title)
        heading.addWidget(subtitle)

        self.grid = QGridLayout()
        self.grid.setContentsMargins(0, 4, 0, 0)
        self.grid.setHorizontalSpacing(16)
        self.grid.setVerticalSpacing(16)

        self.empty_label = QLabel("还没有收藏路线。去首页遇见一条想再走一次的路吧。")
        self.empty_label.setObjectName("profileEmptyText")
        self.empty_label.setWordWrap(True)
        self.empty_label.hide()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 14, 0, 0)
        layout.setSpacing(14)
        layout.addLayout(heading)
        layout.addLayout(self.grid)
        layout.addWidget(self.empty_label)
        layout.addStretch()

    def refresh(self):
        try:
            collections = self.collection_service.list_user_collections(self.current_user["user_id"])
        except Exception as exc:
            QMessageBox.critical(self, "收藏加载失败", str(exc))
            collections = []

        self._clear_grid()
        route_pois = _bulk_route_pois(self.route_service, collections)
        total_minutes = 0
        cities = set()
        poi_count = 0

        for index, route in enumerate(collections):
            pois = route_pois.get(route["route_id"], [])
            cities.add(route.get("city_name"))
            poi_count += len(pois)
            try:
                total_minutes += int(route.get("estimated_duration") or 0)
            except (TypeError, ValueError):
                pass

            card = ShelfRouteCard(route, _route_nodes(pois))
            card.clicked.connect(self.route_selected.emit)
            self.grid.addWidget(card, index // 2, index % 2)

        self.empty_label.setVisible(not collections)
        self.stats_changed.emit(len([city for city in cities if city]), round(total_minutes / 60), poi_count)
        self._loaded = True
        self._dirty = False

    def ensure_loaded(self, force=False):
        if self._loaded and not self._dirty and not force:
            return
        self.refresh()

    def mark_dirty(self):
        self._dirty = True

    def _clear_grid(self):
        while self.grid.count():
            item = self.grid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()


class FootprintMap(QWidget):
    route_selected = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.routes = []
        self.active_route = None
        self.static_provider = StaticAMapProvider()
        self.static_pixmap = QPixmap()
        self.static_error = ""
        self._network = QNetworkAccessManager(self)
        self.setObjectName("footprintMap")
        self.setMinimumHeight(330)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_routes(self, routes):
        self.routes = routes
        self.active_route = routes[0] if routes else None
        self.static_pixmap = QPixmap()
        self.static_error = ""
        self._load_static_map()
        self.update()

    def mousePressEvent(self, event):
        if self.active_route and event.button() == Qt.MouseButton.LeftButton:
            self.route_selected.emit(self.active_route["route"]["route_id"])
        super().mousePressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)

        if not self.static_pixmap.isNull():
            self._paint_static_map(painter, rect)
        else:
            painter.setPen(QPen(QColor("#D4C5AD"), 1))
            painter.setBrush(QColor("#EFE6D5"))
            painter.drawRoundedRect(rect, 12, 12)

            painter.setPen(QPen(QColor("#D8CCB9"), 1, Qt.PenStyle.DashLine))
            for y in range(40, self.height(), 44):
                painter.drawLine(24, y, self.width() - 24, y + 12)
            for x in range(52, self.width(), 92):
                painter.drawLine(x, 26, x - 18, self.height() - 26)

            points = self._scaled_points(rect.adjusted(34, 30, -34, -88))
            for route_data, route_points in points:
                if len(route_points) >= 2:
                    painter.setPen(QPen(QColor("#944717"), 2.2, Qt.PenStyle.DashLine, Qt.PenCapStyle.RoundCap))
                    for start, end in zip(route_points, route_points[1:]):
                        painter.drawLine(start, end)

                for point in route_points:
                    self._draw_pin(painter, point)

        if self.active_route:
            self._draw_info_card(painter, rect)
        elif not self.routes:
            self._draw_empty_state(painter, rect)
        if self.static_error:
            self._draw_static_error(painter, rect)

    def _scaled_points(self, map_rect):
        points = []
        all_lats = []
        all_lngs = []
        for route_data in self.routes:
            for poi in route_data["pois"]:
                try:
                    all_lats.append(float(poi["latitude"]))
                    all_lngs.append(float(poi["longitude"]))
                except (TypeError, ValueError, KeyError):
                    pass

        if not all_lats or not all_lngs:
            return []

        min_lat, max_lat = min(all_lats), max(all_lats)
        min_lng, max_lng = min(all_lngs), max(all_lngs)
        lat_span = max(max_lat - min_lat, 0.0001)
        lng_span = max(max_lng - min_lng, 0.0001)

        for route_data in self.routes:
            route_points = []
            for poi in route_data["pois"]:
                try:
                    lat = float(poi["latitude"])
                    lng = float(poi["longitude"])
                except (TypeError, ValueError, KeyError):
                    continue
                x = map_rect.left() + (lng - min_lng) / lng_span * map_rect.width()
                y = map_rect.bottom() - (lat - min_lat) / lat_span * map_rect.height()
                route_points.append(QPointF(x, y))
            points.append((route_data, route_points))
        return points

    def _draw_pin(self, painter, point):
        painter.setPen(QPen(QColor("#71320d"), 1.5))
        painter.setBrush(QColor("#944717"))
        path = QPainterPath()
        path.addEllipse(QRectF(point.x() - 7, point.y() - 10, 14, 14))
        path.moveTo(point.x() - 5, point.y() + 1)
        path.lineTo(point.x(), point.y() + 12)
        path.lineTo(point.x() + 5, point.y() + 1)
        painter.drawPath(path)
        painter.setBrush(QColor("#FDF7EA"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(point.x(), point.y() - 3), 2.4, 2.4)

    def _draw_info_card(self, painter, rect):
        route = self.active_route["route"]
        card = QRectF(rect.left() + 22, rect.bottom() - 78, rect.width() - 44, 56)
        painter.setPen(QPen(QColor(255, 255, 255, 160), 1))
        painter.setBrush(QColor(255, 253, 248, 218))
        painter.drawRoundedRect(card, 10, 10)

        painter.setPen(QColor("#2F2A24"))
        font = QFont(self.font())
        font.setPointSize(11)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(card.adjusted(14, 8, -14, -30), Qt.AlignmentFlag.AlignLeft, route.get("route_name", "我的路线"))

        painter.setPen(QColor("#665D52"))
        font.setPointSize(9)
        font.setBold(False)
        painter.setFont(font)
        meta = f"{route.get('city_name', '未知城市')} | {_format_distance(route.get('total_distance'))} | {_format_duration(route.get('estimated_duration'))}"
        painter.drawText(card.adjusted(14, 30, -14, -8), Qt.AlignmentFlag.AlignLeft, meta)

    def _draw_empty_state(self, painter, rect):
        painter.setPen(QColor("#73685D"))
        font = QFont(self.font())
        font.setPointSize(11)
        painter.setFont(font)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "还没有发布路线，地图正在等待第一枚焦糖色 Pin。")

    def _load_static_map(self):
        url = self.static_provider.footprint_url(self.routes, size=(760, 360))
        if not url:
            self.static_error = "AMAP_WEB_SERVICE_KEY 未配置，或足迹缺少有效经纬度。"
            return
        reply = self._network.get(QNetworkRequest(QUrl(url)))
        reply.finished.connect(lambda reply=reply: self._static_map_loaded(reply))

    def _static_map_loaded(self, reply):
        data = reply.readAll()
        error = reply.errorString() if reply.error() else ""
        reply.deleteLater()
        pixmap = QPixmap()
        if pixmap.loadFromData(data):
            self.static_pixmap = pixmap
            self.static_error = ""
            self.update()
            return
        self.static_error = self._static_error_text(bytes(data), error)
        self.update()

    def _static_error_text(self, data, network_error=""):
        if network_error:
            return f"高德静态图网络错误：{network_error}"
        try:
            payload = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return "高德静态图返回内容不是图片。"
        info = payload.get("info") or "UNKNOWN_ERROR"
        infocode = payload.get("infocode")
        return f"高德静态图加载失败：{info}" + (f" ({infocode})" if infocode else "")

    def _draw_static_error(self, painter, rect):
        box = QRectF(rect.left() + 22, rect.top() + 18, min(520, rect.width() - 44), 52)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 250, 239, 226))
        painter.drawRoundedRect(box, 9, 9)
        painter.setPen(QColor("#6b3b18"))
        font = QFont(self.font())
        font.setPointSize(9)
        painter.setFont(font)
        painter.drawText(box.adjusted(12, 6, -12, -6), Qt.AlignmentFlag.AlignVCenter, self.static_error)

    def _paint_static_map(self, painter, rect):
        path = QPainterPath()
        path.addRoundedRect(rect, 12, 12)
        painter.setClipPath(path)
        scaled = self.static_pixmap.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        painter.drawPixmap(
            (self.width() - scaled.width()) // 2,
            (self.height() - scaled.height()) // 2,
            scaled,
        )
        painter.setClipping(False)
        painter.setPen(QPen(QColor("#D4C5AD"), 1))
        painter.drawRoundedRect(rect, 12, 12)


class TimelineNode(QFrame):
    route_selected = pyqtSignal(int)

    def __init__(self, route_data, parent=None):
        super().__init__(parent)
        self.route_data = route_data
        self.route = route_data["route"]
        self.setObjectName("timelineNode")

        date = QLabel(_format_date(self.route.get("create_time")))
        date.setObjectName("timelineDate")

        title = QLabel(self.route.get("route_name", "未命名路线"))
        title.setObjectName("timelineTitle")
        title.setWordWrap(True)

        poi_names = [poi.get("poi_name") for poi in route_data["pois"] if poi.get("poi_name")]
        poi_text = " -> ".join(poi_names[:3]) if poi_names else "路线地点待补充"
        body = QLabel(
            f"你发布了 {self.route.get('city_name', '未知城市')} 的路线，"
            f"串起 {len(poi_names)} 处地点：{poi_text}。"
        )
        body.setObjectName("timelineBody")
        body.setWordWrap(True)

        action = QPushButton("在地图上查看")
        action.setObjectName("linkButton")
        action.setCursor(Qt.CursorShape.PointingHandCursor)
        action.clicked.connect(lambda: self.route_selected.emit(self.route["route_id"]))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 12, 14, 12)
        layout.setSpacing(6)
        layout.addWidget(date)
        layout.addWidget(title)
        layout.addWidget(body)
        layout.addWidget(action, alignment=Qt.AlignmentFlag.AlignLeft)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#A8A178"), 1.4, Qt.PenStyle.DashLine))
        painter.drawLine(10, 0, 10, self.height())
        painter.setBrush(QColor("#944717"))
        painter.setPen(QPen(QColor("#FDF7EA"), 2))
        painter.drawEllipse(QPointF(10, 24), 5, 5)


class FootprintsPage(QWidget):
    route_selected = pyqtSignal(int)
    stats_changed = pyqtSignal(int, int, int)

    def __init__(self, current_user, parent=None, auto_load=True):
        super().__init__(parent)
        self.current_user = current_user
        self.route_service = RouteService()
        self.routes = []
        self._loaded = False
        self._dirty = False
        self._build_ui()
        if auto_load:
            self.ensure_loaded()

    def _build_ui(self):
        title = QLabel("漫游足迹")
        title.setObjectName("sectionTitle")
        hint = QLabel("这里先记录你发布过的路线：一条路线，就是你给城市留下的一串脚注。")
        hint.setObjectName("profileSectionHint")
        hint.setWordWrap(True)

        self.map_button = QToolButton()
        self.map_button.setObjectName("profileModeButton")
        self.map_button.setText("地图")
        self.map_button.setCheckable(True)
        self.map_button.setChecked(True)
        self.map_button.clicked.connect(lambda: self._set_mode(0))

        self.time_button = QToolButton()
        self.time_button.setObjectName("profileModeButton")
        self.time_button.setText("时间")
        self.time_button.setCheckable(True)
        self.time_button.clicked.connect(lambda: self._set_mode(1))

        mode = QFrame()
        mode.setObjectName("profileModeSwitch")
        mode_layout = QHBoxLayout(mode)
        mode_layout.setContentsMargins(4, 4, 4, 4)
        mode_layout.setSpacing(2)
        mode_layout.addWidget(self.map_button)
        mode_layout.addWidget(self.time_button)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(title)
        top.addStretch()
        top.addWidget(mode)

        heading = QVBoxLayout()
        heading.setContentsMargins(0, 0, 0, 0)
        heading.setSpacing(5)
        heading.addLayout(top)
        heading.addWidget(hint)

        self.stack = QStackedWidget()
        self.map = FootprintMap()
        self.map.route_selected.connect(self.route_selected.emit)

        self.timeline_container = QWidget()
        self.timeline_layout = QVBoxLayout(self.timeline_container)
        self.timeline_layout.setContentsMargins(0, 0, 0, 0)
        self.timeline_layout.setSpacing(10)

        self.stack.addWidget(self.map)
        self.stack.addWidget(self.timeline_container)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 14, 0, 0)
        layout.setSpacing(14)
        layout.addLayout(heading)
        layout.addWidget(self.stack)
        layout.addStretch()

    def refresh(self):
        try:
            routes = self.route_service.list_created_routes(self.current_user["user_id"], published_only=False)
        except Exception as exc:
            QMessageBox.critical(self, "足迹加载失败", str(exc))
            routes = []

        route_pois = _bulk_route_pois(self.route_service, routes)
        self.routes = []
        cities = set()
        total_minutes = 0
        poi_count = 0
        for route in routes:
            pois = route_pois.get(route["route_id"], [])
            self.routes.append({"route": route, "pois": pois})
            cities.add(route.get("city_name"))
            poi_count += len(pois)
            try:
                total_minutes += int(route.get("estimated_duration") or 0)
            except (TypeError, ValueError):
                pass

        self.map.set_routes(self.routes)
        self._render_timeline()
        self.stats_changed.emit(len([city for city in cities if city]), round(total_minutes / 60), poi_count)
        self._loaded = True
        self._dirty = False

    def ensure_loaded(self, force=False):
        if self._loaded and not self._dirty and not force:
            return
        self.refresh()

    def mark_dirty(self):
        self._dirty = True

    def _render_timeline(self):
        while self.timeline_layout.count():
            item = self.timeline_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        if not self.routes:
            empty = QLabel("还没有发布路线。等第一条路线过审后，它会出现在这里。")
            empty.setObjectName("profileEmptyText")
            empty.setWordWrap(True)
            self.timeline_layout.addWidget(empty)
        else:
            for route_data in self.routes:
                node = TimelineNode(route_data)
                node.route_selected.connect(self.route_selected.emit)
                self.timeline_layout.addWidget(node)
        self.timeline_layout.addStretch()

    def _set_mode(self, index):
        self.stack.setCurrentIndex(index)
        self.map_button.setChecked(index == 0)
        self.time_button.setChecked(index == 1)


class ProfilePage(ProfilePaperCanvas):
    route_selected = pyqtSignal(int)

    def __init__(self, current_user, parent=None, auto_load=True):
        super().__init__(parent)
        self.current_user = current_user
        self.auth_service = AuthService()
        self.collection_stats = (0, 0, 0)
        self.footprint_stats = (0, 0, 0)
        self._loaded = False
        self._build_ui()
        if auto_load:
            self.ensure_loaded()

    def _build_ui(self):
        self.header = ProfileHeader(self.current_user)
        self.header.avatar_clicked.connect(self._show_avatar_menu)

        self.tab_bar = ProfileTabBar()
        self.tab_bar.tab_changed.connect(self._set_tab)

        self.collections = CollectionsShelf(self.current_user, auto_load=False)
        self.collections.route_selected.connect(self.route_selected.emit)
        self.collections.stats_changed.connect(self._set_collection_stats)

        self.footprints = FootprintsPage(self.current_user, auto_load=False)
        self.footprints.route_selected.connect(self.route_selected.emit)
        self.footprints.stats_changed.connect(self._set_footprint_stats)

        self.stack = QStackedWidget()
        self.stack.addWidget(self.collections)
        self.stack.addWidget(self.footprints)

        content = QWidget()
        content.setObjectName("profileContent")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(34, 28, 34, 34)
        content_layout.setSpacing(18)
        content_layout.addWidget(self.header)
        content_layout.addWidget(self.tab_bar)
        content_layout.addWidget(self.stack)
        content_layout.addStretch()

        scroll = QScrollArea()
        scroll.setObjectName("profileMainScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(content)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(scroll)

    def _set_tab(self, index):
        self.stack.setCurrentIndex(index)
        if index == 0:
            self.collections.ensure_loaded()
        elif index == 1:
            self.footprints.ensure_loaded()

    def ensure_loaded(self, force=False):
        if self._loaded and not force:
            return
        current_index = self.stack.currentIndex()
        if current_index == 0:
            self.collections.ensure_loaded(force=force)
        else:
            self.footprints.ensure_loaded(force=force)
        self._loaded = True

    def mark_collections_dirty(self):
        self.collections.mark_dirty()

    def mark_footprints_dirty(self):
        self.footprints.mark_dirty()

    def _set_collection_stats(self, cities, hours, pois):
        self.collection_stats = (cities, hours, pois)
        self._update_header_stats()

    def _set_footprint_stats(self, cities, hours, pois):
        self.footprint_stats = (cities, hours, pois)
        self._update_header_stats()

    def _update_header_stats(self):
        city_count = max(self.collection_stats[0], self.footprint_stats[0])
        hour_count = max(self.collection_stats[1], self.footprint_stats[1])
        poi_count = max(self.collection_stats[2], self.footprint_stats[2])
        self.header.set_stats(city_count, hour_count, poi_count)

    def _show_avatar_menu(self):
        menu = QMenu(self)
        view_action = menu.addAction("查看头像")
        change_action = menu.addAction("更换头像")
        action = menu.exec(self.header.avatar.mapToGlobal(self.header.avatar.rect().bottomLeft()))
        if action == view_action:
            self._show_avatar_preview()
        elif action == change_action:
            self._choose_avatar()

    def _show_avatar_preview(self):
        avatar_path = _asset_path(self.current_user.get("avatar_url"))
        pixmap = QPixmap(str(avatar_path)) if avatar_path else QPixmap()
        if pixmap.isNull():
            pixmap = self._fallback_avatar_pixmap(360)

        dialog = QDialog(self)
        dialog.setObjectName("avatarPreviewDialog")
        dialog.setWindowTitle("查看头像")
        dialog.resize(430, 480)

        image = QLabel()
        image.setObjectName("avatarPreviewImage")
        image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        image.setPixmap(
            pixmap.scaled(
                360,
                360,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

        close_button = QPushButton("关闭")
        close_button.setObjectName("primaryButton")
        close_button.clicked.connect(dialog.accept)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        layout.addWidget(image, 1)
        layout.addWidget(close_button, alignment=Qt.AlignmentFlag.AlignCenter)
        dialog.exec()

    def _choose_avatar(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择头像图片",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.webp)",
        )
        if not file_path:
            return

        source = Path(file_path)
        if source.suffix.lower() not in ALLOWED_AVATAR_EXTENSIONS:
            QMessageBox.warning(self, "头像格式不支持", "请选择 PNG、JPG、BMP 或 WebP 图片。")
            return

        pixmap = QPixmap(str(source))
        if pixmap.isNull():
            QMessageBox.warning(self, "头像读取失败", "这张图片无法作为头像使用。")
            return

        try:
            avatar_url = self._copy_avatar_file(source)
            self.auth_service.update_avatar(self.current_user["user_id"], avatar_url)
        except Exception as exc:
            QMessageBox.critical(self, "更换头像失败", str(exc))
            return

        self.current_user["avatar_url"] = avatar_url
        self.header.set_avatar(avatar_url)
        QMessageBox.information(self, "头像已更新", "新的头像已经保存。")

    def _copy_avatar_file(self, source):
        AVATAR_DIR.mkdir(parents=True, exist_ok=True)
        user_id = self.current_user["user_id"]
        suffix = source.suffix.lower()
        target = AVATAR_DIR / f"user_{user_id}_{int(time.time())}{suffix}"
        shutil.copy2(source, target)
        return str(target.relative_to(PROJECT_ROOT)).replace("\\", "/")

    def _fallback_avatar_pixmap(self, size):
        pixmap = QPixmap(size, size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(2, 2, size - 4, size - 4)
        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        gradient.setColorAt(0, QColor("#F8EAD2"))
        gradient.setColorAt(1, QColor("#d9b37b"))
        painter.setBrush(gradient)
        painter.setPen(QPen(QColor("#D6C5AA"), 2))
        painter.drawRoundedRect(rect, 42, 42)
        painter.setPen(QColor("#2F2A24"))
        font = QFont(self.font())
        font.setPointSize(96)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.current_user.get("username", "U")[:1].upper())
        painter.end()
        return pixmap
