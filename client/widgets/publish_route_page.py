import math
import re
import shutil
import time
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import (
    QButtonGroup,
    QCompleter,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QComboBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QSlider,
    QStackedLayout,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from citywalk_backend.services.city_service import CityService
from citywalk_backend.services.poi_service import POIService
from citywalk_backend.services.route_service import RouteService
from citywalk_backend.services.theme_service import ThemeService
from client.widgets.amap_web_view import AMapWebView
from client.widgets.combo_box_utils import polish_combo_popup
from client.widgets.themed_message_box import ThemedMessageBox as QMessageBox


PROJECT_ROOT = Path(__file__).resolve().parents[2]
COVER_DIR = PROJECT_ROOT / "image" / "routes"
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
WALKING_MINUTES_PER_KM = 25
PUBLISH_POI_BOOTSTRAP_LIMIT = 160
PUBLISH_POI_SEARCH_LIMIT = 60


def _haversine_km(a, b):
    lat1 = math.radians(float(a["latitude"]))
    lon1 = math.radians(float(a["longitude"]))
    lat2 = math.radians(float(b["latitude"]))
    lon2 = math.radians(float(b["longitude"]))
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    value = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 6371.0 * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value))


def _format_duration(minutes):
    if minutes <= 0:
        return "0 min"
    hours, remaining = divmod(int(minutes), 60)
    if hours and remaining:
        return f"{hours} h {remaining} min"
    if hours:
        return f"{hours} h"
    return f"{remaining} min"


