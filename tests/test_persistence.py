from __future__ import annotations

from pathlib import Path

from app.framework.contracts import ScriptContract, ScriptInput
from app.framework.enums import InputType
from app.framework.persistence import PersistenceStore


def _contract() -> ScriptContract:
    return ScriptContract(
        id="persist_plugin",
        name="Persist",
        description="desc",
        version="1.0.0",
        entry_module="m",
        entry_function="f",
        inputs=[
            ScriptInput(name="username", label="User", input_type=InputType.STRING),
            ScriptInput(name="password", label="Password", input_type=InputType.PASSWORD),
            ScriptInput(name="token", label="Token", input_type=InputType.STRING, secret=True, store_secret=False),
            ScriptInput(name="transient", label="Transient", input_type=InputType.STRING, persist_value=False),
            ScriptInput(
                name="non_preset",
                label="Non preset",
                input_type=InputType.STRING,
                persist_in_presets=False,
            ),
        ],
    )


def test_secret_fields_not_persisted(tmp_path: Path) -> None:
    store = PersistenceStore(path=tmp_path / "state.json")
    contract = _contract()

    payload = {
        "username": "alice",
        "password": "supersecret",
        "token": "abc",
        "transient": "skip",
        "non_preset": "x",
    }

    store.set_last_values(contract, payload)
    values = store.get_last_values(contract.id)

    assert values["username"] == "alice"
    assert "password" not in values
    assert "token" not in values
    assert "transient" not in values


def test_preset_respects_persist_in_presets(tmp_path: Path) -> None:
    store = PersistenceStore(path=tmp_path / "state.json")
    contract = _contract()
    payload = {
        "username": "alice",
        "password": "supersecret",
        "non_preset": "should-be-removed",
    }

    store.save_preset(contract, "default", payload)
    preset = store.get_preset(contract.id, "default")

    assert preset is not None
    assert preset["username"] == "alice"
    assert "password" not in preset
    assert "non_preset" not in preset
