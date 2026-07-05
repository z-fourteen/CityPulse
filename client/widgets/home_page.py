from pathlib import Path

from PyQt6.QtCore import (
    QEasingCurve,
    QPointF,
    QRectF,
    QSize,
    QTimer,
    Qt,
    QVariantAnimation,
    pyqtSignal,
)
from PyQt6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PyQt6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)

from client.api import get_api_client, unwrap_data
from client.filter_presets import DISTANCE_FILTERS, DURATION_FILTERS
from client.widgets.menu_utils import polish_menu_popup
from client.widgets.themed_message_box import ThemedMessageBox as QMessageBox

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ROUTE_CARD_ESTIMATED_HEIGHT = 484
ROUTE_CARD_OVERSCAN = 3
ROUTE_COVER_TARGET_HEIGHT = 264
ROUTE_COVER_TARGET_WIDTH = 640
ROUTE_CARD_MAX_WIDTH = 760


def _asset_path(raw_path):
    if not raw_path:
        return None
    cleaned = str(raw_path).replace("\\", "/").lstrip("/")
    candidate = PROJECT_ROOT / cleaned
    return candidate if candidate.exists() else None


def _apply_route_tag_style(label, tag_text):
    variant = "featured" if tag_text == "本周主推" else "default"
    if label.property("variant") == variant:
        return
    label.setProperty("variant", variant)
    style = label.style()
    if style is not None:
        style.unpolish(label)
        style.polish(label)
    label.update()


class PaperCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.texture = QPixmap(
            str(PROJECT_ROOT / "client" / "resources" / "auth" / "paper_texture.png")
        )
        self.setObjectName("homePaperCanvas")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#E7DBC2"))

        if not self.texture.isNull():
            painter.setOpacity(0.32)
            painter.drawTiledPixmap(self.rect(), self.texture)
            painter.setOpacity(1)

        pen = QPen(QColor(255, 255, 255, 34), 1)
        painter.setPen(pen)
        for y in range(22, self.height(), 34):
            painter.drawLine(0, y, self.width(), y)

        super().paintEvent(event)


class FilterChip(QToolButton):
    changed = pyqtSignal(str, object)

    def __init__(self, title, options, parent=None):
        super().__init__(parent)
        self.title = title
        self.value = None
        self.setObjectName("homeFilterChip")
        self.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        menu = QMenu(self)
        menu.setObjectName("homeFilterMenu")
        polish_menu_popup(menu)
        clear_action = menu.addAction(f"全部{title}")
        clear_action.triggered.connect(lambda: self._select(None, None))
        menu.addSeparator()
        for label, data in options:
            action = menu.addAction(label)
            action.triggered.connect(
                lambda checked=False, label=label, data=data: self._select(label, data)
            )
        self.setMenu(menu)
        self._update_text()

    def _select(self, label, value):
        self.value = value
        self._selected_label = label
        self._update_text()
        self.changed.emit(self.title, self.value)

    def _update_text(self):
        suffix = getattr(self, "_selected_label", None)
        self.setText(f"{self.title} · {suffix}  ▾" if suffix else f"{self.title}  ▾")


def _city_names(cities):
    return [
        city["city_name"] if isinstance(city, dict) else str(city) for city in cities
    ]


def _group_cities_by_initial(cities):
    grouped = {}
    for city in cities:
        if isinstance(city, dict):
            name = city.get("city_name")
            initial = city.get("pinyin_initial") or "#"
        else:
            name = str(city)
            initial = "#"
        if name:
            grouped.setdefault(str(initial).upper(), []).append(name)
    return {key: sorted(values) for key, values in sorted(grouped.items())}


