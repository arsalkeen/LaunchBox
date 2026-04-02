from __future__ import annotations

from pathlib import Path

import build


def _write(path: Path, text: str = "x = 1\n") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_discover_plugin_imports_recurses(monkeypatch, tmp_path: Path) -> None:
    scripts_root = tmp_path / "app" / "scripts"
    plugin_root = scripts_root / "sample_plugin"
    _write(plugin_root / "__init__.py")
    _write(plugin_root / "manifest.py")
    _write(plugin_root / "script.py")
    _write(plugin_root / "helpers" / "__init__.py")
    _write(plugin_root / "helpers" / "util.py")

    monkeypatch.setattr(build, "SCRIPTS_ROOT", scripts_root)
    modules = build.discover_plugin_imports()

    assert "app.scripts.sample_plugin" in modules
    assert "app.scripts.sample_plugin.manifest" in modules
    assert "app.scripts.sample_plugin.script" in modules
    assert "app.scripts.sample_plugin.helpers" in modules
    assert "app.scripts.sample_plugin.helpers.util" in modules
