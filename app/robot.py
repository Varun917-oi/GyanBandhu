"""Lightweight animated robot avatar drawn with Qt primitives."""
import math
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QWidget


class RobotAvatar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(260, 230)
        self.setMaximumSize(360, 310)
        self.phase = 0
        self.expression = "Idle"
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(40)

    def _tick(self):
        self.phase = (self.phase + 1) % 360
        self.update()

    def set_expression(self, value):
        self.expression = value
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        bob = math.sin(math.radians(self.phase * 2)) * 4
        cx, cy = w / 2, h / 2 + bob
        glow = QRadialGradient(cx, cy, min(w, h) * .47)
        glow.setColorAt(0, QColor(62, 91, 190, 65))
        glow.setColorAt(1, QColor(13, 22, 38, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(glow)
        p.drawEllipse(int(cx-w*.43), int(cy-h*.45), int(w*.86), int(h*.9))
        p.setBrush(QColor("#172640"))
        p.setPen(QPen(QColor("#5878df"), 2.2))
        p.drawRoundedRect(int(cx-78), int(cy-62), 156, 126, 48, 48)
        p.setBrush(QColor("#243a60"))
        p.drawRoundedRect(int(cx-91), int(cy-20), 13, 39, 6, 6)
        p.drawRoundedRect(int(cx+78), int(cy-20), 13, 39, 6, 6)
        eye_y = int(cy - 17)
        eye_color = QColor("#9bb1ff")
        if self.expression == "Thinking":
            eye_color = QColor("#c1b2ff")
        elif self.expression == "Error":
            eye_color = QColor("#ff8c91")
        elif self.expression == "Listening":
            eye_color = QColor("#a0ffcf")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(eye_color)
        p.drawRoundedRect(int(cx-43), eye_y, 25, 9, 4, 4)
        p.drawRoundedRect(int(cx+18), eye_y, 25, 9, 4, 4)
        p.setPen(QPen(QColor("#88a2ff"), 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        if self.expression == "Speaking":
            p.setBrush(QColor("#88a2ff"))
            p.drawEllipse(int(cx-8), int(cy+9), 16, 12 + int(abs(math.sin(math.radians(self.phase*7)))*7))
        elif self.expression == "Error":
            p.drawLine(int(cx-12), int(cy+14), int(cx+12), int(cy+8))
        else:
            p.drawArc(int(cx-15), int(cy+5), 30, 20, 205*16, 130*16)
        p.setPen(QPen(QColor("#6687ed"), 2))
        p.drawLine(int(cx), int(cy-64), int(cx), int(cy-78))
        p.setBrush(QColor("#9bb1ff"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(int(cx-5), int(cy-85), 10, 10)
        p.end()
