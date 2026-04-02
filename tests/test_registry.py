from __future__ import annotations

from app.framework.discovery import discover_plugins
from app.framework.registry import PluginRegistry


def test_registry_visible_and_search() -> None:
    registry = PluginRegistry.from_discovery(discover_plugins())

    visible_ids = [item.id for item in registry.visible()]
    assert "example_report" in visible_ids
    assert "example_cleanup" in visible_ids

    searched = registry.search(query="cleanup")
    assert any(item.id == "example_cleanup" for item in searched)
