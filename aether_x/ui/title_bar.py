from __future__ import annotations

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from aether_x.ui.icons import vector_icon
from aether_x.ui.logo_widget import render_logo_pixmap


class CustomTitleBar(QWidget):
    minimize_clicked = Signal()
    maximize_clicked = Signal()
    close_clicked = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(44)
        self._drag_pos: QPoint | None = None
        self.setStyleSheet("CustomTitleBar { background-color: #0D0F12; border-bottom: 1px solid #272D3B; }")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 0, 8, 0)
        layout.setSpacing(10)

        logo_lbl = QLabel()
        logo_lbl.setPixmap(render_logo_pixmap(26))
        logo_lbl.setFixedSize(26, 26)
        layout.addWidget(logo_lbl)

        brand = QLabel("AETHER-X")
        brand.setStyleSheet("color: #F0F4F8; font-weight: 800; font-size: 13px; letter-spacing: 2px;")
        layout.addWidget(brand)

        badge = QLabel("ANDROID 14 x86_64")
        badge.setStyleSheet(
            "color: #00F0FF; background-color: rgba(0, 240, 255, 0.10); border: 1px solid rgba(0, 240, 255, 0.35); "
            "border-radius: 5px; padding: 2px 7px; font-size: 10px; font-weight: 700;"
        )
        layout.addWidget(badge)
        layout.addStretch()

        self.btn_min = self._ctrl_btn("minimize", "#222733")
        self.btn_max = self._ctrl_btn("maximize", "#222733")
        self.btn_close = self._ctrl_btn("close", "#FF3B5C")

        self.btn_min.clicked.connect(self.minimize_clicked.emit)
        self.btn_max.clicked.connect(self.maximize_clicked.emit)
        self.btn_close.clicked.connect(self.close_clicked.emit)
        layout.addWidget(self.btn_min)
        layout.addWidget(self.btn_max)
        layout.addWidget(self.btn_close)

    def _ctrl_btn(self, icon_name: str, hover_bg: str) -> QPushButton:
        btn = QPushButton()
        btn.setIcon(vector_icon(icon_name, 14, "#8E98AD"))
        btn.setFixedSize(36, 30)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(
            f"QPushButton {{ background: transparent; border: none; border-radius: 6px; }} "
            f"QPushButton:hover {{ background-color: {hover_bg}; }}"
        )
        return btn

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and not self.window().isMaximized():
            self._drag_pos = event.globalPosition().toPoint() - self.window().frameGeometry().topLeft()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.window().move(event.globalPosition().toPoint() - self._drag_pos)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_pos = None

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.maximize_clicked.emit()