class CityPickerPanel(QWidget):
    city_selected = pyqtSignal(object)

    def __init__(self, common_cities, hot_cities, all_cities, parent=None):
        super().__init__(parent)
        self.setObjectName("homeCityPickerPanel")
        self.setMinimumWidth(520)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(12)

        self._add_section(
            layout, "常用城市", _city_names(common_cities), empty_text="暂无"
        )
        self._add_section(
            layout, "热门城市", _city_names(hot_cities), empty_text="暂无"
        )
        self._add_all_cities(layout, all_cities)

    def _add_section(self, parent_layout, title, cities, empty_text=None):
        title_label = QLabel(title)
        title_label.setObjectName("homeCitySectionTitle")
        parent_layout.addWidget(title_label)

        row = QWidget()
        row_layout = QHBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(7)

        if cities:
            for city in cities:
                row_layout.addWidget(self._city_button(city))
            row_layout.addStretch()
        else:
            empty = QLabel(empty_text or "暂无")
            empty.setObjectName("homeCityEmpty")
            row_layout.addWidget(empty)
            row_layout.addStretch()
        parent_layout.addWidget(row)

    def _add_all_cities(self, parent_layout, all_cities):
        title_label = QLabel("所有城市")
        title_label.setObjectName("homeCitySectionTitle")
        parent_layout.addWidget(title_label)

        scroll = QScrollArea()
        scroll.setObjectName("homeCityScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setFixedHeight(210)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(8)

        grouped_cities = _group_cities_by_initial(all_cities)
        if not grouped_cities:
            empty = QLabel("暂无")
            empty.setObjectName("homeCityEmpty")
            content_layout.addWidget(empty)

        for letter, cities in grouped_cities.items():
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(7)

            letter_label = QLabel(letter)
            letter_label.setObjectName("homeCityLetter")
            letter_label.setFixedWidth(22)
            row_layout.addWidget(letter_label)

            for city in cities:
                row_layout.addWidget(self._city_button(city))
            row_layout.addStretch()
            content_layout.addWidget(row)

        scroll.setWidget(content)
        parent_layout.addWidget(scroll)

    def _city_button(self, city):
        button = QPushButton(city)
        button.setObjectName("homeCityButton")
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.clicked.connect(lambda: self.city_selected.emit(city))
        return button


class CityFilterChip(QToolButton):
    changed = pyqtSignal(str, object)

    def __init__(self, common_cities, hot_cities, all_cities, parent=None):
        super().__init__(parent)
        self.title = "城市"
        self.value = None
        self._selected_label = None
        self.setObjectName("homeFilterChip")
        self.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self.menu = QMenu(self)
        self.menu.setObjectName("homeFilterMenu")
        polish_menu_popup(self.menu)

        clear_action = self.menu.addAction("全部城市")
        clear_action.triggered.connect(lambda: self._select(None))
        self.menu.addSeparator()

        panel = CityPickerPanel(common_cities, hot_cities, all_cities)
        panel.city_selected.connect(self._select)
        action = QWidgetAction(self.menu)
        action.setDefaultWidget(panel)
        self.menu.addAction(action)
        self.setMenu(self.menu)
        self._update_text()

    def _select(self, city):
        self.value = city
        self._selected_label = city
        self._update_text()
        self.menu.hide()
        self.changed.emit(self.title, self.value)

    def _update_text(self):
        self.setText(
            f"{self.title} · {self._selected_label}  ▾"
            if self._selected_label
            else f"{self.title}  ▾"
        )


class SearchPanel(QFrame):
    search_changed = pyqtSignal(str)
    filter_changed = pyqtSignal(str, object)

    def __init__(
        self,
        common_cities=None,
        hot_cities=None,
        all_cities=None,
        themes=None,
        parent=None,
    ):
        super().__init__(parent)
        self.setObjectName("homeSearchPanel")
        self.common_cities = list(common_cities or [])
        self.hot_cities = list(hot_cities or [])
        self.all_cities = list(all_cities or [])
        self.themes = list(themes or [])

        icon = QLabel("⌕")
        icon.setObjectName("homeSearchIcon")
        icon.setFixedWidth(30)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.search_input = QLineEdit()
        self.search_input.setObjectName("homeSearchInput")
        self.search_input.setPlaceholderText("搜索城市、主题、感兴趣的地点...")
        self.search_input.textChanged.connect(self.search_changed.emit)

        search_box = QFrame()
        search_box.setObjectName("homeSearchBox")
        search_layout = QHBoxLayout(search_box)
        search_layout.setContentsMargins(18, 0, 18, 0)
        search_layout.setSpacing(8)
        search_layout.addWidget(icon)
        search_layout.addWidget(self.search_input)

        chip_row = QWidget()
        chip_row.setObjectName("homeChipRow")
        self.chip_layout = QHBoxLayout(chip_row)
        self.chip_layout.setContentsMargins(0, 0, 0, 0)
        self.chip_layout.setSpacing(10)

        scroll = QScrollArea()
        scroll.setObjectName("homeChipScroll")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setFixedHeight(48)
        scroll.setWidget(chip_row)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        layout.addWidget(search_box)
        layout.addWidget(scroll)
        self._rebuild_chips()

    def update_options(self, common_cities=None, hot_cities=None, all_cities=None, themes=None):
        self.common_cities = list(common_cities or [])
        self.hot_cities = list(hot_cities or [])
        self.all_cities = list(all_cities or [])
        self.themes = list(themes or [])
        self._rebuild_chips()

    def _rebuild_chips(self):
        while self.chip_layout.count():
            item = self.chip_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        chips = [
            CityFilterChip(self.common_cities, self.hot_cities, self.all_cities),
            FilterChip(
                "距离",
                [
                    (label, key)
                    for label, key, _min_value, _max_value in DISTANCE_FILTERS
                ],
            ),
            FilterChip(
                "耗时",
                [
                    (label, key)
                    for label, key, _min_value, _max_value in DURATION_FILTERS
                ],
            ),
            FilterChip(
                "主题",
                [
                    (theme["theme_name"], theme["theme_name"])
                    for theme in self.themes
                    if theme.get("theme_name")
                ],
            ),
        ]
        for chip in chips:
            chip.changed.connect(self.filter_changed.emit)
            self.chip_layout.addWidget(chip)
        self.chip_layout.addStretch()


class RouteCover(QWidget):
    _pixmap_cache = {}

    def __init__(self, route, parent=None):
        super().__init__(parent)
        self.route = {}
        self.pixmap = QPixmap()
        self._scaled_pixmap = None
        self._scaled_key = None
        self.setMinimumHeight(ROUTE_COVER_TARGET_HEIGHT)
        self.setMaximumHeight(ROUTE_COVER_TARGET_HEIGHT)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.set_route(route)

    def set_route(self, route):
        self.route = dict(route or {})
        self.pixmap = QPixmap()
        self._scaled_pixmap = None
        self._scaled_key = None
        image_path = _asset_path(self.route.get("cover_image_url"))
        if image_path:
            cache_key = str(image_path)
            cached = self._pixmap_cache.get(cache_key)
            if cached is None:
                source = QPixmap(str(image_path))
                cached = (
                    source.scaled(
                        QSize(ROUTE_COVER_TARGET_WIDTH, ROUTE_COVER_TARGET_HEIGHT),
                        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                    if not source.isNull()
                    else QPixmap()
                )
                self._pixmap_cache[cache_key] = cached
            self.pixmap = cached
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect())
        path = QPainterPath()
        path.addRoundedRect(rect, 8, 8)
        painter.setClipPath(path)

        if not self.pixmap.isNull():
            scaled = self._scaled_for_size()
            painter.drawPixmap(
                (self.width() - scaled.width()) // 2,
                (self.height() - scaled.height()) // 2,
                scaled,
            )
        else:
            gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
            gradient.setColorAt(0, QColor("#c8b48d"))
            gradient.setColorAt(0.48, QColor("#c99b61"))
            gradient.setColorAt(1, QColor("#944717"))
            painter.fillRect(rect, gradient)

            painter.setPen(QPen(QColor(255, 250, 240, 72), 1))
            for y in (44, 78, 118):
                painter.drawLine(QPointF(18, y), QPointF(self.width() - 22, y + 18))

            painter.setBrush(QColor(245, 236, 219, 170))
            painter.setPen(Qt.PenStyle.NoPen)
            for i, x in enumerate((32, 92, 156, 224, 292)):
                top = 52 + (i % 2) * 20
                painter.drawRoundedRect(QRectF(x, top, 38, 88), 3, 3)

        painter.setClipping(False)
        shade = QLinearGradient(rect.bottomLeft(), rect.topLeft())
        shade.setColorAt(0, QColor(44, 37, 30, 120))
        shade.setColorAt(0.62, QColor(44, 37, 30, 16))
        shade.setColorAt(1, QColor(44, 37, 30, 0))
        painter.fillRect(rect, shade)

    def _scaled_for_size(self):
        size_key = (self.width(), self.height())
        if self._scaled_pixmap is None or self._scaled_key != size_key:
            self._scaled_key = size_key
            target_size = QSize(
                max(1, self.width()),
                max(1, self.height()),
            )
            self._scaled_pixmap = self.pixmap.scaled(
                target_size,
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
        return self._scaled_pixmap


class RouteFlowWidget(QWidget):
    def __init__(self, nodes, parent=None):
        super().__init__(parent)
        self.nodes = nodes[:4]
        self.progress = 0.0
        self.setMinimumHeight(54)

    def set_progress(self, value):
        self.progress = float(value)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(8, 4, -8, -4)
        count = max(1, len(self.nodes))
        y = rect.top() + 16
        active = QColor("#944717")
        normal = QColor("#625950")
        color = QColor(
            int(normal.red() + (active.red() - normal.red()) * self.progress),
            int(normal.green() + (active.green() - normal.green()) * self.progress),
            int(normal.blue() + (active.blue() - normal.blue()) * self.progress),
        )

        points = []
        if count == 1:
            points = [QPointF(rect.center().x(), y)]
        else:
            usable = max(1, rect.width() - 12)
            points = [
                QPointF(rect.left() + i * usable / (count - 1), y) for i in range(count)
            ]

        painter.setPen(QPen(color, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for start, end in zip(points, points[1:]):
            painter.drawLine(start, end)

        label_font = QFont(self.font())
        label_font.setPointSize(9)
        painter.setFont(label_font)
        painter.setPen(color)

        for index, point in enumerate(points):
            lift = 3.0 * self.progress if index == 0 else 1.8 * self.progress
            center = QPointF(point.x(), point.y() - lift)
            painter.setBrush(QColor("#f9f3e8"))
            painter.setPen(QPen(color, 2))
            painter.drawEllipse(center, 5.5, 5.5)
            text = self.nodes[index]
            metrics = painter.fontMetrics()
            clipped = metrics.elidedText(
                text, Qt.TextElideMode.ElideRight, max(52, rect.width() // count + 8)
            )
            text_rect = QRectF(point.x() - 48, y + 10, 96, 24)
            painter.setPen(color)
            painter.drawText(
                text_rect,
                Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
                clipped,
            )


class RouteCard(QFrame):
    clicked = pyqtSignal(int)

    def __init__(self, route, tag, nodes, parent=None):
        super().__init__(parent)
        self.route = route
        self.route_id = route["route_id"]
        self.setObjectName("homeRouteCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumWidth(310)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(22)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(151, 101, 45, 34))
        self.setGraphicsEffect(shadow)

        self.cover = RouteCover(route)

        tag_label = QLabel(tag)
        tag_label.setObjectName("homeRouteTag")
        tag_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        tag_label.setFixedHeight(28)
        _apply_route_tag_style(tag_label, tag)

        cover_shell = QFrame()
        cover_shell.setObjectName("homeCoverShell")
        cover_shell.setMinimumHeight(176)
        cover_layout = QVBoxLayout(cover_shell)
        cover_layout.setContentsMargins(0, 0, 0, 0)
        cover_layout.addWidget(self.cover)
        tag_label.setParent(cover_shell)
        tag_label.move(14, 12)
        tag_label.raise_()

        title = QLabel(route["route_name"])
        title.setObjectName("homeRouteTitle")
        title.setWordWrap(True)
        title.setMaximumHeight(52)

        distance = self._format_distance(route.get("total_distance"))
        duration = self._format_duration(route.get("estimated_duration"))
        meta = QLabel(f"📏 {distance}  |  ⏱ {duration}")
        meta.setObjectName("homeRouteMeta")

        self.flow = RouteFlowWidget(nodes)

        detail = QPushButton("查看路线")
        detail.setObjectName("homeRouteLink")
        detail.setCursor(Qt.CursorShape.PointingHandCursor)
        detail.clicked.connect(lambda: self.clicked.emit(self.route_id))

        body = QVBoxLayout()
        body.setContentsMargins(16, 12, 16, 14)
        body.setSpacing(8)
        body.addWidget(title)
        body.addWidget(meta)
        body.addWidget(self.flow)
        body.addWidget(detail, alignment=Qt.AlignmentFlag.AlignLeft)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(cover_shell)
        layout.addLayout(body)

        self.animation = QVariantAnimation(self)
        self.animation.setDuration(220)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.valueChanged.connect(self.flow.set_progress)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.route_id)
        super().mousePressEvent(event)

    def enterEvent(self, event):
        self.animation.stop()
        self.animation.setStartValue(self.flow.progress)
        self.animation.setEndValue(1.0)
        self.animation.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.animation.stop()
        self.animation.setStartValue(self.flow.progress)
        self.animation.setEndValue(0.0)
        self.animation.start()
        super().leaveEvent(event)

    def _format_distance(self, value):
        try:
            return f"{float(value):.1f} km"
        except (TypeError, ValueError):
            return "未知距离"

    def _format_duration(self, value):
        try:
            minutes = int(value)
        except (TypeError, ValueError):
            return "未知耗时"
        if minutes >= 60:
            hours = minutes / 60
            return f"{hours:.1f} h"
        return f"{minutes} min"


class VirtualRouteCard(QFrame):
    clicked = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.route = {}
        self.route_id = None
        self.setObjectName("homeRouteCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumWidth(310)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(22)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(151, 101, 45, 34))
        self.setGraphicsEffect(shadow)

        self.cover = RouteCover({})

        self.tag_label = QLabel("")
        self.tag_label.setObjectName("homeRouteTag")
        self.tag_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.tag_label.setFixedHeight(28)

        self.cover_shell = QFrame()
        self.cover_shell.setObjectName("homeCoverShell")
        self.cover_shell.setMinimumHeight(ROUTE_COVER_TARGET_HEIGHT)
        cover_layout = QVBoxLayout(self.cover_shell)
        cover_layout.setContentsMargins(0, 0, 0, 0)
        cover_layout.addWidget(self.cover)
        self.tag_label.setParent(self.cover_shell)
        self.tag_label.move(14, 12)
        self.tag_label.raise_()

        self.title_label = QLabel("")
        self.title_label.setObjectName("homeRouteTitle")
        self.title_label.setWordWrap(True)
        self.title_label.setMaximumHeight(70)

        self.meta_label = QLabel("")
        self.meta_label.setObjectName("homeRouteMeta")

        self.flow = RouteFlowWidget([])

        self.detail_button = QPushButton("查看路线")
        self.detail_button.setObjectName("homeRouteLink")
        self.detail_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.detail_button.clicked.connect(self._emit_click)

        body = QVBoxLayout()
        body.setContentsMargins(24, 20, 24, 22)
        body.setSpacing(14)
        body.addWidget(self.title_label)
        body.addWidget(self.meta_label)
        body.addWidget(self.flow)
        body.addWidget(self.detail_button, alignment=Qt.AlignmentFlag.AlignLeft)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        layout.addWidget(self.cover_shell)
        layout.addLayout(body)

        self.animation = QVariantAnimation(self)
        self.animation.setDuration(220)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.valueChanged.connect(self.flow.set_progress)

    def bind_data(self, route, tag, nodes):
        self.route = dict(route or {})
        self.route_id = self.route.get("route_id")
        self.cover.set_route(self.route)
        self.tag_label.setText(tag)
        _apply_route_tag_style(self.tag_label, tag)
        self._update_tag_label_geometry()
        self.title_label.setText(self.route.get("route_name") or "")
        distance = self._format_distance(self.route.get("total_distance"))
        duration = self._format_duration(self.route.get("estimated_duration"))
        self.meta_label.setText(f"距离 {distance} · 耗时 {duration}")
        self.flow.nodes = list(nodes or [])[:4]
        self.flow.progress = 0.0
        self.flow.update()
        self.animation.stop()
        self.adjustSize()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._emit_click()
        super().mousePressEvent(event)

    def enterEvent(self, event):
        self.animation.stop()
        self.animation.setStartValue(self.flow.progress)
        self.animation.setEndValue(1.0)
        self.animation.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.animation.stop()
        self.animation.setStartValue(self.flow.progress)
        self.animation.setEndValue(0.0)
        self.animation.start()
        super().leaveEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_tag_label_geometry()

    def _emit_click(self):
        if self.route_id is not None:
            self.clicked.emit(self.route_id)

    def _update_tag_label_geometry(self):
        self.tag_label.adjustSize()
        self.tag_label.move(14, 12)

    def _format_distance(self, value):
        try:
            return f"{float(value):.1f} km"
        except (TypeError, ValueError):
            return "未知距离"

    def _format_duration(self, value):
        try:
            minutes = int(value)
        except (TypeError, ValueError):
            return "未知耗时"
        if minutes >= 60:
            hours = minutes / 60
            return f"{hours:.1f} h"
        return f"{minutes} min"


class VirtualRouteList(QWidget):
    route_selected = pyqtSignal(int)
    load_more_requested = pyqtSignal()

    def __init__(self, tag_provider, nodes_provider, parent=None):
        super().__init__(parent)
        self._tag_provider = tag_provider
        self._nodes_provider = nodes_provider
        self._routes = []
        self._visible_cards = {}
        self._card_pool = []
        self._scroll_value = 0
        self._viewport_height = 0
        self._card_height = ROUTE_CARD_ESTIMATED_HEIGHT
        self._vertical_gap = 24
        self._horizontal_margin = 14
        self._card_max_width = ROUTE_CARD_MAX_WIDTH
        self._pending_load_more = False
        self.setMinimumHeight(0)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_routes(self, routes):
        self._routes = list(routes or [])
        self._release_all_cards()
        self._update_container_height()
        self._update_visible_cards()

    def update_viewport(self, scroll_value, viewport_height):
        self._scroll_value = max(0, int(scroll_value))
        self._viewport_height = max(0, int(viewport_height))
        self._update_visible_cards()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_visible_cards()

    def _update_container_height(self):
        count = len(self._routes)
        stride = self._card_height + self._vertical_gap
        total_height = max(0, count * stride - self._vertical_gap)
        self.setMinimumHeight(total_height)
        self.resize(max(self.width(), 1), total_height)

    def _update_visible_cards(self):
        count = len(self._routes)
        if count <= 0:
            self._release_all_cards()
            return

        stride = self._card_height + self._vertical_gap
        start_index = max(0, self._scroll_value // max(1, stride) - ROUTE_CARD_OVERSCAN)
        visible_count = max(1, self._viewport_height // max(1, stride) + 1)
        end_index = min(count, start_index + visible_count + ROUTE_CARD_OVERSCAN * 2)
        active_indexes = set(range(start_index, end_index))

        for index in list(self._visible_cards.keys()):
            if index not in active_indexes:
                self._recycle_card(index)

        available_width = min(
            self._card_max_width,
            max(320, self.width() - self._horizontal_margin * 2),
        )
        card_x = max(0, (self.width() - available_width) // 2)
        for index in range(start_index, end_index):
            card = self._visible_cards.get(index)
            if card is None:
                card = self._take_card()
                self._visible_cards[index] = card
            route = self._routes[index]
            card.bind_data(
                route,
                self._tag_provider(route),
                self._nodes_provider(route),
            )
            card.setGeometry(
                card_x,
                index * stride,
                available_width,
                self._card_height,
            )
            card.show()

        self._maybe_request_load_more(end_index)

    def _take_card(self):
        if self._card_pool:
            card = self._card_pool.pop()
        else:
            card = VirtualRouteCard(self)
            card.clicked.connect(self.route_selected.emit)
        card.setParent(self)
        return card

    def _recycle_card(self, index):
        card = self._visible_cards.pop(index, None)
        if card is None:
            return
        card.hide()
        self._card_pool.append(card)

    def _release_all_cards(self):
        for index in list(self._visible_cards.keys()):
            self._recycle_card(index)

    def _maybe_request_load_more(self, end_index):
        remaining = len(self._routes) - end_index
        should_load = remaining <= max(4, ROUTE_CARD_OVERSCAN * 2)
        if should_load and not self._pending_load_more:
            self._pending_load_more = True
            self.load_more_requested.emit()
        elif not should_load:
            self._pending_load_more = False

    def mark_load_more_complete(self):
        self._pending_load_more = False


class HomePage(PaperCanvas):
    explore_requested = pyqtSignal()
    publish_requested = pyqtSignal()
    route_selected = pyqtSignal(int)
    collections_requested = pyqtSignal()

    def __init__(self, current_user, parent=None, auto_load=True):
        super().__init__(parent)
        self.current_user = current_user
        self.api_client = get_api_client()
        self.routes = []
        self.filtered_routes = []
        self.route_nodes = {}
        self.page_size = 20
        self.filters = {}
        self.search_text = ""
        self.sort_by = "updated"
        self.common_cities = []
        self.hot_cities = []
        self.all_cities = []
        self.themes = []
        self.main_scroll = None
        self._next_offset = 0
        self._has_more_routes = True
        self._is_loading_more = False
        self._search_mode = False
        self._loaded = False
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(300)
        self._search_timer.timeout.connect(self._run_keyword_search)
        self._build_ui()
        if auto_load:
            self.ensure_loaded()

    def _build_ui(self):
        self.search_panel = SearchPanel(
            self.common_cities,
            self.hot_cities,
            self.all_cities,
            self.themes,
        )
        self.search_panel.search_changed.connect(self._set_search_text)
        self.search_panel.filter_changed.connect(self._set_filter)

        greeting = QLabel(f"你好，{self.current_user['username']}")
        greeting.setObjectName("pageEyebrow")

        headline = QLabel("今天，想去读懂哪条街道的故事？")
        headline.setObjectName("homeHeadline")
        headline.setWordWrap(True)

        top_layout = QVBoxLayout()
        top_layout.setSpacing(10)
        top_layout.addWidget(greeting)
        top_layout.addWidget(headline)
        top_layout.addWidget(self.search_panel)

        title_row = QHBoxLayout()
        title = QLabel("优质路线")
        title.setObjectName("sectionTitle")
        self.hot_sort_button = QPushButton("按热度")
        self.hot_sort_button.setObjectName("homeSortButton")
        self.hot_sort_button.setCheckable(True)
        self.hot_sort_button.clicked.connect(lambda: self._set_sort("hot"))
        self.time_sort_button = QPushButton("按时间")
        self.time_sort_button.setObjectName("homeSortButton")
        self.time_sort_button.setCheckable(True)
        self.time_sort_button.clicked.connect(lambda: self._set_sort("updated"))
        self._sync_sort_buttons()

        sort_group = QFrame()
        sort_group.setObjectName("homeSortGroup")
        sort_layout = QHBoxLayout(sort_group)
        sort_layout.setContentsMargins(3, 3, 3, 3)
        sort_layout.setSpacing(3)
        sort_layout.addWidget(self.hot_sort_button)
        sort_layout.addWidget(self.time_sort_button)

        title_row.addWidget(title)
        title_row.addStretch()
        title_row.addWidget(sort_group)

        self.route_list = VirtualRouteList(self._route_tag, self._route_nodes_for_route)
        self.route_list.route_selected.connect(self.route_selected.emit)
        self.route_list.load_more_requested.connect(self._load_more_routes)

        self.empty_label = QLabel(
            "暂时没有符合条件的路线。换一个关键词，城市会重新露出线索。"
        )
        self.empty_label.setObjectName("homeEmptyText")
        self.empty_label.setWordWrap(True)
        self.empty_label.hide()

        self.loading_label = QLabel("正在准备首页内容...")
        self.loading_label.setObjectName("homeEmptyText")
        self.loading_label.setWordWrap(True)

        content = QWidget()
        content.setObjectName("homeContent")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(34, 28, 34, 34)
        content_layout.setSpacing(18)
        content_layout.addLayout(top_layout)
        content_layout.addLayout(title_row)
        content_layout.addWidget(self.route_list)
        content_layout.addWidget(self.loading_label)
        content_layout.addWidget(self.empty_label)
        content_layout.addSpacing(54)
        content_layout.addStretch()

        scroll = QScrollArea()
        scroll.setObjectName("homeMainScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(content)
        scroll.verticalScrollBar().valueChanged.connect(self._on_main_scroll)
        self.main_scroll = scroll

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(scroll)

        self.create_prompt = self._build_create_prompt()
        self.create_prompt.setParent(self)
        self.create_prompt.raise_()

    def _build_create_prompt(self):
        create_prompt = QFrame()
        create_prompt.setObjectName("homeCreatePrompt")
        create_prompt.setFixedHeight(46)

        shadow = QGraphicsDropShadowEffect(create_prompt)
        shadow.setBlurRadius(16)
        shadow.setOffset(0, 5)
        shadow.setColor(QColor(151, 101, 45, 28))
        create_prompt.setGraphicsEffect(shadow)

        left_text = QLabel("想分享路线？")
        left_text.setObjectName("homeCreatePromptSideText")
        right_text = QLabel("记录你的城市漫游")
        right_text.setObjectName("homeCreatePromptSideText")

        publish_button = QPushButton("发布路线")
        publish_button.setObjectName("homeCreatePromptButton")
        publish_button.clicked.connect(self.publish_requested.emit)

        create_layout = QHBoxLayout(create_prompt)
        create_layout.setContentsMargins(14, 6, 14, 6)
        create_layout.setSpacing(12)
        create_layout.addWidget(left_text, 1, alignment=Qt.AlignmentFlag.AlignRight)
        create_layout.addWidget(
            publish_button, 0, alignment=Qt.AlignmentFlag.AlignCenter
        )
        create_layout.addWidget(right_text, 1, alignment=Qt.AlignmentFlag.AlignLeft)
        return create_prompt

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if not hasattr(self, "create_prompt"):
            return
        width = min(560, max(420, self.width() - 80))
        height = self.create_prompt.height()
        x = (self.width() - width) // 2
        y = self.height() - height - 6
        self.create_prompt.setGeometry(x, y, width, height)
        self.create_prompt.raise_()

    def refresh(self):
        self.loading_label.setText("正在准备首页内容...")
        self.loading_label.show()
        try:
            data = unwrap_data(
                self.api_client.get_home_bootstrap(
                    {
                        "user_id": self.current_user.get("user_id"),
                        "sort_by": self.sort_by,
                        "limit": self.page_size,
                        "offset": 0,
                        "hot_city_limit": 12,
                    }
                )
            )
            self.routes = list(data.get("routes") or [])
            self.route_nodes = data.get("route_poi_summaries") or {}
            self.common_cities = list(data.get("common_cities") or [])
            self.hot_cities = list(data.get("hot_cities") or [])
            self.all_cities = list(data.get("all_cities") or [])
            self.themes = list(data.get("themes") or [])
            self._next_offset = len(self.routes)
            self._has_more_routes = len(self.routes) >= self.page_size
            self._is_loading_more = False
            self.search_panel.update_options(
                common_cities=self.common_cities,
                hot_cities=self.hot_cities,
                all_cities=self.all_cities,
                themes=self.themes,
            )
        except Exception as exc:
            QMessageBox.warning(self, "首页加载失败", str(exc))
            self.routes = []
            self.route_nodes = {}
            self.common_cities = []
            self.hot_cities = []
            self.all_cities = []
            self.themes = []
            self._next_offset = 0
            self._has_more_routes = False
            self._is_loading_more = False
            self.search_panel.update_options()
        self._apply_filters()
        self.loading_label.hide()
        self._loaded = True

    def ensure_loaded(self, force=False):
        if self._loaded and not force:
            return
        self.refresh()

    def _set_sort(self, sort_by):
        if self.sort_by == sort_by:
            self._sync_sort_buttons()
            return
        self.sort_by = sort_by
        self._sync_sort_buttons()
        if self._uses_remote_search():
            self._run_keyword_search()
            return
        self.refresh()

    def _sync_sort_buttons(self):
        if not hasattr(self, "hot_sort_button"):
            return
        self.hot_sort_button.setChecked(self.sort_by == "hot")
        self.time_sort_button.setChecked(self.sort_by == "updated")

    def _set_search_text(self, text):
        self.search_text = text.strip()
        if self._uses_remote_search():
            self._search_timer.start()
            return
        self._search_timer.stop()
        if self._search_mode:
            self._search_mode = False
            self.refresh()
            return
        self._apply_filters()

    def _set_filter(self, title, value):
        key_map = {
            "城市": "city",
            "距离": "distance",
            "耗时": "duration",
            "主题": "theme",
        }
        self.filters[key_map[title]] = value
        if self._uses_remote_search():
            self._run_keyword_search()
            return
        self._apply_filters()

    def _apply_filters(self):
        routes = []
        for route in self.routes:
            if not self._search_mode and not self._matches_search(route):
                continue
            if not self._matches_filters(route):
                continue
            routes.append(route)
        self.filtered_routes = routes
        self.empty_label.setVisible(not self.filtered_routes)
        self.route_list.set_routes(self.filtered_routes)
        self._sync_virtual_list_viewport()
        self._queue_load_more_if_needed()

    def _load_more_routes(self):
        if self._search_mode:
            return
        if self._is_loading_more or not self._has_more_routes:
            return

        self._is_loading_more = True
        self.loading_label.setText("正在加载更多路线...")
        self.loading_label.show()
        try:
            data = unwrap_data(
                self.api_client.get_home_bootstrap(
                    {
                        "user_id": self.current_user.get("user_id"),
                        "sort_by": self.sort_by,
                        "limit": self.page_size,
                        "offset": self._next_offset,
                        "hot_city_limit": 12,
                    }
                )
            )
            self._append_route_page(
                list(data.get("routes") or []),
                data.get("route_poi_summaries") or {},
            )
        except Exception as exc:
            QMessageBox.warning(self, "更多路线加载失败", str(exc))
        finally:
            self._is_loading_more = False
            self.route_list.mark_load_more_complete()
            self.loading_label.hide()

    def _append_route_page(self, routes, route_nodes):
        if not routes:
            self._has_more_routes = False
            return

        existing_ids = {route.get("route_id") for route in self.routes}
        appended_routes = []
        for route in routes:
            route_id = route.get("route_id")
            if route_id in existing_ids:
                continue
            existing_ids.add(route_id)
            self.routes.append(route)
            appended_routes.append(route)

        self.route_nodes.update(route_nodes)
        self._next_offset += len(routes)
        self._has_more_routes = len(routes) >= self.page_size

        if not appended_routes:
            self._queue_load_more_if_needed()
            return

        new_filtered_routes = [
            route
            for route in appended_routes
            if self._matches_search(route) and self._matches_filters(route)
        ]
        if not new_filtered_routes:
            self._queue_load_more_if_needed()
            return

        if not self.filtered_routes:
            self.filtered_routes = new_filtered_routes
            self.route_list.set_routes(self.filtered_routes)
            self._sync_virtual_list_viewport()
            self._queue_load_more_if_needed()
            return

        self.filtered_routes.extend(new_filtered_routes)
        self.route_list.set_routes(self.filtered_routes)
        self._sync_virtual_list_viewport()
        self._queue_load_more_if_needed()

    def _matches_search(self, route):
        if not self.search_text:
            return True
        keyword = self.search_text.lower()
        haystack = " ".join(
            str(route.get(field) or "")
            for field in ("route_name", "city_name", "theme_name", "description")
        ).lower()
        return keyword in haystack

    def _matches_filters(self, route):
        city = self.filters.get("city")
        if city and route.get("city_name") != city:
            return False

        theme = self.filters.get("theme")
        if theme and route.get("theme_name") != theme:
            return False

        distance = self.filters.get("distance")
        try:
            km = float(route.get("total_distance") or 0)
        except (TypeError, ValueError):
            km = 0
        if distance and not self._in_configured_range(km, distance, DISTANCE_FILTERS):
            return False

        duration = self.filters.get("duration")
        try:
            minutes = int(route.get("estimated_duration") or 0)
        except (TypeError, ValueError):
            minutes = 0
        if duration and not self._in_configured_range(
            minutes, duration, DURATION_FILTERS
        ):
            return False

        return True

    def _in_configured_range(self, value, selected_key, ranges):
        for _label, key, min_value, max_value in ranges:
            if key != selected_key:
                continue
            if min_value is not None and value <= min_value:
                return False
            if max_value is not None and value > max_value:
                return False
            return True
        return True

    def _route_nodes_for_route(self, route):
        return self.route_nodes.get(route["route_id"]) or [
            route.get("city_name", "城市")
        ]

    def _route_tag(self, route):
        try:
            rating = float(route.get("avg_rating") or 0)
            distance = float(route.get("total_distance") or 0)
            duration = int(route.get("estimated_duration") or 0)
            collect_count = int(route.get("collect_count") or 0)
        except (TypeError, ValueError):
            rating = 0
            distance = 0
            duration = 0
            collect_count = 0

        if rating >= 4.7:
            return "人文高分"
        if collect_count >= 2:
            return "收藏升温"
        if distance <= 3:
            return "轻松慢行"
        if 90 <= duration <= 180:
            return "适宜午后"
        return "本周主推"

    def _queue_load_more_if_needed(self):
        if self._search_mode:
            return
        if not self.main_scroll or not self._has_more_routes or self._is_loading_more:
            return
        scrollbar = self.main_scroll.verticalScrollBar()
        if scrollbar.maximum() <= max(0, self.main_scroll.viewport().height() // 3):
            QTimer.singleShot(0, self._load_more_routes)

    def _on_main_scroll(self, value):
        self._sync_virtual_list_viewport()
        if self._search_mode:
            return
        if not self.main_scroll or self._is_loading_more or not self._has_more_routes:
            return
        scrollbar = self.main_scroll.verticalScrollBar()
        if scrollbar.maximum() - value <= 320:
            self._load_more_routes()

    def _sync_virtual_list_viewport(self):
        if not self.main_scroll:
            return
        scrollbar = self.main_scroll.verticalScrollBar()
        self.route_list.update_viewport(
            scrollbar.value(),
            self.main_scroll.viewport().height(),
        )

    def _uses_remote_search(self):
        return len(self.search_text.strip()) >= 2

    def _run_keyword_search(self):
        keyword = self.search_text.strip()
        if len(keyword) < 2:
            return

        self._search_mode = True
        self._is_loading_more = True
        self._has_more_routes = False
        self.loading_label.setText("正在搜索相关路线...")
        self.loading_label.show()
        try:
            data = unwrap_data(
                self.api_client.get_route_search(
                    {
                        "keyword": keyword,
                        "city_id": self._selected_city_id(),
                        "theme_id": self._selected_theme_id(),
                        "limit": max(self.page_size, 30),
                        "offset": 0,
                    }
                )
            )
            self.routes = list(data.get("routes") or [])
            self.route_nodes = data.get("route_poi_summaries") or {}
            self._next_offset = len(self.routes)
            self._apply_filters()
        except Exception as exc:
            QMessageBox.warning(self, "搜索失败", str(exc))
            self.routes = []
            self.route_nodes = {}
            self.filtered_routes = []
            self.route_list.set_routes([])
            self.empty_label.show()
        finally:
            self._is_loading_more = False
            self.loading_label.hide()

    def _selected_city_id(self):
        city_name = self.filters.get("city")
        if not city_name:
            return None
        for city in self.all_cities:
            if isinstance(city, dict) and city.get("city_name") == city_name:
                return city.get("city_id")
        return None

    def _selected_theme_id(self):
        theme_name = self.filters.get("theme")
        if not theme_name:
            return None
        for theme in self.themes:
            if theme.get("theme_name") == theme_name:
                return theme.get("theme_id")
        return None
