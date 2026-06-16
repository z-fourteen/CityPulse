import math
from pathlib import Path

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import QWidget


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class ExploreMapCanvas(QWidget):
    point_selected = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("exploreMapCanvas")
        self.setMouseTracking(True)
        self.points = []
        self.route_points = []
        self.heat_mode = "hot"
        self.selected_poi_id = None
        self._phase = 0.0
        self._hover_poi_id = None
        self._zoom = 1.0
        self._offset = QPointF(0, 0)
        self.fallback_reason = ""
        self._last_drag_pos = None
        self._screen_points = {}
        self._texture = QPixmap(str(PROJECT_ROOT / "client" / "resources" / "auth" / "paper_texture.png"))

        self._timer = QTimer(self)
        self._timer.setInterval(42)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def set_points(self, points):
        self.points = list(points)
        self._screen_points.clear()
        self.update()

    def set_fallback_reason(self, reason):
        self.fallback_reason = str(reason or "")
        self.update()

    def set_heat_mode(self, mode):
        self.heat_mode = mode
        self.update()

    def set_route_points(self, route_points):
        self.route_points = list(route_points or [])
        self.update()

    def select_poi(self, poi_id):
        self.selected_poi_id = poi_id
        self.update()

    def reset_view(self):
        self._zoom = 1.0
        self._offset = QPointF(0, 0)
        self.update()

    def zoom_in(self):
        self._zoom = min(2.2, self._zoom * 1.16)
        self.update()

    def zoom_out(self):
        self._zoom = max(0.72, self._zoom / 1.16)
        self.update()

    def _tick(self):
        self._phase = (self._phase + 0.045) % (math.pi * 2)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._paint_paper(painter)
        self._paint_fake_streets(painter)
        self._screen_points = self._project_all_points()
        self._paint_route(painter)
        self._paint_points(painter)
        self._paint_compass_hint(painter)
        self._paint_fallback_reason(painter)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            point = self._hit_test(event.position())
            if point:
                self.selected_poi_id = point["poi_id"]
                self.point_selected.emit(point)
                self.update()
                return
            self._last_drag_pos = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._last_drag_pos is not None:
            delta = event.position() - self._last_drag_pos
            self._offset += delta
            self._last_drag_pos = event.position()
            self.update()
            return

        point = self._hit_test(event.position())
        next_hover = point["poi_id"] if point else None
        if next_hover != self._hover_poi_id:
            self._hover_poi_id = next_hover
            self.setCursor(Qt.CursorShape.PointingHandCursor if point else Qt.CursorShape.ArrowCursor)
            self.update()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._last_drag_pos = None
        self.setCursor(Qt.CursorShape.ArrowCursor)
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        if event.angleDelta().y() > 0:
            self.zoom_in()
        else:
            self.zoom_out()

    def _paint_paper(self, painter):
        rect = QRectF(self.rect())
        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        gradient.setColorAt(0.0, QColor("#eee4cf"))
        gradient.setColorAt(0.52, QColor("#e4d4b8"))
        gradient.setColorAt(1.0, QColor("#d9c59d"))
        painter.fillRect(rect, gradient)

        if not self._texture.isNull():
            painter.setOpacity(0.24)
            painter.drawTiledPixmap(self.rect(), self._texture)
            painter.setOpacity(1.0)

        painter.setPen(QPen(QColor(108, 78, 44, 46), 1))
        for inset in (10, 15, 21):
            painter.drawRoundedRect(self.rect().adjusted(inset, inset, -inset, -inset), 18, 18)

    def _paint_fake_streets(self, painter):
        painter.save()
        painter.translate(self._offset)
        painter.scale(self._zoom, self._zoom)

        w = self.width() / self._zoom
        h = self.height() / self._zoom
        base = QPointF(-self._offset.x() / self._zoom, -self._offset.y() / self._zoom)

        painter.setPen(QPen(QColor("#c8b891"), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        street_paths = [
            [(0.05, 0.22), (0.24, 0.26), (0.48, 0.20), (0.76, 0.31), (0.96, 0.27)],
            [(0.02, 0.56), (0.19, 0.49), (0.38, 0.54), (0.58, 0.47), (0.95, 0.51)],
            [(0.16, 0.08), (0.22, 0.30), (0.20, 0.58), (0.31, 0.91)],
            [(0.62, 0.08), (0.58, 0.28), (0.67, 0.52), (0.60, 0.88)],
            [(0.41, 0.10), (0.48, 0.34), (0.43, 0.66), (0.52, 0.94)],
        ]
        for path_points in street_paths:
            path = QPainterPath()
            first = QPointF(base.x() + path_points[0][0] * w, base.y() + path_points[0][1] * h)
            path.moveTo(first)
            for x, y in path_points[1:]:
                path.lineTo(QPointF(base.x() + x * w, base.y() + y * h))
            painter.drawPath(path)

        painter.setPen(QPen(QColor("#d7caa8"), 1.1, Qt.PenStyle.DotLine, Qt.PenCapStyle.RoundCap))
        for i in range(8):
            y = base.y() + (0.13 + i * 0.105) * h
            painter.drawLine(QPointF(base.x() + 0.07 * w, y), QPointF(base.x() + 0.91 * w, y + math.sin(i) * 16))

        painter.restore()

    def _paint_route(self, painter):
        if len(self.route_points) < 2:
            return

        projected = []
        lookup = {point["poi_id"]: self._screen_points.get(point["poi_id"]) for point in self.points}
        for point in self.route_points:
            pos = lookup.get(point.get("poi_id"))
            if pos is None:
                pos = self._project(point)
            projected.append(pos)

        painter.setPen(QPen(QColor(115, 87, 51, 168), 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        for start, end in zip(projected, projected[1:]):
            painter.drawLine(start, end)

        painter.setPen(QPen(QColor(255, 248, 223, 205), 1.4, Qt.PenStyle.DashLine, Qt.PenCapStyle.RoundCap))
        for start, end in zip(projected, projected[1:]):
            painter.drawLine(start, end)

    def _paint_points(self, painter):
        pulse = (math.sin(self._phase) + 1) / 2
        font = QFont(self.font())
        font.setPointSize(9)
        font.setBold(True)
        painter.setFont(font)

        ordered = sorted(self.points, key=lambda item: item.get("score", 0))
        for point in ordered:
            pos = self._screen_points.get(point["poi_id"])
            if pos is None:
                continue

            score = float(point.get("score") or 0)
            hidden = bool(point.get("is_hidden"))
            selected = point["poi_id"] == self.selected_poi_id
            hovered = point["poi_id"] == self._hover_poi_id

            if self.heat_mode == "hidden":
                pin_size = 8 + min(3, max(0, 4 - point.get("route_count", 0)))
                fill = QColor("#944717" if hidden else "#b9773d")
                glow = QColor(214, 177, 99, 72 if hidden else 44)
            else:
                pin_size = 7 + min(4, score / 30)
                fill = QColor("#b9773d")
                glow = QColor(164, 91, 42, 56)

            if selected or hovered:
                pin_size += 2

            self._draw_pin_marker(
                painter,
                pos,
                pin_size,
                fill,
                glow,
                pulse,
                selected=selected,
                hovered=hovered,
            )

            if hovered or selected:
                label = painter.fontMetrics().elidedText(point["poi_name"], Qt.TextElideMode.ElideRight, 118)
                text_rect = QRectF(pos.x() + pin_size + 6, pos.y() - 22, 128, 30)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(255, 250, 239, 218))
                painter.drawRoundedRect(text_rect, 8, 8)
                painter.setPen(QColor("#3a3026"))
                painter.drawText(text_rect.adjusted(8, 0, -8, 0), Qt.AlignmentFlag.AlignVCenter, label)

    def _paint_compass_hint(self, painter):
        box = QRectF(self.width() - 92, 28, 48, 48)
        painter.setBrush(QColor(97, 66, 35, 190))
        painter.setPen(QPen(QColor(236, 199, 128, 190), 1))
        painter.drawEllipse(box)
        center = box.center()
        painter.setPen(QPen(QColor("#f5dfad"), 2))
        painter.drawLine(center, QPointF(center.x(), center.y() - 15))
        painter.drawLine(center, QPointF(center.x() + 8, center.y() + 11))
        painter.drawLine(center, QPointF(center.x() - 8, center.y() + 11))
        painter.setPen(QColor("#f8e8c0"))
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, "N")

    def _paint_fallback_reason(self, painter):
        if not self.fallback_reason:
            return

        text = "高德地图未显示，当前为本地备用地图。\n" + self.fallback_reason
        rect = QRectF(28, 26, min(620, self.width() - 160), 64)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 250, 239, 226))
        painter.drawRoundedRect(rect, 12, 12)

        font = QFont(self.font())
        font.setPointSize(9)
        painter.setFont(font)
        painter.setPen(QColor("#6b3b18"))
        painter.drawText(rect.adjusted(14, 9, -14, -9), Qt.AlignmentFlag.AlignVCenter, text)

    def _project_all_points(self):
        return {point["poi_id"]: self._project(point) for point in self.points}

    def _draw_pin_marker(self, painter, pos, pin_size, fill, glow, pulse, selected=False, hovered=False):
        glow_radius = pin_size * (1.1 + 0.12 * pulse)
        if selected or hovered:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(glow.red(), glow.green(), glow.blue(), 72 if selected else 42))
            painter.drawEllipse(QPointF(pos.x(), pos.y() - pin_size * 0.22), glow_radius, glow_radius)

        path = self._pin_path(pos, pin_size)
        fill_color = QColor(fill)
        fill_color.setAlpha(228 if selected else (212 if hovered else 188))
        painter.setPen(QPen(QColor(255, 250, 234, 210), 1.05 if selected else 0.9))
        painter.setBrush(fill_color)
        painter.drawPath(path)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#fff8ea"))
        dot_radius = max(1.2, pin_size * 0.18)
        painter.drawEllipse(QPointF(pos.x(), pos.y() - pin_size * 0.26), dot_radius, dot_radius)

    def _pin_path(self, pos, pin_size):
        width = pin_size * 0.72
        height = pin_size * 1.36
        tip_y = pos.y() + height * 0.32
        top_y = pos.y() - height * 0.58
        left_x = pos.x() - width * 0.54
        right_x = pos.x() + width * 0.54
        control_y = pos.y() + height * 0.1
        path = QPainterPath(QPointF(pos.x(), tip_y))
        path.cubicTo(
            QPointF(left_x, control_y),
            QPointF(left_x, top_y),
            QPointF(pos.x(), top_y),
        )
        path.cubicTo(
            QPointF(right_x, top_y),
            QPointF(right_x, control_y),
            QPointF(pos.x(), tip_y),
        )
        return path

    def _project(self, point):
        all_points = self.points or [point]
        lats = [float(item.get("latitude") or 0) for item in all_points]
        lngs = [float(item.get("longitude") or 0) for item in all_points]
        min_lat, max_lat = min(lats), max(lats)
        min_lng, max_lng = min(lngs), max(lngs)
        if abs(max_lat - min_lat) < 0.0001:
            max_lat += 0.01
            min_lat -= 0.01
        if abs(max_lng - min_lng) < 0.0001:
            max_lng += 0.01
            min_lng -= 0.01

        pad = 72
        usable_w = max(1, self.width() - pad * 2)
        usable_h = max(1, self.height() - pad * 2)
        lng = float(point.get("longitude") or min_lng)
        lat = float(point.get("latitude") or min_lat)
        x = pad + (lng - min_lng) / (max_lng - min_lng) * usable_w
        y = pad + (max_lat - lat) / (max_lat - min_lat) * usable_h

        center = QPointF(self.width() / 2, self.height() / 2)
        scaled = center + (QPointF(x, y) - center) * self._zoom + self._offset
        return scaled

    def _hit_test(self, pos):
        target = QPointF(pos)
        for point in sorted(self.points, key=lambda item: item.get("score", 0), reverse=True):
            screen = self._screen_points.get(point["poi_id"])
            if screen is None:
                continue
            if self.heat_mode == "hidden":
                radius = 10 + min(3, max(0, 4 - point.get("route_count", 0)))
            else:
                radius = 9 + min(4, float(point.get("score") or 0) / 35)
            marker_center = QPointF(screen.x(), screen.y() - radius * 0.18)
            if math.hypot(target.x() - marker_center.x(), target.y() - marker_center.y()) <= radius:
                return point
        return None
