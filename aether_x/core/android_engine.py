from __future__ import annotations

import ctypes
import json
import platform
import re
import shutil
import subprocess
import tempfile
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, QThread, QTimer, Qt, Signal
from PySide6.QtGui import QWindow
from PySide6.QtWidgets import QWidget

from aether_x.core.config import DEVICE_PROFILES, ConfigManager

try:
    from androguard.core.apk import APK  # type: ignore
except Exception:
    APK = None


@dataclass
class ApkMetadata:
    package_name: str
    app_name: str
    version_name: str
    icon_path: str
    source_path: str


def _find_hwnd_for_pid(pid: int) -> int | None:
    if platform.system() != "Windows":
        return None
    user32 = ctypes.windll.user32
    found: list[int] = []
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def cb(hwnd, _lparam) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        proc_id = ctypes.c_uint32()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(proc_id))
        if proc_id.value == pid:
            found.append(int(hwnd))
            return False
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    return found[0] if found else None


def _strip_window_borders(hwnd: int) -> None:
    if platform.system() != "Windows":
        return
    user32 = ctypes.windll.user32
    GWL_STYLE = -16
    WS_CAPTION = 0x00C00000
    WS_THICKFRAME = 0x00040000
    style = user32.GetWindowLongW(hwnd, GWL_STYLE)
    user32.SetWindowLongW(hwnd, GWL_STYLE, style & ~(WS_CAPTION | WS_THICKFRAME))


class AdbTouchInjector(QObject):
    """Inyector táctil de baja latencia usando tubería persistente de adb shell / sendevent."""

    touch_dispatched = Signal(str)

    def __init__(self, adb_exe: Path | None, serial: str = "") -> None:
        super().__init__()
        self.adb_exe = adb_exe
        self.serial = serial
        self._shell_proc: subprocess.Popen | None = None
        self._touch_dev = "/dev/input/event1"
        self._tracking_id = 100

    def update_connection(self, adb_exe: Path | None, serial: str) -> None:
        self.adb_exe = adb_exe
        self.serial = serial
        self._restart_shell()

    def _restart_shell(self) -> None:
        self.close()
        if not self.adb_exe or not self.adb_exe.exists() or not self.serial:
            return
        try:
            self._shell_proc = subprocess.Popen(
                [str(self.adb_exe), "-s", self.serial, "shell"],
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if platform.system() == "Windows" else 0,
            )
        except Exception:
            self._shell_proc = None

    def _send_cmd(self, command: str) -> None:
        self.touch_dispatched.emit(command)
        if self._shell_proc and self._shell_proc.stdin and self._shell_proc.poll() is None:
            try:
                self._shell_proc.stdin.write(command + "\n")
                self._shell_proc.stdin.flush()
            except Exception:
                self._shell_proc = None

    def tap(self, x: int, y: int) -> None:
        self._send_cmd(f"input tap {x} {y}")

    def swipe(self, x1: int, y1: int, x2: int, y2: int, duration_ms: int = 80) -> None:
        self._send_cmd(f"input swipe {x1} {y1} {x2} {y2} {duration_ms}")

    def touch_down(self, slot: int, x: int, y: int) -> None:
        self._tracking_id += 1
        d = self._touch_dev
        cmds = (
            f"sendevent {d} 3 47 {slot};"
            f"sendevent {d} 3 57 {self._tracking_id};"
            f"sendevent {d} 3 53 {x};"
            f"sendevent {d} 3 54 {y};"
            f"sendevent {d} 1 330 1;"
            f"sendevent {d} 0 0 0"
        )
        self._send_cmd(cmds)

    def touch_move(self, slot: int, x: int, y: int) -> None:
        d = self._touch_dev
        cmds = (
            f"sendevent {d} 3 47 {slot};"
            f"sendevent {d} 3 53 {x};"
            f"sendevent {d} 3 54 {y};"
            f"sendevent {d} 0 0 0"
        )
        self._send_cmd(cmds)

    def touch_up(self, slot: int) -> None:
        d = self._touch_dev
        cmds = (
            f"sendevent {d} 3 47 {slot};"
            f"sendevent {d} 3 57 -1;"
            f"sendevent {d} 1 330 0;"
            f"sendevent {d} 0 0 0"
        )
        self._send_cmd(cmds)

    def keyevent(self, code: int) -> None:
        self._send_cmd(f"input keyevent {code}")

    def close(self) -> None:
        if self._shell_proc is not None:
            try:
                self._shell_proc.terminate()
            except Exception:
                pass
            self._shell_proc = None


