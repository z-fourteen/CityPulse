import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from PyQt6.QtCore import QObject, QTimer, QUrl, pyqtSignal, pyqtSlot
from PyQt6.QtWidgets import QLabel, QStackedLayout, QWidget

from citywalk_backend.core.config import amap_config

try:
    from PyQt6.QtWebChannel import QWebChannel
    from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
    from PyQt6.QtWebEngineWidgets import QWebEngineView
except ImportError:
    QWebChannel = None
    QWebEnginePage = None
    QWebEngineSettings = None
    QWebEngineView = None


PROJECT_ROOT = Path(__file__).resolve().parents[2]
AMAP_HTML = PROJECT_ROOT / "client" / "resources" / "map" / "amap_map.html"
_AMAP_HTML_TEMPLATE = None
_WEB_ENGINE_WARMUP_VIEW = None


def _json_default(value):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return str(value)


def _load_amap_html_template():
    global _AMAP_HTML_TEMPLATE
    if _AMAP_HTML_TEMPLATE is None:
        _AMAP_HTML_TEMPLATE = AMAP_HTML.read_text(encoding="utf-8")
    return _AMAP_HTML_TEMPLATE


def warm_up_web_engine(parent=None):
    global _WEB_ENGINE_WARMUP_VIEW
    if QWebEngineView is None or _WEB_ENGINE_WARMUP_VIEW is not None:
        return _WEB_ENGINE_WARMUP_VIEW is not None

    view = QWebEngineView(parent)
    view.resize(1, 1)
    view.hide()
    view.setHtml("<!doctype html><html><body></body></html>")
    _WEB_ENGINE_WARMUP_VIEW = view
    return True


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


class DiagnosticWebEnginePage(QWebEnginePage if QWebEnginePage is not None else QObject):
    console_message = pyqtSignal(str)

    def javaScriptConsoleMessage(self, level, message, line_number, source_id):
        self.console_message.emit(f"{source_id}:{line_number}: {message}")
        super().javaScriptConsoleMessage(level, message, line_number, source_id)


class AMapWebView(QWidget):
    point_selected = pyqtSignal(dict)
    item_selected = pyqtSignal(dict)
    map_ready = pyqtSignal()
    map_failed = pyqtSignal(str)

    def __init__(self, parent=None, lazy_load=True):
        super().__init__(parent)
        self._pending_points = []
        self._pending_route_points = []
        self._pending_selected_points = []
        self._pending_selected_marker = None
        self._pending_heat_mode = "hot"
        self._pending_search_keyword = ""
        self._pending_search_city = ""
        self._is_web_ready = False
        self._is_initialized = False
        self.is_available = False
        self.last_error = ""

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
        can_use, reason = self._web_map_availability()
        self.last_error = "" if can_use else reason
        self.fallback_label.setText(self._fallback_text(self.last_error))
        if can_use:
            self.is_available = True
            if lazy_load:
                QTimer.singleShot(0, self.ensure_loaded)
            else:
                self.ensure_loaded()

    def set_points(self, points):
        self._pending_points = list(points or [])
        self._run_js("setPoints", self._pending_points)

    def set_route_points(self, route_points):
        self._pending_route_points = list(route_points or [])
        self._run_js("setRoutePoints", self._pending_route_points)

    def set_selected_points(self, points):
        self._pending_selected_points = list(points or [])
        self._run_js("setSelectedPoints", self._pending_selected_points)

    def search_places(self, keyword, city_name=""):
        self._pending_search_keyword = keyword or ""
        self._pending_search_city = city_name or ""
        self._run_js("searchPlaces", {"keyword": self._pending_search_keyword, "city_name": self._pending_search_city})

    def set_heat_mode(self, mode):
        self._pending_heat_mode = mode or "hot"
        self._run_js("setHeatMode", self._pending_heat_mode)

    def select_poi(self, poi_id):
        self._pending_selected_marker = poi_id
        self._run_js("selectPoi", poi_id)

    def zoom_in(self):
        self._run_js("zoomIn")

    def zoom_out(self):
        self._run_js("zoomOut")

    def reset_view(self):
        self._run_js("resetView")

    def fit_view(self):
        self._run_js("fitView")

    def ensure_loaded(self):
        if not self.is_available or self._is_initialized:
            return
        self._is_initialized = True
        self._build_web_view()

    def is_loaded(self):
        return self._is_initialized

    def _can_use_web_map(self):
        return self._web_map_availability()[0]

    def _web_map_availability(self):
        if QWebEngineView is None:
            return False, "PyQt6-WebEngine is not installed or cannot be imported."
        if QWebChannel is None:
            return False, "PyQt6 QtWebChannel is not installed or cannot be imported."
        if not AMAP_HTML.exists():
            return False, f"AMap HTML file is missing: {AMAP_HTML}"
        if not amap_config.is_configured:
            return False, "AMAP_WEB_KEY is empty in backend/.env."
        return True, ""

    def _fallback_text(self, reason):
        if reason:
            return f"AMap is unavailable. Local fallback map stays active.\n\nReason: {reason}"
        return "AMap is not ready yet. Local fallback map stays active."

    def _build_web_view(self):
        self.web_view = QWebEngineView(self)
        if QWebEnginePage is not None:
            page = DiagnosticWebEnginePage(self.web_view)
            page.console_message.connect(self._on_console_message)
            self.web_view.setPage(page)
        if QWebEngineSettings is not None:
            settings = self.web_view.page().settings()
            settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
            settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
            settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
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
        html = _load_amap_html_template()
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
            self._fail("AMap HTML failed to load")
            return

    def _on_map_ready(self):
        self._is_web_ready = True
        self._sync_state()
        self.map_ready.emit()

    def _on_map_failed(self, message):
        self._fail(message)

    def _on_console_message(self, message):
        if "AMap" in message or "webapi.amap.com" in message or "Invalid" in message or "Error" in message:
            self.last_error = f"JavaScript console: {message}"
            self.fallback_label.setText(self._fallback_text(self.last_error))

    def _fail(self, message):
        self._is_web_ready = False
        self.last_error = str(message or "AMap failed to load")
        self.fallback_label.setText(self._fallback_text(self.last_error))
        self.layout.setCurrentWidget(self.fallback_label)
        self.map_failed.emit(self.last_error)

    def _run_js(self, function_name, payload=None):
        if not self._is_web_ready or self.web_view is None:
            return
        if payload is None:
            script = f"window.citypulseMap && window.citypulseMap.{function_name}();"
        else:
            script = (
                "window.citypulseMap && "
                f"window.citypulseMap.{function_name}("
                f"{json.dumps(payload, ensure_ascii=False, default=_json_default)});"
            )
        self.web_view.page().runJavaScript(script)

    def _sync_state(self):
        payload = {
            "heatMode": self._pending_heat_mode,
            "points": self._pending_points,
            "routePoints": self._pending_route_points,
            "selectedPoints": self._pending_selected_points,
            "search": {
                "keyword": self._pending_search_keyword,
                "city_name": self._pending_search_city,
            },
            "selectedMarkerKey": self._pending_selected_marker,
        }
        self._run_js("syncState", payload)
