"""Custom exceptions for MCP Server API."""


class MCPServerAPIError(Exception):
    """Base exception for MCP Server API errors."""

    pass


class ServerNotFoundError(MCPServerAPIError):
    """Raised when a requested server is not found."""

    pass


class ServerHealthCheckError(MCPServerAPIError):
    """Raised when server health check fails."""

    pass


class ServerInspectionError(MCPServerAPIError):
    """Raised when server inspection fails."""

    pass


class ConfigGenerationError(MCPServerAPIError):
    """Raised when config generation fails."""

    pass


class InvalidServerTypeError(MCPServerAPIError):
    """Raised when server type is not recognized."""

    pass


class VirtualEnvironmentError(MCPServerAPIError):
    """Raised when virtual environment is not properly configured."""

    pass
