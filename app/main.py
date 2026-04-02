from __future__ import annotations

import sys

from app.framework.discovery import discover_plugins
from app.framework.logging_config import setup_logging
from app.framework.persistence import PersistenceStore
from app.framework.registry import PluginRegistry
from app.gui.main_window import run_gui


def main(argv: list[str] | None = None) -> int:
    argv = list(argv if argv is not None else sys.argv[1:])
    setup_logging()

    if "--executor" in argv:
        argv.remove("--executor")
        from app.framework.executor import main as executor_main

        return executor_main(argv)

    discovery = discover_plugins()
    registry = PluginRegistry.from_discovery(discovery)
    persistence = PersistenceStore()
    return run_gui(registry=registry, persistence=persistence)


if __name__ == "__main__":
    raise SystemExit(main())
