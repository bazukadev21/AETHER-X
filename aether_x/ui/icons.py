from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF


def render_vector_pixmap(name: str, size: int = 24, color: str = "#F0F4F8") -> QPixmap:
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(color), max(1.6, size * 0.085))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    s = float(size)
    m = s * 0.16
    w = s - 2 * m

    if name == "library":
        cell = w * 0.43
        gap = w - 2 * cell
        for r in range(2):
            for c in range(2):
                painter.drawRoundedRect(QRectF(m + c * (cell + gap), m + r * (cell + gap), cell, cell), 2.2, 2.2)
    elif name == "android":
        painter.drawRoundedRect(QRectF(s * 0.24, s * 0.34, s * 0.52, s * 0.46), 4, 4)
        painter.drawArc(QRectF(s * 0.26, s * 0.14, s * 0.48, s * 0.36), 0, 180 * 16)
        painter.drawLine(QPointF(s * 0.36, s * 0.12), QPointF(s * 0.42, s * 0.20))
        painter.drawLine(QPointF(s * 0.64, s * 0.12), QPointF(s * 0.58, s * 0.20))
    elif name == "settings":
        cx, cy = s / 2.0, s / 2.0
        painter.drawEllipse(QPointF(cx, cy), w * 0.2, w * 0.2)
        painter.drawEllipse(QPointF(cx, cy), w * 0.42, w * 0.42)
        for ang in range(0, 360, 45):
            painter.save()
            painter.translate(cx, cy)
            painter.rotate(ang)
            painter.drawLine(QPointF(0, -w * 0.42), QPointF(0, -w * 0.52))
            painter.restore()
    elif name == "bios":
        painter.drawRoundedRect(QRectF(s * 0.26, s * 0.26, s * 0.48, s * 0.48), 3.0, 3.0)
        painter.drawRect(QRectF(s * 0.38, s * 0.38, s * 0.24, s * 0.24))
    elif name == "apk":
        painter.drawRoundedRect(QRectF(s * 0.22, m, s * 0.56, w), 3.0, 3.0)
        painter.drawLine(QPointF(s * 0.50, s * 0.34), QPointF(s * 0.50, s * 0.66))
        painter.drawLine(QPointF(s * 0.38, s * 0.54), QPointF(s * 0.50, s * 0.66))
        painter.drawLine(QPointF(s * 0.62, s * 0.54), QPointF(s * 0.50, s * 0.66))
    elif name == "gamepad":
        painter.drawRoundedRect(QRectF(m, s * 0.28, w, s * 0.46), s * 0.18, s * 0.18)
        painter.drawLine(QPointF(s * 0.30, s * 0.44), QPointF(s * 0.30, s * 0.58))
        painter.drawLine(QPointF(s * 0.23, s * 0.51), QPointF(s * 0.37, s * 0.51))
    elif name == "crosshair":
        cx, cy = s / 2.0, s / 2.0
        painter.drawEllipse(QPointF(cx, cy), w * 0.34, w * 0.34)
        painter.drawLine(QPointF(cx, m), QPointF(cx, s - m))
        painter.drawLine(QPointF(m, cy), QPointF(s - m, cy))
    elif name == "shake":
        painter.drawRoundedRect(QRectF(s * 0.32, m, s * 0.36, w), 3.0, 3.0)
        painter.drawLine(QPointF(s * 0.16, s * 0.35), QPointF(s * 0.22, s * 0.50))
        painter.drawLine(QPointF(s * 0.84, s * 0.35), QPointF(s * 0.78, s * 0.50))
    elif name == "vol_up":
        painter.drawPolygon(QPolygonF([QPointF(m, s * 0.42), QPointF(s * 0.40, s * 0.42), QPointF(s * 0.58, s * 0.24), QPointF(s * 0.58, s * 0.76), QPointF(s * 0.40, s * 0.58), QPointF(m, s * 0.58)]))
        painter.drawLine(QPointF(s * 0.70, s * 0.50), QPointF(s * 0.86, s * 0.50))
        painter.drawLine(QPointF(s * 0.78, s * 0.42), QPointF(s * 0.78, s * 0.58))
    elif name == "vol_down":
        painter.drawPolygon(QPolygonF([QPointF(m, s * 0.42), QPointF(s * 0.40, s * 0.42), QPointF(s * 0.58, s * 0.24), QPointF(s * 0.58, s * 0.76), QPointF(s * 0.40, s * 0.58), QPointF(m, s * 0.58)]))
        painter.drawLine(QPointF(s * 0.70, s * 0.50), QPointF(s * 0.86, s * 0.50))
    elif name == "rotate":
        painter.drawArc(QRectF(m, m, w, w), 40 * 16, 270 * 16)
        painter.drawLine(QPointF(s * 0.72, s * 0.20), QPointF(s * 0.78, s * 0.34))
        painter.drawLine(QPointF(s * 0.63, s * 0.34), QPointF(s * 0.78, s * 0.34))
    elif name == "camera":
        painter.drawRoundedRect(QRectF(m, s * 0.30, w, s * 0.48), 3.0, 3.0)
        painter.drawEllipse(QPointF(s * 0.50, s * 0.54), s * 0.14, s * 0.14)
    elif name == "folder":
        painter.drawPolygon(QPolygonF([QPointF(m, s * 0.25), QPointF(s * 0.42, s * 0.25), QPointF(s * 0.50, s * 0.34), QPointF(s - m, s * 0.34), QPointF(s - m, s - m), QPointF(m, s - m)]))
    elif name == "back":
        painter.drawLine(QPointF(s * 0.66, s * 0.24), QPointF(s * 0.34, s * 0.50))
        painter.drawLine(QPointF(s * 0.34, s * 0.50), QPointF(s * 0.66, s * 0.76))
    elif name == "home":
        painter.drawEllipse(QPointF(s * 0.50, s * 0.50), w * 0.38, w * 0.38)
    elif name == "recents":
        painter.drawRoundedRect(QRectF(s * 0.26, s * 0.26, s * 0.48, s * 0.48), 3.0, 3.0)
    elif name == "fullscreen":
        for sx, sy, dx, dy in ((m, m, 1, 1), (s - m, m, -1, 1), (m, s - m, 1, -1), (s - m, s - m, -1, -1)):
            painter.drawLine(QPointF(sx, sy), QPointF(sx + dx * s * 0.18, sy))
            painter.drawLine(QPointF(sx, sy), QPointF(sx, sy + dy * s * 0.18))
    elif name == "minimize":
        painter.drawLine(QPointF(s * 0.26, s * 0.55), QPointF(s * 0.74, s * 0.55))
    elif name == "maximize":
        painter.drawRect(QRectF(s * 0.28, s * 0.28, s * 0.44, s * 0.44))
    elif name == "close":
        painter.drawLine(QPointF(s * 0.28, s * 0.28), QPointF(s * 0.72, s * 0.72))
        painter.drawLine(QPointF(s * 0.72, s * 0.28), QPointF(s * 0.28, s * 0.72))

    painter.end()
    return pixmap


def vector_icon(name: str, size: int = 20, color: str = "#F0F4F8") -> QIcon:
    return QIcon(render_vector_pixmap(name, size=size, color=color))
