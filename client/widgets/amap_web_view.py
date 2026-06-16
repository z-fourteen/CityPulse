import json
from pathlib import Path

from PyQt6.QtCore import QObject, QUrl, pyqtSignal, pyqtSlot
from PyQt6.QtWidgets import QLabel, QStackedLayout, QWidget

from citywalk_backend.core.config import amap_config

try:
    from PyQt6.QtWebChannel import QWebChannel
    from PyQt6.QtWebEngineWidgets import QWebEngineView
except ImportError:
    QWebChannel = None
    QWebEngineView = None


PROJECT_ROOT = Path(__file__).resolve().parents[2]
AMAP_HTML = PROJECT_ROOT / "client" / "resources" / "map" / "amap_map.html"


class AMapBridge(QObject):
    point_selected = pyqtSignal(dict)
    map_ready = pyqtSignal()
    map_failed = pyqtSignal(str)

    @pyqtSlot(str)
    def pointSelected(self, payload):
        try:
            point = json.loads(payload)
        except json.JSONDecodeError:
            return
        self.point_selected.emit(point)

    @pyqtSlot()
    def mapReady(self):
        self.map_ready.emit()

    @pyqtSlot(str)
    def mapFailed(self, message):
        self.map_failed.emit(message)


class AMapWebView(QWidget):
    point_selected = pyqtSignal(dict)
    item_selected = pyqtSignal(dict)
    map_ready = pyqtSignal()
    map_failed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pending_points = []
        self._pending_route_points = []
        self._pending_selected_points = []
        self._pending_heat_mode = "hot"
        self._is_web_ready = False
        self.is_available = False

        self.layout = QStackedLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)

        self.fallback_label = QLabel("AMap is not configured. Local fallback map stays active.")
        self.fallback_label.setObjectName("mapFallbackLabel")
        self.fallback_label.setWordWrap(True)
        self.fallback_label.setStyleSheet(
            "background: #E7DBC2; color: #665D52; padding: 18px; border-radius: 12px;"
        )
        self.layout.addWidget(self.fallback_label)

        self.web_view = None
        self.bridge = None
        self.channel = None
        if self._can_use_web_map():
            self.is_available = True
            self._build_web_view()

    def set_points(self, points):
        self._pending_points = list(points or [])
        self._run_js("setPoints", self._pending_points)

    def set_route_points(self, route_points):
        self._pending_route_points = list(route_points or [])
        self._run_js("setRoutePoints", self._pending_route_points)

    def set_selected_points(self, points):
        self._pending_selected_points = list(points or [])
        self._run_js("setSelectedPoints", self._pending_selected_points)

    def set_heat_mode(self, mode):
        self._pending_heat_mode = mode or "hot"
        self._run_js("setHeatMode", self._pending_heat_mode)

    def select_poi(self, poi_id):
        self._run_js("selectPoi", poi_id)

    def zoom_in(self):
        self._run_js("zoomIn")

    def zoom_out(self):
        self._run_js("zoomOut")

    def reset_view(self):
        self._run_js("resetView")

    def _can_use_web_map(self):
        return (
            QWebEngineView is not None
            and QWebChannel is not None
            and AMAP_HTML.exists()
            and amap_config.is_configured
        )

    def _build_web_view(self):
        self.web_view = QWebEngineView(self)
        self.bridge = AMapBridge(self)
        self.bridge.point_selected.connect(self.point_selected.emit)
        self.bridge.point_selected.connect(self.item_selected.emit)
        self.bridge.map_ready.connect(self._on_map_ready)
        self.bridge.map_failed.connect(self._on_map_failed)

        self.channel = QWebChannel(self.web_view.page())
        self.channel.registerObject("citypulseBridge", self.bridge)
        self.web_view.page().setWebChannel(self.channel)

        self.layout.addWidget(self.web_view)
        self.layout.setCurrentWidget(self.web_view)
        self._load_html()

    def _load_html(self):
        html = AMAP_HTML.read_text(encoding="utf-8")
        html = html.replace(
            "__CITYPULSE_AMAP_SETTINGS__",
            json.dumps(
                {
                    "webKey": amap_config.web_key,
                    "securityJsCode": amap_config.security_js_code,
                    "serviceHost": amap_config.service_host,
                    "mapStyle": amap_config.map_style,
                },
                ensure_ascii=False,
            ),
        )
        self.web_view.loadFinished.connect(self._on_load_finished)
        self.web_view.setHtml(html, QUrl.fromLocalFile(str(AMAP_HTML.parent) + "/"))

    def _on_load_finished(self, ok):
        if not ok:
            self._is_web_ready = False
            self.layout.setCurrentWidget(self.fallback_label)
            self.map_failed.emit("AMap HTML failed to load")
            return

    def _on_map_ready(self):
        self._is_web_ready = True
        self.set_heat_mode(self._pending_heat_mode)
        self.set_points(self._pending_points)
        self.set_selected_points(self._pending_selected_points)
        self.set_route_points(self._pending_route_points)
        self.map_ready.emit()

    def _on_map_failed(self, message):
        self._is_web_ready = False
        self.layout.setCurrentWidget(self.fallback_label)
        self.map_failed.emit(message)

    def _run_js(self, function_name, payload=None):
        if not self._is_web_ready or self.web_view is None:
            return
        if payload is None:
            script = f"window.citypulseMap && window.citypulseMap.{function_name}();"
        else:
            script = (
                "window.citypulseMap && "
                f"window.citypulseMap.{function_name}("
                f"{json.dumps(payload, ensure_ascii=False)});"
            )
        self.web_view.page().runJavaScript(script)
