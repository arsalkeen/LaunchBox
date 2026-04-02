from __future__ import annotations

from pathlib import Path

from app.framework.contracts import ScriptContract, ScriptInput
from app.framework.enums import InputType
from app.framework.validation import validate_payload


def _build_contract(tmp_path: Path) -> ScriptContract:
    existing_file = tmp_path / "input.txt"
    existing_file.write_text("ok", encoding="utf-8")

    existing_dir = tmp_path / "folder"
    existing_dir.mkdir()

    return ScriptContract(
        id="validator_plugin",
        name="Validator",
        description="Validation test",
        version="1.0.0",
        entry_module="m",
        entry_function="f",
        inputs=[
            ScriptInput(name="required_text", label="Required", input_type=InputType.STRING, required=True, allow_empty=False),
            ScriptInput(name="count", label="Count", input_type=InputType.INT, min_value=1, max_value=5, default=1),
            ScriptInput(name="code", label="Code", input_type=InputType.STRING, pattern=r"[A-Z]{3}", required=True),
            ScriptInput(name="as_json", label="JSON", input_type=InputType.JSON, required=False),
            ScriptInput(name="input_file", label="Input file", input_type=InputType.EXISTING_FILE, required=True),
            ScriptInput(name="input_dir", label="Input dir", input_type=InputType.EXISTING_DIRECTORY, required=True),
            ScriptInput(name="flag", label="Flag", input_type=InputType.BOOL, default=False),
            ScriptInput(
                name="dependent",
                label="Dependent",
                input_type=InputType.STRING,
                visible_if={"field": "flag", "equals": True},
                required=False,
            ),
        ],
    )


def test_validate_payload_success(tmp_path: Path) -> None:
    contract = _build_contract(tmp_path)

    payload = {
        "required_text": "hello",
        "count": 2,
        "code": "ABC",
        "as_json": '{"x": 1}',
        "input_file": str(tmp_path / "input.txt"),
        "input_dir": str(tmp_path / "folder"),
        "flag": True,
        "dependent": "shown",
    }
    result = validate_payload(contract, payload)

    assert result.ok
    assert result.payload["count"] == 2
    assert result.payload["as_json"] == {"x": 1}


def test_validate_payload_rejects_invalid_values(tmp_path: Path) -> None:
    contract = _build_contract(tmp_path)

    payload = {
        "required_text": "",
        "count": 9,
        "code": "abc",
        "as_json": "not-json",
        "input_file": str(tmp_path / "missing.txt"),
        "input_dir": str(tmp_path / "missing-dir"),
    }
    result = validate_payload(contract, payload)

    assert not result.ok
    fields = {item.field for item in result.errors}
    assert {"required_text", "count", "code", "as_json", "input_file", "input_dir"}.issubset(fields)
