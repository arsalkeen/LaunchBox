from __future__ import annotations

import sys
from pathlib import Path

from .generated_plugin_imports import PLUGIN_HIDDEN_IMPORTS
from .paths import is_frozen, resources_root, scripts_root


def executor_command(script_id: str, payload_json: str) -> list[str]:
    if is_frozen():
        return [sys.executable, "--executor", "--script-id", script_id, "--payload", payload_json]
    return [sys.executable, "-m", "app.framework.executor", "--script-id", script_id, "--payload", payload_json]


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
    base = Path(getattr(sys, "_MEIPASS", Path.cwd()))
    return base / relative
