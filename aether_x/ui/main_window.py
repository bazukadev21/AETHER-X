from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QSizeGrip,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from aether_x.core.android_engine import AndroidEngine, ApkInstallWorker, ApkMetadata
from aether_x.core.app_library import AndroidAppEntry, AppLibraryManager
from aether_x.core.config import ConfigManager
from aether_x.core.controller_manager import ConnectedController, ControllerManager
from aether_x.core.telemetry import TelemetryMonitor, TelemetrySnapshot
from aether_x.ui.android_viewport import AndroidViewportPanel
from aether_x.ui.app_grid_view import AppGridView
from aether_x.ui.icons import vector_icon
from aether_x.ui.logo_widget import create_app_icon
from aether_x.ui.settings_panel import SettingsPanel
from aether_x.ui.sidebar import SidebarMenu
from aether_x.ui.system_info_panel import SystemInfoPanel
from aether_x.ui.title_bar import CustomTitleBar


class FloatingToast(QFrame):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setFixedSize(370, 62)
        self.hide()
        self.setStyleSheet(
            "FloatingToast { background-color: rgba(22, 25, 32, 245); border: 1.5px solid #00F0FF; border-radius: 12px; } "
            "QLabel { border: none; }"
        )
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 8, 14, 8)
        row.setSpacing(12)
        self.icon_lbl = QLabel()
        self.icon_lbl.setPixmap(vector_icon("apk", 24, "#00F0FF").pixmap(24, 24))
        row.addWidget(self.icon_lbl)
        col = QVBoxLayout()
        self.title_lbl = QLabel()
        self.title_lbl.setStyleSheet("color: #00F0FF; font-weight: 800; font-size: 12px;")
        self.sub_lbl = QLabel()
        self.sub_lbl.setStyleSheet("color: #F0F4F8; font-size: 11px;")
        col.addWidget(self.title_lbl)
        col.addWidget(self.sub_lbl)
        row.addLayout(col, stretch=1)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(3600)
        self._timer.timeout.connect(self.hide)

    def show_msg(self, title: str, subtitle: str, icon_name: str = "apk") -> None:
        self.icon_lbl.setPixmap(vector_icon(icon_name, 24, "#00F0FF").pixmap(24, 24))
        self.title_lbl.setText(title)
        self.sub_lbl.setText(subtitle)
        p = self.parentWidget()
        if p:
            self.move(p.width() - self.width() - 24, p.height() - self.height() - 48)
        self.show()
        self.raise_()
        self._timer.start()