class ApkInstallWorker(QThread):
    """Extrae metadatos/icono oficial e instala .apk o .xapk vía ADB en segundo plano."""

    progress_status = Signal(str)
    installed_ok = Signal(object)
    install_failed = Signal(str)

    def __init__(self, engine: AndroidEngine, package_file: Path) -> None:
        super().__init__()
        self.engine = engine
        self.package_file = package_file

    def run(self) -> None:
        try:
            self.progress_status.emit(f"Analizando paquete {self.package_file.name}...")
            meta = self.engine.extract_package_metadata(self.package_file)

            if self.engine.is_adb_connected():
                self.progress_status.emit(f"Instalando {meta.app_name} vía ADB...")
                ok, msg = self.engine.adb_install_package(self.package_file)
                if not ok:
                    self.install_failed.emit(msg)
                    return
            else:
                dest = self.engine.config.apks_dir / self.package_file.name
                if self.package_file.resolve() != dest.resolve():
                    shutil.copy2(self.package_file, dest)
                    meta.source_path = str(dest)

            self.progress_status.emit(f"{meta.app_name} listo en la biblioteca.")
            self.installed_ok.emit(meta)
        except Exception as exc:
            self.install_failed.emit(f"Error procesando {self.package_file.name}: {exc}")


class AndroidEngine(QObject):
    """Motor de virtualización Android x86_64 (QEMU/AVD + ADB + scrcpy/QWindow.fromWinId)."""

    vm_status_changed = Signal(bool, str)
    embedded_surface_ready = Signal(object)

    def __init__(self, config: ConfigManager) -> None:
        super().__init__()
        self.config = config
        self.adb_exe = self._resolve_tool("adb.exe", "adb")
        self.aapt_exe = self._resolve_tool("aapt.exe", "aapt")
        self.scrcpy_exe = self._resolve_tool("scrcpy.exe", "scrcpy")
        self.emulator_exe = self._resolve_tool("emulator.exe", "emulator")
        self.qemu_exe = self._resolve_tool("qemu-system-x86_64.exe", "qemu-system-x86_64")

        self.active_serial: str = ""
        self._vm_proc: subprocess.Popen | None = None
        self._scrcpy_proc: subprocess.Popen | None = None
        self.touch_injector = AdbTouchInjector(self.adb_exe, "")

    def _resolve_tool(self, win_name: str, unix_name: str) -> Path | None:
        name = win_name if platform.system() == "Windows" else unix_name
        local = self.config.platform_tools_dir / name
        if local.exists():
            return local
        in_path = shutil.which(name)
        return Path(in_path) if in_path else None

    def is_adb_connected(self) -> bool:
        return bool(self.active_serial and self.adb_exe and self.adb_exe.exists())

    def probe_adb_device(self) -> str:
        if not self.adb_exe or not self.adb_exe.exists():
            self.active_serial = ""
            self.vm_status_changed.emit(False, "ADB no encontrado en /platform-tools/ (Modo Simulado)")
            return ""
        try:
            res = subprocess.run(
                [str(self.adb_exe), "devices"],
                capture_output=True,
                text=True,
                timeout=3,
                creationflags=subprocess.CREATE_NO_WINDOW if platform.system() == "Windows" else 0,
            )
            for line in res.stdout.splitlines()[1:]:
                parts = line.strip().split()
                if len(parts) >= 2 and parts[1] == "device":
                    if self.active_serial != parts[0]:
                        self.active_serial = parts[0]
                        self.touch_injector.update_connection(self.adb_exe, self.active_serial)
                        self.apply_build_prop_to_adb()
                    self.vm_status_changed.emit(True, f"Android Conectado ({self.active_serial})")
                    return self.active_serial
        except Exception:
            pass

        self.active_serial = ""
        self.vm_status_changed.emit(False, "Instancia Virtual en espera (Sin ADB activo)")
        return ""

    def start_android_instance(self, host_widget: QWidget) -> None:
        serial = self.probe_adb_device()
        cores = int(self.config.get("android_vm", "cpu_cores", 4))
        ram_mb = int(self.config.get("android_vm", "ram_mb", 4096))

        if not serial:
            if self.emulator_exe and self.emulator_exe.exists():
                avd = self.config.get("android_vm", "avd_name", "AetherX_Android14_x86_64")
                cmd = [
                    str(self.emulator_exe),
                    "-avd", avd,
                    "-cores", str(cores),
                    "-memory", str(ram_mb),
                    "-gpu", "host",
                    "-no-boot-anim",
                ]
                self._vm_proc = subprocess.Popen(cmd)
                self._wait_for_window_and_embed(self._vm_proc.pid, host_widget)
                return

            sys_iso = next(self.config.system_image_dir.glob("*.img"), None) or next(
                self.config.system_image_dir.glob("*.iso"), None
            )
            if self.qemu_exe and self.qemu_exe.exists() and sys_iso:
                cmd = [
                    str(self.qemu_exe),
                    "-smp", str(cores),
                    "-m", str(ram_mb),
                    "-cdrom", str(sys_iso),
                    "-vga", "virtio",
                ]
                self._vm_proc = subprocess.Popen(cmd)
                self._wait_for_window_and_embed(self._vm_proc.pid, host_widget)
                return

            self.vm_status_changed.emit(
                False,
                f"Viewport Android Virtual ({cores} Cores • {ram_mb // 1024} GB RAM)",
            )
            return

        if self.scrcpy_exe and self.scrcpy_exe.exists():
            max_fps = int(self.config.get("android_vm", "max_fps", 120))
            cmd = [
                str(self.scrcpy_exe),
                "-s", serial,
                "--window-borderless",
                "--no-audio",
                f"--max-fps={max_fps}",
                "--window-title=AETHERX_SURFACE",
            ]
            self._scrcpy_proc = subprocess.Popen(cmd)
            self._wait_for_window_and_embed(self._scrcpy_proc.pid, host_widget)

    def _wait_for_window_and_embed(self, pid: int, host_widget: QWidget) -> None:
        start = time.monotonic()
        timer = QTimer(self)
        timer.setInterval(250)

        def poll() -> None:
            hwnd = _find_hwnd_for_pid(pid)
            if hwnd:
                timer.stop()
                _strip_window_borders(hwnd)
                qwin = QWindow.fromWinId(hwnd)
                container = QWidget.createWindowContainer(qwin, host_widget)
                container.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
                self.embedded_surface_ready.emit(container)
            elif time.monotonic() - start > 10.0:
                timer.stop()

        timer.timeout.connect(poll)
        timer.start()

    def apply_build_prop_to_adb(self) -> None:
        self.config.write_virtual_build_prop()
        if not self.is_adb_connected():
            return
        prof_name = self.config.get("android_vm", "device_profile", "ASUS ROG Phone 8 Pro")
        prof = DEVICE_PROFILES.get(prof_name, DEVICE_PROFILES["ASUS ROG Phone 8 Pro"])
        max_fps = int(self.config.get("android_vm", "max_fps", 120))
        for prop, val in (
            ("ro.product.model", prof["model"]),
            ("ro.product.brand", prof["brand"]),
            ("persist.sys.aether.max_fps", str(max_fps)),
        ):
            self.touch_injector._send_cmd(f"setprop {prop} '{val}'")

    def launch_app_package(self, package_name: str) -> bool:
        if not self.is_adb_connected() or not package_name:
            return False
        try:
            subprocess.Popen(
                [
                    str(self.adb_exe), "-s", self.active_serial,
                    "shell", "monkey", "-p", package_name, "-c",
                    "android.intent.category.LAUNCHER", "1",
                ],
                creationflags=subprocess.CREATE_NO_WINDOW if platform.system() == "Windows" else 0,
            )
            return True
        except Exception:
            return False

    def adb_install_package(self, file_path: Path) -> tuple[bool, str]:
        if not self.is_adb_connected():
            return False, "No hay instancia ADB conectada."
        ext = file_path.suffix.lower()
        if ext == ".apk":
            res = subprocess.run(
                [str(self.adb_exe), "-s", self.active_serial, "install", "-r", "-g", str(file_path)],
                capture_output=True,
                text=True,
                timeout=120,
            )
            ok = res.returncode == 0 and "Success" in res.stdout
            return ok, res.stdout or res.stderr

        if ext == ".xapk":
            with tempfile.TemporaryDirectory() as tmp:
                tmp_dir = Path(tmp)
                with zipfile.ZipFile(file_path, "r") as zf:
                    zf.extractall(tmp_dir)
                apks = [str(p) for p in tmp_dir.glob("*.apk")]
                if not apks:
                    return False, "El paquete .xapk no contiene archivos .apk."
                res = subprocess.run(
                    [str(self.adb_exe), "-s", self.active_serial, "install-multiple", "-r", "-g", *apks],
                    capture_output=True,
                    text=True,
                    timeout=180,
                )
                obb_root = tmp_dir / "Android" / "obb"
                if obb_root.exists():
                    subprocess.run(
                        [str(self.adb_exe), "-s", self.active_serial, "push", str(obb_root), "/sdcard/Android/obb/"],
                        capture_output=True,
                    )
                ok = res.returncode == 0 and "Success" in res.stdout
                return ok, res.stdout or res.stderr

        return False, f"Formato no soportado: {ext}"

    def extract_package_metadata(self, file_path: Path) -> ApkMetadata:
        stem_clean = re.sub(r"[_\-\.]+", " ", file_path.stem).strip().title()
        package_name = f"com.aether.{re.sub(r'[^a-z0-9]', '', file_path.stem.lower()) or 'app'}"
        app_name = stem_clean or "Android App"
        version_name = "1.0"
        icon_bytes: bytes | None = None

        if file_path.suffix.lower() == ".xapk":
            with zipfile.ZipFile(file_path, "r") as zf:
                if "manifest.json" in zf.namelist():
                    manifest = json.loads(zf.read("manifest.json").decode("utf-8", errors="ignore"))
                    package_name = manifest.get("package_name", package_name)
                    app_name = manifest.get("name", app_name)
                    version_name = manifest.get("version_name", version_name)
                if "icon.png" in zf.namelist():
                    icon_bytes = zf.read("icon.png")

        elif file_path.suffix.lower() == ".apk":
            if APK is not None:
                try:
                    apk_obj = APK(str(file_path))
                    package_name = apk_obj.get_package() or package_name
                    app_name = apk_obj.get_app_name() or app_name
                    version_name = apk_obj.get_androidversion_name() or version_name
                    icon_rel = apk_obj.get_app_icon()
                    if icon_rel and icon_rel.lower().endswith(".png"):
                        icon_bytes = apk_obj.get_file(icon_rel)
                except Exception:
                    pass

            if icon_bytes is None and self.aapt_exe and self.aapt_exe.exists():
                try:
                    out = subprocess.check_output(
                        [str(self.aapt_exe), "dump", "badging", str(file_path)],
                        text=True,
                        errors="ignore",
                        timeout=10,
                    )
                    m_pkg = re.search(r"package:\s+name='([^']+)'", out)
                    m_lbl = re.search(r"application-label:'([^']+)'", out)
                    m_ico = re.search(r"application-icon-\d+:'([^']+\.png)'", out)
                    if m_pkg:
                        package_name = m_pkg.group(1)
                    if m_lbl:
                        app_name = m_lbl.group(1)
                    if m_ico:
                        with zipfile.ZipFile(file_path, "r") as zf:
                            if m_ico.group(1) in zf.namelist():
                                icon_bytes = zf.read(m_ico.group(1))
                except Exception:
                    pass

            if icon_bytes is None:
                try:
                    with zipfile.ZipFile(file_path, "r") as zf:
                        png_candidates = [
                            n for n in zf.namelist()
                            if n.lower().endswith(".png") and ("ic_launcher" in n.lower() or "icon" in n.lower())
                        ]
                        png_candidates.sort(key=lambda n: ("xxxhdpi" not in n, "xxhdpi" not in n, -len(n)))
                        if png_candidates:
                            icon_bytes = zf.read(png_candidates[0])
                except Exception:
                    pass

        icon_dest = self.config.icons_cache_dir / f"{package_name}.png"
        if icon_bytes:
            icon_dest.write_bytes(icon_bytes)

        return ApkMetadata(
            package_name=package_name,
            app_name=app_name,
            version_name=version_name,
            icon_path=str(icon_dest) if icon_dest.exists() else "",
            source_path=str(file_path),
        )

    def trigger_shake(self) -> None:
        if self.is_adb_connected():
            self.touch_injector._send_cmd("am broadcast -a com.aether.ACTION_SHAKE")

    def set_rotation(self, landscape: bool) -> None:
        if self.is_adb_connected():
            self.touch_injector._send_cmd("settings put system accelerometer_rotation 0")
            self.touch_injector._send_cmd(f"settings put system user_rotation {1 if landscape else 0}")

    def sync_shared_folder(self) -> Path:
        self.config.shared_dir.mkdir(parents=True, exist_ok=True)
        if self.is_adb_connected() and self.adb_exe:
            subprocess.Popen(
                [str(self.adb_exe), "-s", self.active_serial, "push", str(self.config.shared_dir), "/sdcard/Download/AetherShared"],
                creationflags=subprocess.CREATE_NO_WINDOW if platform.system() == "Windows" else 0,
            )
        return self.config.shared_dir

    def shutdown(self) -> None:
        self.touch_injector.close()
        for proc in (self._scrcpy_proc, self._vm_proc):
            if proc is not None and proc.poll() is None:
                proc.terminate()
