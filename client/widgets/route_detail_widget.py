from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from client.widgets.map_placeholder_widget import MapPlaceholderWidget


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
        self.title = QLabel("选择一条路线")
        self.title.setObjectName("detailTitle")

        self.meta = QLabel("从左侧路线列表开始探索。")
        self.meta.setObjectName("pageSubtitle")
        self.meta.setWordWrap(True)

        self.favorite_button = QPushButton("收藏这条路线")
        self.favorite_button.clicked.connect(self.favorite_toggled.emit)
        self.favorite_button.setEnabled(False)

        self.refresh_button = QPushButton("刷新")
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
        self.comment_input.setPlaceholderText("写下这段城市漫游给你的感受...")
        self.comment_input.setFixedHeight(72)

        self.submit_review_button = QPushButton("写下感受")
        self.submit_review_button.setObjectName("primaryButton")
        self.submit_review_button.clicked.connect(self._submit_review)
        self.submit_review_button.setEnabled(False)

        review_header = QHBoxLayout()
        review_header.addWidget(QLabel("评分"))
        review_header.addWidget(self.rating_input)
        review_header.addStretch()
        review_header.addWidget(self.submit_review_button)

        self.map_widget = MapPlaceholderWidget()

        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)

        self.story_panel = QFrame()
        self.story_panel.setObjectName("softPanel")
        story_layout = QVBoxLayout(self.story_panel)
        story_layout.setContentsMargins(12, 12, 12, 12)
        story_layout.addWidget(self.detail_text)

        content_splitter = QSplitter(Qt.Orientation.Horizontal)
        content_splitter.addWidget(self.map_widget)
        content_splitter.addWidget(self.story_panel)
        content_splitter.setSizes([300, 420])

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addWidget(self.title)
        layout.addWidget(self.meta)
        layout.addLayout(action_layout)
        layout.addWidget(content_splitter, 1)
        layout.addLayout(review_header)
        layout.addWidget(self.comment_input)

    def show_route(self, data, is_collected=False):
        route = data["route"]
        pois = data["pois"]
        reviews = data["reviews"]

        self.route_id = route["route_id"]
        self.is_collected = is_collected
        self.title.setText(route["route_name"])
        self.meta.setText(
            f"{route['city_name']} · {route['theme_name']} · "
            f"{route['total_distance']} km · {route['estimated_duration']} min · "
            f"{route['avg_rating']} 分"
        )
        self.favorite_button.setEnabled(True)
        self.refresh_button.setEnabled(True)
        self.submit_review_button.setEnabled(True)
        self._update_favorite_button()
        self.map_widget.set_route(route, pois)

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
城市：{route['city_name']}
主题：{route['theme_name']}
创建者：{route['creator_name']}
距离：{route['total_distance']} km
预计耗时：{route['estimated_duration']} min
评分：{route['avg_rating']}    浏览：{route['view_count']}    收藏：{route['collect_count']}

路线简介：
{route['description'] or ''}

路线故事：
{route.get('detail_description') or ''}

文化背景：
{route.get('cultural_background') or ''}

漫游提示：
{route.get('tips') or ''}

脚步顺序：
{chr(10).join(poi_lines)}

大家的感受：
{chr(10).join(review_lines)}
""".strip()
        self.detail_text.setPlainText(content)

    def set_collected(self, is_collected):
        self.is_collected = is_collected
        self._update_favorite_button()

    def _update_favorite_button(self):
        if self.is_collected:
            self.favorite_button.setText("取消收藏")
        else:
            self.favorite_button.setText("收藏这条路线")

    def _submit_review(self):
        self.review_submitted.emit(self.rating_input.value(), self.comment_input.toPlainText().strip())
