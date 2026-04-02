from __future__ import annotations

import os
import sys
from pathlib import Path

from .generated_plugin_imports import PLUGIN_HIDDEN_IMPORTS
from .paths import is_frozen, resources_root, runtime_base_dir, scripts_root


def executor_command(script_id: str, payload_json: str) -> list[str]:
    if is_frozen():
        return [sys.executable, "--executor", "--script-id", script_id, "--payload", payload_json]
    return [sys.executable, "-u", "-m", "app.framework.executor", "--script-id", script_id, "--payload", payload_json]


def executor_environment(base: dict[str, str] | None = None) -> dict[str, str]:
    env = dict(base if base is not None else os.environ)
    env.setdefault("PYTHONUNBUFFERED", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    return env


def pyinstaller_datas() -> list[tuple[str, str]]:
    return [
        (str(resources_root()), "app/resources"),
        (str(scripts_root()), "app/scripts"),
    ]


def hidden_imports() -> list[str]:
    return sorted(set(PLUGIN_HIDDEN_IMPORTS))


def packaged_plugins_note() -> str:
    return (
        "Plugins are bundled at build time. Adding new plugins requires rebuilding the executable "
        "unless you implement an external plugin directory model."
    )


def resolve_bundled_path(relative: str) -> Path:
    return runtime_base_dir() / relative
