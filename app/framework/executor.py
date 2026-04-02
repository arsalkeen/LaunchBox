from __future__ import annotations

import argparse
import json
import logging
import queue
import sys
import threading
import time
import traceback
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable

from .discovery import discover_plugins
from .logging_config import setup_logging
from .masking import mask_payload
from .plugin_loader import resolve_entry_callable
from .registry import PluginRegistry
from .validation import validate_payload

LOGGER = logging.getLogger("LaunchBox.executor")

EXIT_OK = 0
EXIT_VALIDATION_ERROR = 2
EXIT_PLUGIN_NOT_FOUND = 3
EXIT_LOAD_ERROR = 4
EXIT_RUNTIME_ERROR = 5
EXIT_TIMEOUT = 124


@dataclass(slots=True)
class ExecutorOutcome:
    exit_code: int
    status: str
    elapsed_seconds: float
    message: str = ""


def _json_default(value: Any) -> Any:
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return str(value)


def _invoke_with_timeout(func: Callable[..., Any], kwargs: dict[str, Any], timeout_seconds: int | None) -> Any:
    out: "queue.Queue[tuple[str, Any]]" = queue.Queue(maxsize=1)

    def runner() -> None:
        try:
            result = func(**kwargs)
            out.put(("ok", result))
        except Exception as exc:  # pragma: no cover - exercised via executor tests
            out.put(("err", (exc, traceback.format_exc())))

    thread = threading.Thread(target=runner, daemon=True)
    thread.start()
    thread.join(timeout=timeout_seconds)

    if thread.is_alive():
        raise TimeoutError(f"Execution exceeded timeout ({timeout_seconds}s)")

    status, payload = out.get()
    if status == "err":
        exc, tb = payload
        raise RuntimeError(tb) from exc
    return payload


def execute_script(
    script_id: str,
    raw_payload: dict[str, Any],
    plugin_root: Path | None = None,
    base_package: str | None = "app.scripts",
) -> ExecutorOutcome:
    start = time.perf_counter()
    registry = PluginRegistry.from_discovery(discover_plugins(plugin_root=plugin_root, base_package=base_package))

    contract = registry.get(script_id)
    if contract is None:
        message = f"Plugin '{script_id}' was not found"
        print(message, file=sys.stderr, flush=True)
        return ExecutorOutcome(EXIT_PLUGIN_NOT_FOUND, "plugin_not_found", time.perf_counter() - start, message)

    validation = validate_payload(contract, raw_payload)
    if not validation.ok:
        print("Payload validation failed:", file=sys.stderr, flush=True)
        for issue in validation.errors:
            print(f" - {issue.field}: {issue.message}", file=sys.stderr, flush=True)
        return ExecutorOutcome(
            EXIT_VALIDATION_ERROR,
            "validation_error",
            time.perf_counter() - start,
            "Payload validation failed",
        )

    safe_payload = validation.payload
    print(f"[executor] Starting '{contract.name}' ({contract.id})", flush=True)
    LOGGER.info("Executing %s with payload=%s", contract.id, mask_payload(contract, safe_payload))

    try:
        entry = resolve_entry_callable(contract, scripts_root=plugin_root or Path("app/scripts"), base_package=base_package)
    except Exception as exc:
        message = f"Failed to load plugin entrypoint: {exc}"
        print(message, file=sys.stderr, flush=True)
        LOGGER.exception(message)
        return ExecutorOutcome(EXIT_LOAD_ERROR, "load_error", time.perf_counter() - start, message)

    try:
        result = _invoke_with_timeout(entry, safe_payload, contract.timeout_seconds)
    except TimeoutError as exc:
        message = str(exc)
        print(message, file=sys.stderr, flush=True)
        return ExecutorOutcome(EXIT_TIMEOUT, "timeout", time.perf_counter() - start, message)
    except Exception as exc:
        message = f"Unhandled plugin runtime error: {exc}"
        print(message, file=sys.stderr, flush=True)
        LOGGER.exception("Plugin execution failed")
        return ExecutorOutcome(EXIT_RUNTIME_ERROR, "runtime_error", time.perf_counter() - start, message)

    exit_code = EXIT_OK
    if isinstance(result, int):
        exit_code = result
    elif result is not None:
        print("[executor] Result:", json.dumps(result, default=_json_default), flush=True)

    elapsed = time.perf_counter() - start
    print(f"[executor] Finished in {elapsed:.2f}s with exit_code={exit_code}", flush=True)
    status = "success" if exit_code == 0 else "failed"
    return ExecutorOutcome(exit_code=exit_code, status=status, elapsed_seconds=elapsed)


def _parse_payload(payload: str) -> dict[str, Any]:
    raw = json.loads(payload)
    if not isinstance(raw, dict):
        raise ValueError("Payload must be a JSON object")
    return raw


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generic Pattern B plugin executor")
    parser.add_argument("--script-id", required=True, help="Plugin/script id to execute")
    parser.add_argument("--payload", required=True, help="JSON payload string")
    parser.add_argument("--plugin-root", default=None, help="Optional plugin root override")
    parser.add_argument("--base-package", default="app.scripts", help="Plugin base package (set empty for file mode)")
    return parser


def main(argv: list[str] | None = None) -> int:
    setup_logging()
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    try:
        payload = _parse_payload(args.payload)
    except Exception as exc:
        print(f"Invalid payload JSON: {exc}", file=sys.stderr, flush=True)
        return EXIT_VALIDATION_ERROR

    base_package = args.base_package or None
    plugin_root = Path(args.plugin_root) if args.plugin_root else None

    outcome = execute_script(
        script_id=args.script_id,
        raw_payload=payload,
        plugin_root=plugin_root,
        base_package=base_package,
    )
    return outcome.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
