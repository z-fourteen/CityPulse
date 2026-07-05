from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QStackedLayout, QWidget

from client.widgets.amap_web_view import AMapWebView
from client.widgets.explore_map_canvas import ExploreMapCanvas


class ExploreMapView(QWidget):
    point_selected = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._points = []
        self._route_points = []
        self._heat_mode = "hot"
        self._selected_poi_id = None

        self.layout = QStackedLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)

        self.fallback_map = ExploreMapCanvas(self)
        self.web_map = AMapWebView(self)

        self.layout.addWidget(self.fallback_map)
        self.layout.addWidget(self.web_map)
        self.layout.setCurrentWidget(self.fallback_map)

        self.fallback_map.point_selected.connect(self.point_selected.emit)
        self.web_map.point_selected.connect(self.point_selected.emit)
        self.web_map.map_ready.connect(self._show_web_map)
        self.web_map.map_failed.connect(self._show_fallback_map)
        if not self.web_map.is_available:
            self._show_fallback_map(self.web_map.last_error)

    def ensure_web_map_loaded(self):
        self.web_map.ensure_loaded()

    def set_points(self, points):
        self._points = [self._normalize_point(point) for point in points or []]
        self.fallback_map.set_points(self._points)
        self.web_map.set_points(self._points)

    def set_heat_mode(self, mode):
        self._heat_mode = mode
        self._points = [self._normalize_point(point) for point in self._points]
        self.fallback_map.set_heat_mode(mode)
        self.web_map.set_heat_mode(mode)

    def set_route_points(self, route_points):
        self._route_points = [self._normalize_point(point, marker_type="footstep") for point in route_points or []]
        self.fallback_map.set_route_points(self._route_points)
        self.web_map.set_route_points(self._route_points)

    def select_poi(self, poi_id):
        self._selected_poi_id = poi_id
        self.fallback_map.select_poi(poi_id)
        self.web_map.select_poi(poi_id)

    def zoom_in(self):
        self.layout.currentWidget().zoom_in()

    def zoom_out(self):
        self.layout.currentWidget().zoom_out()

    def reset_view(self):
        self.layout.currentWidget().reset_view()

    def _show_web_map(self):
        self.fallback_map.set_fallback_reason("")
        self.layout.setCurrentWidget(self.web_map)

    def _show_fallback_map(self, message=None):
        self.fallback_map.set_fallback_reason(message)
        self.layout.setCurrentWidget(self.fallback_map)

    def _normalize_point(self, point, marker_type=None):
        normalized = dict(point)
        heat = self._safe_int(normalized.get("heat_percent"), default=0)
        route_count = self._safe_int(normalized.get("route_count"), default=0)
        if marker_type:
            normalized["marker_type"] = marker_type
        elif self._heat_mode == "hidden":
            normalized["marker_type"] = "footstep"
        else:
            normalized["marker_type"] = "pulse"
        normalized["heat_percent"] = heat
        normalized["route_count"] = route_count
        normalized["marker_key"] = normalized.get("marker_key") or self._marker_key(normalized)
        normalized["marker_size"] = self._marker_size(heat, route_count)
        normalized["marker_level"] = self._marker_level(heat)
        normalized["marker_label"] = (
            normalized.get("display_name")
            or normalized.get("poi_name")
            or "City corner"
        )
        return normalized

    def _safe_int(self, value, default=0):
        try:
            return int(value)
        except (TypeError, ValueError):
            return default

    def _marker_key(self, point):
        if point.get("poi_id") is not None:
            return f"poi:{point['poi_id']}"
        return (
            f"point:{point.get('poi_name') or point.get('display_name') or 'corner'}:"
            f"{point.get('latitude')}:{point.get('longitude')}"
        )

    def _marker_size(self, heat, route_count):
        if self._heat_mode == "hidden":
            return 12 + max(0, min(3, 4 - route_count))
        return 13 + min(10, max(0, heat) // 10)

    def _marker_level(self, heat):
        if heat >= 78:
            return "high"
        if heat >= 42:
            return "medium"
        return "low"