def _safe_coordinate(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _normalized_poi_with_coordinates(poi):
    normalized = dict(poi or {})
    latitude = _safe_coordinate(normalized.get("latitude"))
    longitude = _safe_coordinate(normalized.get("longitude"))
    normalized["latitude"] = latitude
    normalized["longitude"] = longitude
    normalized["_has_valid_coordinates"] = latitude is not None and longitude is not None
    return normalized


def _clean_text(value):
    return str(value or "").strip()


def _is_weak_mapclick_name(name, poi):
    value = _clean_text(name)
    if not value:
        return True
    street = _clean_text(poi.get("street_name"))
    street_number = _clean_text(poi.get("street_number"))
    if value in {street, street_number, f"{street}{street_number}"}:
        return True
    if re.fullmatch(r"[\d\s.,，。-]+", value) or re.fullmatch(r"[\dA-Za-z-]+号?", value):
        return True
    return bool(re.search(r"(路|街|大道|道|巷|胡同|弄|公路|高速|街道)(\d+号?)?$", value))


def _extract_mapclick_name_from_address(poi):
    rest = _clean_text(poi.get("address") or poi.get("description"))
    if not rest:
        return ""
    parts = [
        poi.get("province_name"),
        poi.get("city_name"),
        poi.get("district_name"),
        poi.get("township_name"),
        poi.get("street_name"),
        poi.get("street_number"),
    ]
    for part in (_clean_text(part) for part in parts):
        if part and rest.startswith(part):
            rest = rest[len(part):]
    rest = re.sub(r"^[,，、\s-]+", "", rest).strip()
    return "" if _is_weak_mapclick_name(rest, poi) else rest


def _fallback_mapclick_name(poi):
    street = _clean_text(poi.get("street_name"))
    district = _clean_text(poi.get("district_name"))
    city = _clean_text(poi.get("city_name"))
    if street:
        return f"{street}附近选点"
    if district:
        return f"{district}地图选点"
    if city:
        return f"{city}地图选点"
    return "地图选点"


def _normalize_mapclick_poi_name(poi):
    normalized = dict(poi or {})
    marker_key = _clean_text(normalized.get("marker_key"))
    if not marker_key.startswith("mapclick:"):
        return normalized
    current_name = normalized.get("poi_name") or normalized.get("display_name")
    if _is_weak_mapclick_name(current_name, normalized):
        current_name = _extract_mapclick_name_from_address(normalized) or _fallback_mapclick_name(normalized)
    normalized["poi_name"] = current_name
    normalized["display_name"] = current_name
    return normalized


class PublishPaperCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.texture = QPixmap(str(PROJECT_ROOT / "client" / "resources" / "auth" / "paper_texture.png"))
        self.setObjectName("publishPaperCanvas")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#E7DBC2"))
        if not self.texture.isNull():
            painter.setOpacity(0.30)
            painter.drawTiledPixmap(self.rect(), self.texture)
            painter.setOpacity(1)
        painter.setPen(QPen(QColor(255, 255, 255, 28), 1))
        for y in range(24, self.height(), 36):
            painter.drawLine(0, y, self.width(), y)
        super().paintEvent(event)


class PublishMapCanvas(QWidget):
    poi_added = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("publishMapCanvas")
        self.pois = []
        self.filtered_pois = []
        self.selected_pois = []
        self.setMinimumHeight(360)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)

    def set_pois(self, pois):
        self.pois = list(pois or [])
        self.filtered_pois = list(pois or [])
        self.update()

    def filter_pois(self, keyword):
        keyword = (keyword or "").strip().lower()
        if not keyword:
            self.filtered_pois = self.pois
        else:
            self.filtered_pois = [
                poi for poi in self.pois
                if keyword in " ".join(str(poi.get(key) or "") for key in ("poi_name", "address", "category_name", "city_name")).lower()
            ]
        self.update()

    def set_selected_pois(self, pois):
        self.selected_pois = list(pois or [])
        self.update()

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        clicked = self._nearest_poi(event.position())
        if clicked:
            self.poi_added.emit(clicked)
        super().mousePressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)

        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        gradient.setColorAt(0, QColor("#eee2c8"))
        gradient.setColorAt(0.55, QColor("#d5c49f"))
        gradient.setColorAt(1, QColor("#d9b37b"))
        painter.setBrush(gradient)
        painter.setPen(QPen(QColor("#c7ad82"), 1))
        painter.drawRoundedRect(rect, 12, 12)

        painter.setPen(QPen(QColor(95, 88, 72, 45), 1, Qt.PenStyle.DashLine))
        for y in range(44, self.height(), 54):
            painter.drawLine(28, y, self.width() - 28, y + 18)
        for x in range(54, self.width(), 86):
            painter.drawLine(x, 28, x - 22, self.height() - 28)

        points = self._points_for(self.filtered_pois)
        selected_ids = {poi["poi_id"] for poi in self.selected_pois}
        selected_points = [point for poi, point in points if poi["poi_id"] in selected_ids]
        if len(selected_points) >= 2:
            painter.setPen(QPen(QColor("#944717"), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            for start, end in zip(selected_points, selected_points[1:]):
                painter.drawLine(start, end)

        for poi, point in points:
            active = poi["poi_id"] in selected_ids
            self._draw_pin(painter, point, poi, active)

        self._draw_legend(painter, rect)

    def _draw_pin(self, painter, point, poi, active):
        color = QColor("#6f877a") if active else QColor("#b5c4bc")
        pin_size = 6.2 if active else 5.2
        self._draw_map_dot(painter, point, color, pin_size, active)
        painter.setPen(QColor("#2f2a24"))
        font = QFont(self.font())
        font.setPointSize(8)
        font.setBold(active)
        painter.setFont(font)
        text = painter.fontMetrics().elidedText(poi.get("poi_name", "POI"), Qt.TextElideMode.ElideRight, 76)
        painter.drawText(QRectF(point.x() + pin_size + 4, point.y() - 16, 84, 22), Qt.AlignmentFlag.AlignVCenter, text)

    def _draw_legend(self, painter, rect):
        card = QRectF(rect.left() + 18, rect.top() + 18, 270, 58)
        painter.setBrush(QColor(255, 250, 239, 205))
        painter.setPen(QPen(QColor(155, 122, 80, 120), 1))
        painter.drawRoundedRect(card, 10, 10)
        painter.setPen(QColor("#2f2a24"))
        font = QFont(self.font())
        font.setPointSize(12)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(card.adjusted(14, 8, -14, -30), Qt.AlignmentFlag.AlignLeft, "轻量化地图轨迹编辑器")
        painter.setPen(QColor("#665D52"))
        font.setPointSize(9)
        font.setBold(False)
        painter.setFont(font)
        painter.drawText(card.adjusted(14, 31, -14, -8), Qt.AlignmentFlag.AlignLeft, "点击地图上的地点，把它串成一条路线")

    def _nearest_poi(self, position):
        nearest = None
        nearest_distance = 9999
        for poi, point in self._points_for(self.filtered_pois):
            distance = math.hypot(position.x() - point.x(), position.y() - point.y())
            if distance < nearest_distance:
                nearest = poi
                nearest_distance = distance
        return nearest if nearest_distance <= 18 else None

    def _points_for(self, pois):
        if not pois:
            return []
        rect = QRectF(self.rect()).adjusted(56, 94, -120, -54)
        valid_pois = [
            poi for poi in pois
            if poi.get("_has_valid_coordinates")
            and poi.get("latitude") is not None
            and poi.get("longitude") is not None
        ]
        if not valid_pois:
            return []
        lats = [poi["latitude"] for poi in valid_pois]
        lngs = [poi["longitude"] for poi in valid_pois]
        min_lat, max_lat = min(lats), max(lats)
        min_lng, max_lng = min(lngs), max(lngs)
        lat_span = max(max_lat - min_lat, 0.0001)
        lng_span = max(max_lng - min_lng, 0.0001)
        grouped = {}
        for poi in valid_pois:
            lat = poi["latitude"]
            lng = poi["longitude"]
            x = rect.left() + (lng - min_lng) / lng_span * rect.width()
            y = rect.bottom() - (lat - min_lat) / lat_span * rect.height()
            grouped.setdefault((round(lat, 6), round(lng, 6)), []).append((poi, QPointF(x, y)))
        points = []
        for items in grouped.values():
            count = len(items)
            for index, (poi, base_point) in enumerate(items):
                if count == 1:
                    points.append((poi, base_point))
                    continue
                angle = (2 * math.pi * index) / count
                radius = 8 + min(12, 2.4 * count)
                offset = QPointF(math.cos(angle) * radius, math.sin(angle) * radius)
                points.append((poi, base_point + offset))
        return points

    def _draw_map_dot(self, painter, point, color, pin_size, active):
        fill = QColor(color)
        fill.setAlpha(232 if active else 205)
        painter.setPen(QPen(QColor("#f2f7f3"), 1.0 if active else 0.9))
        painter.setBrush(fill)
        painter.drawEllipse(point, pin_size, pin_size)
        if active:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(214, 224, 218, 210), 1.5))
            painter.drawEllipse(point, pin_size + 2.4, pin_size + 2.4)


