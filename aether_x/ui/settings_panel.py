from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QSlider,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from aether_x.core.config import DEVICE_PROFILES, ConfigManager


class SettingsPanel(QWidget):
    """Configuración Avanzada: Rendimiento Virtual Android (CPU/RAM/FPS/Perfil), Gráficos y Audio."""

    profile_or_perf_changed = Signal()

    def __init__(self, config: ConfigManager, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.config = config
        self._setup_ui()

    def _setup_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        title = QLabel("Ajustes de Rendimiento Virtual y Dispositivo")
        title.setStyleSheet("font-size: 22px; font-weight: 800;")
        sub = QLabel("Asigna núcleos CPU, RAM, FPS máximos y modelo emulado (build.prop) para tus juegos Android.")
        sub.setStyleSheet("color: #8E98AD; font-size: 12px;")
        root.addWidget(title)
        root.addWidget(sub)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_performance_tab(), "  Rendimiento & Teléfono  ")
        self.tabs.addTab(self._build_graphics_tab(), "  Gráficos  ")
        self.tabs.addTab(self._build_audio_tab(), "  Audio & Sensibilidad  ")
        root.addWidget(self.tabs)

    def _build_performance_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        form = QFormLayout()
        form.setSpacing(16)

        self.cmb_cores = QComboBox()
        for c in (1, 2, 4, 6, 8):
            self.cmb_cores.addItem(f"{c} Cores (vCPU)", c)
        cur_cores = int(self.config.get("android_vm", "cpu_cores", 4))
        idx_c = self.cmb_cores.findData(cur_cores)
        if idx_c >= 0:
            self.cmb_cores.setCurrentIndex(idx_c)
        self.cmb_cores.currentIndexChanged.connect(
            lambda: self._update_vm("cpu_cores", self.cmb_cores.currentData())
        )
        form.addRow("Asignación de CPU:", self.cmb_cores)

        self.cmb_ram = QComboBox()
        for gb in (2, 4, 6, 8, 12, 16):
            self.cmb_ram.addItem(f"{gb} GB RAM ({gb * 1024} MB)", gb * 1024)
        cur_ram = int(self.config.get("android_vm", "ram_mb", 4096))
        idx_r = self.cmb_ram.findData(cur_ram)
        if idx_r >= 0:
            self.cmb_ram.setCurrentIndex(idx_r)
        self.cmb_ram.currentIndexChanged.connect(
            lambda: self._update_vm("ram_mb", self.cmb_ram.currentData())
        )
        form.addRow("Memoria RAM Virtual:", self.cmb_ram)

        self.cmb_fps = QComboBox()
        for fps in (60, 90, 120, 240):
            self.cmb_fps.addItem(f"{fps} FPS Máximos", fps)
        cur_fps = int(self.config.get("android_vm", "max_fps", 120))
        idx_f = self.cmb_fps.findData(cur_fps)
        if idx_f >= 0:
            self.cmb_fps.setCurrentIndex(idx_f)
        self.cmb_fps.currentIndexChanged.connect(
            lambda: self._update_vm("max_fps", self.cmb_fps.currentData())
        )
        form.addRow("Tasa de Cuadros (FPS):", self.cmb_fps)

        self.cmb_device = QComboBox()
        self.cmb_device.addItems(list(DEVICE_PROFILES.keys()))
        self.cmb_device.setCurrentText(self.config.get("android_vm", "device_profile", "ASUS ROG Phone 8 Pro"))
        self.cmb_device.currentTextChanged.connect(lambda v: self._update_vm("device_profile", v))
        form.addRow("Perfil de Teléfono (build.prop):", self.cmb_device)

        self.cmb_res = QComboBox()
        self.cmb_res.addItems(["1280x720 (HD)", "1920x1080 (FHD+)", "2560x1440 (2K QHD)"])
        self.cmb_res.setCurrentText(self.config.get("android_vm", "resolution", "1920x1080 (FHD+)"))
        self.cmb_res.currentTextChanged.connect(lambda v: self._update_vm("resolution", v))
        form.addRow("Resolución de Pantalla:", self.cmb_res)

        layout.addLayout(form)
        layout.addStretch()
        return page

    def _update_vm(self, key: str, value) -> None:
        self.config.set("android_vm", key, value)
        self.profile_or_perf_changed.emit()

    def _build_graphics_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        form = QFormLayout()
        form.setSpacing(16)

        cmb_api = QComboBox()
        cmb_api.addItems(["Vulkan", "DirectX 12 (ANGLE)", "OpenGL ES 3.2"])
        cmb_api.setCurrentText(self.config.get("graphics", "backend", "Vulkan"))
        cmb_api.currentTextChanged.connect(lambda v: self.config.set("graphics", "backend", v))
        form.addRow("Motor Gráfico:", cmb_api)

        cmb_astc = QComboBox()
        cmb_astc.addItems(["Hardware GPU", "Software Decodificado", "Desactivado"])
        cmb_astc.setCurrentText(self.config.get("graphics", "astc_textures", "Hardware GPU"))
        cmb_astc.currentTextChanged.connect(lambda v: self.config.set("graphics", "astc_textures", v))
        form.addRow("Texturas ASTC:", cmb_astc)

        chk_vsync = QCheckBox("Activar V-Sync en Viewport")
        chk_vsync.setChecked(bool(self.config.get("graphics", "vsync", True)))
        chk_vsync.toggled.connect(lambda v: self.config.set("graphics", "vsync", v))
        form.addRow("Sincronización:", chk_vsync)

        layout.addLayout(form)
        layout.addStretch()
        return page

    def _build_audio_tab(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        form = QFormLayout()
        form.setSpacing(16)

        vol_row = QHBoxLayout()
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(0, 100)
        slider.setValue(int(self.config.get("audio", "master_volume", 85)))
        lbl_v = QLabel(f"{slider.value()}%")
        lbl_v.setStyleSheet("color: #00F0FF; font-weight: 700;")
        slider.valueChanged.connect(lambda v: (lbl_v.setText(f"{v}%"), self.config.set("audio", "master_volume", v)))
        vol_row.addWidget(slider)
        vol_row.addWidget(lbl_v)
        form.addRow("Volumen Maestro:", vol_row)

        sens_row = QHBoxLayout()
        s_aim = QSlider(Qt.Orientation.Horizontal)
        s_aim.setRange(50, 300)
        s_aim.setValue(int(float(self.config.get("controls", "aim_sensitivity", 1.35)) * 100))
        lbl_s = QLabel(f"{s_aim.value() / 100:.2f}x")
        lbl_s.setStyleSheet("color: #00F0FF; font-weight: 700;")
        s_aim.valueChanged.connect(
            lambda v: (lbl_s.setText(f"{v / 100:.2f}x"), self.config.set("controls", "aim_sensitivity", round(v / 100, 2)))
        )
        sens_row.addWidget(s_aim)
        sens_row.addWidget(lbl_s)
        form.addRow("Sensibilidad Mira Libre (F1):", sens_row)

        layout.addLayout(form)
        layout.addStretch()
        return page
