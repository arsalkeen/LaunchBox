from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.framework.contracts import ScriptContract, ScriptInput
from app.framework.validation import is_field_active

from .field_factory import FieldBinding, create_field_widget


@dataclass(slots=True)
class _FieldRow:
    definition: ScriptInput
    binding: FieldBinding
    row_widget: QWidget


class DynamicForm(QWidget):
    values_changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.contract: ScriptContract | None = None
        self._rows: dict[str, _FieldRow] = {}
        self._groups_container = QWidget(self)
        self._groups_layout = QVBoxLayout(self._groups_container)
        self._groups_layout.setContentsMargins(10, 10, 10, 10)
        self._groups_layout.setSpacing(8)

        self.advanced_toggle = QCheckBox("Show advanced fields", self)
        self.advanced_toggle.toggled.connect(self._update_field_states)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setWidget(self._groups_container)

        layout = QVBoxLayout(self)
        layout.addWidget(self.advanced_toggle)
        layout.addWidget(scroll, 1)

    def set_contract(self, contract: ScriptContract) -> None:
        self.contract = contract
        self._clear_layout()
        self._rows.clear()

        groups: dict[str, list[ScriptInput]] = {}
        for field in sorted(contract.inputs, key=lambda x: (x.display_group or "General", x.display_order, x.label.lower())):
            groups.setdefault(field.display_group or "General", []).append(field)

        for group_name, fields in groups.items():
            box = QGroupBox(group_name, self._groups_container)
            box_layout = QVBoxLayout(box)
            box_layout.setContentsMargins(8, 8, 8, 8)
            box_layout.setSpacing(6)

            for field in fields:
                binding = create_field_widget(field, box)
                row = self._build_row(field, binding.widget, box)
                box_layout.addWidget(row)
                self._rows[field.name] = _FieldRow(definition=field, binding=binding, row_widget=row)
                binding.connect_change(self._on_any_value_changed)

            self._groups_layout.addWidget(box)

        self._groups_layout.addStretch(1)
        self.reset_to_defaults()
        self._update_field_states()

    def _build_row(self, field: ScriptInput, input_widget: QWidget, parent: QWidget) -> QWidget:
        row = QWidget(parent)
        layout = QHBoxLayout(row)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(8)

        label_text = field.label + (" *" if field.required else "")
        label = QLabel(label_text, row)
        label.setMinimumWidth(180)
        if field.tooltip:
            label.setToolTip(field.tooltip)
            input_widget.setToolTip(field.tooltip)
        layout.addWidget(label)
        layout.addWidget(input_widget, 1)
        return row

    def _clear_layout(self) -> None:
        while self._groups_layout.count():
            item = self._groups_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _on_any_value_changed(self) -> None:
        self._update_field_states()
        self.values_changed.emit()

    def _update_field_states(self) -> None:
        if self.contract is None:
            return
        values = self.values(include_inactive=True)
        show_advanced = self.advanced_toggle.isChecked()

        for row in self._rows.values():
            active = is_field_active(row.definition, values)
            advanced_ok = show_advanced or not row.definition.advanced
            row.row_widget.setVisible(active and advanced_ok)
            row.binding.widget.setEnabled(active and not row.definition.read_only)

    def values(self, include_inactive: bool = False) -> dict[str, Any]:
        current: dict[str, Any] = {}
        for name, row in self._rows.items():
            if not include_inactive and not row.row_widget.isVisible():
                continue
            current[name] = row.binding.get_value()
        return current

    def set_values(self, values: dict[str, Any]) -> None:
        for name, value in values.items():
            row = self._rows.get(name)
            if row:
                row.binding.set_value(value)
        self._update_field_states()

    def reset_to_defaults(self) -> None:
        if self.contract is None:
            return
        for field in self.contract.inputs:
            row = self._rows.get(field.name)
            if not row:
                continue
            row.binding.set_value(field.default)
        self._update_field_states()
