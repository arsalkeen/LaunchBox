from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.framework.contracts import ScriptContract, ScriptInput
from app.framework.enums import InputType


def test_contract_accepts_rich_input_contract() -> None:
    contract = ScriptContract(
        id="sample_plugin",
        name="Sample",
        description="desc",
        version="1.0.0",
        entry_module="sample.module",
        entry_function="run",
        inputs=[
            ScriptInput(
                name="environment",
                label="Environment",
                input_type=InputType.CHOICE,
                choices=[("dev", "Development"), ("prod", "Production")],
            )
        ],
    )

    assert contract.inputs[0].choices[0].value == "dev"


def test_contract_rejects_duplicate_input_names() -> None:
    with pytest.raises(ValidationError):
        ScriptContract(
            id="dup_fields",
            name="Duplicate",
            description="desc",
            version="1.0.0",
            entry_module="sample.module",
            entry_function="run",
            inputs=[
                ScriptInput(name="x", label="X", input_type=InputType.STRING),
                ScriptInput(name="x", label="X2", input_type=InputType.STRING),
            ],
        )


def test_choice_field_requires_choices() -> None:
    with pytest.raises(ValidationError):
        ScriptInput(name="env", label="Env", input_type=InputType.CHOICE)


def test_dangerous_contract_requires_confirmation_by_default() -> None:
    contract = ScriptContract(
        id="dangerous_plugin",
        name="Danger",
        description="desc",
        version="1.0.0",
        entry_module="sample.module",
        entry_function="run",
        dangerous=True,
    )
    assert contract.requires_confirmation is True
