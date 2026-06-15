from PyQt6.QtCore import QPropertyAnimation, pyqtProperty
from PyQt6.QtGui import QColor, QPainter
from PyQt6.QtWidgets import QPushButton


class FootstepButton(QPushButton):
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self._step_opacity = 0.0
        self._animation = QPropertyAnimation(self, b"stepOpacity", self)
        self._animation.setDuration(180)

    def get_step_opacity(self):
        return self._step_opacity

    def set_step_opacity(self, value):
        self._step_opacity = value
        self.update()

    stepOpacity = pyqtProperty(float, get_step_opacity, set_step_opacity)

    def enterEvent(self, event):
        self._animate_to(1.0)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._animate_to(0.0)
        super().leaveEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        if self._step_opacity <= 0.02 or not self.isEnabled():
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        color = QColor(255, 250, 243, int(72 * self._step_opacity))
        painter.setPen(color)
        painter.setBrush(color)

        start_x = self.width() - 46
        center_y = self.height() // 2
        painter.drawEllipse(start_x, center_y - 7, 7, 11)
        painter.drawEllipse(start_x + 14, center_y + 1, 7, 11)
        painter.drawEllipse(start_x + 26, center_y - 8, 7, 11)

    def _animate_to(self, value):
        self._animation.stop()
        self._animation.setStartValue(self._step_opacity)
        self._animation.setEndValue(value)
        self._animation.start()
