from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Callable

from PySide6.QtCore import QDate, QDateTime
from PySide6.QtGui import QDoubleValidator, QIntValidator
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDateTimeEdit,
    QDoubleSpinBox,
    QLineEdit,
    QPlainTextEdit,
    QSpinBox,
    QWidget,
)

from app.framework.contracts import ScriptInput
from app.framework.enums import InputType

from .widgets import MultiChoiceWidget, PathPickerWidget


@dataclass(slots=True)
class FieldBinding:
    widget: QWidget
    get_value: Callable[[], Any]
    set_value: Callable[[Any], None]
    connect_change: Callable[[Callable[[], None]], None]


def _combo_binding(field: ScriptInput, widget: QComboBox) -> FieldBinding:
    def get_value() -> Any:
        return widget.currentData()

    def set_value(value: Any) -> None:
        index = widget.findData(value)
        if index < 0:
            return
        widget.setCurrentIndex(index)

    return FieldBinding(widget, get_value, set_value, widget.currentIndexChanged.connect)


def create_field_widget(field: ScriptInput, parent: QWidget | None = None) -> FieldBinding:
    if field.input_type in (InputType.STRING, InputType.MULTILINE_STRING):
        if field.input_type == InputType.MULTILINE_STRING or field.multiline:
            widget = QPlainTextEdit(parent)
            widget.setPlaceholderText(field.placeholder)
            if field.read_only:
                widget.setReadOnly(True)
            return FieldBinding(
                widget,
                widget.toPlainText,
                lambda value: widget.setPlainText("" if value is None else str(value)),
                widget.textChanged.connect,
            )

        line = QLineEdit(parent)
        line.setPlaceholderText(field.placeholder)
        line.setReadOnly(field.read_only)
        if field.max_length:
            line.setMaxLength(field.max_length)
        return FieldBinding(
            line,
            line.text,
            lambda value: line.setText("" if value is None else str(value)),
            line.textChanged.connect,
        )

    if field.input_type == InputType.PASSWORD:
        line = QLineEdit(parent)
        line.setPlaceholderText(field.placeholder)
        line.setEchoMode(QLineEdit.EchoMode.Password)
        line.setReadOnly(field.read_only)
        return FieldBinding(
            line,
            line.text,
            lambda value: line.setText("" if value is None else str(value)),
            line.textChanged.connect,
        )

    if field.input_type == InputType.INT:
        min_int = -2_147_483_648
        max_int = 2_147_483_647
        if field.min_value is not None and field.max_value is not None and (
            field.min_value < min_int or field.max_value > max_int
        ):
            line = QLineEdit(parent)
            line.setValidator(QIntValidator(parent))
            return FieldBinding(
                line,
                lambda: int(line.text()) if line.text() else None,
                lambda value: line.setText("" if value is None else str(value)),
                line.textChanged.connect,
            )

        spin = QSpinBox(parent)
        spin.setRange(int(field.min_value) if field.min_value is not None else min_int, int(field.max_value) if field.max_value is not None else max_int)
        return FieldBinding(
            spin,
            spin.value,
            lambda value: spin.setValue(int(value) if value is not None else spin.minimum()),
            spin.valueChanged.connect,
        )

    if field.input_type == InputType.FLOAT:
        spin = QDoubleSpinBox(parent)
        spin.setDecimals(6)
        spin.setRange(
            float(field.min_value) if field.min_value is not None else -1e12,
            float(field.max_value) if field.max_value is not None else 1e12,
        )
        return FieldBinding(
            spin,
            spin.value,
            lambda value: spin.setValue(float(value) if value is not None else 0.0),
            spin.valueChanged.connect,
        )

    if field.input_type == InputType.BOOL:
        checkbox = QCheckBox(parent)
        return FieldBinding(
            checkbox,
            checkbox.isChecked,
            lambda value: checkbox.setChecked(bool(value)),
            checkbox.toggled.connect,
        )

    if field.input_type == InputType.CHOICE:
        combo = QComboBox(parent)
        if not field.required:
            combo.addItem("-- Select --", "")
        for option in field.choices:
            combo.addItem(option.label, option.value)
        return _combo_binding(field, combo)

    if field.input_type == InputType.MULTI_CHOICE:
        multi = MultiChoiceWidget(parent)
        multi.set_options(field.choices)
        return FieldBinding(
            multi,
            multi.values,
            lambda value: multi.set_values(value or []),
            multi.value_changed.connect,
        )

    if field.input_type in {
        InputType.FILE,
        InputType.DIRECTORY,
        InputType.EXISTING_FILE,
        InputType.EXISTING_DIRECTORY,
    }:
        picker = PathPickerWidget(
            mode="file" if field.input_type in {InputType.FILE, InputType.EXISTING_FILE} else "directory",
            existing_only=field.input_type in {InputType.EXISTING_FILE, InputType.EXISTING_DIRECTORY},
            dialog_title=field.browse_dialog_title,
            file_filter=field.file_filter,
            parent=parent,
        )
        picker.line_edit.setPlaceholderText(field.placeholder)
        picker.set_read_only(field.read_only)
        return FieldBinding(
            picker,
            picker.text,
            lambda value: picker.set_text("" if value is None else str(value)),
            picker.value_changed.connect,
        )

    if field.input_type == InputType.DATE:
        edit = QDateEdit(parent)
        edit.setCalendarPopup(True)
        edit.setDate(QDate.currentDate())

        def get_value() -> str:
            return edit.date().toPython().isoformat()

        def set_value(value: Any) -> None:
            if isinstance(value, date):
                edit.setDate(QDate(value.year, value.month, value.day))
            elif isinstance(value, str) and value:
                parsed = date.fromisoformat(value)
                edit.setDate(QDate(parsed.year, parsed.month, parsed.day))

        return FieldBinding(edit, get_value, set_value, edit.dateChanged.connect)

    if field.input_type == InputType.DATETIME:
        edit = QDateTimeEdit(parent)
        edit.setCalendarPopup(True)
        edit.setDateTime(QDateTime.currentDateTime())

        def get_value() -> str:
            return edit.dateTime().toPython().isoformat()

        def set_value(value: Any) -> None:
            if isinstance(value, datetime):
                edit.setDateTime(QDateTime(value.year, value.month, value.day, value.hour, value.minute, value.second))
            elif isinstance(value, str) and value:
                parsed = datetime.fromisoformat(value)
                edit.setDateTime(
                    QDateTime(parsed.year, parsed.month, parsed.day, parsed.hour, parsed.minute, parsed.second)
                )

        return FieldBinding(edit, get_value, set_value, edit.dateTimeChanged.connect)

    if field.input_type == InputType.JSON:
        editor = QPlainTextEdit(parent)
        editor.setPlaceholderText(field.placeholder or '{"key": "value"}')
        return FieldBinding(
            editor,
            editor.toPlainText,
            lambda value: editor.setPlainText("" if value is None else str(value)),
            editor.textChanged.connect,
        )

    fallback = QLineEdit(parent)
    fallback.setPlaceholderText(field.placeholder)
    fallback.setReadOnly(field.read_only)
    if field.input_type == InputType.FLOAT:
        fallback.setValidator(QDoubleValidator(parent))
    return FieldBinding(
        fallback,
        fallback.text,
        lambda value: fallback.setText("" if value is None else str(value)),
        fallback.textChanged.connect,
    )
