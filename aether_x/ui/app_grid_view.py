from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Property, QEasingCurve, QPointF, QPropertyAnimation, QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from aether_x.core.app_library import AndroidAppEntry
from aether_x.core.config import ConfigManager
from aether_x.ui.icons import vector_icon


def build_app_icon_pixmap(app_entry: AndroidAppEntry, size: int = 92) -> QPixmap:
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    clip = QPainterPath()
    clip.addRoundedRect(QRectF(0, 0, size, size), 20, 20)
    painter.setClipPath(clip)

    if app_entry.icon_path and Path(app_entry.icon_path).exists():
        loaded = QPixmap(app_entry.icon_path)
        if not loaded.isNull():
            painter.drawPixmap(
                0,
                0,
                loaded.scaled(
                    size,
                    size,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                ),
            )
            painter.end()
            return pix

    base = QColor.fromHsv(app_entry.accent_hue, 195, 75)
    bright = QColor.fromHsv(app_entry.accent_hue, 230, 235)
    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QColor("#121722"))
    grad.setColorAt(1.0, base)
    painter.fillRect(0, 0, size, size, grad)

    glow = QRadialGradient(QPointF(size * 0.7, size * 0.25), size * 0.7)
    glow.setColorAt(0.0, QColor(bright.red(), bright.green(), bright.blue(), 120))
    glow.setColorAt(1.0, QColor(0, 0, 0, 0))
    painter.fillRect(0, 0, size, size, glow)

    initials = "".join(w[0] for w in app_entry.app_name.split()[:2]).upper() or "AP"
    painter.setFont(QFont("Segoe UI", 26, QFont.Weight.Black))
    painter.setPen(QColor("#00F0FF"))
    painter.drawText(QRectF(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, initials)
    painter.end()
    return pix


class AndroidAppCard(QFrame):
    launched = Signal(object)

    def __init__(self, app_entry: AndroidAppEntry, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.app_entry = app_entry
        self._hover = 0.0
        self.setFixedSize(228, 224)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._anim = QPropertyAnimation(self, b"hover_factor", self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 16, 14, 14)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)

        icon_lbl = QLabel()
        icon_lbl.setPixmap(build_app_icon_pixmap(app_entry, 88))
        icon_lbl.setFixedSize(88, 88)
        layout.addWidget(icon_lbl, alignment=Qt.AlignmentFlag.AlignCenter)

        title = QLabel(app_entry.app_name)
        title.setStyleSheet("color: #F0F4F8; font-weight: 700; font-size: 13px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setText(title.fontMetrics().elidedText(app_entry.app_name, Qt.TextElideMode.ElideRight, 195))
        layout.addWidget(title)

        pkg = QLabel(app_entry.package_name)
        pkg.setStyleSheet("color: #5C6578; font-size: 10px;")
        pkg.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pkg.setText(pkg.fontMetrics().elidedText(app_entry.package_name, Qt.TextElideMode.ElideRight, 195))
        layout.addWidget(pkg)

        bottom = QHBoxLayout()
        badge = QLabel(f"{app_entry.fps_target} FPS")
        badge.setStyleSheet(
            "color: #10E88A; background: rgba(16,232,138,0.12); border: 1px solid #10E88A; "
            "border-radius: 5px; padding: 2px 7px; font-size: 10px; font-weight: 700;"
        )
        bottom.addWidget(badge)
        bottom.addStretch()
        cat = QLabel(f"⏱ {app_entry.formatted_playtime()}")
        cat.setStyleSheet("color: #8E98AD; font-size: 10px;")
        bottom.addWidget(cat)
        layout.addLayout(bottom)

    def get_hover_factor(self) -> float:
        return self._hover

    def set_hover_factor(self, v: float) -> None:
        self._hover = v
        self.update()

    hover_factor = Property(float, get_hover_factor, set_hover_factor)

    def enterEvent(self, event) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._hover)
        self._anim.setEndValue(1.0)
        self._anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._hover)
        self._anim.setEndValue(0.0)
        self._anim.start()
        super().leaveEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.launched.emit(self.app_entry)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        lift = self._hover * 4.0
        rect = QRectF(self.rect()).adjusted(2, 6 - lift, -2, -2 - lift)

        if self._hover > 0.02:
            painter.setPen(QPen(QColor(0, 240, 255, int(90 * self._hover)), 4.0))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect, 13.0, 13.0)

        bg = QColor("#222733") if self._hover > 0.5 else QColor("#161920")
        border = QColor("#00F0FF") if self._hover > 0.25 else QColor("#272D3B")
        painter.setBrush(bg)
        painter.setPen(QPen(border, 1.5))
        painter.drawRoundedRect(rect, 12.0, 12.0)
        painter.end()


class AppGridView(QWidget):
    """Cuadrícula de aplicaciones Android con botón Instalar APK y soporte Drag & Drop."""

    app_launched = Signal(object)
    apk_install_requested = Signal(Path)

    def __init__(self, config: ConfigManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.config = config
        self._apps: list[AndroidAppEntry] = []
        self._setup_ui()

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 16)
        root.setSpacing(16)

        header = QHBoxLayout()
        t_box = QVBoxLayout()
        h1 = QLabel("Mis Aplicaciones y Juegos Android")
        h1.setStyleSheet("font-size: 22px; font-weight: 800;")
        self.sub_lbl = QLabel("Arrastra un archivo .apk o .xapk en cualquier parte de la ventana para instalarlo")
        self.sub_lbl.setStyleSheet("color: #8E98AD; font-size: 12px;")
        t_box.addWidget(h1)
        t_box.addWidget(self.sub_lbl)
        header.addLayout(t_box)
        header.addStretch()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar juego o paquete...")
        self.search_input.setFixedWidth(240)
        self.search_input.textChanged.connect(self._render_grid)
        header.addWidget(self.search_input)

        self.btn_install_apk = QPushButton(" Instalar APK / XAPK")
        self.btn_install_apk.setIcon(vector_icon("apk", 16, "#0D0F12"))
        self.btn_install_apk.setProperty("accent", True)
        self.btn_install_apk.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_install_apk.clicked.connect(self._pick_apk)
        header.addWidget(self.btn_install_apk)
        root.addLayout(header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        self.grid_container = QWidget()
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setContentsMargins(4, 4, 4, 16)
        self.grid_layout.setSpacing(18)
        self.grid_layout.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        scroll.setWidget(self.grid_container)
        root.addWidget(scroll)

    def _pick_apk(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar paquete Android (.apk / .xapk)",
            str(self.config.apks_dir),
            "Paquetes Android (*.apk *.xapk)",
        )
        if file_path:
            self.apk_install_requested.emit(Path(file_path))

    def set_apps(self, apps: list[AndroidAppEntry]) -> None:
        self._apps = apps
        self._render_grid()

    def _render_grid(self) -> None:
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        q = self.search_input.text().strip().lower()
        filtered = [a for a in self._apps if not q or q in a.app_name.lower() or q in a.package_name.lower()]
        cols = max(1, (self.width() - 60) // 246)
        for idx, entry in enumerate(filtered):
            card = AndroidAppCard(entry, self.grid_container)
            card.launched.connect(self.app_launched.emit)
            self.grid_layout.addWidget(card, idx // cols, idx % cols)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self._apps:
            self._render_grid()