class PublishMapView(QWidget):
    poi_added = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.pois = []
        self.filtered_pois = []
        self.selected_pois = []
        self.search_results = []
        self.city_name = ""
        self.keyword = ""

        self.layout = QStackedLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)

        self.fallback_map = PublishMapCanvas(self)
        self.web_map = AMapWebView(self)
        self.layout.addWidget(self.fallback_map)
        self.layout.addWidget(self.web_map)
        self.layout.setCurrentWidget(self.fallback_map)

        self.fallback_map.poi_added.connect(self.poi_added.emit)
        self.web_map.item_selected.connect(self.poi_added.emit)
        self.web_map.map_ready.connect(self._show_web_map)
        self.web_map.map_failed.connect(self._show_fallback_map)
        if not self.web_map.is_available:
            self._show_fallback_map()

    def ensure_web_map_loaded(self):
        self.web_map.ensure_loaded()

    def set_pois(self, pois):
        self.pois = list(pois or [])
        self._apply_filter()

    def filter_pois(self, keyword):
        self.keyword = (keyword or "").strip().lower()
        if self.keyword and self.web_map.is_available:
            self.web_map.search_places(self.keyword, self.city_name)
        elif self.web_map.is_available:
            self.web_map.search_places("", self.city_name)
            self.search_results = []
        self._apply_filter()

    def set_city_context(self, city_name):
        self.city_name = city_name or ""

    def set_selected_pois(self, pois):
        self.selected_pois = [self._normalize_poi(poi, selected=True, index=index) for index, poi in enumerate(pois or [])]
        self.fallback_map.set_selected_pois(self.selected_pois)
        self.web_map.set_selected_points(self.selected_pois)

    def _apply_filter(self):
        if self.search_results:
            source = self.search_results
        elif not self.keyword:
            source = self.pois
        else:
            source = [
                poi for poi in self.pois
                if self.keyword in " ".join(
                    str(poi.get(key) or "")
                    for key in ("poi_name", "address", "category_name", "city_name")
                ).lower()
            ]
        self.filtered_pois = [self._normalize_poi(poi) for poi in source]
        self.fallback_map.set_pois(self.filtered_pois)
        self.web_map.set_points(self.filtered_pois)
        self.web_map.set_selected_points(self.selected_pois)

    def _show_web_map(self):
        self.layout.setCurrentWidget(self.web_map)

    def _show_fallback_map(self, _message=None):
        self.layout.setCurrentWidget(self.fallback_map)

    def _normalize_poi(self, poi, selected=False, index=None):
        normalized = _normalized_poi_with_coordinates(poi)
        normalized["marker_key"] = self._poi_key(normalized)
        normalized["marker_type"] = "footstep" if selected else "pulse"
        normalized["marker_size"] = 30 if selected else 22
        normalized["marker_level"] = "high" if selected else "medium"
        normalized["marker_label"] = normalized.get("poi_name") or "POI"
        if index is not None:
            normalized["marker_index"] = index + 1
        return normalized

    def _poi_key(self, poi):
        if poi.get("marker_key"):
            return str(poi["marker_key"])
        if poi.get("poi_id"):
            return f"poi:{poi['poi_id']}"
        return "search:{name}:{lat}:{lng}".format(
            name=(poi.get("poi_name") or poi.get("display_name") or "").strip(),
            lat=poi.get("latitude"),
            lng=poi.get("longitude"),
        )


class ThemeChip(QPushButton):
    def __init__(self, theme_id, label, parent=None):
        super().__init__(label, parent)
        self.theme_id = theme_id
        self.setCheckable(True)
        self.setObjectName("publishThemeChip")
        self.setCursor(Qt.CursorShape.PointingHandCursor)


