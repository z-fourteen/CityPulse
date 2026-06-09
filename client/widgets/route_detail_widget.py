from PyQt6.QtWidgets import QLabel, QTextEdit, QVBoxLayout, QWidget


class RouteDetailWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        self.title = QLabel("Select a route")
        self.title.setStyleSheet("font-size: 18px; font-weight: 700;")

        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addWidget(self.title)
        layout.addWidget(self.detail_text, 1)

    def show_route(self, data):
        route = data["route"]
        pois = data["pois"]
        reviews = data["reviews"]

        self.title.setText(route["route_name"])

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
