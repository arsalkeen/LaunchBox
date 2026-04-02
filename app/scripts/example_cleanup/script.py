from __future__ import annotations

import time


def run(environment: str, resource_prefix: str, dry_run: bool = True) -> int:
    print(
        f"Starting cleanup simulation for environment={environment}, prefix={resource_prefix}, dry_run={dry_run}",
        flush=True,
    )

    candidates = [f"{resource_prefix}{suffix}" for suffix in ["cache", "tmp", "old-jobs"]]

    if dry_run:
        print("Dry run enabled: no destructive action will occur.", flush=True)
    else:
        print("WARNING: dry_run is disabled. This is still simulation only in this example plugin.", flush=True)

    for idx, resource in enumerate(candidates, start=1):
        print(f"[{idx}/{len(candidates)}] Evaluating resource: {resource}", flush=True)
        time.sleep(0.4)
        if dry_run:
            print(f"Would remove: {resource}", flush=True)
        else:
            print(f"Simulated force-remove: {resource}", flush=True)
        time.sleep(0.25)

    if environment == "prod" and not dry_run:
        print("Strong warning: production simulated cleanup requested with dry_run disabled.", flush=True)

    print("Cleanup simulation finished.", flush=True)
    return 0
