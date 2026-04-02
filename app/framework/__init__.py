"""Core framework modules for plugin contracts, discovery, and execution."""

from .contracts import ChoiceOption, PluginDiagnostics, ScriptContract, ScriptInput
from .discovery import DiscoveryResult, discover_plugins
from .registry import PluginRegistry

__all__ = [
    "ChoiceOption",
    "PluginDiagnostics",
    "ScriptContract",
    "ScriptInput",
    "DiscoveryResult",
    "PluginRegistry",
    "discover_plugins",
]
