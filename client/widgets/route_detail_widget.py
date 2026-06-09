from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


class RouteDetailWidget(QWidget):
    favorite_toggled = pyqtSignal()
    review_submitted = pyqtSignal(float, str)
    refresh_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.route_id = None
        self.is_collected = False
        self._build_ui()

    def _build_ui(self):
        self.title = QLabel("Select a route")
        self.title.setStyleSheet("font-size: 18px; font-weight: 700;")

        self.favorite_button = QPushButton("Favorite Route")
        self.favorite_button.clicked.connect(self.favorite_toggled.emit)
        self.favorite_button.setEnabled(False)

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh_requested.emit)
        self.refresh_button.setEnabled(False)

        action_layout = QHBoxLayout()
        action_layout.addWidget(self.favorite_button)
        action_layout.addWidget(self.refresh_button)
        action_layout.addStretch()

        self.rating_input = QDoubleSpinBox()
        self.rating_input.setRange(0, 5)
        self.rating_input.setSingleStep(0.5)
        self.rating_input.setValue(5)

        self.comment_input = QTextEdit()
        self.comment_input.setPlaceholderText("Write a short review...")
        self.comment_input.setFixedHeight(72)

        self.submit_review_button = QPushButton("Submit Review")
        self.submit_review_button.setObjectName("primaryButton")
        self.submit_review_button.clicked.connect(self._submit_review)
        self.submit_review_button.setEnabled(False)

        review_header = QHBoxLayout()
        review_header.addWidget(QLabel("Rating"))
        review_header.addWidget(self.rating_input)
        review_header.addStretch()
        review_header.addWidget(self.submit_review_button)

        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addWidget(self.title)
        layout.addLayout(action_layout)
        layout.addLayout(review_header)
        layout.addWidget(self.comment_input)
        layout.addWidget(self.detail_text, 1)

    def show_route(self, data, is_collected=False):
        route = data["route"]
        pois = data["pois"]
        reviews = data["reviews"]

        self.route_id = route["route_id"]
        self.is_collected = is_collected
        self.title.setText(route["route_name"])
        self.favorite_button.setEnabled(True)
        self.refresh_button.setEnabled(True)
        self.submit_review_button.setEnabled(True)
        self._update_favorite_button()

        poi_lines = [
            f"{poi['sequence_order']}. {poi['poi_name']} [{poi['category_name']}] "
            f"({poi['latitude']}, {poi['longitude']}) - {poi['note'] or ''}"
            for poi in pois
        ]
        review_lines = [
            f"- {review['username']}: {review['rating']} / 5\n  {review['comment'] or ''}"
            for review in reviews
        ]

        content = f"""
City: {route['city_name']}
Theme: {route['theme_name']}
Creator: {route['creator_name']}
Distance: {route['total_distance']} km
Duration: {route['estimated_duration']} min
Rating: {route['avg_rating']}    Views: {route['view_count']}    Collections: {route['collect_count']}

Description:
{route['description'] or ''}

Detail:
{route.get('detail_description') or ''}

Cultural Background:
{route.get('cultural_background') or ''}

Tips:
{route.get('tips') or ''}

POI Sequence:
{chr(10).join(poi_lines)}

Reviews:
{chr(10).join(review_lines)}
""".strip()
        self.detail_text.setPlainText(content)

    def set_collected(self, is_collected):
        self.is_collected = is_collected
        self._update_favorite_button()

    def _update_favorite_button(self):
        if self.is_collected:
            self.favorite_button.setText("Cancel Favorite")
        else:
            self.favorite_button.setText("Favorite Route")

    def _submit_review(self):
        self.review_submitted.emit(self.rating_input.value(), self.comment_input.toPlainText().strip())
