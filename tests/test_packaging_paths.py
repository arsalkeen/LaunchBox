from __future__ import annotations

from pathlib import Path

from app.framework.packaging import executor_command
from app.framework.paths import app_root, is_frozen, runtime_base_dir


def test_source_mode_paths() -> None:
    assert is_frozen() is False
    assert app_root().name == "app"


def test_frozen_mode_path_resolution(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr("sys.frozen", True, raising=False)
    monkeypatch.setattr("sys._MEIPASS", str(tmp_path), raising=False)

    assert is_frozen() is True
    assert runtime_base_dir() == tmp_path

    cmd = executor_command("example_report", "{}")
    assert "--executor" in cmd
