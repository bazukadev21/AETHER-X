from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QPushButton, QVBoxLayout, QWidget

from aether_x.ui.icons import vector_icon


class AndroidSidebar(QFrame):
    """Barra vertical compacta estilo BlueStacks al borde derecho del viewport."""

    action_triggered = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedWidth(48)
        self.setStyleSheet("AndroidSidebar { background-color: #161920; border-left: 1px solid #272D3B; }")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 10, 5, 10)
        layout.setSpacing(6)

        top_actions = [
            ("keymapper", "gamepad", "Editor Keymapper (Teclado/Ratón)"),
            ("aim_f1", "crosshair", "Mira Libre / Modo Disparo (F1)"),
            ("shake", "shake", "Agitar Pantalla (Shake)"),
            ("vol_up", "vol_up", "Subir Volumen"),
            ("vol_down", "vol_down", "Bajar Volumen"),
            ("rotate", "rotate", "Rotar Pantalla (Horizontal / Vertical)"),
            ("screenshot", "camera", "Captura de Pantalla"),
            ("install_apk", "apk", "Instalar APK / XAPK"),
            ("shared_folder", "folder", "Abrir Carpeta Compartida PC-Android"),
        ]
        for action_id, icon_name, tip in top_actions:
            layout.addWidget(self._make_btn(action_id, icon_name, tip))

        layout.addStretch()

        nav_actions = [
            ("back", "back", "Atrás (Android Back)"),
            ("home", "home", "Inicio (Android Home)"),
            ("recents", "recents", "Multitarea (Recents)"),
        ]
        for action_id, icon_name, tip in nav_actions:
            layout.addWidget(self._make_btn(action_id, icon_name, tip))

    def _make_btn(self, action_id: str, icon_name: str, tooltip: str) -> QPushButton:
        btn = QPushButton()
        btn.setIcon(vector_icon(icon_name, 18, "#00F0FF" if action_id in ("keymapper", "aim_f1") else "#F0F4F8"))
        btn.setToolTip(tooltip)
        btn.setFixedSize(38, 36)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(
            "QPushButton { background: transparent; border: 1px solid transparent; border-radius: 8px; padding: 0; } "
            "QPushButton:hover { background-color: #222733; border: 1px solid #00F0FF; }"
        )
        btn.clicked.connect(lambda: self.action_triggered.emit(action_id))
        return btn
