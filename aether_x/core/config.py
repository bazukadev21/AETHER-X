from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, Signal


def get_app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


DEVICE_PROFILES: dict[str, dict[str, str]] = {
    "ASUS ROG Phone 8 Pro": {
        "brand": "asus",
        "manufacturer": "ASUSTeK COMPUTER INC.",
        "model": "ASUS_AI2401_A",
        "device": "AI2401",
        "dpi": "440",
        "heap": "1024m",
    },
    "Samsung Galaxy S24 Ultra": {
        "brand": "samsung",
        "manufacturer": "samsung",
        "model": "SM-S928B",
        "device": "e3q",
        "dpi": "480",
        "heap": "1024m",
    },
    "Xiaomi 14 Ultra": {
        "brand": "Xiaomi",
        "manufacturer": "Xiaomi",
        "model": "24030PN60G",
        "device": "aurora",
        "dpi": "440",
        "heap": "768m",
    },
    "Google Pixel 9 Pro": {
        "brand": "google",
        "manufacturer": "Google",
        "model": "Pixel 9 Pro",
        "device": "caiman",
        "dpi": "420",
        "heap": "768m",
    },
}


DEFAULT_CONFIG: dict[str, Any] = {
    "android_vm": {
        "cpu_cores": 4,
        "ram_mb": 4096,
        "max_fps": 120,
        "device_profile": "ASUS ROG Phone 8 Pro",
        "resolution": "1920x1080 (FHD+)",
        "orientation": "landscape",
        "avd_name": "AetherX_Android14_x86_64",
        "adb_port": 5555,
        "root_enabled": False,
    },
    "graphics": {
        "backend": "Vulkan",
        "vsync": True,
        "anti_aliasing": "MSAA 4x",
        "astc_textures": "Hardware GPU",
    },
    "audio": {
        "backend": "WASAPI (Baja Latencia)",
        "master_volume": 85,
        "mute_unfocused": False,
    },
    "controls": {
        "active_profile": "Shooter / Battle Royale (WASD + F1)",
        "auto_map_plug_play": True,
        "aim_sensitivity": 1.35,
    },
}


class ConfigManager(QObject):
    """Gestiona configuración persistente, carpetas Android y build.prop virtual."""

    config_changed = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.app_root = get_app_root()
        self.base_dir = Path.home() / ".aether_x"

        self.apks_dir = self.app_root / "apks"
        self.system_image_dir = self.app_root / "system_image"
        self.platform_tools_dir = self.app_root / "platform-tools"
        self.icons_cache_dir = self.app_root / "icons_cache"
        self.shared_dir = self.app_root / "shared"

        self.config_file = self.base_dir / "android_config.json"
        self.apps_file = self.base_dir / "android_apps.json"
        self.keymaps_dir = self.base_dir / "keymaps"
        self.screenshots_dir = self.base_dir / "screenshots"
        self.build_prop_file = self.system_image_dir / "build.prop"

        self._data: dict[str, Any] = copy.deepcopy(DEFAULT_CONFIG)
        self.ensure_directories()
        self.load()
        self.write_virtual_build_prop()

    def ensure_directories(self) -> None:
        for directory in (
            self.base_dir,
            self.apks_dir,
            self.system_image_dir,
            self.platform_tools_dir,
            self.icons_cache_dir,
            self.shared_dir,
            self.keymaps_dir,
            self.screenshots_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)

    def load(self) -> None:
        if not self.config_file.exists():
            self.save()
            return
        try:
            with self.config_file.open("r", encoding="utf-8") as fh:
                loaded = json.load(fh)
            self._deep_merge(self._data, loaded)
        except (OSError, json.JSONDecodeError):
            self._data = copy.deepcopy(DEFAULT_CONFIG)
            self.save()

    def _deep_merge(self, target: dict[str, Any], source: dict[str, Any]) -> None:
        for key, value in source.items():
            if isinstance(value, dict) and isinstance(target.get(key), dict):
                self._deep_merge(target[key], value)
            else:
                target[key] = value

    def save(self) -> None:
        self.ensure_directories()
        with self.config_file.open("w", encoding="utf-8") as fh:
            json.dump(self._data, fh, indent=2, ensure_ascii=False)

    def get(self, section: str, key: str, default: Any = None) -> Any:
        return self._data.get(section, {}).get(key, default)

    def set(self, section: str, key: str, value: Any, emit: bool = True) -> None:
        if section not in self._data or not isinstance(self._data[section], dict):
            self._data[section] = {}
        self._data[section][key] = value
        self.save()
        if section == "android_vm":
            self.write_virtual_build_prop()
        if emit:
            self.config_changed.emit(section)

    def write_virtual_build_prop(self) -> str:
        """Genera/actualiza system_image/build.prop según el perfil de teléfono y FPS."""
        profile_name = self.get("android_vm", "device_profile", "ASUS ROG Phone 8 Pro")
        prof = DEVICE_PROFILES.get(profile_name, DEVICE_PROFILES["ASUS ROG Phone 8 Pro"])
        max_fps = int(self.get("android_vm", "max_fps", 120))
        cores = int(self.get("android_vm", "cpu_cores", 4))
        ram_mb = int(self.get("android_vm", "ram_mb", 4096))

        content = (
            "# AETHER-X Virtual Android build.prop (Generado automáticamente)\n"
            f"ro.product.brand={prof['brand']}\n"
            f"ro.product.manufacturer={prof['manufacturer']}\n"
            f"ro.product.model={prof['model']}\n"
            f"ro.product.marketname={profile_name}\n"
            f"ro.product.device={prof['device']}\n"
            "ro.build.version.release=14\n"
            "ro.build.version.sdk=34\n"
            f"ro.sf.lcd_density={prof['dpi']}\n"
            f"dalvik.vm.heapsize={prof['heap']}\n"
            f"persist.sys.aether.cpu_cores={cores}\n"
            f"persist.sys.aether.ram_mb={ram_mb}\n"
            f"persist.sys.aether.max_fps={max_fps}\n"
            "debug.egl.hw=1\n"
            "ro.hardware.egl=swiftshader\n"
        )
        self.build_prop_file.write_text(content, encoding="utf-8")
        return content

    def load_apps_cache(self) -> list[dict[str, Any]]:
        if not self.apps_file.exists():
            return []
        try:
            with self.apps_file.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def save_apps_cache(self, apps: list[dict[str, Any]]) -> None:
        self.ensure_directories()
        with self.apps_file.open("w", encoding="utf-8") as fh:
            json.dump(apps, fh, indent=2, ensure_ascii=False)
