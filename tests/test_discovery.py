from __future__ import annotations

from pathlib import Path

from app.framework.discovery import discover_plugins


def _write_valid_plugin(root: Path, plugin_id: str) -> None:
    plugin_dir = root / plugin_id
    plugin_dir.mkdir(parents=True)
    (plugin_dir / "manifest.py").write_text(
        """
from app.framework.contracts import ScriptContract

CONTRACT = ScriptContract(
    id=\"valid_plugin\",
    name=\"Valid\",
    description=\"ok\",
    version=\"1.0.0\",
    entry_module=\"math\",
    entry_function=\"sqrt\",
)
""".replace("valid_plugin", plugin_id),
        encoding="utf-8",
    )


def test_discovery_collects_valid_and_invalid(tmp_path: Path) -> None:
    _write_valid_plugin(tmp_path, "valid_plugin")

    invalid = tmp_path / "invalid_plugin"
    invalid.mkdir()
    (invalid / "manifest.py").write_text("BROKEN = True\n", encoding="utf-8")

    result = discover_plugins(plugin_root=tmp_path, base_package=None)

    assert "valid_plugin" in result.contracts
    assert len(result.diagnostics) == 1
    assert result.diagnostics[0].plugin_id == "invalid_plugin"
