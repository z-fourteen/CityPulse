import json
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PyQt6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PyQt6.QtWidgets import (
    QButtonGroup,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from client.map.static_amap_provider import StaticAMapProvider

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PAPER_TEXTURE = PROJECT_ROOT / "client" / "resources" / "auth" / "paper_texture.png"
LEAF_SHADOW_LEFT = (
    PROJECT_ROOT / "client" / "resources" / "auth" / "leaf_shadow_left.png"
)
LEAF_SHADOW_RIGHT = (
    PROJECT_ROOT / "client" / "resources" / "auth" / "leaf_shadow_right.png"
)


def _asset_path(raw_path):
    if not raw_path:
        return None
    cleaned = str(raw_path).replace("\\", "/").lstrip("/")
    candidate = PROJECT_ROOT / cleaned
    return candidate if candidate.exists() else None


def _duration_text(minutes):
    try:
        value = int(minutes or 0)
    except (TypeError, ValueError):
        value = 0
    if value < 60:
        return f"{value} 分钟"
    hours = value / 60
    return f"约 {hours:.1f} 小时"


class RouteDetailPaper(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.texture = QPixmap(str(PAPER_TEXTURE))
        self.left_shadow = QPixmap(str(LEAF_SHADOW_LEFT))
        self.right_shadow = QPixmap(str(LEAF_SHADOW_RIGHT))
        self.setObjectName("routeDetailPaper")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#E7DBC2"))
        if not self.texture.isNull():
            painter.setOpacity(0.22)
            painter.drawTiledPixmap(self.rect(), self.texture)
            painter.setOpacity(1)

        if not self.left_shadow.isNull():
            painter.setOpacity(0.13)
            scaled = self.left_shadow.scaledToHeight(
                min(460, max(240, self.height() // 2)),
                Qt.TransformationMode.SmoothTransformation,
            )
            painter.drawPixmap(-70, max(190, self.height() // 2), scaled)
            painter.setOpacity(1)

        if not self.right_shadow.isNull():
            painter.setOpacity(0.16)
            scaled = self.right_shadow.scaledToHeight(
                min(520, max(260, self.height() // 2)),
                Qt.TransformationMode.SmoothTransformation,
            )
            painter.drawPixmap(self.width() - scaled.width() + 80, 60, scaled)
            painter.setOpacity(1)

        painter.setPen(QPen(QColor(255, 255, 255, 30), 1))
        for y in range(28, self.height(), 38):
            painter.drawLine(0, y, self.width(), y + 8)
        super().paintEvent(event)


class HeroImage(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.pixmap = QPixmap()
        self.title = "选择一条路线"
        self.subtitle = "让城市把脚步慢慢展开"
        self.setMinimumHeight(250)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_route(self, route):
        self.title = route.get("route_name", "未命名路线")
        self.subtitle = (
            f"{route.get('city_name', '城市')} · {route.get('theme_name', '漫游')}"
        )
        image_path = _asset_path(route.get("cover_image_url"))
        self.pixmap = QPixmap(str(image_path)) if image_path else QPixmap()
        self.update()

    def clear(self):
        self.pixmap = QPixmap()
        self.title = "选择一条路线"
        self.subtitle = "让城市把脚步慢慢展开"
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        path = QPainterPath()
        path.addRoundedRect(rect, 8, 8)
        painter.setClipPath(path)

        if self.pixmap.isNull():
            gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
            gradient.setColorAt(0, QColor("#d9b37b"))
            gradient.setColorAt(0.52, QColor("#8f7653"))
            gradient.setColorAt(1, QColor("#3D4F41"))
            painter.fillRect(rect, gradient)
            painter.setPen(QPen(QColor(255, 250, 239, 46), 1))
            for x in range(-40, self.width(), 54):
                painter.drawLine(x, 0, x + 180, self.height())
        else:
            scaled = self.pixmap.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            painter.drawPixmap(
                (self.width() - scaled.width()) // 2,
                (self.height() - scaled.height()) // 2,
                scaled,
            )

        shade = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        shade.setColorAt(0, QColor(20, 18, 14, 44))
        shade.setColorAt(0.58, QColor(20, 18, 14, 48))
        shade.setColorAt(1, QColor(20, 18, 14, 132))
        painter.fillRect(rect, shade)
        painter.setClipping(False)
        painter.setPen(QPen(QColor(255, 250, 239, 155), 1))
        painter.drawRoundedRect(rect, 8, 8)

        painter.setPen(QColor("#FFF9EC"))
        title_font = QFont(self.font())
        title_font.setPointSize(25)
        title_font.setBold(True)
        painter.setFont(title_font)
        title = painter.fontMetrics().elidedText(
            self.title, Qt.TextElideMode.ElideRight, self.width() - 72
        )
        painter.drawText(
            QRectF(34, self.height() - 104, self.width() - 68, 42),
            Qt.AlignmentFlag.AlignLeft,
            title,
        )

        subtitle_font = QFont(self.font())
        subtitle_font.setPointSize(12)
        subtitle_font.setBold(True)
        painter.setFont(subtitle_font)
        painter.setPen(QColor(255, 248, 232, 220))
        subtitle = painter.fontMetrics().elidedText(
            self.subtitle, Qt.TextElideMode.ElideRight, self.width() - 72
        )
        painter.drawText(
            QRectF(36, self.height() - 62, self.width() - 72, 26),
            Qt.AlignmentFlag.AlignLeft,
            subtitle,
        )


class HeroToolButton(QToolButton):
    def __init__(self, tone="paper", parent=None):
        super().__init__(parent)
        self.tone = tone
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        radius = min(rect.width(), rect.height()) / 2

        if self.tone == "brass":
            fill = QColor("#D6B16B") if self.isChecked() else QColor(214, 177, 107, 226)
            border = QColor(138, 95, 53, 215)
        else:
            fill = QColor(255, 250, 239, 228)
            border = QColor(255, 255, 255, 225)

        if self.underMouse() and self.isEnabled():
            fill = fill.lighter(106)
        if not self.isEnabled():
            fill = QColor(245, 234, 216, 150)
            border = QColor(255, 255, 255, 120)

        painter.setPen(QPen(border, 1.5 if self.tone == "paper" else 2))
        painter.setBrush(fill)
        painter.drawRoundedRect(rect, radius, radius)

        font = QFont(self.font())
        font.setPointSize(23 if self.tone == "paper" else 21)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor("#2C251E"))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.text())

    def enterEvent(self, event):
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.update()
        super().leaveEvent(event)


class HeroCTAButton(QPushButton):
    def __init__(self, text, parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        base_rect = QRectF(self.rect()).adjusted(2, 4, -2, -4)
        if not self.isEnabled():
            fill = QColor("#9BA090")
        elif self.isDown():
            fill = QColor("#263729")
        elif self.underMouse():
            fill = QColor("#314234")
        else:
            fill = QColor("#3D4F41")

        if self.underMouse() and self.isEnabled() and not self.isDown():
            shadow_rect = QRectF(base_rect).translated(0, 4)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(44, 37, 30, 55))
            painter.drawRoundedRect(
                shadow_rect, shadow_rect.height() / 2, shadow_rect.height() / 2
            )
            rect = QRectF(base_rect).translated(0, -2)
        elif self.isDown():
            rect = QRectF(base_rect).translated(0, 1)
        else:
            rect = base_rect

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(fill)
        painter.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)

        font = QFont(self.font())
        font.setPointSize(15)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor("#FFFAF3"))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.text())

    def enterEvent(self, event):
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self.update()
        super().mouseReleaseEvent(event)


class HeroStatPanel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)

    def paintEvent(self, event):
        return


class StatChip(QFrame):
    def __init__(self, title, value, parent=None):
        super().__init__(parent)
        self.setObjectName("routeDetailStatChip")
        title_label = QLabel(title)
        title_label.setObjectName("routeDetailStatTitle")
        value_label = QLabel(value)
        value_label.setObjectName("routeDetailStatValue")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 4, 12, 4)
        layout.setSpacing(1)
        layout.addWidget(title_label)
        layout.addWidget(value_label)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        painter.setPen(QPen(QColor(255, 255, 255, 105), 1))
        painter.setBrush(QColor(255, 250, 239, 145))
        painter.drawRoundedRect(rect, 7, 7)


class HeroStage(QWidget):
    back_requested = pyqtSignal()
    navigate_requested = pyqtSignal()
    share_requested = pyqtSignal()
    favorite_toggled = pyqtSignal()
    refresh_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(340)
        self.hero = HeroImage(self)
        self.back_button = HeroToolButton("paper", self)
        self.back_button.setObjectName("routeDetailFloatButton")
        self.back_button.setText("‹")
        self.back_button.setToolTip("返回首页")
        self.back_button.clicked.connect(self.back_requested.emit)

        self.share_button = HeroToolButton("paper", self)
        self.share_button.setObjectName("routeDetailFloatButton")
        self.share_button.setText("↗")
        self.share_button.setToolTip("分享路线")
        self.share_button.clicked.connect(self.share_requested.emit)

        self.favorite_button = HeroToolButton("brass", self)
        self.favorite_button.setObjectName("routeDetailBinderButton")
        self.favorite_button.setText("☆")
        self.favorite_button.setCheckable(True)
        self.favorite_button.setToolTip("装订到书架")
        self.favorite_button.clicked.connect(self.favorite_toggled.emit)

        self.refresh_button = HeroToolButton("paper", self)
        self.refresh_button.setObjectName("routeDetailFloatButton")
        self.refresh_button.setText("↻")
        self.refresh_button.setToolTip("刷新路线详情")
        self.refresh_button.clicked.connect(self.refresh_requested.emit)

        self.stat_panel = HeroStatPanel(self)
        self.stat_panel.setObjectName("routeDetailStatPanel")
        self.stat_grid = QGridLayout(self.stat_panel)
        self.stat_grid.setContentsMargins(0, 0, 0, 0)
        self.stat_grid.setHorizontalSpacing(6)
        self.stat_grid.setVerticalSpacing(6)

        self.cta_button = QPushButton("开启漫游导航", self)
        self.cta_button.hide()
        self.cta_button = HeroCTAButton("开启漫游导航", self)
        self.cta_button.setObjectName("routeDetailCTA")
        self.cta_button.clicked.connect(self.navigate_requested.emit)

        self._route_loaded = False
        self.set_enabled(False)

    def set_enabled(self, enabled):
        self._route_loaded = enabled
        self.favorite_button.setEnabled(enabled)
        self.refresh_button.setEnabled(enabled)
        self.share_button.setEnabled(enabled)
        self.cta_button.setEnabled(enabled)

    def set_route(self, route, is_collected=False):
        self.hero.set_route(route)
        self.set_enabled(True)
        self.set_collected(is_collected)
        self._set_stats(
            [
                ("路程", f"{route.get('total_distance') or 0} km"),
                ("用时", _duration_text(route.get("estimated_duration"))),
                ("树荫", self._shade_text(route)),
                ("评分", f"{route.get('avg_rating') or 0} / 5"),
            ]
        )

    def clear(self):
        self.hero.clear()
        self.set_enabled(False)
        self._set_stats(
            [("路程", "--"), ("用时", "--"), ("树荫", "--"), ("评分", "--")]
        )
        self.set_collected(False)

    def set_collected(self, is_collected):
        self.favorite_button.setChecked(is_collected)
        self.favorite_button.setText("★" if is_collected else "☆")
        self.favorite_button.setToolTip(
            "已装订至你的个人主页书架" if is_collected else "装订到书架"
        )

    def set_back_tooltip(self, text):
        self.back_button.setToolTip(text)

    def resizeEvent(self, event):
        margin = 18
        self.hero.setGeometry(0, 0, self.width(), max(250, self.height() - 64))
        self.back_button.setGeometry(margin, 18, 42, 42)
        self.share_button.setGeometry(self.width() - 60, 18, 42, 42)
        self.refresh_button.setGeometry(self.width() - 108, 18, 42, 42)
        self.favorite_button.setGeometry(self.width() - 158, 18, 44, 44)

        stat_width = min(560, max(390, self.width() - 240))
        self.stat_panel.setGeometry(
            self.width() - stat_width - 22, self.hero.height() - 28, stat_width, 60
        )
        self.cta_button.setGeometry(24, self.hero.height() - 24, 176, 54)
        for widget in (
            self.stat_panel,
            self.cta_button,
            self.back_button,
            self.share_button,
            self.favorite_button,
            self.refresh_button,
        ):
            widget.raise_()
        super().resizeEvent(event)

    def _set_stats(self, stats):
        while self.stat_grid.count():
            item = self.stat_grid.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        for index, (title, value) in enumerate(stats):
            self.stat_grid.addWidget(StatChip(title, value), index // 4, index % 4)

    def _shade_text(self, route):
        text = " ".join(
            str(route.get(key) or "")
            for key in (
                "route_name",
                "theme_name",
                "description",
                "detail_description",
                "tips",
            )
        )
        shade_words = ("树", "荫", "公园", "湖", "自然", "绿", "梧桐")
        score = 62 + min(4, sum(1 for word in shade_words if word in text)) * 6
        return f"{score}%"


class DetailTabBar(QFrame):
    tab_changed = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("routeDetailTabBar")
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)
        for index, label in enumerate(("漫游路书", "路线评价")):
            button = QPushButton(label)
            button.setObjectName("routeDetailTabButton")
            button.setCheckable(True)
            button.clicked.connect(
                lambda checked=False, index=index: self.tab_changed.emit(index)
            )
            self.group.addButton(button, index)
            layout.addWidget(button)
            if index == 0:
                button.setChecked(True)

    def set_index(self, index):
        button = self.group.button(index)
        if button:
            button.setChecked(True)


class MiniRouteMap(QWidget):
    ANIM_DURATION = 48  # frames (~770ms at 60fps)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("routeDetailMiniMap")
        self.pois = []
        self.active_poi_id = None
        self.static_provider = StaticAMapProvider()
        self.static_pixmap = QPixmap()
        self.static_error = ""
        self._network = QNetworkAccessManager(self)
        self.setMinimumHeight(300)

        # Animation state
        self._anim_timer = QTimer(self)
        self._anim_timer.setInterval(16)  # ~60fps
        self._anim_timer.timeout.connect(self._anim_tick)
        self._anim_frame = 0
        self._anim_prev_id = None

    def set_route(self, pois):
        self._anim_timer.stop()
        self._anim_frame = 0
        self.pois = pois or []
        self.active_poi_id = self.pois[0]["poi_id"] if self.pois else None
        self._anim_prev_id = self.active_poi_id
        self.static_pixmap = QPixmap()
        self.static_error = ""
        self._load_static_map()
        self.update()

    def focus_poi(self, poi_id):
        if poi_id == self.active_poi_id:
            return
        self._anim_prev_id = self.active_poi_id
        self.active_poi_id = poi_id
        self._anim_frame = 0
        self._anim_timer.start()

    def _anim_tick(self):
        self._anim_frame += 1
        if self._anim_frame >= self.ANIM_DURATION:
            self._anim_timer.stop()
            self._anim_frame = self.ANIM_DURATION
        self.update()

    def _anim_progress(self):
        """Return easing value in [0, 1]."""
        if not self._anim_timer.isActive():
            return 1.0
        t = self._anim_frame / self.ANIM_DURATION
        # Smooth-step easing: t²(3-2t)
        return t * t * (3 - 2 * t)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(1, 1, -1, -1)

        if not self.static_pixmap.isNull():
            self._paint_static_map(painter, rect)
        else:
            gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
            gradient.setColorAt(0, QColor("#f5f1e7"))
            gradient.setColorAt(0.56, QColor("#e2dccb"))
            gradient.setColorAt(1, QColor("#c9d4c7"))
            painter.setBrush(gradient)
            painter.setPen(QPen(QColor(111, 154, 130, 88), 1))
            painter.drawRoundedRect(rect, 8, 8)

            painter.setPen(QPen(QColor(111, 154, 130, 34), 1, Qt.PenStyle.DashLine))
            for y in range(42, self.height(), 52):
                painter.drawLine(24, y, self.width() - 24, y + 22)
            for x in range(44, self.width(), 72):
                painter.drawLine(x, 22, x - 18, self.height() - 24)

        # ── POI markers (handles both static-map and hand-drawn modes) ──
        self._paint_poi_markers(painter)

        # ── Animated subtitle ──
        progress = self._anim_progress()
        active = next(
            (poi for poi in self.pois if poi.get("poi_id") == self.active_poi_id), None
        )
        new_subtitle = (
            active.get("poi_name") if active else "移动到路书节点，地图会亮起脚印"
        )
        prev_active = next(
            (poi for poi in self.pois if poi.get("poi_id") == self._anim_prev_id), None
        )
        old_subtitle = (
            prev_active.get("poi_name")
            if prev_active and progress < 1
            else None
        )

        painter.setPen(QColor("#665D52"))
        subtitle_font = QFont(self.font())
        subtitle_font.setPointSize(9)
        painter.setFont(subtitle_font)

        if old_subtitle and progress < 1:
            # Fade out old
            painter.setOpacity(1 - progress)
            painter.drawText(
                QRectF(18, self.height() - 44, self.width() - 36, 28),
                Qt.AlignmentFlag.AlignLeft,
                painter.fontMetrics().elidedText(
                    old_subtitle, Qt.TextElideMode.ElideRight, self.width() - 42
                ),
            )
            # Fade in new
            painter.setOpacity(progress)
            painter.drawText(
                QRectF(18, self.height() - 44, self.width() - 36, 28),
                Qt.AlignmentFlag.AlignLeft,
                painter.fontMetrics().elidedText(
                    new_subtitle, Qt.TextElideMode.ElideRight, self.width() - 42
                ),
            )
            painter.setOpacity(1)
        else:
            painter.setOpacity(1)
            painter.drawText(
                QRectF(18, self.height() - 44, self.width() - 36, 28),
                Qt.AlignmentFlag.AlignLeft,
                painter.fontMetrics().elidedText(
                    new_subtitle, Qt.TextElideMode.ElideRight, self.width() - 42
                ),
            )

        self._paint_static_error(painter, rect)

    def _points(self):
        if not self.pois:
            return []
        rect = QRectF(self.rect()).adjusted(42, 64, -72, -64)
        lats = [float(poi.get("latitude") or 0) for poi in self.pois]
        lngs = [float(poi.get("longitude") or 0) for poi in self.pois]
        min_lat, max_lat = min(lats), max(lats)
        min_lng, max_lng = min(lngs), max(lngs)
        lat_span = max(max_lat - min_lat, 0.0001)
        lng_span = max(max_lng - min_lng, 0.0001)
        points = []
        for poi in self.pois:
            lat = float(poi.get("latitude") or 0)
            lng = float(poi.get("longitude") or 0)
            x = rect.left() + (lng - min_lng) / lng_span * rect.width()
            y = rect.bottom() - (lat - min_lat) / lat_span * rect.height()
            points.append((poi, QPointF(x, y)))
        return points

    def _load_static_map(self):
        url = self.static_provider.route_url(
            self.pois,
            size=(520, 360),
            include_markers=False,
            include_path=False,
        )
        if not url:
            self.static_error = "AMAP_WEB_SERVICE_KEY 未配置，或路线缺少有效经纬度。"
            return
        reply = self._network.get(QNetworkRequest(QUrl(url)))
        reply.finished.connect(lambda reply=reply: self._static_map_loaded(reply))

    def _static_map_loaded(self, reply):
        data = reply.readAll()
        error = reply.errorString() if reply.error() else ""
        reply.deleteLater()
        pixmap = QPixmap()
        if pixmap.loadFromData(data):
            self.static_pixmap = pixmap
            self.static_error = ""
            self.update()
            return
        self.static_error = self._static_error_text(bytes(data), error)
        self.update()

    def _static_error_text(self, data, network_error=""):
        if network_error:
            return f"高德静态图网络错误：{network_error}"
        try:
            payload = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return "高德静态图返回内容不是图片。"
        info = payload.get("info") or "UNKNOWN_ERROR"
        infocode = payload.get("infocode")
        return f"高德静态图加载失败：{info}" + (f" ({infocode})" if infocode else "")

    def _paint_static_error(self, painter, rect):
        if not self.static_error:
            return
        box = QRectF(rect.left() + 14, rect.top() + 46, rect.width() - 28, 54)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 250, 239, 226))
        painter.drawRoundedRect(box, 8, 8)
        painter.setPen(QColor("#2F5D50"))
        font = QFont(self.font())
        font.setPointSize(8)
        painter.setFont(font)
        painter.drawText(
            box.adjusted(10, 6, -10, -6),
            Qt.AlignmentFlag.AlignVCenter,
            self.static_error,
        )

    def _paint_static_map(self, painter, rect):
        path = QPainterPath()
        path.addRoundedRect(rect, 8, 8)
        painter.setClipPath(path)
        scaled = self.static_pixmap.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        painter.drawPixmap(
            (self.width() - scaled.width()) // 2,
            (self.height() - scaled.height()) // 2,
            scaled,
        )
        painter.setClipping(False)
        painter.setPen(QPen(QColor(111, 154, 130, 112), 1))
        painter.drawRoundedRect(rect, 8, 8)

    def _paint_poi_markers(self, painter):
        """Draw animated POI markers (handles both static-map and hand-drawn modes)."""
        points = self._points()
        if not points:
            return

        progress = self._anim_progress()
        self._paint_footstep_guide(painter, points, progress)

        active_index = self._point_index(points, self.active_poi_id)
        prev_index = self._point_index(points, self._anim_prev_id)
        route_position = self._interpolated_route_position(active_index, prev_index, progress)
        moving_point = self._point_at_route_position(points, route_position)

        for index, (poi, point) in enumerate(points, start=1):
            poi_id = poi.get("poi_id")
            is_cur = poi_id == self.active_poi_id
            passed = (index - 1) <= route_position
            radius = 9 if is_cur else 6.5
            fill = QColor("#2F5D50") if is_cur else QColor("#6E9A82") if passed else QColor("#B7CDBD")

            if is_cur:
                glow_radius = radius + 5 + (1 - min(1, progress)) * 2
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(47, 93, 80, 54))
                painter.drawEllipse(point, glow_radius, glow_radius)

            painter.setBrush(fill)
            painter.setPen(QPen(QColor("#fff9ec"), 2 if is_cur else 1.2))
            painter.drawEllipse(point, radius, radius)

            # Number label
            painter.setPen(QColor("#2C251E"))
            font = QFont(self.font())
            font.setPointSize(8)
            font.setBold(is_cur)
            painter.setFont(font)
            painter.drawText(
                QRectF(point.x() + 9, point.y() - 13, 92, 24),
                Qt.AlignmentFlag.AlignVCenter,
                str(index),
            )

        if progress < 1 and moving_point is not None and active_index != prev_index:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(47, 93, 80, 70))
            painter.drawEllipse(moving_point, 9, 9)
            painter.setBrush(QColor("#2F5D50"))
            painter.drawEllipse(moving_point, 5.5, 5.5)
            painter.setBrush(QColor("#DDEDDD"))
            painter.drawEllipse(moving_point, 2.4, 2.4)

    def _paint_footstep_guide(self, painter, points, progress):
        if len(points) < 2:
            return

        active_index = self._point_index(points, self.active_poi_id)
        prev_index = self._point_index(points, self._anim_prev_id)
        route_position = self._interpolated_route_position(active_index, prev_index, progress)

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(111, 154, 130, 82), 2.0, Qt.PenStyle.DashLine, Qt.PenCapStyle.RoundCap))
        for (_poi_a, start), (_poi_b, end) in zip(points, points[1:]):
            painter.drawLine(start, end)

        painter.setPen(QPen(QColor("#2F5D50"), 3.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        full_segments = int(route_position)
        partial = route_position - full_segments
        for index in range(min(full_segments, len(points) - 1)):
            painter.drawLine(points[index][1], points[index + 1][1])

        if 0 <= full_segments < len(points) - 1 and partial > 0:
            start = points[full_segments][1]
            end = points[full_segments + 1][1]
            partial_end = QPointF(
                start.x() + (end.x() - start.x()) * partial,
                start.y() + (end.y() - start.y()) * partial,
            )
            painter.drawLine(start, partial_end)

    def _point_index(self, points, poi_id):
        for index, (poi, _point) in enumerate(points):
            if poi.get("poi_id") == poi_id:
                return index
        return 0

    def _interpolated_route_position(self, active_index, prev_index, progress):
        if active_index == prev_index:
            return float(active_index)
        return prev_index + (active_index - prev_index) * progress

    def _point_at_route_position(self, points, route_position):
        if not points:
            return None
        if route_position <= 0:
            return points[0][1]
        if route_position >= len(points) - 1:
            return points[-1][1]
        start_index = int(route_position)
        partial = route_position - start_index
        start = points[start_index][1]
        end = points[start_index + 1][1]
        return QPointF(
            start.x() + (end.x() - start.x()) * partial,
            start.y() + (end.y() - start.y()) * partial,
        )


class LogbookCard(QFrame):
    selected = pyqtSignal(int)
    HOVER_SELECT_DELAY_MS = 140

    def __init__(self, index, poi, parent=None):
        super().__init__(parent)
        self.poi = poi
        self.poi_id = poi.get("poi_id")
        self.setObjectName("routeLogbookCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._hover_timer = QTimer(self)
        self._hover_timer.setSingleShot(True)
        self._hover_timer.setInterval(self.HOVER_SELECT_DELAY_MS)
        self._hover_timer.timeout.connect(self._emit_hover_selection)

        number = QLabel(f"{index:02d}")
        number.setObjectName("routeLogbookNumber")
        number.setAlignment(Qt.AlignmentFlag.AlignCenter)
        number.setFixedSize(38, 38)

        title = QLabel(poi.get("poi_name", "城市角落"))
        title.setObjectName("routeLogbookTitle")
        title.setWordWrap(True)

        meta_bits = [poi.get("category_name"), poi.get("address")]
        meta = QLabel(" · ".join(bit for bit in meta_bits if bit) or "沿途停靠点")
        meta.setObjectName("routeLogbookMeta")
        meta.setWordWrap(True)

        note = (
            poi.get("note")
            or poi.get("description")
            or "这里还没有补充说明，适合留给下一次路过时补上。"
        )
        story = QLabel(f"“{note}”")
        story.setObjectName("routeLogbookStory")
        story.setWordWrap(True)

        walk = QLabel(self._walk_text(poi))
        walk.setObjectName("routeLogbookWalk")

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(10)
        top.addWidget(number)
        top.addWidget(title, 1)
        top.addWidget(walk)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(6)
        layout.addLayout(top)
        layout.addWidget(meta)
        layout.addWidget(story)

    def enterEvent(self, event):
        if self.poi_id is not None:
            self._hover_timer.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover_timer.stop()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.poi_id is not None:
            self._hover_timer.stop()
            self.selected.emit(self.poi_id)
        super().mousePressEvent(event)

    def _emit_hover_selection(self):
        if self.poi_id is not None and self.underMouse():
            self.selected.emit(self.poi_id)

    def _walk_text(self, poi):
        distance = float(poi.get("segment_distance") or 0)
        minutes = int(poi.get("estimated_time") or 0)
        if distance <= 0 and minutes <= 0:
            return "起点"
        parts = []
        if distance > 0:
            parts.append(f"{distance:.1f} km")
        if minutes > 0:
            parts.append(f"{minutes} min")
        return " / ".join(parts)


class LogbookTimeline(QWidget):
    poi_selected = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.pois = []
        self.setObjectName("routeLogbookTimeline")
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(20, 8, 2, 8)
        self.layout.setSpacing(12)

    def set_pois(self, pois):
        self.pois = pois or []
        while self.layout.count():
            item = self.layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        if not self.pois:
            empty = QLabel("这条路线暂时没有路书节点。")
            empty.setObjectName("routeDetailEmptyText")
            empty.setWordWrap(True)
            self.layout.addWidget(empty)
        else:
            for index, poi in enumerate(self.pois, start=1):
                card = LogbookCard(index, poi)
                card.selected.connect(self.poi_selected.emit)
                self.layout.addWidget(card)
        self.layout.addStretch()

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.pois:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(
            QPen(QColor("#3D4F41"), 2, Qt.PenStyle.DashLine, Qt.PenCapStyle.RoundCap)
        )
        painter.drawLine(11, 28, 11, max(28, self.height() - 36))


class LogbookSection(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.timeline = LogbookTimeline()
        self.map = MiniRouteMap()
        self.timeline.poi_selected.connect(self.map.focus_poi)

        intro = QFrame()
        intro.setObjectName("routeDetailIntroPanel")
        self.description = QLabel()
        self.description.setObjectName("routeDetailIntroText")
        self.description.setWordWrap(True)
        self.culture = QLabel()
        self.culture.setObjectName("routeDetailIntroText")
        self.culture.setWordWrap(True)
        self.tips = QLabel()
        self.tips.setObjectName("routeDetailTipText")
        self.tips.setWordWrap(True)
        intro_layout = QVBoxLayout(intro)
        intro_layout.setContentsMargins(14, 12, 14, 12)
        intro_layout.setSpacing(8)
        intro_layout.addWidget(self.description)
        intro_layout.addWidget(self.culture)
        intro_layout.addWidget(self.tips)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(12)
        left_layout.addWidget(intro)
        left_layout.addWidget(self.timeline, 1)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        layout.addWidget(left, 2)
        layout.addWidget(self.map, 1)

    def set_route(self, route, pois):
        self.description.setText(
            route.get("description") or "发布者还没有写路线简介，先顺着这些地点慢慢看。"
        )
        detail = (
            route.get("detail_description")
            or "路书节点里保存着每一段停留的短评，像翻开一本沿街手账。"
        )
        self.culture.setText(detail)
        self.tips.setText(
            f"漫游提示：{route.get('tips') or '穿舒适的鞋，给每个转角留一点临时起意的时间。'}"
        )
        self.timeline.set_pois(pois)
        self.map.set_route(pois)

    def clear(self):
        self.description.setText("请选择一条路线。")
        self.culture.clear()
        self.tips.clear()
        self.timeline.set_pois([])
        self.map.set_route([])


class StampCommentCard(QFrame):
    def __init__(self, review, index, parent=None):
        super().__init__(parent)
        self.setObjectName(
            "routeStampCommentCardAlt" if index % 2 else "routeStampCommentCard"
        )

        name = QLabel(review.get("username", "漫游者"))
        name.setObjectName("routeCommentName")
        rating = float(review.get("rating") or 0)
        score = QLabel(f"{rating:.1f} / 5")
        score.setObjectName("routeCommentScore")

        comment = QLabel(review.get("comment") or "只留下了脚步，没有留下文字。")
        comment.setObjectName("routeCommentBody")
        comment.setWordWrap(True)

        stamp = QLabel(self._stamp_for(rating, comment.text()))
        stamp.setObjectName("routeCommentStamp")
        stamp.setAlignment(Qt.AlignmentFlag.AlignCenter)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.addWidget(name)
        top.addStretch()
        top.addWidget(score)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)
        layout.addLayout(top)
        layout.addWidget(comment)
        layout.addWidget(stamp, alignment=Qt.AlignmentFlag.AlignRight)

    def _stamp_for(self, rating, comment):
        if "避" in comment or "坑" in comment:
            return "避坑"
        if "长椅" in comment or "休息" in comment:
            return "长椅很多"
        if rating >= 4.5:
            return "推荐"
        if rating >= 3.5:
            return "可慢走"
        return "再观察"


class CommentsSection(QWidget):
    review_submitted = pyqtSignal(float, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("routeCommentsSection")
        self.cards_body = QWidget()
        self.cards_layout = QVBoxLayout(self.cards_body)
        self.cards_layout.setContentsMargins(4, 4, 4, 4)
        self.cards_layout.setSpacing(12)

        title = QLabel("路线评价")
        title.setObjectName("routeCommentsTitle")
        hint = QLabel("查看其他用户的路线反馈，也可以补充你的评分、提醒或建议。")
        hint.setObjectName("routeCommentsHint")
        hint.setWordWrap(True)
        heading = QVBoxLayout()
        heading.setContentsMargins(0, 0, 0, 0)
        heading.setSpacing(4)
        heading.addWidget(title)
        heading.addWidget(hint)

        scroll = QScrollArea()
        scroll.setObjectName("routeCommentsScroll")
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.cards_body)

        self.rating_input = QDoubleSpinBox()
        self.rating_input.setRange(0, 5)
        self.rating_input.setSingleStep(0.5)
        self.rating_input.setValue(5)
        self.rating_input.setObjectName("routeRatingInput")

        self.comment_input = QTextEdit()
        self.comment_input.setObjectName("routeCommentInput")
        self.comment_input.setPlaceholderText("写下你对这条路线的评价、提醒或建议...")
        self.comment_input.setFixedHeight(84)

        self.submit_button = QPushButton("提交评价")
        self.submit_button.setObjectName("routeCommentSubmit")
        self.submit_button.clicked.connect(self._submit)

        form = QFrame()
        form.setObjectName("routeCommentForm")
        form_header = QHBoxLayout()
        form_header.setContentsMargins(0, 0, 0, 0)
        form_title = QLabel("写评价")
        form_title.setObjectName("routeCommentPanelTitle")
        rating_label = QLabel("评分")
        rating_label.setObjectName("routeCommentFieldLabel")
        form_header.addWidget(form_title)
        form_header.addSpacing(12)
        form_header.addWidget(rating_label)
        form_header.addWidget(self.rating_input)
        form_header.addStretch()
        form_header.addWidget(self.submit_button)
        self.validation_hint = QLabel("")
        self.validation_hint.setObjectName("routeCommentValidation")
        self.validation_hint.hide()
        form_layout = QVBoxLayout(form)
        form_layout.setContentsMargins(14, 12, 14, 14)
        form_layout.setSpacing(10)
        form_layout.addLayout(form_header)
        form_layout.addWidget(self.comment_input)
        form_layout.addWidget(self.validation_hint)

        list_panel = QFrame()
        list_panel.setObjectName("routeCommentListPanel")
        list_header = QHBoxLayout()
        list_header.setContentsMargins(0, 0, 0, 0)
        self.list_title = QLabel("全部评价")
        self.list_title.setObjectName("routeCommentPanelTitle")
        list_header.addWidget(self.list_title)
        list_header.addStretch()
        list_layout = QVBoxLayout(list_panel)
        list_layout.setContentsMargins(14, 12, 14, 14)
        list_layout.setSpacing(10)
        list_layout.addLayout(list_header)
        list_layout.addWidget(scroll, 1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        layout.addLayout(heading)
        layout.addWidget(form)
        layout.addWidget(list_panel, 1)

    def set_reviews(self, reviews):
        count = len(reviews or [])
        self.list_title.setText(f"全部评价 · {count}条" if count else "全部评价")
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        if not reviews:
            empty = QLabel("还没有路线评价。你可以成为第一个评价这条路线的人。")
            empty.setObjectName("routeDetailEmptyText")
            empty.setWordWrap(True)
            self.cards_layout.addWidget(empty)
        else:
            for index, review in enumerate(reviews):
                self.cards_layout.addWidget(StampCommentCard(review, index))
        self.cards_layout.addStretch()

    def set_enabled(self, enabled):
        self.submit_button.setEnabled(enabled)
        self.rating_input.setEnabled(enabled)
        self.comment_input.setEnabled(enabled)

    def _submit(self):
        comment = self.comment_input.toPlainText().strip()
        if not comment:
            self.validation_hint.setText("请先填写评价内容。")
            self.validation_hint.show()
            self.comment_input.setFocus()
            return
        self.validation_hint.hide()
        self.review_submitted.emit(self.rating_input.value(), comment)


class RouteDetailWidget(RouteDetailPaper):
    back_requested = pyqtSignal()
    favorite_toggled = pyqtSignal()
    review_submitted = pyqtSignal(float, str)
    refresh_requested = pyqtSignal()
    comments_requested = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.route_id = None
        self.is_collected = False
        self._comments_loaded = False
        self._build_ui()
        self._clear_state()

    def _build_ui(self):
        self.hero = HeroStage()
        self.hero.back_requested.connect(self.back_requested.emit)
        self.hero.favorite_toggled.connect(self.favorite_toggled.emit)
        self.hero.refresh_requested.connect(self.refresh_requested.emit)
        self.hero.navigate_requested.connect(self._show_navigation_hint)
        self.hero.share_requested.connect(self._show_share_hint)

        self.toast = QLabel("")
        self.toast.setObjectName("routeDetailToast")
        self.toast.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.toast.hide()

        self.tab_bar = DetailTabBar()
        self.stack = QStackedWidget()
        self.stack.setObjectName("routeDetailStack")
        self.tab_bar.tab_changed.connect(self._set_tab)

        self.logbook = LogbookSection()
        self.comments = CommentsSection()
        self.comments.review_submitted.connect(self.review_submitted.emit)
        self.stack.addWidget(self.logbook)
        self.stack.addWidget(self.comments)

        scroll_body = QWidget()
        scroll_body.setObjectName("routeDetailContent")
        body_layout = QVBoxLayout(scroll_body)
        body_layout.setContentsMargins(22, 18, 22, 26)
        body_layout.setSpacing(16)
        body_layout.addWidget(self.hero)
        body_layout.addWidget(self.toast)
        body_layout.addWidget(self.tab_bar, alignment=Qt.AlignmentFlag.AlignLeft)
        body_layout.addWidget(self.stack, 1)

        scroll = QScrollArea()
        scroll.setObjectName("routeDetailScroll")
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(scroll_body)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(scroll)

    def show_route(self, data, is_collected=False):
        route = data["route"]
        pois = data["pois"]
        reviews = data.get("reviews") or []

        self.route_id = route["route_id"]
        self.is_collected = is_collected
        self._comments_loaded = bool(reviews)
        self.hero.set_route(route, is_collected=is_collected)
        self.logbook.set_route(route, pois)
        self.comments.set_reviews(reviews)
        self.comments.set_enabled(True)
        self.tab_bar.set_index(0)
        self.stack.setCurrentIndex(0)
        self.toast.hide()

    def set_reviews(self, reviews):
        self._comments_loaded = True
        self.comments.set_reviews(reviews or [])
        self.comments.set_enabled(True)

    def set_collected(self, is_collected):
        self.is_collected = is_collected
        self.hero.set_collected(is_collected)
        if is_collected:
            self._show_toast("已装订至你的个人主页书架")

    def set_back_tooltip(self, text):
        self.hero.set_back_tooltip(text)

    def _set_tab(self, index):
        self.stack.setCurrentIndex(index)
        self.tab_bar.set_index(index)
        if index == 1 and self.route_id and not self._comments_loaded:
            self.comments_requested.emit(self.route_id)

    def _clear_state(self):
        self.route_id = None
        self.is_collected = False
        self._comments_loaded = False
        self.hero.clear()
        self.logbook.clear()
        self.comments.set_reviews([])
        self.comments.set_enabled(False)

    def _show_navigation_hint(self):
        self._show_toast("漫游导航已准备好：跟着绿色脚印慢慢走。")

    def _show_share_hint(self):
        self._show_toast("分享明信片已生成，适合发给下一位同行者。")

    def _show_toast(self, text):
        self.toast.setText(text)
        self.toast.show()
