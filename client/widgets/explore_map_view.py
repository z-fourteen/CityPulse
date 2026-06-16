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
            self._show_fallback_map()

    def set_points(self, points):
        self._points = [self._normalize_point(point) for point in points or []]
        self.fallback_map.set_points(self._points)
        self.web_map.set_points(self._points)

    def set_heat_mode(self, mode):
        self._heat_mode = mode
        self.fallback_map.set_heat_mode(mode)
        self.web_map.set_points([self._normalize_point(point) for point in self._points])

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
        self.layout.setCurrentWidget(self.web_map)
        self.web_map.set_points(self._points)
        self.web_map.set_route_points(self._route_points)
        if self._selected_poi_id is not None:
            self.web_map.select_poi(self._selected_poi_id)

    def _show_fallback_map(self, _message=None):
        self.layout.setCurrentWidget(self.fallback_map)

    def _normalize_point(self, point, marker_type=None):
        normalized = dict(point)
        if marker_type:
            normalized["marker_type"] = marker_type
        elif self._heat_mode == "hidden":
            normalized["marker_type"] = "footstep"
        else:
            normalized["marker_type"] = "pulse"
        return normalized
