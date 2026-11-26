from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from aether_x.core.android_engine import AndroidEngine
from aether_x.core.app_library import AppLibraryManager
from aether_x.core.config import ConfigManager
from aether_x.ui.logo_widget import create_app_icon
from aether_x.ui.main_window import MainWindow
from aether_x.ui.splash_screen import AetherSplashScreen
from aether_x.ui.theme import GLOBAL_QSS


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("AETHER-X")
    app.setApplicationVersion("1.0.0")
    app.setWindowIcon(create_app_icon())
    app.setStyleSheet(GLOBAL_QSS)

    config = ConfigManager()
    engine = AndroidEngine(config)
    library = AppLibraryManager(config, engine)

    splash = AetherSplashScreen(config, engine, library)
    holder: dict[str, MainWindow] = {}

    def launch_dashboard(apps) -> None:
        window = MainWindow(config, engine, library, apps)
        holder["main"] = window
        window.show()

    splash.finished.connect(launch_dashboard)
    splash.start_sequence()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