class MainWindow(QMainWindow):
    """Ventana unificada de AETHER-X Android Emulator con Drag & Drop APK/XAPK."""

    def __init__(
        self,
        config: ConfigManager,
        engine: AndroidEngine,
        library: AppLibraryManager,
        initial_apps: list[AndroidAppEntry],
    ) -> None:
        super().__init__()
        self.config = config
        self.engine = engine
        self.library = library
        self._install_workers: list[ApkInstallWorker] = []

        self.setWindowTitle("AETHER-X Android Emulator")
        self.setWindowIcon(create_app_icon())
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setMinimumSize(1120, 700)
        self.resize(1320, 800)
        self.setAcceptDrops(True)

        shell = QWidget()
        shell.setObjectName("MainShell")
        self.setCentralWidget(shell)

        root_layout = QVBoxLayout(shell)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        self.title_bar = CustomTitleBar(self)
        self.title_bar.minimize_clicked.connect(self.showMinimized)
        self.title_bar.maximize_clicked.connect(lambda: self.showNormal() if self.isMaximized() else self.showMaximized())
        self.title_bar.close_clicked.connect(self.close)
        root_layout.addWidget(self.title_bar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self.sidebar = SidebarMenu(self)
        self.sidebar.tab_changed.connect(self._on_tab)
        body.addWidget(self.sidebar)

        self.stack = QStackedWidget()
        self.app_grid = AppGridView(config)
        self.app_grid.set_apps(initial_apps)
        self.app_grid.app_launched.connect(self._launch_app)
        self.app_grid.apk_install_requested.connect(self._install_apk_file)

        self.android_viewport = AndroidViewportPanel(config, engine)
        self.android_viewport.install_apk_requested.connect(self._install_apk_file)
        self.android_viewport.back_to_library.connect(self._go_library)

        self.settings_panel = SettingsPanel(config)
        self.settings_panel.profile_or_perf_changed.connect(self.engine.apply_build_prop_to_adb)

        self.sys_panel = SystemInfoPanel(config, engine)

        self.stack.addWidget(self.app_grid)
        self.stack.addWidget(self.android_viewport)
        self.stack.addWidget(self.settings_panel)
        self.stack.addWidget(self.sys_panel)
        body.addWidget(self.stack)
        root_layout.addLayout(body, stretch=1)

        status_bar = QFrame()
        status_bar.setFixedHeight(32)
        status_bar.setStyleSheet("QFrame { background-color: #0D0F12; border-top: 1px solid #272D3B; } QLabel { font-size: 11px; color: #8E98AD; }")
        sb = QHBoxLayout(status_bar)
        sb.setContentsMargins(16, 0, 6, 0)
        sb.setSpacing(20)

        self.lbl_profile = QLabel()
        self.lbl_fps = QLabel()
        self.lbl_vm = QLabel()
        self.lbl_pad = QLabel()
        sb.addWidget(self.lbl_profile)
        sb.addWidget(self.lbl_fps)
        sb.addWidget(self.lbl_vm)
        sb.addStretch()
        sb.addWidget(self.lbl_pad)
        sb.addWidget(QSizeGrip(status_bar))
        root_layout.addWidget(status_bar)

        self.toast = FloatingToast(shell)
        self.controller_mgr = ControllerManager()
        self.controller_mgr.controller_connected.connect(self._on_pad_connected)
        self.controller_mgr.controller_disconnected.connect(self._on_pad_disconnected)
        self.controller_mgr.start()

        self.telemetry = TelemetryMonitor(config, self.controller_mgr)
        self.telemetry.updated.connect(self._on_telemetry)
        self.telemetry.start()

    def _on_tab(self, idx: int) -> None:
        self.stack.setCurrentIndex(idx)
        self.telemetry.set_android_active(idx == 1)
        if idx == 3:
            self.sys_panel.refresh_info()

    def _go_library(self) -> None:
        self.sidebar.set_active_tab(0)
        self._on_tab(0)

    def _launch_app(self, app_entry: AndroidAppEntry) -> None:
        self.sidebar.set_active_tab(1)
        self._on_tab(1)
        self.android_viewport.launch_android_app(app_entry)

    def _install_apk_file(self, file_path: Path) -> None:
        self.toast.show_msg("Instalando Paquete", f"Procesando {file_path.name}...", "apk")
        worker = ApkInstallWorker(self.engine, file_path)
        worker.progress_status.connect(lambda msg: self.toast.show_msg("Instalador APK/XAPK", msg, "apk"))
        worker.installed_ok.connect(self._on_apk_installed)
        worker.install_failed.connect(lambda err: self.toast.show_msg("Error de Instalación", err, "apk"))
        self._install_workers.append(worker)
        worker.start()

    def _on_apk_installed(self, meta: ApkMetadata) -> None:
        updated = self.library.register_installed_apk(meta)
        self.app_grid.set_apps(updated)
        self.toast.show_msg("Aplicación Instalada", f"{meta.app_name} añadida a la biblioteca", "android")

    def _on_pad_connected(self, ctrl: ConnectedController) -> None:
        self.toast.show_msg("Mando Plug & Play", f"{ctrl.name} listo para Android", "gamepad")

    def _on_pad_disconnected(self, ctrl: ConnectedController) -> None:
        self.toast.show_msg("Mando Desconectado", f"{ctrl.name} desconectado", "gamepad")

    def _on_telemetry(self, snap: TelemetrySnapshot) -> None:
        prof = self.config.get("android_vm", "device_profile", "ASUS ROG Phone 8 Pro")
        self.lbl_profile.setText(f"Dispositivo: {prof}")
        self.lbl_profile.setStyleSheet("color: #00F0FF; font-weight: 700; font-size: 11px;")
        self.lbl_fps.setText(f"FPS: {snap.fps:.1f}")
        self.lbl_vm.setText(f"{snap.ram_text}  •  Host CPU: {snap.cpu_percent:.1f}%")
        self.lbl_pad.setText(f"● {snap.controller_text}")
        self.lbl_pad.setStyleSheet(
            f"color: {'#10E88A' if snap.controller_connected else '#8E98AD'}; font-weight: 600; font-size: 11px;"
        )

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.toLocalFile().lower().endswith((".apk", ".xapk")):
                    event.acceptProposedAction()
                    return

    def dropEvent(self, event: QDropEvent) -> None:
        for url in event.mimeData().urls():
            path = Path(url.toLocalFile())
            if path.suffix.lower() in (".apk", ".xapk"):
                self._install_apk_file(path)

    def closeEvent(self, event) -> None:
        self.engine.shutdown()
        super().closeEvent(event)
