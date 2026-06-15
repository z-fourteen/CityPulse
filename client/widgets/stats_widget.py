from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from citywalk_backend.services.stats_service import StatsService
from client.widgets.themed_message_box import ThemedMessageBox as QMessageBox


class StatsWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.stats_service = StatsService()
        self._build_ui()
        self.load_stats()

    def _build_ui(self):
        header = QLabel("Hot Stats")
        header.setStyleSheet("font-size: 22px; font-weight: 700;")

        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.load_stats)

        top_bar = QHBoxLayout()
        top_bar.addWidget(header)
        top_bar.addStretch()
        top_bar.addWidget(refresh_button)

        self.route_table = QTableWidget(0, 6)
        self.route_table.setHorizontalHeaderLabels([
            "Route",
            "Views",
            "Collections",
            "Rating",
            "Popularity",
            "ID",
        ])
        self.route_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.route_table.horizontalHeader().setStretchLastSection(True)

        self.poi_table = QTableWidget(0, 5)
        self.poi_table.setHorizontalHeaderLabels([
            "POI",
            "Routes",
            "Published Routes",
            "Visits",
            "ID",
        ])
        self.poi_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.poi_table.horizontalHeader().setStretchLastSection(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)
        layout.addLayout(top_bar)
        layout.addWidget(QLabel("Top Routes"))
        layout.addWidget(self.route_table)
        layout.addWidget(QLabel("Top POIs"))
        layout.addWidget(self.poi_table)

    def load_stats(self):
        try:
            top_routes = self.stats_service.get_top_routes(10)
            top_pois = self.stats_service.get_top_pois(10)
        except Exception as exc:
            QMessageBox.critical(self, "Load stats failed", str(exc))
            return

        self.route_table.setRowCount(len(top_routes))
        for row, route in enumerate(top_routes):
            values = [
                route["route_name"],
                route["view_count"],
                route["collect_count"],
                route["avg_rating"],
                route["popularity_score"],
                route["route_id"],
            ]
            for col, value in enumerate(values):
                self.route_table.setItem(row, col, QTableWidgetItem(str(value)))

        self.poi_table.setRowCount(len(top_pois))
        for row, poi in enumerate(top_pois):
            values = [
                poi["poi_name"],
                poi["route_count"],
                poi["published_route_count"],
                poi["visit_count"],
                poi["poi_id"],
            ]
            for col, value in enumerate(values):
                self.poi_table.setItem(row, col, QTableWidgetItem(str(value)))

        self.route_table.resizeColumnsToContents()
        self.poi_table.resizeColumnsToContents()
