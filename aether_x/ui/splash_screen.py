from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QGuiApplication, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QLabel, QProgressBar, QVBoxLayout, QWidget

from aether_x.core.android_engine import AndroidEngine
from aether_x.core.app_library import AppLibraryManager
from aether_x.core.config import ConfigManager
from aether_x.ui.logo_widget import AetherLogoWidget


class AetherSplashScreen(QWidget):
    """Pantalla de carga sin bordes para inicializar el motor Android x86_64 y ADB."""

    finished = Signal(list)

    def __init__(self, config: ConfigManager, engine: AndroidEngine, library: AppLibraryManager) -> None:
        super().__init__()
        self.config = config
        self.engine = engine
        self.library = library
        self._apps = []
        self._step_idx = 0

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.SplashScreen
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(560, 360)
        self._center()
        self._setup_ui()

        self._steps = [
            (25, "Inicializando hipervisor QEMU / Android x86_64...", lambda: self.config.write_virtual_build_prop()),
            (55, "Conectando puente ADB (Android Debug Bridge)...", lambda: self.engine.probe_adb_device()),
            (80, "Indexando aplicaciones .APK / .XAPK e iconos...", self._load_apps),
            (100, "Preparando Keymapper táctil y escritorio AETHER-X...", lambda: None),
        ]

    def _center(self) -> None:
        screen = QGuiApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            self.move(geo.x() + (geo.width() - self.width()) // 2, geo.y() + (geo.height() - self.height()) // 2)

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(42, 34, 42, 34)
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.logo = AetherLogoWidget(132, animated=True, parent=self)
        layout.addWidget(self.logo, alignment=Qt.AlignmentFlag.AlignCenter)

        title = QLabel("AETHER-X")
        f = QFont("Segoe UI", 24, QFont.Weight.Bold)
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 5.0)
        title.setFont(f)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        sub = QLabel("ANDROID 14 x86_64 GAMING ENGINE  •  v1.0.0")
        sub.setStyleSheet("color: #00F0FF; font-size: 11px; font-weight: 700; letter-spacing: 2px;")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(sub)
        layout.addSpacing(12)

        self.status_lbl = QLabel("Iniciando servicios...")
        self.status_lbl.setStyleSheet("color: #8E98AD; font-size: 12px;")
        self.status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_lbl)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(8)
        self.progress.setStyleSheet(
            "QProgressBar { background-color: #0D0F12; border: 1px solid #272D3B; border-radius: 4px; }"
            "QProgressBar::chunk { border-radius: 3px; background-color: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #0084FF, stop:1 #00F0FF); }"
        )
        layout.addWidget(self.progress)

    def _load_apps(self) -> None:
        self._apps = self.library.load_or_scan()

    def start_sequence(self) -> None:
        self.show()
        QTimer.singleShot(250, self._next)

    def _next(self) -> None:
        if self._step_idx >= len(self._steps):
            fade = QPropertyAnimation(self, b"windowOpacity", self)
            fade.setDuration(240)
            fade.setStartValue(1.0)
            fade.setEndValue(0.0)
            fade.finished.connect(self._done)
            fade.start()
            self._fade_anim = fade
            return

        val, msg, fn = self._steps[self._step_idx]
        self.status_lbl.setText(msg)
        fn()
        anim = QPropertyAnimation(self.progress, b"value", self)
        anim.setDuration(300)
        anim.setStartValue(self.progress.value())
        anim.setEndValue(val)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()
        self._anim = anim
        self._step_idx += 1
        QTimer.singleShot(400, self._next)

    def _done(self) -> None:
        self.logo.set_animated(False)
        self.close()
        self.finished.emit(self._apps)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        outer = QRectF(self.rect()).adjusted(6, 6, -6, -6)
        grad = QLinearGradient(outer.topLeft(), outer.bottomRight())
        grad.setColorAt(0.0, QColor("#161920"))
        grad.setColorAt(1.0, QColor("#0D0F12"))
        painter.setBrush(grad)
        painter.setPen(QPen(QColor(0, 240, 255, 165), 1.6))
        painter.drawRoundedRect(outer, 20.0, 20.0)
        painter.end()
