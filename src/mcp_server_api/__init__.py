"""MCP Server API - A thin Python API for managing MCP servers."""

__version__ = "0.1.0"

from .api import MCPServerAPI
from .models import MCPServersConfig, ServerCapabilities, ServerInfo

__all__ = ["MCPServerAPI", "ServerInfo", "ServerCapabilities", "MCPServersConfig"]
