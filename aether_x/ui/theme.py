from __future__ import annotations

GLOBAL_QSS = """
QWidget {
    background-color: transparent;
    color: #F0F4F8;
    font-family: "Segoe UI", "Inter", "Roboto", sans-serif;
    font-size: 13px;
}
QMainWindow, #MainShell {
    background-color: #0D0F12;
}
QScrollArea {
    border: none;
    background-color: transparent;
}
QScrollBar:vertical {
    background: #0D0F12;
    width: 8px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background: #272D3B;
    min-height: 30px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover {
    background: #00F0FF;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}
QLineEdit, QComboBox, QTextEdit {
    background-color: #161920;
    border: 1px solid #272D3B;
    border-radius: 8px;
    padding: 8px 12px;
    color: #F0F4F8;
}
QLineEdit:focus, QComboBox:focus {
    border: 1px solid #00F0FF;
}
QComboBox QAbstractItemView {
    background-color: #161920;
    border: 1px solid #00F0FF;
    color: #F0F4F8;
    selection-background-color: rgba(0, 240, 255, 0.22);
    selection-color: #00F0FF;
}
QPushButton {
    background-color: #1B1F28;
    border: 1px solid #272D3B;
    border-radius: 8px;
    padding: 8px 14px;
    color: #F0F4F8;
    font-weight: 600;
}
QPushButton:hover {
    border: 1px solid #00F0FF;
    background-color: #222733;
    color: #00F0FF;
}
QPushButton[accent="true"] {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00F0FF, stop:1 #0099FF);
    border: none;
    color: #0D0F12;
    font-weight: 700;
}
QPushButton[accent="true"]:hover {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #45F5FF, stop:1 #26AAFF);
}
QSlider::groove:horizontal {
    height: 6px;
    background: #272D3B;
    border-radius: 3px;
}
QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0084FF, stop:1 #00F0FF);
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: #00F0FF;
    border: 2px solid #0D0F12;
    width: 16px;
    height: 16px;
    margin: -5px 0;
    border-radius: 8px;
}
QTabWidget::pane {
    border: 1px solid #272D3B;
    border-radius: 12px;
    background-color: #161920;
}
QTabBar::tab {
    background-color: #0D0F12;
    border: 1px solid #272D3B;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 10px 18px;
    margin-right: 4px;
    color: #8E98AD;
    font-weight: 600;
}
QTabBar::tab:selected {
    background-color: #161920;
    color: #00F0FF;
    border-color: #00F0FF;
}
"""
