from __future__ import annotations

import json
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any

from .contracts import ScriptContract, ScriptInput, ValidationIssue, ValidationResult
from .enums import InputType


def _is_empty(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return value == ""
    if isinstance(value, (list, tuple, dict, set)):
        return len(value) == 0
    return False


def _parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return bool(value)
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"1", "true", "yes", "y", "on"}:
            return True
        if lowered in {"0", "false", "no", "n", "off"}:
            return False
    raise ValueError("must be a boolean")


def _rule_matches(rule: dict[str, Any] | None, current_values: dict[str, Any]) -> bool:
    if not rule:
        return True
    field_name = rule.get("field")
    if not field_name:
        return True
    current = current_values.get(field_name)

    if "equals" in rule and current != rule["equals"]:
        return False
    if "not_equals" in rule and current == rule["not_equals"]:
        return False
    if "in" in rule and current not in rule["in"]:
        return False
    if "not_in" in rule and current in rule["not_in"]:
        return False
    if "truthy" in rule:
        truthy = bool(current)
        if bool(rule["truthy"]) != truthy:
            return False
    return True


def is_field_active(field: ScriptInput, current_values: dict[str, Any]) -> bool:
    return _rule_matches(field.visible_if, current_values) and _rule_matches(field.enabled_if, current_values)


def _coerce_choice_value(field: ScriptInput, value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def _validate_string(field: ScriptInput, value: Any) -> str:
    text = "" if value is None else str(value)
    if not field.allow_empty and text == "":
        raise ValueError("cannot be empty")
    if field.min_length is not None and len(text) < field.min_length:
        raise ValueError(f"must be at least {field.min_length} characters")
    if field.max_length is not None and len(text) > field.max_length:
        raise ValueError(f"must be at most {field.max_length} characters")
    if field.pattern and not re.fullmatch(field.pattern, text):
        if field.pattern_description:
            raise ValueError(field.pattern_description)
        raise ValueError("does not match required format")
    return text


def _validate_single_field(field: ScriptInput, raw_value: Any) -> Any:
    if _is_empty(raw_value):
        if field.required:
            if field.allow_empty and field.input_type in {
                InputType.STRING,
                InputType.MULTILINE_STRING,
                InputType.PASSWORD,
            }:
                return ""
            raise ValueError("is required")
        return field.empty_value if field.empty_value is not None else None

    if field.input_type in {
        InputType.STRING,
        InputType.MULTILINE_STRING,
        InputType.PASSWORD,
        InputType.FILE,
        InputType.DIRECTORY,
        InputType.EXISTING_FILE,
        InputType.EXISTING_DIRECTORY,
    }:
        value = _validate_string(field, raw_value)

        path = Path(value).expanduser() if value else None
        if field.input_type == InputType.EXISTING_FILE and path and not path.is_file():
            raise ValueError("file does not exist")
        if field.input_type == InputType.EXISTING_DIRECTORY and path and not path.is_dir():
            raise ValueError("directory does not exist")
        if field.input_type == InputType.DIRECTORY and field.directory_must_exist and path and not path.is_dir():
            raise ValueError("directory must exist")
        return value

    if field.input_type == InputType.INT:
        number = int(raw_value)
        if field.min_value is not None and number < field.min_value:
            raise ValueError(f"must be >= {field.min_value}")
        if field.max_value is not None and number > field.max_value:
            raise ValueError(f"must be <= {field.max_value}")
        return number

    if field.input_type == InputType.FLOAT:
        number = float(raw_value)
        if field.min_value is not None and number < field.min_value:
            raise ValueError(f"must be >= {field.min_value}")
        if field.max_value is not None and number > field.max_value:
            raise ValueError(f"must be <= {field.max_value}")
        return number

    if field.input_type == InputType.BOOL:
        return _parse_bool(raw_value)

    if field.input_type == InputType.CHOICE:
        choice = _coerce_choice_value(field, raw_value)
        allowed = {item.value for item in field.choices}
        if choice not in allowed:
            raise ValueError(f"must be one of: {', '.join(sorted(allowed))}")
        return choice

    if field.input_type == InputType.MULTI_CHOICE:
        if isinstance(raw_value, str):
            items = [item.strip() for item in raw_value.split(",") if item.strip()]
        elif isinstance(raw_value, (list, tuple, set)):
            items = [str(item) for item in raw_value]
        else:
            raise ValueError("must be a list of selected values")
        allowed = {item.value for item in field.choices}
        invalid = [item for item in items if item not in allowed]
        if invalid:
            raise ValueError(f"invalid selections: {', '.join(invalid)}")
        return items

    if field.input_type == InputType.DATE:
        if isinstance(raw_value, date) and not isinstance(raw_value, datetime):
            return raw_value
        return date.fromisoformat(str(raw_value))

    if field.input_type == InputType.DATETIME:
        if isinstance(raw_value, datetime):
            return raw_value
        return datetime.fromisoformat(str(raw_value))

    if field.input_type == InputType.JSON:
        if isinstance(raw_value, (dict, list)):
            return raw_value
        if isinstance(raw_value, str):
            return json.loads(raw_value)
        raise ValueError("must be a JSON object, array, or JSON string")

    return raw_value


def validate_payload(contract: ScriptContract, payload: dict[str, Any]) -> ValidationResult:
    normalized: dict[str, Any] = {}
    errors: list[ValidationIssue] = []

    for field in sorted(contract.inputs, key=lambda x: x.display_order):
        if not is_field_active(field, {**payload, **normalized}):
            continue

        raw = payload.get(field.name, field.default)
        try:
            value = _validate_single_field(field, raw)
            if value is None and field.required:
                raise ValueError("is required")
            if value is not None:
                normalized[field.name] = value
        except Exception as exc:
            errors.append(ValidationIssue(field=field.name, message=str(exc)))

    return ValidationResult(payload=normalized, errors=errors)
