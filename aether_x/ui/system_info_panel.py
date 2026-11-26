from __future__ import annotations

from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QTextEdit, QVBoxLayout, QWidget

from aether_x.core.android_engine import AndroidEngine
from aether_x.core.config import ConfigManager


class SystemInfoPanel(QWidget):
    """Diagnóstico del puente ADB, QEMU y vista en tiempo real de build.prop virtual."""

    def __init__(self, config: ConfigManager, engine: AndroidEngine, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.config = config
        self.engine = engine

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        title = QLabel("Sistema Android x86_64, ADB y build.prop")
        title.setStyleSheet("font-size: 22px; font-weight: 800;")
        root.addWidget(title)

        card = QFrame()
        card.setStyleSheet("QFrame { background-color: #161920; border: 1px solid #272D3B; border-radius: 12px; } QLabel { border: none; color: #8E98AD; }")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(18, 16, 18, 16)
        c_lay.setSpacing(6)

        self.lbl_adb = QLabel()
        self.lbl_paths = QLabel(
            f"APKs: {config.apks_dir}  |  Imagen: {config.system_image_dir}  |  Platform-Tools: {config.platform_tools_dir}"
        )
        btn_probe = QPushButton("Reconectar Puente ADB")
        btn_probe.setProperty("accent", True)
        btn_probe.clicked.connect(self.refresh_info)
        c_lay.addWidget(self.lbl_adb)
        c_lay.addWidget(self.lbl_paths)
        c_lay.addWidget(btn_probe)
        root.addWidget(card)

        lbl_bp = QLabel("Contenido actual de system_image/build.prop:")
        lbl_bp.setStyleSheet("color: #00F0FF; font-weight: 700;")
        root.addWidget(lbl_bp)

        self.txt_build_prop = QTextEdit()
        self.txt_build_prop.setReadOnly(True)
        root.addWidget(self.txt_build_prop)
        self.refresh_info()

    def refresh_info(self) -> None:
        serial = self.engine.probe_adb_device()
        if serial:
            self.lbl_adb.setText(f"● ADB Conectado: {serial}")
            self.lbl_adb.setStyleSheet("color: #10E88A; font-weight: 700; border: none;")
        else:
            self.lbl_adb.setText("● Sin instancia ADB activa (Coloca adb.exe/emulator en /platform-tools/ o conecta un emulador)")
            self.lbl_adb.setStyleSheet("color: #FFB020; font-weight: 700; border: none;")

        self.txt_build_prop.setPlainText(self.config.write_virtual_build_prop())
