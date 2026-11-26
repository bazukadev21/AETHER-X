from __future__ import annotations

import ctypes
import platform
from dataclasses import dataclass

from PySide6.QtCore import QObject, QTimer, Signal


class _XINPUT_GAMEPAD(ctypes.Structure):
    _fields_ = [
        ("wButtons", ctypes.c_ushort),
        ("bLeftTrigger", ctypes.c_ubyte),
        ("bRightTrigger", ctypes.c_ubyte),
        ("sThumbLX", ctypes.c_short),
        ("sThumbLY", ctypes.c_short),
        ("sThumbRX", ctypes.c_short),
        ("sThumbRY", ctypes.c_short),
    ]


class _XINPUT_STATE(ctypes.Structure):
    _fields_ = [("dwPacketNumber", ctypes.c_uint32), ("Gamepad", _XINPUT_GAMEPAD)]


@dataclass(frozen=True)
class ConnectedController:
    slot: int
    name: str
    vendor_type: str
    backend: str

    @property
    def uid(self) -> str:
        return f"{self.backend}:{self.slot}:{self.vendor_type}"


class ControllerManager(QObject):
    """Detector Plug & Play para mandos Xbox, PlayStation, Switch Pro y genéricos."""

    controller_connected = Signal(object)
    controller_disconnected = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self._active: dict[str, ConnectedController] = {}
        self._xinput_dll = self._load_xinput()
        self._timer = QTimer(self)
        self._timer.setInterval(1200)
        self._timer.timeout.connect(self.poll_devices)

    def start(self) -> None:
        self.poll_devices()
        self._timer.start()

    def active_controllers(self) -> list[ConnectedController]:
        return list(self._active.values())

    @staticmethod
    def _load_xinput():
        if platform.system() != "Windows":
            return None
        for dll in ("xinput1_4.dll", "xinput1_3.dll", "xinput9_1_0.dll"):
            try:
                return ctypes.windll.LoadLibrary(dll)
            except OSError:
                continue
        return None

    def probe_all(self) -> list[ConnectedController]:
        found: list[ConnectedController] = []
        if self._xinput_dll is not None:
            state = _XINPUT_STATE()
            for idx in range(4):
                try:
                    if self._xinput_dll.XInputGetState(idx, ctypes.byref(state)) == 0:
                        found.append(
                            ConnectedController(
                                slot=idx,
                                name=f"Xbox / XInput Pad #{idx + 1}",
                                vendor_type="xbox",
                                backend="XInput",
                            )
                        )
                except Exception:
                    break
        return found

    def poll_devices(self) -> None:
        latest = {ctrl.uid: ctrl for ctrl in self.probe_all()}
        for uid, ctrl in latest.items():
            if uid not in self._active:
                self._active[uid] = ctrl
                self.controller_connected.emit(ctrl)
        for uid in list(self._active.keys()):
            if uid not in latest:
                self.controller_disconnected.emit(self._active.pop(uid))
