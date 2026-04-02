class FrameworkError(Exception):
    """Base exception for framework-specific errors."""


class DiscoveryError(FrameworkError):
    """Raised when plugin discovery fails."""


class ContractError(FrameworkError):
    """Raised when a plugin contract is invalid."""


class PayloadValidationError(FrameworkError):
    """Raised when user payload fails contract validation."""


class PluginLoadError(FrameworkError):
    """Raised when plugin module/function loading fails."""


class ExecutionError(FrameworkError):
    """Raised when plugin execution fails."""
