from __future__ import annotations


def app_stylesheet() -> str:
    return """
    QWidget {
        font-family: "Segoe UI", "SF Pro Text", sans-serif;
        font-size: 13px;
    }
    QMainWindow {
        //background: #f4f6f8;
        background: #000000;
    }
    QGroupBox {
        border: 1px solid #d9dee4;
        border-radius: 6px;
        margin-top: 10px;
        padding-top: 10px;
        background: #ffffff;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        left: 10px;
        padding: 0 4px;
        color: #1f2933;
        font-weight: 600;
    }
    QPushButton {
        background: #0f62fe;
        color: white;
        border: none;
        border-radius: 4px;
        padding: 6px 12px;
    }
    QPushButton:disabled {
        background: #b0b9c3;
    }
    QPushButton[secondary="true"] {
        background: #eef2f7;
        color: #22313f;
        border: 1px solid #ccd5df;
    }
    QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QDateTimeEdit {
        border: 1px solid #c4ccd5;
        border-radius: 4px;
        padding: 4px;
        background: #ffffff;
    }
    QListWidget {
        border: 1px solid #c4ccd5;
        border-radius: 4px;
        background: #ffffff;
    }
    QScrollArea {
        padding: 40px;
    }
    """
