from __future__ import annotations

from PySide6.QtWidgets import QInputDialog, QMessageBox, QWidget

from app.framework.contracts import ScriptContract, ValidationIssue


def show_validation_errors(parent: QWidget, issues: list[ValidationIssue]) -> None:
    text = "\n".join([f"- {issue.field}: {issue.message}" for issue in issues])
    QMessageBox.warning(parent, "Validation Error", text)


def confirm_plugin_execution(parent: QWidget, contract: ScriptContract) -> bool:
    if not contract.requires_confirmation and not contract.dangerous:
        return True
    title = "Confirm Dangerous Action" if contract.dangerous else "Confirm Execution"
    if contract.confirm_text:
        text = contract.confirm_text
    elif contract.dangerous:
        text = f"{contract.name} is marked as dangerous. Do you want to continue?"
    else:
        text = f"Run {contract.name}?"
    return QMessageBox.question(parent, title, text) == QMessageBox.StandardButton.Yes


def ask_preset_name(parent: QWidget) -> str | None:
    value, ok = QInputDialog.getText(parent, "Save Preset", "Preset name:")
    if not ok:
        return None
    value = value.strip()
    return value or None