class CoverDropZone(QFrame):
    cover_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("publishCoverDrop")
        self.cover_path = None
        self.pixmap = QPixmap()
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(122)
        self.setMaximumHeight(138)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.choose_file()
        super().mousePressEvent(event)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls:
            self.set_file(Path(urls[0].toLocalFile()))

    def choose_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择路线封面",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp *.webp)",
        )
        if file_path:
            self.set_file(Path(file_path))

    def set_file(self, source):
        if source.suffix.lower() not in ALLOWED_IMAGE_EXTENSIONS:
            QMessageBox.warning(self, "封面格式不支持", "请选择 PNG、JPG、BMP 或 WebP 图片。")
            return
        pixmap = QPixmap(str(source))
        if pixmap.isNull():
            QMessageBox.warning(self, "封面读取失败", "这张图片无法作为路线封面使用。")
            return
        COVER_DIR.mkdir(parents=True, exist_ok=True)
        target = COVER_DIR / f"route_{int(time.time())}{source.suffix.lower()}"
        shutil.copy2(source, target)
        self.cover_path = "/" + str(target.relative_to(PROJECT_ROOT)).replace("\\", "/")
        self.pixmap = pixmap
        self.cover_changed.emit(self.cover_path)
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        if not self.pixmap.isNull():
            path = QPainterPath()
            path.addRoundedRect(rect, 14, 14)
            painter.setClipPath(path)
            scaled = self.pixmap.scaled(self.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
            painter.drawPixmap((self.width() - scaled.width()) // 2, (self.height() - scaled.height()) // 2, scaled)
            painter.setClipping(False)
            return
        painter.setPen(QPen(QColor("#9B876C"), 1.6, Qt.PenStyle.DashLine))
        painter.setBrush(QColor(255, 253, 248, 132))
        painter.drawRoundedRect(rect, 14, 14)
        painter.setPen(QColor("#6B6055"))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "点击或拖拽上传路线封面")


class BeadNodeCard(QFrame):
    removed = pyqtSignal(int)
    note_changed = pyqtSignal(int, str)

    def __init__(self, index, poi, parent=None):
        super().__init__(parent)
        self.poi = poi
        self.index = index
        self.setObjectName("beadNodeCard")

        number = QLabel(str(index + 1))
        number.setObjectName("beadNumber")
        number.setFixedSize(28, 28)
        number.setAlignment(Qt.AlignmentFlag.AlignCenter)

        title = QLabel(poi.get("poi_name", "未命名地点"))
        title.setObjectName("beadTitle")
        title.setWordWrap(True)

        meta = QLabel(f"{poi.get('category_name', '地点')} · {poi.get('address', '')}")
        meta.setObjectName("beadMeta")
        meta.setWordWrap(True)

        remove = QPushButton("移除")
        remove.setObjectName("beadRemoveButton")
        remove.clicked.connect(lambda: self.removed.emit(self.poi["poi_id"]))

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(8)
        top.addWidget(number)
        top.addWidget(title, 1)
        top.addWidget(remove)

        self.note = QLineEdit()
        self.note.setObjectName("beadNoteInput")
        self.note.setPlaceholderText("写下这个街角的小故事或漫游贴士...")
        self.note.textChanged.connect(lambda text: self.note_changed.emit(self.poi["poi_id"], text))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(7)
        layout.addLayout(top)
        layout.addWidget(meta)
        layout.addWidget(self.note)


class BeadTimeline(QWidget):
    poi_removed = pyqtSignal(int)
    note_changed = pyqtSignal(int, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.pois = []
        self.notes = {}
        self.setObjectName("beadTimeline")
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(18, 8, 0, 8)
        self.layout.setSpacing(10)

    def set_pois(self, pois, notes):
        self.pois = pois
        self.notes = notes
        while self.layout.count():
            item = self.layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        if not pois:
            empty = QLabel("在左侧地图上点击地点，它们会像街头串珠一样出现在这里。")
            empty.setObjectName("publishEmptyText")
            empty.setWordWrap(True)
            self.layout.addWidget(empty)
        else:
            for index, poi in enumerate(pois):
                card = BeadNodeCard(index, poi)
                card.note.setText(notes.get(poi["poi_id"], ""))
                card.removed.connect(self.poi_removed.emit)
                card.note_changed.connect(self.note_changed.emit)
                self.layout.addWidget(card)
        self.layout.addStretch()

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.pois:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#944717"), 2, Qt.PenStyle.DashLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(12, 22, 12, max(22, self.height() - 28))


class PreviewFlow(QWidget):
    def __init__(self, nodes, parent=None):
        super().__init__(parent)
        self.nodes = nodes[:4]
        self.setMinimumHeight(56)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(10, 6, -10, -6)
        y = rect.top() + 16
        count = max(1, len(self.nodes))
        points = [QPointF(rect.center().x(), y)] if count == 1 else [QPointF(rect.left() + i * rect.width() / (count - 1), y) for i in range(count)]
        painter.setPen(QPen(QColor("#944717"), 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for start, end in zip(points, points[1:]):
            painter.drawLine(start, end)
        painter.setFont(QFont(self.font().family(), 9))
        for index, point in enumerate(points):
            painter.setBrush(QColor("#FFF9EC"))
            painter.setPen(QPen(QColor("#944717"), 2))
            painter.drawEllipse(point, 5.5, 5.5)
            text = painter.fontMetrics().elidedText(self.nodes[index], Qt.TextElideMode.ElideRight, 82)
            painter.setPen(QColor("#665D52"))
            painter.drawText(QRectF(point.x() - 48, y + 10, 96, 24), Qt.AlignmentFlag.AlignHCenter, text)


class RoutePreviewDialog(QDialog):
    def __init__(self, data, parent=None):
        super().__init__(parent)
        self.setObjectName("routePreviewDialog")
        self.setWindowTitle("预览我的手账")
        self.resize(430, 560)

        cover = QLabel()
        cover.setObjectName("previewCover")
        cover.setFixedHeight(230)
        cover.setScaledContents(True)
        pixmap = QPixmap(data.get("cover_file") or "")
        if pixmap.isNull():
            pixmap = QPixmap(430, 230)
            pixmap.fill(QColor("#d9b37b"))
        cover.setPixmap(pixmap)

        title = QLabel(data.get("title") or "未命名路线")
        title.setObjectName("previewTitle")
        title.setWordWrap(True)
        meta = QLabel(f"📏 {data['distance']:.1f} km  |  ⏱ {_format_duration(data['duration'])}")
        meta.setObjectName("previewMeta")
        flow = PreviewFlow(data.get("nodes") or ["起点", "终点"])

        close = QPushButton("收起预览")
        close.setObjectName("primaryButton")
        close.clicked.connect(self.accept)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)
        layout.addWidget(cover)
        layout.addWidget(title)
        layout.addWidget(meta)
        layout.addWidget(flow)
        layout.addStretch()
        layout.addWidget(close, alignment=Qt.AlignmentFlag.AlignCenter)


class PublishRoutePage(PublishPaperCanvas):
    route_submitted = pyqtSignal(int)

    def __init__(self, current_user, parent=None, auto_load=True):
        super().__init__(parent)
        self.current_user = current_user
        self.city_service = CityService()
        self.poi_service = POIService()
        self.route_service = RouteService()
        self.theme_service = ThemeService()
        self.cities = []
        self.themes = []
        self.pois = []
        self.selected_pois = []
        self.notes = {}
        self.cover_path = None
        self.cover_file = None
        self.selected_theme_id = None
        self.using_custom_theme = False
        self._loaded = False
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(280)
        self._search_timer.timeout.connect(self._run_poi_search)
        self._build_ui()
        if auto_load:
            self.ensure_loaded()

    def _build_ui(self):
        self.map_canvas = PublishMapView()
        self.map_canvas.poi_added.connect(self._add_poi)

        map_search = QLineEdit()
        map_search.setObjectName("publishSearchInput")
        map_search.setPlaceholderText("搜索地图 POI，或直接点击标记点添加到路线...")
        map_search.textChanged.connect(self._queue_poi_search)
        self.map_search_input = map_search

        left = QFrame()
        left.setObjectName("publishPanel")
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(16, 16, 16, 16)
        left_layout.setSpacing(12)
        left_layout.addWidget(map_search)
        left_layout.addWidget(self.map_canvas, 1)

        self.title_input = QLineEdit()
        self.title_input.setObjectName("publishTitleInput")
        self.title_input.setPlaceholderText("给这条 City Walk 起一个名字")

        self.city_combo = QComboBox()
        self.city_combo.setObjectName("publishCityCombo")
        self.city_combo.setEditable(True)
        self.city_combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        polish_combo_popup(self.city_combo)
        self.city_combo.currentIndexChanged.connect(self._city_changed)

        self.distance_label = QLabel("0.0 km")
        self.distance_label.setObjectName("publishMetricValue")
        self.duration_label = QLabel("0 h")
        self.duration_label.setObjectName("publishMetricValue")

        metrics = QGridLayout()
        metrics.setHorizontalSpacing(12)
        metrics.addWidget(self._metric_card("距离", self.distance_label), 0, 0)
        metrics.addWidget(self._metric_card("用时", self.duration_label), 0, 1)

        self.stay_slider = QSlider(Qt.Orientation.Horizontal)
        self.stay_slider.setRange(0, 480)
        self.stay_slider.setSingleStep(15)
        self.stay_slider.setPageStep(30)
        self.stay_slider.valueChanged.connect(self._update_metrics)
        self.stay_input = QSpinBox()
        self.stay_input.setObjectName("publishStayInput")
        self.stay_input.setRange(0, 480)
        self.stay_input.setSingleStep(5)
        self.stay_input.setSuffix(" min")
        self.stay_input.valueChanged.connect(self._sync_stay_controls_from_input)
        self.stay_label = QLabel("驻留时间 +0 min")
        self.stay_label.setObjectName("publishHintText")

        theme_row = QHBoxLayout()
        theme_row.setContentsMargins(0, 0, 0, 0)
        theme_row.setSpacing(8)
        self.theme_group = QButtonGroup(self)
        self.theme_group.setExclusive(True)
        self.theme_row = theme_row

        self.custom_theme = QLineEdit()
        self.custom_theme.setObjectName("publishSmallInput")
        self.custom_theme.setPlaceholderText("输入新的主题标签，审核通过后会写入主题库")
        self.custom_theme.setEnabled(False)

        self.description_input = QTextEdit()
        self.description_input.setObjectName("publishDescriptionInput")
        self.description_input.setPlaceholderText("写下这条路线的整体描述、适合谁走、为什么值得去。")
        self.description_input.setMinimumHeight(110)

        self.cover = CoverDropZone()
        self.cover.cover_changed.connect(self._set_cover)

        self.timeline = BeadTimeline()
        self.timeline.poi_removed.connect(self._remove_poi)
        self.timeline.note_changed.connect(self._set_note)
        timeline_scroll = QScrollArea()
        timeline_scroll.setObjectName("publishTimelineScroll")
        timeline_scroll.setWidgetResizable(True)
        timeline_scroll.setFrameShape(QFrame.Shape.NoFrame)
        timeline_scroll.setWidget(self.timeline)
        timeline_scroll.setMinimumHeight(150)

        preview = QPushButton("预览我的手账")
        preview.setObjectName("publishPreviewButton")
        preview.clicked.connect(self._show_preview)

        submit = QPushButton("发布")
        submit.setObjectName("publishStampButton")
        submit.clicked.connect(self._submit)

        right = QFrame()
        right.setObjectName("publishPanel")
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(14, 12, 14, 12)
        right_layout.setSpacing(10)
        right_layout.addWidget(QLabel("路线标题"))
        right_layout.addWidget(self.title_input)
        right_layout.addWidget(QLabel("路线城市"))
        right_layout.addWidget(self.city_combo)
        right_layout.addLayout(metrics)
        stay_row = QHBoxLayout()
        stay_row.setContentsMargins(0, 0, 0, 0)
        stay_row.setSpacing(10)
        stay_row.addWidget(self.stay_label, 1)
        stay_row.addWidget(self.stay_input)
        right_layout.addLayout(stay_row)
        right_layout.addWidget(self.stay_slider)
        right_layout.addWidget(QLabel("路线整体描述"))
        right_layout.addWidget(self.description_input)
        right_layout.addWidget(QLabel("主题标签"))
        right_layout.addLayout(theme_row)
        right_layout.addWidget(self.custom_theme)
        right_layout.addWidget(QLabel("路线封面"))
        right_layout.addWidget(self.cover)
        right_layout.addWidget(QLabel("街头串珠节点链"))
        right_layout.addWidget(timeline_scroll, 1)
        actions = QHBoxLayout()
        actions.addWidget(preview)
        actions.addStretch()
        actions.addWidget(submit)
        right_layout.addLayout(actions)

        right_scroll = QScrollArea()
        right_scroll.setObjectName("publishFormScroll")
        right_scroll.setWidgetResizable(True)
        right_scroll.setFrameShape(QFrame.Shape.NoFrame)
        right_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        right_scroll.setMinimumHeight(0)
        right_scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
        right_scroll.setWidget(right)

        header = QLabel("发布路线")
        header.setObjectName("publishPageTitle")
        subtitle = QLabel("一边串联地图上的地点，一边写下路线评价。发布后将进入管理员审核。")
        subtitle.setObjectName("publishHintText")
        subtitle.setWordWrap(True)

        columns = QHBoxLayout()
        columns.setContentsMargins(0, 0, 0, 0)
        columns.setSpacing(16)
        columns.addWidget(left, 1)
        columns.addWidget(right_scroll, 1)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(22, 18, 22, 22)
        content_layout.setSpacing(10)
        content_layout.addWidget(header)
        content_layout.addWidget(subtitle)
        content_layout.addLayout(columns, 1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(content)

    def refresh(self):
        self._load_cities()
        self._load_themes()
        try:
            self._reload_city_pois(keyword="")
        except Exception as exc:
            QMessageBox.warning(self, "POI 加载失败", str(exc))
            self.pois = []
        self.map_canvas.set_pois(self.pois)
        self.map_canvas.set_city_context(self._selected_city_name())
        self._loaded = True

    def ensure_loaded(self, force=False):
        if self._loaded and not force:
            return
        self.refresh()

    def _load_cities(self):
        if self.cities:
            return
        try:
            self.cities = self.city_service.list_all_cities()
        except Exception as exc:
            QMessageBox.warning(self, "城市加载失败", str(exc))
            self.cities = []

        self.city_combo.blockSignals(True)
        self.city_combo.clear()
        for city in self.cities:
            label = f"{city['city_name']} · {city['province']}"
            self.city_combo.addItem(label, city["city_id"])
        self.city_combo.blockSignals(False)
        self._init_city_search()

    def _selected_city_id(self):
        if self.city_combo.count() == 0:
            return None
        return self.city_combo.currentData()

    def _selected_city_name(self):
        index = self.city_combo.currentIndex()
        if index < 0 or index >= len(self.cities):
            return ""
        return self.cities[index]["city_name"]

    def _init_city_search(self):
        if not self.cities:
            return
        labels = [f"{city['city_name']} · {city['province']}" for city in self.cities]
        completer = QCompleter(labels, self.city_combo)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.city_combo.setCompleter(completer)
        line_edit = self.city_combo.lineEdit()
        if line_edit is not None:
            line_edit.setPlaceholderText("搜索城市")
            line_edit.editingFinished.connect(self._apply_city_search_selection)

    def _apply_city_search_selection(self):
        line_edit = self.city_combo.lineEdit()
        if line_edit is None:
            return
        entered = line_edit.text().strip().lower()
        if not entered:
            return
        for index, city in enumerate(self.cities):
            label = f"{city['city_name']} · {city['province']}"
            haystack = f"{city['city_name']} {city['province']} {label}".lower()
            if entered in haystack:
                self.city_combo.setCurrentIndex(index)
                return

    def _city_changed(self):
        try:
            self._reload_city_pois(keyword=self.map_search_input.text().strip())
        except Exception as exc:
            QMessageBox.warning(self, "POI 加载失败", str(exc))
            self.pois = []
        self.selected_pois = []
        self.notes = {}
        self.map_canvas.set_city_context(self._selected_city_name())
        self.map_canvas.set_pois(self.pois)
        self._sync_nodes()

    def activate_map(self):
        self.map_canvas.ensure_web_map_loaded()

    def _queue_poi_search(self, keyword):
        self.map_canvas.filter_pois(keyword)
        self._search_timer.start()

    def _run_poi_search(self):
        self._reload_city_pois(keyword=self.map_search_input.text().strip())
        self.map_canvas.set_pois(self.pois)
        self._sync_nodes()

    def _reload_city_pois(self, keyword=""):
        city_id = self._selected_city_id()
        cleaned_keyword = (keyword or "").strip()
        limit = PUBLISH_POI_SEARCH_LIMIT if cleaned_keyword else PUBLISH_POI_BOOTSTRAP_LIMIT
        self.pois = list(
            self.poi_service.search_pois(
                city_id=city_id,
                keyword=cleaned_keyword or None,
                limit=limit,
            ) or []
        )

    def _load_themes(self):
        try:
            self.themes = self.theme_service.list_themes()
        except Exception as exc:
            QMessageBox.warning(self, "主题加载失败", str(exc))
            self.themes = []
        self._render_theme_chips()

    def _metric_card(self, title, value_label):
        card = QFrame()
        card.setObjectName("publishMetricCard")
        label = QLabel(title)
        label.setObjectName("publishMetricLabel")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 9, 12, 9)
        layout.setSpacing(3)
        layout.addWidget(label)
        layout.addWidget(value_label)
        return card

    def _set_theme(self, theme_id):
        self.selected_theme_id = theme_id
        self.using_custom_theme = False
        self.custom_theme.setEnabled(False)
        self._sync_theme_selection()

    def _set_custom_theme(self):
        self.selected_theme_id = None
        self.using_custom_theme = True
        self.custom_theme.setEnabled(True)
        self.custom_theme.setFocus()
        self._sync_theme_selection()

    def _render_theme_chips(self):
        while self.theme_row.count():
            item = self.theme_row.takeAt(0)
            widget = item.widget()
            if widget:
                self.theme_group.removeButton(widget)
                widget.deleteLater()

        valid_theme_ids = {theme["theme_id"] for theme in self.themes}
        if self.selected_theme_id not in valid_theme_ids:
            self.selected_theme_id = self.themes[0]["theme_id"] if self.themes and not self.using_custom_theme else None

        for theme in self.themes:
            chip = ThemeChip(theme["theme_id"], theme["theme_name"])
            chip.clicked.connect(
                lambda checked=False, tid=theme["theme_id"]: self._set_theme(tid)
            )
            self.theme_group.addButton(chip)
            self.theme_row.addWidget(chip)

        custom_chip = ThemeChip("__custom__", "自定义")
        custom_chip.clicked.connect(self._set_custom_theme)
        self.theme_group.addButton(custom_chip)
        self.theme_row.addWidget(custom_chip)
        self.custom_theme_chip = custom_chip
        self.theme_row.addStretch()
        self._sync_theme_selection()

    def _sync_theme_selection(self):
        for button in self.theme_group.buttons():
            if getattr(button, "theme_id", None) == self.selected_theme_id:
                button.setChecked(True)
            elif button is getattr(self, "custom_theme_chip", None):
                button.setChecked(self.using_custom_theme)
            else:
                button.setChecked(False)

    def _set_cover(self, cover_path):
        self.cover_path = cover_path
        self.cover_file = str(PROJECT_ROOT / cover_path.lstrip("/"))

    def _add_poi(self, poi):
        poi = _normalize_mapclick_poi_name(poi)
        selected_index = self._selected_poi_index(poi)
        if selected_index >= 0:
            selected = self.selected_pois.pop(selected_index)
            self.notes.pop(selected.get("poi_id"), None)
            self._sync_nodes()
            return

        normalized_poi = self._ensure_selected_poi(poi)
        self.selected_pois.append(normalized_poi)
        self._sync_nodes()

    def _remove_poi(self, poi_id):
        self.selected_pois = [poi for poi in self.selected_pois if poi["poi_id"] != poi_id]
        self.notes.pop(poi_id, None)
        self._sync_nodes()

    def _set_note(self, poi_id, text):
        self.notes[poi_id] = text

    def _selected_poi_index(self, poi):
        target_key = self._poi_identity(poi)
        for index, item in enumerate(self.selected_pois):
            if self._poi_identity(item) == target_key:
                return index
        return -1

    def _poi_identity(self, poi):
        if poi.get("poi_id"):
            return f"poi:{poi['poi_id']}"
        if poi.get("marker_key"):
            return f"marker:{poi['marker_key']}"
        return "coord:{lat}:{lng}:{name}".format(
            lat=poi.get("latitude"),
            lng=poi.get("longitude"),
            name=(poi.get("poi_name") or "").strip(),
        )

    def _ensure_selected_poi(self, poi):
        normalized = _normalize_mapclick_poi_name(poi)
        if normalized.get("poi_id"):
            normalized["marker_key"] = normalized.get("marker_key") or f"poi:{normalized['poi_id']}"
            return normalized

        poi_id = self.poi_service.ensure_poi(self._selected_city_id(), normalized)
        normalized["poi_id"] = poi_id
        normalized["city_id"] = self._selected_city_id()
        normalized["city_name"] = normalized.get("city_name") or self._selected_city_name()
        normalized["category_name"] = normalized.get("category_name") or "用户发现"
        normalized["address"] = normalized.get("address") or normalized.get("poi_name") or "地图检索点"
        normalized["description"] = normalized.get("description") or normalized.get("poi_name") or "地图检索点"
        normalized["marker_key"] = normalized.get("marker_key") or f"poi:{poi_id}"

        if not any(existing.get("poi_id") == poi_id for existing in self.pois):
            self.pois.append(normalized)
            self.map_canvas.set_pois(self.pois)
        return normalized

    def _sync_nodes(self):
        self.map_canvas.set_selected_pois(self.selected_pois)
        self.timeline.set_pois(self.selected_pois, self.notes)
        self._update_metrics()

    def _route_distance(self):
        if len(self.selected_pois) < 2:
            return 0.0
        return sum(_haversine_km(a, b) for a, b in zip(self.selected_pois, self.selected_pois[1:]))

    def _base_duration(self):
        return int(math.ceil(self._route_distance() * WALKING_MINUTES_PER_KM))

    def _total_duration(self):
        return self._base_duration() + self._stay_minutes()

    def _stay_minutes(self):
        return int(self.stay_input.value())

    def _sync_stay_controls_from_input(self, value):
        if self.stay_slider.value() != value:
            self.stay_slider.blockSignals(True)
            self.stay_slider.setValue(min(value, self.stay_slider.maximum()))
            self.stay_slider.blockSignals(False)
        self._update_metrics()

    def _update_metrics(self):
        slider_value = self.stay_slider.value()
        if self.stay_input.value() != slider_value and self.sender() is self.stay_slider:
            self.stay_input.blockSignals(True)
            self.stay_input.setValue(slider_value)
            self.stay_input.blockSignals(False)
        distance = self._route_distance()
        self.distance_label.setText(f"{distance:.1f} km")
        self.duration_label.setText(_format_duration(self._total_duration()))
        self.stay_label.setText(f"驻留时间 +{self._stay_minutes()} min")

    def _preview_data(self):
        return {
            "title": self.title_input.text().strip(),
            "distance": self._route_distance(),
            "duration": self._total_duration(),
            "description": self.description_input.toPlainText().strip(),
            "nodes": [poi.get("poi_name", "地点") for poi in self.selected_pois],
            "cover_file": self.cover_file,
        }

    def _show_preview(self):
        RoutePreviewDialog(self._preview_data(), self).exec()

    def _submit(self):
        title = self.title_input.text().strip()
        if not title:
            QMessageBox.warning(self, "缺少路线标题", "请先给这条路线起一个名字。")
            return
        if len(self.selected_pois) < 2:
            QMessageBox.warning(self, "路线节点不足", "至少选择 2 个地点，才能串成一条路线。")
            return

        city_id = self._selected_city_id()
        if city_id is None:
            QMessageBox.warning(self, "缺少路线城市", "请先选择这条路线所属的城市。")
            return

        requested_theme_name = self.custom_theme.text().strip() if self.using_custom_theme else None
        if self.using_custom_theme and not requested_theme_name:
            QMessageBox.warning(self, "缺少自定义主题", "请输入新的主题标签名称。")
            return
        if not self.using_custom_theme and self.selected_theme_id is None:
            QMessageBox.warning(self, "缺少主题标签", "请选择一个已有主题，或切换到自定义主题。")
            return

        route_data = {
            "route_name": title,
            "theme_id": self.selected_theme_id,
            "requested_theme_name": requested_theme_name,
            "city_id": city_id,
            "description": self.description_input.toPlainText().strip(),
            "cover_image_url": self.cover_path,
            "total_distance": round(self._route_distance(), 2),
            "estimated_duration": self._total_duration(),
            "detail_description": self._detail_description(),
            "cultural_background": "这条路线由用户在地图上串联 POI 生成，发布后等待管理员审核。",
            "tips": "建议根据天气、体力和店铺营业时间灵活调整停留节奏。",
        }
        poi_items = []
        for index, poi in enumerate(self.selected_pois):
            segment = 0 if index == 0 else _haversine_km(self.selected_pois[index - 1], poi)
            poi_items.append({
                "poi_id": poi["poi_id"],
                "segment_distance": round(segment, 2),
                "estimated_time": int(math.ceil(segment * WALKING_MINUTES_PER_KM)),
                "note": self.notes.get(poi["poi_id"], ""),
            })
        try:
            route_id = self.route_service.create_route(self.current_user, route_data, poi_items)
        except Exception as exc:
            QMessageBox.critical(self, "发布失败", str(exc))
            return
        QMessageBox.information(self, "已提交审核", "路线已提交审核，管理员通过后会出现在首页。")
        self.route_submitted.emit(route_id)
        self._reset_form()

    def _detail_description(self):
        lines = []
        for poi in self.selected_pois:
            note = self.notes.get(poi["poi_id"], "").strip()
            if note:
                lines.append(f"{poi.get('poi_name')}: {note}")
        return "\n".join(lines)

    def _reset_form(self):
        self.title_input.clear()
        self.description_input.clear()
        self.custom_theme.clear()
        self.using_custom_theme = False
        if self.themes:
            self.selected_theme_id = self.themes[0]["theme_id"]
        self.custom_theme.setEnabled(False)
        self._sync_theme_selection()
        self.map_search_input.clear()
        self.stay_slider.setValue(0)
        self.stay_input.setValue(0)
        self.selected_pois = []
        self.notes = {}
        self.cover_path = None
        self.cover_file = None
        self.cover.pixmap = QPixmap()
        self.cover.cover_path = None
        self.cover.update()
        self._sync_nodes()
