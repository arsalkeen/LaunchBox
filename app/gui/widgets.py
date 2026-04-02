from __future__ import annotations

from typing import Iterable

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QWidget,
)

from app.framework.contracts import ChoiceOption


class PathPickerWidget(QWidget):
    value_changed = Signal()

    def __init__(
        self,
        mode: str,
        existing_only: bool,
        dialog_title: str | None = None,
        file_filter: str | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.mode = mode
        self.existing_only = existing_only
        self.dialog_title = dialog_title or ("Select file" if mode == "file" else "Select directory")
        self.file_filter = file_filter or "All Files (*)"

        self.line_edit = QLineEdit(self)
        self.browse_button = QPushButton("Browse", self)
        self.browse_button.setProperty("secondary", True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.line_edit, 1)
        layout.addWidget(self.browse_button)

        self.line_edit.textChanged.connect(self.value_changed.emit)
        self.browse_button.clicked.connect(self._on_browse)

    def _on_browse(self) -> None:
        if self.mode == "file":
            if self.existing_only:
                path, _ = QFileDialog.getOpenFileName(self, self.dialog_title, self.text(), self.file_filter)
            else:
                path, _ = QFileDialog.getSaveFileName(self, self.dialog_title, self.text(), self.file_filter)
            if path:
                self.set_text(path)
        else:
            path = QFileDialog.getExistingDirectory(self, self.dialog_title, self.text())
            if path:
                self.set_text(path)

    def text(self) -> str:
        return self.line_edit.text().strip()

    def set_text(self, value: str) -> None:
        self.line_edit.setText(value)

    def set_read_only(self, value: bool) -> None:
        self.line_edit.setReadOnly(value)
        self.browse_button.setEnabled(not value)


class MultiChoiceWidget(QListWidget):
    value_changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.itemChanged.connect(lambda _: self.value_changed.emit())

    def set_options(self, options: Iterable[ChoiceOption]) -> None:
        self.clear()
        for option in options:
            item = QListWidgetItem(option.label)
            item.setData(256, option.value)
            item.setFlags(item.flags() | item.flags().ItemIsUserCheckable)
            item.setCheckState(False)
            self.addItem(item)

    def values(self) -> list[str]:
        selected: list[str] = []
        for idx in range(self.count()):
            item = self.item(idx)
            if item.checkState():
                selected.append(str(item.data(256)))
        return selected

    def set_values(self, values: Iterable[str]) -> None:
        lookup = {str(v) for v in values}
        for idx in range(self.count()):
            item = self.item(idx)
            item.setCheckState(2 if str(item.data(256)) in lookup else 0)
