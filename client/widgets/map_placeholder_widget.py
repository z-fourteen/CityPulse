from PyQt6.QtWidgets import QFrame, QLabel, QVBoxLayout


class MapPlaceholderWidget(QFrame):
    """Temporary map surface with the same public API planned for QWebEngineView."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("mapPlaceholder")
        self.route = None
        self.pois = []
        self._build_ui()

    def _build_ui(self):
        self.title = QLabel("路线地图接口")
        self.title.setObjectName("mapTitle")

        self.summary = QLabel("选择路线后，这里将展示 POI 标记和步行路径。")
        self.summary.setObjectName("mapSummary")
        self.summary.setWordWrap(True)

        self.poi_text = QLabel("地图组件预留：之后可替换为 QWebEngineView + Leaflet。")
        self.poi_text.setObjectName("mapPoiText")
        self.poi_text.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(8)
        layout.addWidget(self.title)
        layout.addWidget(self.summary)
        layout.addStretch()
        layout.addWidget(self.poi_text)

    def set_route(self, route, pois):
        self.route = route
        self.pois = pois

        if not route:
            self.summary.setText("选择路线后，这里将展示 POI 标记和步行路径。")
            self.poi_text.setText("地图组件预留：之后可替换为 QWebEngineView + Leaflet。")
            return

        route_name = route.get("route_name", "未命名路线")
        city_name = route.get("city_name", "未知城市")
        self.summary.setText(f"{city_name} · {route_name}")

        if not pois:
            self.poi_text.setText("这条路线暂时没有 POI 坐标。")
            return

        poi_lines = [
            f"{poi['sequence_order']}. {poi['poi_name']} ({poi['latitude']}, {poi['longitude']})"
            for poi in pois[:5]
        ]
        more_text = "" if len(pois) <= 5 else f"\n... 还有 {len(pois) - 5} 个地点"
        self.poi_text.setText("\n".join(poi_lines) + more_text)

    def highlight_poi(self, poi_id):
        for poi in self.pois:
            if poi.get("poi_id") == poi_id:
                self.poi_text.setText(
                    f"已选中：{poi['poi_name']}\n"
                    f"坐标：{poi['latitude']}, {poi['longitude']}\n"
                    f"后续地图接入时将在这里高亮 marker。"
                )
                return
