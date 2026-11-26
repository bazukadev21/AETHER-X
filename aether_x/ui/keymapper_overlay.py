from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QCursor, QFont, QKeyEvent, QMouseEvent, QPainter, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QWidget

from aether_x.core.android_engine import AdbTouchInjector
from aether_x.core.config import ConfigManager


@dataclass
class TouchControlNode:
    id: str
    kind: str
    label: str
    key_name: str
    rx: float
    ry: float
    radius: float = 24.0


DEFAULT_KEYMAP: list[TouchControlNode] = [
    TouchControlNode("joy_move", "joystick", "WASD", "WASD", 0.16, 0.72, 54.0),
    TouchControlNode("aim_look", "aim", "MIRA F1", "F1", 0.68, 0.45, 28.0),
    TouchControlNode("btn_fire", "button", "DISPARO", "MOUSE_LEFT", 0.85, 0.72, 28.0),
    TouchControlNode("btn_jump", "button", "ESPACIO", "Space", 0.88, 0.50, 22.0),
    TouchControlNode("btn_reload", "button", "R", "R", 0.78, 0.84, 20.0),
    TouchControlNode("btn_crouch", "button", "C", "C", 0.72, 0.68, 20.0),
]


class KeymapperOverlay(QWidget):
    """Overlay visual que traduce Teclado + Ratón (WASD, F1 Mira Libre, Click) a tacto Android."""

    aim_mode_changed = Signal(bool)
    edit_mode_changed = Signal(bool)
    hud_feedback = Signal(str)

    def __init__(
        self,
        config: ConfigManager,
        injector: AdbTouchInjector,
        package_name: str = "global",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.config = config
        self.injector = injector
        self.package_name = package_name

        self.edit_mode = False
        self.aim_mode = False
        self.nodes: list[TouchControlNode] = []
        self._dragging_node: TouchControlNode | None = None
        self._binding_node: TouchControlNode | None = None
        self._pressed_keys: set[str] = set()
        self._joy_active = False
        self._ignoring_warp = False

        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._load_keymap()
        self._build_edit_toolbar()

    def _build_edit_toolbar(self) -> None:
        self.edit_bar = QFrame(self)
        self.edit_bar.setStyleSheet(
            "QFrame { background-color: rgba(13, 15, 18, 232); border: 1px solid #00F0FF; border-radius: 10px; }"
        )
        lay = QHBoxLayout(self.edit_bar)
        lay.setContentsMargins(12, 6, 12, 6)
        lay.setSpacing(8)

        lbl = QLabel("EDITOR KEYMAPPER:")
        lbl.setStyleSheet("color: #00F0FF; font-weight: 800; font-size: 11px; border: none;")
        lay.addWidget(lbl)

        btn_add = QPushButton("+ Botón Táctil")
        btn_add.clicked.connect(self._add_touch_button)
        btn_save = QPushButton("Guardar Perfil")
        btn_save.setProperty("accent", True)
        btn_save.clicked.connect(self._save_and_exit_edit)
        lay.addWidget(btn_add)
        lay.addWidget(btn_save)
        self.edit_bar.adjustSize()
        self.edit_bar.hide()

    def set_package(self, package_name: str) -> None:
        self.package_name = package_name
        self._load_keymap()
        self.update()

    def _keymap_file(self):
        safe = self.package_name.replace("/", "_")
        return self.config.keymaps_dir / f"{safe}.json"

    def _load_keymap(self) -> None:
        path = self._keymap_file()
        if path.exists():
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                self.nodes = [TouchControlNode(**item) for item in raw]
                return
            except Exception:
                pass
        self.nodes = [TouchControlNode(**asdict(n)) for n in DEFAULT_KEYMAP]

    def save_keymap(self) -> None:
        self._keymap_file().write_text(json.dumps([asdict(n) for n in self.nodes], indent=2), encoding="utf-8")

    def toggle_edit_mode(self) -> None:
        self.edit_mode = not self.edit_mode
        if self.edit_mode and self.aim_mode:
            self.set_aim_mode(False)
        self.edit_bar.setVisible(self.edit_mode)
        self._position_edit_bar()
        self.edit_mode_changed.emit(self.edit_mode)
        self.hud_feedback.emit(
            "Modo Edición Keymapper: arrastra controles o doble clic para asignar tecla"
            if self.edit_mode
            else "Controles táctiles bloqueados (Modo Juego)"
        )
        self.update()

    def _save_and_exit_edit(self) -> None:
        self.save_keymap()
        self.toggle_edit_mode()

    def _add_touch_button(self) -> None:
        idx = len(self.nodes) + 1
        self.nodes.append(
            TouchControlNode(f"btn_custom_{idx}", "button", "TAP", "F", 0.50, 0.50, 22.0)
        )
        self.update()

    def set_aim_mode(self, enabled: bool) -> None:
        if self.edit_mode:
            return
        self.aim_mode = enabled
        if enabled:
            self.setCursor(Qt.CursorShape.BlankCursor)
            self._warp_cursor_center()
            self.hud_feedback.emit("Mira Libre ACTIVA (F1 para liberar ratón • Clic Izq: Disparar)")
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.injector.touch_up(slot=1)
            self.hud_feedback.emit("Mira Libre DESACTIVADA (Cursor libre)")
        self.aim_mode_changed.emit(enabled)
        self.update()

    def _warp_cursor_center(self) -> None:
        center = self.rect().center()
        self._ignoring_warp = True
        QCursor.setPos(self.mapToGlobal(center))
        self._ignoring_warp = False

    def _to_android_xy(self, rx: float, ry: float) -> tuple[int, int]:
        w, h = (1920, 1080) if self.width() >= self.height() else (1080, 1920)
        return int(rx * w), int(ry * h)

    def _node_at(self, pos: QPointF) -> TouchControlNode | None:
        w, h = float(self.width()), float(self.height())
        for node in reversed(self.nodes):
            if math.hypot(pos.x() - node.rx * w, pos.y() - node.ry * h) <= node.radius + 4:
                return node
        return None

    def mousePressEvent(self, event: QMouseEvent) -> None:
        self.setFocus()
        if self.edit_mode:
            node = self._node_at(event.position())
            if node is not None:
                self._dragging_node = node
                return
        elif self.aim_mode and event.button() == Qt.MouseButton.LeftButton:
            fire = next((n for n in self.nodes if n.key_name == "MOUSE_LEFT"), None)
            if fire:
                ax, ay = self._to_android_xy(fire.rx, fire.ry)
                self.injector.touch_down(slot=2, x=ax, y=ay)
                self.hud_feedback.emit(f"Disparo táctil -> ({ax}, {ay})")
                return
        elif not self.edit_mode and event.button() == Qt.MouseButton.LeftButton:
            rx = event.position().x() / max(1, self.width())
            ry = event.position().y() / max(1, self.height())
            ax, ay = self._to_android_xy(rx, ry)
            self.injector.tap(ax, ay)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if self.edit_mode:
            node = self._node_at(event.position())
            if node and node.kind == "button":
                self._binding_node = node
                self.hud_feedback.emit("Presiona la tecla que deseas asignar al botón...")
                self.update()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self.edit_mode and self._dragging_node is not None:
            self._dragging_node.rx = max(0.05, min(0.95, event.position().x() / max(1, self.width())))
            self._dragging_node.ry = max(0.08, min(0.94, event.position().y() / max(1, self.height())))
            self.update()
            return

        if self.aim_mode and not self._ignoring_warp:
            center = self.rect().center()
            dx = event.position().x() - center.x()
            dy = event.position().y() - center.y()
            if abs(dx) > 1.5 or abs(dy) > 1.5:
                sens = float(self.config.get("controls", "aim_sensitivity", 1.35))
                aim_node = next((n for n in self.nodes if n.kind == "aim"), None)
                ax, ay = self._to_android_xy(aim_node.rx if aim_node else 0.68, aim_node.ry if aim_node else 0.45)
                tx = max(50, min(1870, int(ax + dx * 2.2 * sens)))
                ty = max(50, min(1030, int(ay + dy * 2.2 * sens)))
                self.injector.swipe(ax, ay, tx, ty, duration_ms=25)
                self._warp_cursor_center()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self.edit_mode and self._dragging_node is not None:
            self._dragging_node = None
            self.save_keymap()
        elif self.aim_mode and event.button() == Qt.MouseButton.LeftButton:
            self.injector.touch_up(slot=2)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.isAutoRepeat():
            return
        if event.key() == Qt.Key.Key_F1:
            self.set_aim_mode(not self.aim_mode)
            return

        key_name = self._normalize_key(event)
        if self.edit_mode and self._binding_node is not None:
            self._binding_node.key_name = key_name
            self._binding_node.label = key_name[:7]
            self._binding_node = None
            self.save_keymap()
            self.update()
            return

        self._pressed_keys.add(key_name)
        if key_name in ("W", "A", "S", "D"):
            self._dispatch_joystick()
            return

        for node in self.nodes:
            if node.kind == "button" and node.key_name.upper() == key_name.upper():
                ax, ay = self._to_android_xy(node.rx, node.ry)
                self.injector.touch_down(slot=3, x=ax, y=ay)
                self.hud_feedback.emit(f"Tecla [{key_name}] -> Tap ({ax}, {ay})")

    def keyReleaseEvent(self, event: QKeyEvent) -> None:
        if event.isAutoRepeat():
            return
        key_name = self._normalize_key(event)
        self._pressed_keys.discard(key_name)
        if key_name in ("W", "A", "S", "D"):
            self._dispatch_joystick()
            return
        for node in self.nodes:
            if node.kind == "button" and node.key_name.upper() == key_name.upper():
                self.injector.touch_up(slot=3)

    def _dispatch_joystick(self) -> None:
        joy = next((n for n in self.nodes if n.kind == "joystick"), None)
        if not joy:
            return
        dx = (1 if "D" in self._pressed_keys else 0) - (1 if "A" in self._pressed_keys else 0)
        dy = (1 if "S" in self._pressed_keys else 0) - (1 if "W" in self._pressed_keys else 0)
        cx, cy = self._to_android_xy(joy.rx, joy.ry)

        if dx == 0 and dy == 0:
            if self._joy_active:
                self._joy_active = False
                self.injector.touch_up(slot=0)
            return

        length = math.hypot(dx, dy)
        tx = int(cx + (dx / length) * 140)
        ty = int(cy + (dy / length) * 140)
        if not self._joy_active:
            self._joy_active = True
            self.injector.touch_down(slot=0, x=cx, y=cy)
        self.injector.touch_move(slot=0, x=tx, y=ty)

    @staticmethod
    def _normalize_key(event: QKeyEvent) -> str:
        if event.key() == Qt.Key.Key_Space:
            return "Space"
        txt = event.text().strip().upper()
        return txt or Qt.Key(event.key()).name.replace("Key_", "")

    def _position_edit_bar(self) -> None:
        self.edit_bar.adjustSize()
        self.edit_bar.move((self.width() - self.edit_bar.width()) // 2, 14)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._position_edit_bar()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = float(self.width()), float(self.height())

        if self.edit_mode:
            painter.fillRect(self.rect(), QColor(0, 240, 255, 18))

        alpha = 215 if self.edit_mode else 105
        for node in self.nodes:
            cx, cy = node.rx * w, node.ry * h
            is_binding = self._binding_node is node
            color = QColor("#FFB020") if is_binding else (QColor("#FF3B5C") if node.kind == "aim" else QColor("#00F0FF"))
            color.setAlpha(alpha)

            painter.setBrush(QColor(13, 15, 18, int(alpha * 0.72)))
            painter.setPen(QPen(color, 2.0 if self.edit_mode else 1.4))
            painter.drawEllipse(QPointF(cx, cy), node.radius, node.radius)

            if node.kind == "joystick":
                painter.drawEllipse(QPointF(cx, cy), node.radius * 0.36, node.radius * 0.36)

            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            painter.setPen(QColor(240, 244, 248, min(255, alpha + 30)))
            painter.drawText(
                QRectF(cx - node.radius, cy - node.radius, node.radius * 2, node.radius * 2),
                Qt.AlignmentFlag.AlignCenter,
                "TECLA?" if is_binding else node.label,
            )

        painter.end()
