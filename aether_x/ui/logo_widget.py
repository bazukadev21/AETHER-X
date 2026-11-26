from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QConicalGradient,
    QIcon,
    QLinearGradient,
    QPainter,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
)
from PySide6.QtWidgets import QWidget


def paint_aether_logo(painter: QPainter, rect: QRectF, ring_angle: float = 0.0, pulse_phase: float = 0.5) -> None:
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    cx = rect.center().x()
    cy = rect.center().y()
    radius = min(rect.width(), rect.height()) * 0.46

    pulse_alpha = int(45 + 55 * (0.5 + 0.5 * math.sin(pulse_phase)))
    glow = QRadialGradient(QPointF(cx, cy), radius * 1.15)
    glow.setColorAt(0.0, QColor(0, 240, 255, pulse_alpha))
    glow.setColorAt(0.55, QColor(0, 140, 255, int(pulse_alpha * 0.45)))
    glow.setColorAt(1.0, QColor(0, 240, 255, 0))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(glow)
    painter.drawEllipse(QPointF(cx, cy), radius * 1.12, radius * 1.12)

    ring_rect = QRectF(cx - radius * 0.88, cy - radius * 0.88, radius * 1.76, radius * 1.76)
    conical = QConicalGradient(QPointF(cx, cy), -ring_angle)
    conical.setColorAt(0.0, QColor("#00F0FF"))
    conical.setColorAt(0.3, QColor("#0084FF"))
    conical.setColorAt(0.6, QColor(0, 240, 255, 25))
    conical.setColorAt(1.0, QColor("#00F0FF"))
    ring_pen = QPen(conical, max(2.2, radius * 0.085))
    ring_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(ring_pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawArc(ring_rect, int((-ring_angle) * 16), 275 * 16)

    hex_r = radius * 0.56
    hex_points = QPolygonF([
        QPointF(cx + hex_r * math.cos(math.radians(60 * i - 30)), cy + hex_r * math.sin(math.radians(60 * i - 30)))
        for i in range(6)
    ])
    hex_grad = QLinearGradient(cx - hex_r, cy - hex_r, cx + hex_r, cy + hex_r)
    hex_grad.setColorAt(0.0, QColor("#1B212E"))
    hex_grad.setColorAt(1.0, QColor("#0D0F12"))
    painter.setBrush(hex_grad)
    painter.setPen(QPen(QColor(0, 240, 255, 200), max(1.4, radius * 0.04)))
    painter.drawPolygon(hex_points)

    stroke = max(1.8, radius * 0.075)
    mono_pen = QPen(QColor("#00F0FF"), stroke)
    mono_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(mono_pen)
    apex = QPointF(cx, cy - hex_r * 0.46)
    painter.drawLine(apex, QPointF(cx - hex_r * 0.40, cy + hex_r * 0.38))
    painter.drawLine(apex, QPointF(cx + hex_r * 0.40, cy + hex_r * 0.38))

    painter.setPen(QPen(QColor("#F0F4F8"), stroke * 0.85, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(QPointF(cx - hex_r * 0.36, cy - hex_r * 0.02), QPointF(cx + hex_r * 0.36, cy + hex_r * 0.24))
    painter.drawLine(QPointF(cx + hex_r * 0.36, cy - hex_r * 0.02), QPointF(cx - hex_r * 0.36, cy + hex_r * 0.24))
    painter.restore()


def render_logo_pixmap(size: int = 128) -> QPixmap:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    paint_aether_logo(painter, QRectF(0, 0, size, size), ring_angle=35.0, pulse_phase=1.2)
    painter.end()
    return pixmap


def create_app_icon() -> QIcon:
    icon = QIcon()
    for sz in (16, 24, 32, 48, 64, 128, 256):
        icon.addPixmap(render_logo_pixmap(sz))
    return icon


class AetherLogoWidget(QWidget):
    def __init__(self, size: int = 120, animated: bool = True, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(size, size)
        self._angle = 0.0
        self._pulse = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        if animated:
            self._timer.start()

    def _tick(self) -> None:
        self._angle = (self._angle + 2.8) % 360.0
        self._pulse += 0.08
        self.update()

    def set_animated(self, enabled: bool) -> None:
        if enabled and not self._timer.isActive():
            self._timer.start()
        elif not enabled:
            self._timer.stop()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        paint_aether_logo(painter, QRectF(self.rect()), ring_angle=self._angle, pulse_phase=self._pulse)
        painter.end()
