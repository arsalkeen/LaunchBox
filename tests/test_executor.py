from __future__ import annotations

from pathlib import Path

from app.framework.executor import (
    EXIT_LOAD_ERROR,
    EXIT_PLUGIN_NOT_FOUND,
    EXIT_VALIDATION_ERROR,
    execute_script,
)


def test_executor_success_for_example_report() -> None:
    outcome = execute_script(
        script_id="example_report",
        raw_payload={"account_id": "ACC-123", "days": 2, "verbose": False},
    )
    assert outcome.exit_code == 0


def test_executor_rejects_invalid_payload() -> None:
    outcome = execute_script(script_id="example_report", raw_payload={"days": 2})
    assert outcome.exit_code == EXIT_VALIDATION_ERROR


def test_executor_handles_missing_plugin() -> None:
    outcome = execute_script(script_id="missing_plugin", raw_payload={})
    assert outcome.exit_code == EXIT_PLUGIN_NOT_FOUND


def test_executor_handles_missing_module(tmp_path: Path) -> None:
    plugin = tmp_path / "broken_module"
    plugin.mkdir()
    (plugin / "manifest.py").write_text(
        """
from app.framework.contracts import ScriptContract
CONTRACT = ScriptContract(
    id=\"broken_module\",
    name=\"Broken\",
    description=\"broken\",
    version=\"1.0.0\",
    entry_module=\"does.not.exist\",
    entry_function=\"run\",
)
""",
        encoding="utf-8",
    )

    outcome = execute_script(
        script_id="broken_module",
        raw_payload={},
        plugin_root=tmp_path,
        base_package=None,
    )
    assert outcome.exit_code == EXIT_LOAD_ERROR


def test_executor_handles_missing_function(tmp_path: Path) -> None:
    plugin = tmp_path / "broken_function"
    plugin.mkdir()
    (plugin / "manifest.py").write_text(
        """
from app.framework.contracts import ScriptContract
CONTRACT = ScriptContract(
    id=\"broken_function\",
    name=\"Broken Function\",
    description=\"broken\",
    version=\"1.0.0\",
    entry_module=\"math\",
    entry_function=\"not_here\",
)
""",
        encoding="utf-8",
    )

    outcome = execute_script(
        script_id="broken_function",
        raw_payload={},
        plugin_root=tmp_path,
        base_package=None,
    )
    assert outcome.exit_code == EXIT_LOAD_ERROR
