from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from citywalk_backend.services.route_service import RouteService

from client.widgets.route_detail_widget import RouteDetailWidget


class RouteListWidget(QWidget):
    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self.route_service = RouteService()
        self.routes = []
        self._build_ui()
        self.load_routes()

    def _build_ui(self):
        header = QLabel("Route Browser")
        header.setStyleSheet("font-size: 22px; font-weight: 700;")

        self.sort_combo = QComboBox()
        self.sort_combo.addItem("Hot", "hot")
        self.sort_combo.addItem("Latest", "latest")
        self.sort_combo.addItem("Rating", "rating")

        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.load_routes)

        controls = QHBoxLayout()
        controls.addWidget(QLabel("Sort by"))
        controls.addWidget(self.sort_combo)
        controls.addStretch()
        controls.addWidget(refresh_button)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels([
            "ID",
            "Route",
            "City",
            "Theme",
            "Rating",
            "Collections",
            "Popularity",
        ])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self._show_selected_route)
        self.table.horizontalHeader().setStretchLastSection(True)

        self.detail = RouteDetailWidget()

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
            self.routes = self.route_service.list_routes(sort_by=sort_by)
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
        try:
            data = self.route_service.get_route_detail(
                route_id,
                user_id=self.current_user["user_id"],
                ip_address="127.0.0.1",
                record_view=True,
            )
            self.detail.show_route(data)
        except Exception as exc:
            QMessageBox.critical(self, "Load detail failed", str(exc))
