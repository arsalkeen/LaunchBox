from __future__ import annotations

import logging
import traceback
from dataclasses import dataclass, field
from pathlib import Path

from .contracts import PluginDiagnostics, ScriptContract
from .enums import DiagnosticSeverity
from .paths import scripts_root
from .plugin_loader import load_contract


@dataclass(slots=True)
class DiscoveryResult:
    contracts: dict[str, ScriptContract] = field(default_factory=dict)
    diagnostics: list[PluginDiagnostics] = field(default_factory=list)


LOGGER = logging.getLogger("LaunchBox.discovery")


def discover_plugins(
    plugin_root: Path | None = None,
    base_package: str | None = "app.scripts",
) -> DiscoveryResult:
    root = plugin_root or scripts_root()
    result = DiscoveryResult()

    if not root.exists():
        result.diagnostics.append(
            PluginDiagnostics(
                severity=DiagnosticSeverity.WARNING,
                message=f"Plugin root does not exist: {root}",
                plugin_path=str(root),
            )
        )
        return result

    for candidate in sorted([p for p in root.iterdir() if p.is_dir()], key=lambda p: p.name.lower()):
        manifest = candidate / "manifest.py"
        if not manifest.exists():
            continue
        plugin_id = candidate.name
        try:
            contract = load_contract(plugin_id, scripts_root=root, base_package=base_package)
            if contract.id != plugin_id:
                raise ValueError(
                    f"Manifest id '{contract.id}' does not match folder name '{plugin_id}'."
                )
            if contract.id in result.contracts:
                raise ValueError(f"Duplicate plugin id discovered: {contract.id}")
            result.contracts[contract.id] = contract
            LOGGER.info("Discovered plugin: %s", contract.id)
        except Exception as exc:
            tb = traceback.format_exc()
            result.diagnostics.append(
                PluginDiagnostics(
                    plugin_id=plugin_id,
                    plugin_path=str(candidate),
                    severity=DiagnosticSeverity.ERROR,
                    message=str(exc),
                    exception_type=type(exc).__name__,
                    traceback=tb,
                )
            )
            LOGGER.error("Invalid plugin '%s': %s", plugin_id, exc)

    return result
