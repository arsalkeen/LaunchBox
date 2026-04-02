from __future__ import annotations

from dataclasses import dataclass, field

from .contracts import PluginDiagnostics, ScriptContract
from .discovery import DiscoveryResult


@dataclass(slots=True)
class PluginRegistry:
    contracts: dict[str, ScriptContract] = field(default_factory=dict)
    diagnostics: list[PluginDiagnostics] = field(default_factory=list)

    @classmethod
    def from_discovery(cls, result: DiscoveryResult) -> "PluginRegistry":
        return cls(contracts=result.contracts, diagnostics=result.diagnostics)

    def get(self, script_id: str) -> ScriptContract | None:
        return self.contracts.get(script_id)

    def require(self, script_id: str) -> ScriptContract:
        contract = self.get(script_id)
        if contract is None:
            raise KeyError(f"Plugin '{script_id}' not found")
        return contract

    def all(self) -> list[ScriptContract]:
        return list(self.contracts.values())

    def visible(self) -> list[ScriptContract]:
        plugins = [p for p in self.contracts.values() if p.enabled and p.show_in_menu]
        return sorted(
            plugins,
            key=lambda item: (
                (item.category or "").lower(),
                (item.subcategory or "").lower(),
                item.menu_order,
                item.name.lower(),
            ),
        )

    def categories(self) -> list[str]:
        categories = {p.category for p in self.visible() if p.category}
        return sorted(categories)

    def search(self, query: str = "", category: str | None = None, tag: str | None = None) -> list[ScriptContract]:
        text = query.strip().lower()
        results: list[ScriptContract] = []
        for plugin in self.visible():
            if category and plugin.category != category:
                continue
            if tag and tag not in plugin.tags:
                continue
            searchable = " ".join(
                [
                    plugin.id,
                    plugin.name,
                    plugin.description,
                    plugin.category or "",
                    " ".join(plugin.tags),
                ]
            ).lower()
            if text and text not in searchable:
                continue
            results.append(plugin)
        return results
