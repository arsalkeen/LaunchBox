from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .contracts import ScriptContract
from .paths import user_data_dir


class PersistenceStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (user_data_dir() / "state.json")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._data = self._load()

    def _default_data(self) -> dict[str, Any]:
        return {
            "window": {},
            "last_selected_plugin": None,
            "last_values": {},
            "presets": {},
        }

    def _load(self) -> dict[str, Any]:
        if not self.path.exists():
            return self._default_data()
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return self._default_data()

    def _save(self) -> None:
        temp_path = self.path.with_suffix(".tmp")
        temp_path.write_text(json.dumps(self._data, indent=2, sort_keys=True, default=str), encoding="utf-8")
        temp_path.replace(self.path)

    def get_window_state(self) -> dict[str, Any]:
        return dict(self._data.get("window", {}))

    def set_window_state(self, state: dict[str, Any]) -> None:
        self._data["window"] = dict(state)
        self._save()

    def get_last_selected_plugin(self) -> str | None:
        value = self._data.get("last_selected_plugin")
        return value if isinstance(value, str) else None

    def set_last_selected_plugin(self, plugin_id: str) -> None:
        self._data["last_selected_plugin"] = plugin_id
        self._save()

    def get_last_values(self, plugin_id: str) -> dict[str, Any]:
        return dict(self._data.get("last_values", {}).get(plugin_id, {}))

    def set_last_values(self, contract: ScriptContract, payload: dict[str, Any]) -> None:
        if not contract.save_last_values:
            return
        values = self._sanitize_values(contract, payload, for_presets=False)
        self._data.setdefault("last_values", {})[contract.id] = values
        self._save()

    def list_presets(self, plugin_id: str) -> list[str]:
        presets = self._data.get("presets", {}).get(plugin_id, {})
        return sorted(presets.keys())

    def save_preset(self, contract: ScriptContract, preset_name: str, payload: dict[str, Any]) -> None:
        if not contract.save_named_presets:
            return
        values = self._sanitize_values(contract, payload, for_presets=True)
        self._data.setdefault("presets", {}).setdefault(contract.id, {})[preset_name] = values
        self._save()

    def get_preset(self, plugin_id: str, preset_name: str) -> dict[str, Any] | None:
        value = self._data.get("presets", {}).get(plugin_id, {}).get(preset_name)
        if isinstance(value, dict):
            return dict(value)
        return None

    def delete_preset(self, plugin_id: str, preset_name: str) -> None:
        presets = self._data.get("presets", {}).get(plugin_id, {})
        if preset_name in presets:
            del presets[preset_name]
            self._save()

    @staticmethod
    def _sanitize_values(contract: ScriptContract, payload: dict[str, Any], for_presets: bool) -> dict[str, Any]:
        allowed: dict[str, Any] = {}
        for field in contract.inputs:
            if field.name not in payload:
                continue
            if not field.persist_value:
                continue
            if for_presets and not field.persist_in_presets:
                continue
            if (field.secret or field.mask_in_logs) and not field.store_secret:
                continue
            allowed[field.name] = payload[field.name]
        return allowed
