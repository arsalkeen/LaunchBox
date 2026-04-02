from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


def run(
    account_id: str,
    days: int = 7,
    verbose: bool = False,
    output_path: str | None = None,
    filters_json: dict[str, Any] | list[Any] | str | None = None,
    notes: str | None = None,
) -> int:
    print(f"Preparing report for account={account_id}, days={days}", flush=True)
    time.sleep(0.35)

    if verbose:
        print("Verbose mode is enabled.", flush=True)

    parsed_filters: Any = None
    if isinstance(filters_json, str) and filters_json.strip():
        parsed_filters = json.loads(filters_json)
    elif filters_json:
        parsed_filters = filters_json

    for step in range(1, 5):
        print(f"Step {step}/4: processing data batch...", flush=True)
        time.sleep(0.45)

    summary = {
        "account_id": account_id,
        "days": days,
        "records_processed": days * 12,
        "filters": parsed_filters,
        "notes_present": bool(notes and notes.strip()),
    }

    print("Report summary:", json.dumps(summary), flush=True)

    if output_path:
        destination = Path(output_path).expanduser()
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(summary, indent=2), encoding="utf-8")
        print(f"Wrote report file: {destination}", flush=True)

    print("Report generation complete.", flush=True)
    return 0
