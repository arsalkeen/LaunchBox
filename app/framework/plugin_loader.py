from __future__ import annotations

import importlib
import importlib.util
from pathlib import Path
from types import ModuleType
from typing import Any, Callable

from .contracts import ScriptContract
from .exceptions import ContractError, PluginLoadError


def _load_module_from_path(module_name: str, file_path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    if spec is None or spec.loader is None:
        raise PluginLoadError(f"Unable to create module spec for {file_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _manifest_module_name(script_id: str, base_package: str | None) -> str:
    if base_package:
        return f"{base_package}.{script_id}.manifest"
    return f"dynamic_plugins.{script_id}.manifest"


def load_contract(
    script_id: str,
    scripts_root: Path,
    base_package: str | None = "app.scripts",
) -> ScriptContract:
    manifest_module = _manifest_module_name(script_id, base_package)
    manifest_path = scripts_root / script_id / "manifest.py"

    try:
        if base_package:
            module = importlib.import_module(manifest_module)
        else:
            module = _load_module_from_path(manifest_module, manifest_path)
    except Exception as exc:
        raise PluginLoadError(f"Failed to import manifest for plugin '{script_id}': {exc}") from exc

    if not hasattr(module, "CONTRACT"):
        raise ContractError(f"Plugin '{script_id}' manifest does not define CONTRACT")

    raw_contract: Any = getattr(module, "CONTRACT")
    if isinstance(raw_contract, ScriptContract):
        contract = raw_contract
    else:
        contract = ScriptContract.model_validate(raw_contract)

    return contract


def _resolve_entry_module_name(
    script_id: str,
    entry_module: str,
    base_package: str | None,
) -> str:
    if entry_module.startswith(".") and base_package:
        return f"{base_package}.{script_id}{entry_module}"
    if base_package and "." not in entry_module:
        return f"{base_package}.{script_id}.{entry_module}"
    return entry_module


def resolve_entry_callable(
    contract: ScriptContract,
    scripts_root: Path,
    base_package: str | None = "app.scripts",
) -> Callable[..., Any]:
    module_name = _resolve_entry_module_name(contract.id, contract.entry_module, base_package)

    module: ModuleType | None = None
    try:
        module = importlib.import_module(module_name)
    except Exception:
        if base_package is None:
            cleaned = contract.entry_module[1:] if contract.entry_module.startswith(".") else contract.entry_module
            relative_module = cleaned.replace(".", "/")
            candidate_path = scripts_root / contract.id / f"{relative_module}.py"
            if candidate_path.exists():
                fallback_name = f"dynamic_plugins.{contract.id}.{cleaned.replace('/', '.')}"
                module = _load_module_from_path(fallback_name, candidate_path)

    if module is None:
        raise PluginLoadError(f"Unable to import entry module '{contract.entry_module}' for '{contract.id}'")

    func = getattr(module, contract.entry_function, None)
    if func is None or not callable(func):
        raise PluginLoadError(
            f"Entry function '{contract.entry_function}' not found/callable in module '{module.__name__}'"
        )
    return func
