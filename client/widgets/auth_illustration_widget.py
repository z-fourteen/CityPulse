from PyQt6.QtCore import QPropertyAnimation, Qt, pyqtProperty
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QWidget


class AuthIllustrationWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._glow = 0.35
        self.setMinimumHeight(230)

        self._glow_animation = QPropertyAnimation(self, b"glow", self)
        self._glow_animation.setStartValue(0.28)
        self._glow_animation.setEndValue(0.72)
        self._glow_animation.setDuration(2400)
        self._glow_animation.setLoopCount(-1)
        self._glow_animation.start()

    def get_glow(self):
        return self._glow

    def set_glow(self, value):
        self._glow = value
        self.update()

    glow = pyqtProperty(float, get_glow, set_glow)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()

        self._draw_background_wash(painter, w, h)
        self._draw_tree_canopy(painter, w, h)
        self._draw_stone_path(painter, w, h)
        self._draw_building(painter, w, h)
        self._draw_lamp(painter, w, h)

    def _draw_background_wash(self, painter, w, h):
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#f4dfbf"))
        painter.drawRoundedRect(0, 0, w, h, 18, 18)

        painter.setBrush(QColor(255, 245, 218, 86))
        painter.drawEllipse(int(w * 0.48), int(h * 0.06), int(w * 0.58), int(h * 0.48))
        painter.setBrush(QColor(120, 136, 98, 32))
        painter.drawEllipse(int(w * -0.05), int(h * 0.03), int(w * 0.56), int(h * 0.42))

    def _draw_tree_canopy(self, painter, w, h):
        leaf_pen = QPen(QColor("#6f7d54"), 2)
        leaf_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(leaf_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        for i in range(5):
            x = int(w * (0.08 + i * 0.08))
            y = int(h * (0.12 + (i % 2) * 0.04))
            path = QPainterPath()
            path.moveTo(x, y)
            path.cubicTo(x + 22, y - 22, x + 56, y - 12, x + 72, y + 10)
            painter.drawPath(path)

        trunk_pen = QPen(QColor("#8a6b45"), 3)
        painter.setPen(trunk_pen)
        painter.drawLine(int(w * 0.16), int(h * 0.08), int(w * 0.12), int(h * 0.82))

    def _draw_stone_path(self, painter, w, h):
        path = QPainterPath()
        path.moveTo(int(w * 0.30), int(h * 0.98))
        path.lineTo(int(w * 0.48), int(h * 0.55))
        path.lineTo(int(w * 0.64), int(h * 0.55))
        path.lineTo(int(w * 0.88), int(h * 0.98))
        path.closeSubpath()

        painter.setPen(QPen(QColor("#7f9095"), 1))
        painter.setBrush(QColor("#cad2cf"))
        painter.drawPath(path)

        seam_pen = QPen(QColor("#829095"), 1)
        painter.setPen(seam_pen)
        for i in range(5):
            y = int(h * (0.62 + i * 0.08))
            painter.drawLine(int(w * 0.42 - i * 10), y, int(w * 0.72 + i * 18), y)
        for i in range(4):
            x = int(w * (0.49 + i * 0.06))
            painter.drawLine(x, int(h * 0.58), x + i * 12, int(h * 0.98))

        painter.setBrush(QColor("#788862"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(int(w * 0.37), int(h * 0.78), 9, 4)
        painter.drawEllipse(int(w * 0.69), int(h * 0.68), 7, 3)

    def _draw_building(self, painter, w, h):
        base_x = int(w * 0.47)
        base_y = int(h * 0.28)
        base_w = int(w * 0.35)
        base_h = int(h * 0.36)

        painter.setPen(QPen(QColor("#8b735d"), 2))
        painter.setBrush(QColor("#efe1cb"))
        painter.drawRoundedRect(base_x, base_y, base_w, base_h, 8, 8)

        painter.setBrush(QColor("#d3b891"))
        painter.drawRect(base_x + 18, base_y + 46, base_w - 36, 8)

        painter.setBrush(QColor("#fff3cf"))
        painter.drawRoundedRect(base_x + 24, base_y + 22, 42, 34, 4, 4)
        painter.drawRoundedRect(base_x + base_w - 66, base_y + 22, 42, 34, 4, 4)

        painter.setBrush(QColor("#9f7650"))
        painter.drawRoundedRect(base_x + int(base_w * 0.42), base_y + int(base_h * 0.55), 38, 62, 5, 5)

        painter.setPen(QPen(QColor("#7c654e"), 2))
        painter.drawLine(base_x + 20, base_y + 12, base_x + base_w - 20, base_y + 12)
        painter.drawLine(base_x + 30, base_y, base_x + base_w - 30, base_y)

    def _draw_lamp(self, painter, w, h):
        x = int(w * 0.74)
        y = int(h * 0.36)
        alpha = int(80 + self._glow * 120)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 190, 100, alpha))
        painter.drawEllipse(x - 28, y - 28, 56, 56)

        painter.setPen(QPen(QColor("#6d5844"), 2))
        painter.drawLine(x, y + 12, x, int(h * 0.73))
        painter.drawLine(x - 13, y + 12, x + 13, y + 12)

        painter.setBrush(QColor("#f3bc68"))
        painter.setPen(QPen(QColor("#6d5844"), 1))
        painter.drawRoundedRect(x - 10, y - 7, 20, 22, 4, 4)
