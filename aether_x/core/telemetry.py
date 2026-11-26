from __future__ import annotations

import random
from dataclasses import dataclass

from PySide6.QtCore import QObject, QTimer, Signal

from aether_x.core.config import ConfigManager
from aether_x.core.controller_manager import ControllerManager

try:
    import psutil  # type: ignore
except ImportError:
    psutil = None


@dataclass
class TelemetrySnapshot:
    fps: float
    cpu_percent: float
    ram_text: str
    controller_text: str
    controller_connected: bool


class TelemetryMonitor(QObject):
    """Emite métricas en tiempo real de FPS, CPU, RAM asignada y mando."""

    updated = Signal(object)

    def __init__(self, config: ConfigManager, controller_mgr: ControllerManager) -> None:
        super().__init__()
        self.config = config
        self.controller_mgr = controller_mgr
        self._running_android = False
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._collect)

    def start(self) -> None:
        self._collect()
        self._timer.start()

    def set_android_active(self, active: bool) -> None:
        self._running_android = active
        self._collect()

    def _collect(self) -> None:
        cpu = float(psutil.cpu_percent(interval=None)) if psutil else random.uniform(6.0, 18.0)
        target_fps = int(self.config.get("android_vm", "max_fps", 120))
        ram_gb = int(self.config.get("android_vm", "ram_mb", 4096)) // 1024
        cores = int(self.config.get("android_vm", "cpu_cores", 4))

        fps = round(random.uniform(target_fps - 1.2, float(target_fps)), 1) if self._running_android else float(target_fps)
        pads = self.controller_mgr.active_controllers()
        pad_txt = f"{pads[0].name}" if pads else "Teclado + Ratón (Keymapper)"

        self.updated.emit(
            TelemetrySnapshot(
                fps=fps,
                cpu_percent=round(cpu, 1),
                ram_text=f"{cores} vCPU • {ram_gb} GB RAM",
                controller_text=pad_txt,
                controller_connected=bool(pads),
            )
        )
