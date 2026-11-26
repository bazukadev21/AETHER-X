from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass

from aether_x.core.android_engine import AndroidEngine, ApkMetadata
from aether_x.core.config import ConfigManager


@dataclass
class AndroidAppEntry:
    package_name: str
    app_name: str
    apk_path: str
    version_name: str
    icon_path: str
    category: str
    playtime_minutes: int
    accent_hue: int
    fps_target: int = 120
    is_system_demo: bool = False

    def formatted_playtime(self) -> str:
        hours, mins = divmod(self.playtime_minutes, 60)
        return f"{mins}m" if hours == 0 else f"{hours}h {mins:02d}m"

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> AndroidAppEntry:
        return cls(
            package_name=str(data.get("package_name", "")),
            app_name=str(data.get("app_name", "Android App")),
            apk_path=str(data.get("apk_path", "")),
            version_name=str(data.get("version_name", "1.0")),
            icon_path=str(data.get("icon_path", "")),
            category=str(data.get("category", "Android 14")),
            playtime_minutes=int(data.get("playtime_minutes", 0)),
            accent_hue=int(data.get("accent_hue", 185)),
            fps_target=int(data.get("fps_target", 120)),
            is_system_demo=bool(data.get("is_system_demo", False)),
        )


def _default_android_apps() -> list[AndroidAppEntry]:
    return [
        AndroidAppEntry(
            package_name="com.dts.freefireth",
            app_name="Free Fire MAX",
            apk_path="android://com.dts.freefireth",
            version_name="2.105",
            icon_path="",
            category="Shooter • Mira F1",
            playtime_minutes=640,
            accent_hue=186,
            fps_target=120,
            is_system_demo=True,
        ),
        AndroidAppEntry(
            package_name="com.activision.callofduty.shooter",
            app_name="Call of Duty: Mobile",
            apk_path="android://com.activision.callofduty.shooter",
            version_name="1.0.46",
            icon_path="",
            category="Shooter • 120 FPS",
            playtime_minutes=915,
            accent_hue=205,
            fps_target=120,
            is_system_demo=True,
        ),
        AndroidAppEntry(
            package_name="com.HoYoverse.GenshinImpact",
            app_name="Genshin Impact",
            apk_path="android://com.HoYoverse.GenshinImpact",
            version_name="5.0",
            icon_path="",
            category="RPG • Vulkan",
            playtime_minutes=410,
            accent_hue=260,
            fps_target=90,
            is_system_demo=True,
        ),
        AndroidAppEntry(
            package_name="com.android.vending",
            app_name="Aether Store / Sistema",
            apk_path="android://com.android.vending",
            version_name="14.0",
            icon_path="",
            category="Sistema Android",
            playtime_minutes=55,
            accent_hue=165,
            fps_target=60,
            is_system_demo=True,
        ),
    ]


class AppLibraryManager:
    """Gestiona las aplicaciones .apk/.xapk instaladas y su caché local."""

    def __init__(self, config: ConfigManager, engine: AndroidEngine) -> None:
        self.config = config
        self.engine = engine

    def load_or_scan(self) -> list[AndroidAppEntry]:
        cached = {
            item["package_name"]: AndroidAppEntry.from_dict(item)
            for item in self.config.load_apps_cache()
            if item.get("package_name")
        }

        if not cached:
            for demo in _default_android_apps():
                cached[demo.package_name] = demo

        for ext in ("*.apk", "*.xapk"):
            for pkg_file in self.config.apks_dir.glob(ext):
                meta = self.engine.extract_package_metadata(pkg_file)
                if meta.package_name not in cached:
                    cached[meta.package_name] = self._entry_from_meta(meta)

        apps = sorted(cached.values(), key=lambda a: (a.is_system_demo, a.app_name.lower()))
        self.config.save_apps_cache([a.to_dict() for a in apps])
        return apps

    def register_installed_apk(self, meta: ApkMetadata) -> list[AndroidAppEntry]:
        apps = {a.package_name: a for a in self.load_or_scan()}
        existing = apps.get(meta.package_name)
        entry = self._entry_from_meta(meta)
        if existing:
            entry.playtime_minutes = existing.playtime_minutes
        apps[meta.package_name] = entry
        result = sorted(apps.values(), key=lambda a: (a.is_system_demo, a.app_name.lower()))
        self.config.save_apps_cache([a.to_dict() for a in result])
        return result

    def _entry_from_meta(self, meta: ApkMetadata) -> AndroidAppEntry:
        hue = int(hashlib.md5(meta.package_name.encode("utf-8")).hexdigest()[:2], 16) % 360
        return AndroidAppEntry(
            package_name=meta.package_name,
            app_name=meta.app_name,
            apk_path=meta.source_path,
            version_name=meta.version_name,
            icon_path=meta.icon_path,
            category="APK / XAPK Instalado",
            playtime_minutes=0,
            accent_hue=hue,
            fps_target=int(self.config.get("android_vm", "max_fps", 120)),
            is_system_demo=False,
        )

    def add_playtime(self, package_name: str, minutes: int) -> None:
        if minutes <= 0:
            return
        cached = self.config.load_apps_cache()
        for item in cached:
            if item.get("package_name") == package_name:
                item["playtime_minutes"] = int(item.get("playtime_minutes", 0)) + minutes
                self.config.save_apps_cache(cached)
                return
