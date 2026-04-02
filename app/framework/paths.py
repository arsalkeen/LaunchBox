from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "LaunchBox"


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def runtime_base_dir() -> Path:
    if is_frozen() and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return project_root()


def app_root() -> Path:
    return runtime_base_dir() / "app"


def scripts_root() -> Path:
    return app_root() / "scripts"


def resources_root() -> Path:
    return app_root() / "resources"


def resolve_resource(*parts: str) -> Path:
    return resources_root().joinpath(*parts)


def user_data_dir(app_name: str = APP_NAME) -> Path:
    if sys.platform.startswith("win"):
        base = Path(os.getenv("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.getenv("XDG_CONFIG_HOME", Path.home() / ".config"))
    path = base / app_name
    path.mkdir(parents=True, exist_ok=True)
    return path


def logs_dir() -> Path:
    path = user_data_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path
