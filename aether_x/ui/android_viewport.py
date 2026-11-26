from __future__ import annotations

import math
import os
import platform
import subprocess
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QFileDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from aether_x.core.android_engine import AndroidEngine
from aether_x.core.app_library import AndroidAppEntry
from aether_x.core.config import ConfigManager
from aether_x.ui.android_sidebar import AndroidSidebar
from aether_x.ui.keymapper_overlay import KeymapperOverlay


class AndroidScreenCanvas(QWidget):
    """Superficie Android incrustada o visor virtual interactivo en tiempo real."""

    def __init__(self, config: ConfigManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.config = config
        self.active_app: AndroidAppEntry | None = None
        self.landscape = True
        self._phase = 0.0
        self._shake_frames = 0
        self._banner = "Instancia Android 14 x86_64 lista"

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _tick(self) -> None:
        self._phase += 0.03
        if self._shake_frames > 0:
            self._shake_frames -= 1
        self.update()

    def trigger_shake_visual(self) -> None:
        self._shake_frames = 18

    def set_banner(self, text: str) -> None:
        self._banner = text
        self.update()

    def set_app(self, app_entry: AndroidAppEntry) -> None:
        self.active_app = app_entry
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#07080A"))

        w, h = float(self.width()), float(self.height())
        target = 16.0 / 9.0 if self.landscape else 9.0 / 16.0
        if (w / max(1.0, h)) > target:
            sw, sh = h * target, h
        else:
            sw, sh = w, w / target

        ox = (w - sw) / 2.0 + (math.sin(self._shake_frames * 2.2) * 10.0 if self._shake_frames else 0.0)
        oy = (h - sh) / 2.0
        vp = QRectF(ox, oy, sw, sh)

        grad = QLinearGradient(vp.topLeft(), vp.bottomRight())
        grad.setColorAt(0.0, QColor("#0D0F12"))
        grad.setColorAt(0.5, QColor("#121D2D"))
        grad.setColorAt(1.0, QColor("#0D0F12"))
        painter.setBrush(grad)
        painter.setPen(QPen(QColor("#272D3B"), 1.5))
        painter.drawRoundedRect(vp, 12.0, 12.0)

        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.setPen(QColor("#8E98AD"))
        profile = self.config.get("android_vm", "device_profile", "ASUS ROG Phone 8 Pro")
        fps = self.config.get("android_vm", "max_fps", 120)
        painter.drawText(QRectF(vp.left() + 16, vp.top() + 8, vp.width() - 32, 22), Qt.AlignmentFlag.AlignLeft, f"{profile}  •  Android 14")
        painter.drawText(QRectF(vp.left() + 16, vp.top() + 8, vp.width() - 32, 22), Qt.AlignmentFlag.AlignRight, f"{fps} FPS  |  Wi-Fi 6E  |  100%")

        cx, cy = vp.center().x(), vp.center().y()
        title = self.active_app.app_name if self.active_app else "Escritorio Android 14 (AETHER-X)"
        pkg = self.active_app.package_name if self.active_app else "com.aether.launcher"

        painter.setPen(QPen(QColor(0, 240, 255, 110), 1.6))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        r = 68.0 + math.sin(self._phase * 2.0) * 6.0
        painter.drawEllipse(QPointF(cx, cy - 16), r, r)

        painter.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        painter.setPen(QColor("#F0F4F8"))
        painter.drawText(QRectF(vp.left() + 20, cy - 34, vp.width() - 40, 36), Qt.AlignmentFlag.AlignCenter, title)

        painter.setFont(QFont("Consolas", 10))
        painter.setPen(QColor("#00F0FF"))
        painter.drawText(QRectF(vp.left() + 20, cy + 6, vp.width() - 40, 24), Qt.AlignmentFlag.AlignCenter, pkg)

        painter.setFont(QFont("Segoe UI", 10))
        painter.setPen(QColor("#8E98AD"))
        painter.drawText(QRectF(vp.left() + 20, vp.bottom() - 34, vp.width() - 40, 24), Qt.AlignmentFlag.AlignCenter, self._banner)
        painter.end()


class AndroidViewportPanel(QWidget):
    """Viewport unificado de AETHER-X con pantalla Android embebida, Keymapper y barra lateral."""

    install_apk_requested = Signal(Path)
    back_to_library = Signal()

    def __init__(self, config: ConfigManager, engine: AndroidEngine, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.config = config
        self.engine = engine
        self._embedded_container: QWidget | None = None
        self._started_vm = False

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        top_bar = QFrame()
        top_bar.setFixedHeight(40)
        top_bar.setStyleSheet("QFrame { background-color: #161920; border-bottom: 1px solid #272D3B; }")
        tb = QHBoxLayout(top_bar)
        tb.setContentsMargins(14, 4, 14, 4)

        btn_back = QPushButton("← Biblioteca")
        btn_back.clicked.connect(self.back_to_library.emit)
        self.lbl_app = QLabel("Instancia Android x86_64")
        self.lbl_app.setStyleSheet("color: #00F0FF; font-weight: 700; border: none;")
        self.lbl_hint = QLabel("F1: Mira Libre  |  WASD: Joystick")
        self.lbl_hint.setStyleSheet("color: #8E98AD; font-size: 11px; border: none;")

        tb.addWidget(btn_back)
        tb.addSpacing(12)
        tb.addWidget(self.lbl_app)
        tb.addStretch()
        tb.addWidget(self.lbl_hint)
        root.addWidget(top_bar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self.stage = QWidget()
        self.screen_canvas = AndroidScreenCanvas(config, self.stage)
        self.keymapper = KeymapperOverlay(config, engine.touch_injector, "global", self.stage)
        self.keymapper.hud_feedback.connect(self.screen_canvas.set_banner)

        self.sidebar_right = AndroidSidebar(self)
        self.sidebar_right.action_triggered.connect(self._handle_sidebar_action)

        body.addWidget(self.stage, stretch=1)
        body.addWidget(self.sidebar_right)
        root.addLayout(body, stretch=1)

        self.engine.embedded_surface_ready.connect(self._attach_embedded_window)
        self.engine.vm_status_changed.connect(lambda _ok, msg: self.screen_canvas.set_banner(msg))

    def launch_android_app(self, app_entry: AndroidAppEntry) -> None:
        self.lbl_app.setText(f"{app_entry.app_name} ({app_entry.package_name})")
        self.screen_canvas.set_app(app_entry)
        self.keymapper.set_package(app_entry.package_name)
        if not self._started_vm:
            self._started_vm = True
            self.engine.start_android_instance(self.stage)
        self.engine.launch_app_package(app_entry.package_name)
        self.keymapper.setFocus()

    def _attach_embedded_window(self, container: QWidget) -> None:
        if self._embedded_container is not None:
            self._embedded_container.deleteLater()
        self._embedded_container = container
        container.setParent(self.stage)
        container.setGeometry(self.stage.rect())
        container.show()
        self.keymapper.raise_()

    def _handle_sidebar_action(self, action_id: str) -> None:
        inj = self.engine.touch_injector
        if action_id == "keymapper":
            self.keymapper.toggle_edit_mode()
        elif action_id == "aim_f1":
            self.keymapper.set_aim_mode(not self.keymapper.aim_mode)
        elif action_id == "shake":
            self.engine.trigger_shake()
            self.screen_canvas.trigger_shake_visual()
            self.screen_canvas.set_banner("Acelerómetro: Shake enviado")
        elif action_id == "vol_up":
            inj.keyevent(24)
            self.screen_canvas.set_banner("Volumen + (KeyEvent 24)")
        elif action_id == "vol_down":
            inj.keyevent(25)
            self.screen_canvas.set_banner("Volumen - (KeyEvent 25)")
        elif action_id == "rotate":
            self.screen_canvas.landscape = not self.screen_canvas.landscape
            self.engine.set_rotation(self.screen_canvas.landscape)
            self.screen_canvas.set_banner(
                "Orientación: Horizontal" if self.screen_canvas.landscape else "Orientación: Vertical"
            )
            self.screen_canvas.update()
        elif action_id == "screenshot":
            out = self.config.screenshots_dir / f"android_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            self.stage.grab().save(str(out), "PNG")
            self.screen_canvas.set_banner(f"Captura guardada: {out.name}")
        elif action_id == "install_apk":
            file_path, _ = QFileDialog.getOpenFileName(
                self, "Instalar APK / XAPK", str(self.config.apks_dir), "Android (*.apk *.xapk)"
            )
            if file_path:
                self.install_apk_requested.emit(Path(file_path))
        elif action_id == "shared_folder":
            shared = self.engine.sync_shared_folder()
            if platform.system() == "Windows":
                os.startfile(str(shared))
            else:
                subprocess.Popen(["xdg-open", str(shared)])
            self.screen_canvas.set_banner(f"Carpeta compartida abierta: {shared}")
        elif action_id == "back":
            inj.keyevent(4)
            self.screen_canvas.set_banner("Botón Atrás (KeyEvent 4)")
        elif action_id == "home":
            inj.keyevent(3)
            self.screen_canvas.set_banner("Inicio Android (KeyEvent 3)")
        elif action_id == "recents":
            inj.keyevent(187)
            self.screen_canvas.set_banner("Multitarea Android (KeyEvent 187)")

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        rect = self.stage.rect()
        self.screen_canvas.setGeometry(rect)
        if self._embedded_container is not None:
            self._embedded_container.setGeometry(rect)
        self.keymapper.setGeometry(rect)
        self.keymapper.raise_()
