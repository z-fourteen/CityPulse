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
                self.selected_poi_id = self._point_key(point)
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
        next_hover = self._point_key(point) if point else None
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
        lookup = {self._point_key(point): self._screen_points.get(self._point_key(point)) for point in self.points}
        for point in self.route_points:
            pos = lookup.get(self._point_key(point))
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
            point_key = self._point_key(point)
            pos = self._screen_points.get(point_key)
            if pos is None:
                continue

            score = float(point.get("score") or 0)
            hidden = bool(point.get("is_hidden"))
            selected = point_key == self.selected_poi_id
            hovered = point_key == self._hover_poi_id

            if self.heat_mode == "hidden":
                radius = 5.2 + min(1.6, max(0, 4 - point.get("route_count", 0)) * 0.35)
                fill = QColor("#7f9a8a" if hidden else "#aab9ad")
                ring = QColor(127, 154, 138, 98 if hidden else 58)
            else:
                heat = int(point.get("heat_percent") or 0)
                radius = 5.8 + min(4.8, heat / 18)
                fill = QColor("#944717" if heat >= 78 else "#b9873e" if heat >= 42 else "#7f9a8a")
                ring = QColor(fill)
                ring.setAlpha(72)

            if selected or hovered:
                radius += 1.8

            ring_radius = radius + 2.2 + pulse * 1.4
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(ring, 1.4))
            painter.drawEllipse(pos, ring_radius, ring_radius)

            fill.setAlpha(220 if self.heat_mode == "hot" else 206)
            painter.setBrush(fill)
            painter.setPen(QPen(QColor("#fff8e8"), 1.35))
            painter.drawEllipse(pos, radius, radius)

            if selected:
                painter.setPen(QPen(QColor("#2f5d50"), 2.0))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(pos, radius + 4.2, radius + 4.2)

            if hovered or selected:
                label = painter.fontMetrics().elidedText(point["poi_name"], Qt.TextElideMode.ElideRight, 118)
                text_rect = QRectF(pos.x() + radius + 7, pos.y() - 15, 128, 30)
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
        return {self._point_key(point): self._project(point) for point in self.points}

    def _point_key(self, point):
        if point.get("marker_key"):
            return str(point["marker_key"])
        if point.get("poi_id") is not None:
            return f"poi:{point['poi_id']}"
        return f"point:{point.get('poi_name') or point.get('display_name') or 'corner'}:{point.get('latitude')}:{point.get('longitude')}"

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
            screen = self._screen_points.get(self._point_key(point))
            if screen is None:
                continue
            if self.heat_mode == "hidden":
                radius = 6.8 + min(1.6, max(0, 4 - point.get("route_count", 0)) * 0.3)
            else:
                radius = 7.0 + min(1.4, float(point.get("score") or 0) / 120)
            if math.hypot(target.x() - screen.x(), target.y() - screen.y()) <= radius:
                return point
        return None
