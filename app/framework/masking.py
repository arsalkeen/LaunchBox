from __future__ import annotations

from typing import Any

from .contracts import ScriptContract


def mask_value(value: Any) -> str:
    if value is None:
        return "<none>"
    text = str(value)
    if not text:
        return "<empty>"
    return "*" * min(8, max(4, len(text)))


def mask_payload(contract: ScriptContract, payload: dict[str, Any]) -> dict[str, Any]:
    masked = dict(payload)
    for field in contract.inputs:
        if field.name not in masked:
            continue
        if field.secret or field.mask_in_logs:
            masked[field.name] = mask_value(masked[field.name])
    return masked
