from __future__ import annotations

import html
import json
from datetime import date, datetime
from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.framework.contracts import ScriptContract
from app.framework.persistence import PersistenceStore
from app.framework.validation import validate_payload

from .dialogs import ask_preset_name, confirm_plugin_execution, show_validation_errors
from .dynamic_form import DynamicForm
from .process_runner import ProcessRunner


class ScriptDetailPanel(QWidget):
    running_state_changed = Signal(bool)

    def __init__(self, persistence: PersistenceStore, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.persistence = persistence
        self.contract: ScriptContract | None = None
        self._presets: list[str] = []

        self.title_label = QLabel("Select a tool", self)
        self.title_label.setStyleSheet("font-size: 20px; font-weight: 700;")
        self.meta_label = QLabel("", self)
        self.description_label = QLabel("", self)
        self.description_label.setWordWrap(True)
        self.help_label = QLabel("", self)
        self.help_label.setWordWrap(True)

        self.form = DynamicForm(self)

        self.execute_button = QPushButton("Execute", self)
        self.stop_button = QPushButton("Stop", self)
        self.stop_button.setProperty("secondary", True)
        self.stop_button.setEnabled(False)
        self.reset_button = QPushButton("Reset", self)
        self.reset_button.setProperty("secondary", True)
        self.clear_output_button = QPushButton("Clear Output", self)
        self.clear_output_button.setProperty("secondary", True)
        self.copy_output_button = QPushButton("Copy Output", self)
        self.copy_output_button.setProperty("secondary", True)
        self.save_output_button = QPushButton("Save Output", self)
        self.save_output_button.setProperty("secondary", True)
        self.save_preset_button = QPushButton("Save Preset", self)
        self.save_preset_button.setProperty("secondary", True)
        self.load_preset_button = QPushButton("Load Preset", self)
        self.load_preset_button.setProperty("secondary", True)

        self.output_console = QTextEdit(self)
        self.output_console.setReadOnly(True)

        self.status_label = QLabel("Idle", self)
        self.exit_code_label = QLabel("Exit code: -", self)
        self.elapsed_label = QLabel("Elapsed: 0.00s", self)

        buttons = QHBoxLayout()
        buttons.addWidget(self.execute_button)
        buttons.addWidget(self.stop_button)
        buttons.addWidget(self.reset_button)
        buttons.addStretch(1)
        buttons.addWidget(self.save_preset_button)
        buttons.addWidget(self.load_preset_button)
        buttons.addWidget(self.clear_output_button)
        buttons.addWidget(self.copy_output_button)
        buttons.addWidget(self.save_output_button)

        status = QHBoxLayout()
        status.addWidget(self.status_label)
        status.addStretch(1)
        status.addWidget(self.exit_code_label)
        status.addWidget(self.elapsed_label)

        layout = QVBoxLayout(self)
        layout.addWidget(self.title_label)
        layout.addWidget(self.meta_label)
        layout.addWidget(self.description_label)
        layout.addWidget(self.help_label)
        layout.addWidget(self.form, 1)
        layout.addLayout(buttons)
        layout.addWidget(self.output_console, 1)
        layout.addLayout(status)

        self.runner = ProcessRunner(self)

        self.execute_button.clicked.connect(self.execute_current)
        self.stop_button.clicked.connect(self.runner.stop)
        self.reset_button.clicked.connect(self._reset)
        self.clear_output_button.clicked.connect(self.output_console.clear)
        self.copy_output_button.clicked.connect(self.output_console.copy)
        self.save_output_button.clicked.connect(self._save_output)
        self.save_preset_button.clicked.connect(self._save_preset)
        self.load_preset_button.clicked.connect(self._load_preset)

        self.runner.started.connect(self._on_started)
        self.runner.stdout_text.connect(lambda text: self._append_output(text, stderr=False))
        self.runner.stderr_text.connect(lambda text: self._append_output(text, stderr=True))
        self.runner.finished.connect(self._on_finished)

    def set_plugin(self, contract: ScriptContract | None) -> None:
        self.contract = contract
        self.output_console.clear()

        if contract is None:
            self.title_label.setText("Select a tool")
            self.description_label.setText("")
            self.help_label.setText("")
            self.meta_label.setText("")
            return

        danger = "DANGEROUS" if contract.dangerous else "SAFE"
        self.title_label.setText(contract.name)
        self.meta_label.setText(
            f"ID: {contract.id} | Version: {contract.version} | Category: {contract.category or '-'} | {danger}"
        )
        self.description_label.setText(contract.description)
        self.help_label.setText(contract.short_help or contract.long_help or "")
        self.form.set_contract(contract)

        last_values = self.persistence.get_last_values(contract.id)
        if last_values:
            self.form.set_values(last_values)

        self._presets = self.persistence.list_presets(contract.id)
        self.status_label.setText("Idle")
        self.exit_code_label.setText("Exit code: -")
        self.elapsed_label.setText("Elapsed: 0.00s")

    def execute_current(self) -> None:
        if self.contract is None:
            return

        raw_values = self.form.values()
        validation = validate_payload(self.contract, raw_values)
        if not validation.ok:
            show_validation_errors(self, validation.errors)
            self.status_label.setText("Validation failed")
            return

        if not confirm_plugin_execution(self, self.contract):
            self.status_label.setText("Cancelled by user")
            return

        self.persistence.set_last_values(self.contract, validation.payload)

        payload_json = json.dumps(validation.payload, default=_json_default)
        self.runner.run(self.contract.id, payload_json, timeout_seconds=self.contract.timeout_seconds)

    def _on_started(self) -> None:
        self.execute_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.reset_button.setEnabled(False)
        self.save_preset_button.setEnabled(False)
        self.load_preset_button.setEnabled(False)
        self.status_label.setText("Running")
        self.exit_code_label.setText("Exit code: -")
        self.elapsed_label.setText("Elapsed: 0.00s")
        self.running_state_changed.emit(True)

    def _on_finished(self, exit_code: int, status: str, elapsed: float) -> None:
        self.execute_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.reset_button.setEnabled(True)
        self.save_preset_button.setEnabled(True)
        self.load_preset_button.setEnabled(True)

        if status == "success":
            message = self.contract.success_message if self.contract else None
            self.status_label.setText(message or "Success")
        elif status == "cancelled":
            self.status_label.setText("Cancelled")
        elif status == "timeout":
            self.status_label.setText("Timed out")
        else:
            message = self.contract.failure_message if self.contract else None
            self.status_label.setText(message or "Failed")

        self.exit_code_label.setText(f"Exit code: {exit_code}")
        self.elapsed_label.setText(f"Elapsed: {elapsed:.2f}s")
        self.running_state_changed.emit(False)

    def _reset(self) -> None:
        self.form.reset_to_defaults()

    def _append_output(self, text: str, stderr: bool) -> None:
        color = "#9f1239" if stderr else "#102a43"
        escaped = html.escape(text).replace("\n", "<br>")
        self.output_console.insertHtml(f"<span style='color:{color}'>{escaped}</span>")
        self.output_console.moveCursor(self.output_console.textCursor().MoveOperation.End)

    def _save_output(self) -> None:
        output = self.output_console.toPlainText()
        if not output:
            QMessageBox.information(self, "No Output", "There is no output to save yet.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save output", "execution-output.txt", "Text Files (*.txt)")
        if path:
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(output)

    def _save_preset(self) -> None:
        if self.contract is None:
            return
        name = ask_preset_name(self)
        if not name:
            return
        values = self.form.values(include_inactive=True)
        self.persistence.save_preset(self.contract, name, values)
        self._presets = self.persistence.list_presets(self.contract.id)
        QMessageBox.information(self, "Preset Saved", f"Preset '{name}' saved.")

    def _load_preset(self) -> None:
        if self.contract is None:
            return
        if not self._presets:
            QMessageBox.information(self, "No Presets", "No presets are available for this plugin.")
            return

        choice, ok = QFileDialog.getOpenFileName(self, "Load Preset (JSON)", "", "JSON Files (*.json)")
        if ok and choice:
            try:
                with open(choice, "r", encoding="utf-8") as handle:
                    data = json.load(handle)
                if not isinstance(data, dict):
                    raise ValueError("Preset file must contain a JSON object")
                self.form.set_values(data)
            except Exception as exc:
                QMessageBox.warning(self, "Preset Error", str(exc))
                return

        from PySide6.QtWidgets import QInputDialog

        preset_name, ok = QInputDialog.getItem(self, "Load Preset", "Preset", self._presets, 0, False)
        if ok and preset_name:
            values = self.persistence.get_preset(self.contract.id, preset_name)
            if values is not None:
                self.form.set_values(values)


def _json_default(value: Any) -> Any:
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value
