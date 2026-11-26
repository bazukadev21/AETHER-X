from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QButtonGroup, QFrame, QLabel, QPushButton, QVBoxLayout, QWidget

from aether_x.ui.icons import vector_icon


class SidebarNavButton(QPushButton):
    def __init__(self, text: str, icon_name: str, index: int, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.icon_name = icon_name
        self.index = index
        self.setCheckable(True)
        self.setFixedHeight(46)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggled.connect(self._refresh)
        self._refresh(False)

    def _refresh(self, checked: bool) -> None:
        self.setIcon(vector_icon(self.icon_name, 18, "#00F0FF" if checked else "#8E98AD"))
        if checked:
            self.setStyleSheet(
                "QPushButton { text-align: left; padding: 0 16px; border: none; border-left: 3px solid #00F0FF; "
                "border-radius: 8px; background-color: rgba(0, 240, 255, 0.14); color: #00F0FF; font-weight: 700; }"
            )
        else:
            self.setStyleSheet(
                "QPushButton { text-align: left; padding: 0 16px; border: none; border-left: 3px solid transparent; "
                "border-radius: 8px; background: transparent; color: #8E98AD; font-weight: 600; } "
                "QPushButton:hover { background-color: #1B1F28; color: #F0F4F8; }"
            )


class SidebarMenu(QFrame):
    tab_changed = Signal(int)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedWidth(232)
        self.setStyleSheet("SidebarMenu { background-color: #161920; border-right: 1px solid #272D3B; }")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 18, 12, 16)
        layout.setSpacing(6)

        lbl = QLabel("ENTORNO ANDROID")
        lbl.setStyleSheet("color: #5C6578; font-size: 10px; font-weight: 700; letter-spacing: 1.5px; padding-left: 8px;")
        layout.addWidget(lbl)
        layout.addSpacing(4)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        items = [
            ("  Mis Apps / Juegos", "library"),
            ("  Instancia Android", "android"),
            ("  Rendimiento y Perfil", "settings"),
            ("  Sistema / ADB", "bios"),
        ]
        self.buttons: list[SidebarNavButton] = []
        for idx, (text, ico) in enumerate(items):
            btn = SidebarNavButton(text, ico, idx, self)
            self.group.addButton(btn, idx)
            layout.addWidget(btn)
            self.buttons.append(btn)

        self.buttons[0].setChecked(True)
        self.group.idClicked.connect(self.tab_changed.emit)
        layout.addStretch()

        card = QFrame()
        card.setStyleSheet("QFrame { background-color: #0D0F12; border: 1px solid #272D3B; border-radius: 10px; }")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(12, 10, 12, 10)
        t1 = QLabel("HYPERVISOR x86_64")
        t1.setStyleSheet("color: #00F0FF; font-size: 11px; font-weight: 700;")
        t2 = QLabel("Arrastra .APK / .XAPK aquí\nMira Libre Shooter: Tecla F1")
        t2.setStyleSheet("color: #8E98AD; font-size: 11px;")
        c_lay.addWidget(t1)
        c_lay.addWidget(t2)
        layout.addWidget(card)

    def set_active_tab(self, idx: int) -> None:
        if 0 <= idx < len(self.buttons):
            self.buttons[idx].setChecked(True)
