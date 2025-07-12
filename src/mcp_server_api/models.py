"""Pydantic models for MCP Server API."""

from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class ServerType(str, Enum):
    """Types of MCP servers supported."""

    PYTHON_FILE = "python_file"
    PYTHON_DIRECTORY = "python_directory"
    JSON_CONFIG = "json_config"


class MCPTool(BaseModel):
    """Represents an MCP tool with its metadata."""

    name: str = Field(..., description="Name of the tool")
    description: str | None = Field(None, description="Description of the tool")
    inputSchema: dict[str, Any] | None = Field(
        None, description="JSON schema for tool input"
    )


class MCPPrompt(BaseModel):
    """Represents an MCP prompt template."""

    name: str = Field(..., description="Name of the prompt")
    description: str | None = Field(None, description="Description of the prompt")
    arguments: list[dict[str, Any]] | None = Field(
        None, description="Arguments for the prompt"
    )


class MCPResource(BaseModel):
    """Represents an MCP resource."""

    uri: str = Field(..., description="URI of the resource")
    name: str | None = Field(None, description="Name of the resource")
    description: str | None = Field(None, description="Description of the resource")


class ServerInfo(BaseModel):
    """Information about a discovered MCP server."""

    name: str = Field(..., description="Name of the server")
    path: Path = Field(..., description="Path to the server file or directory")
    type: ServerType = Field(..., description="Type of server")
    available: bool = Field(
        default=False, description="Whether server is executable/healthy"
    )
    error: str | None = Field(None, description="Error message if server check failed")


class ServerCapabilities(BaseModel):
    """Capabilities exposed by an MCP server."""

    server_name: str = Field(..., description="Name of the server")
    tools: list[MCPTool] = Field(
        default_factory=list, description="List of tools exposed by the server"
    )
    prompts: list[MCPPrompt] = Field(
        default_factory=list, description="List of prompts exposed by the server"
    )
    resources: list[MCPResource] = Field(
        default_factory=list, description="List of resources exposed by the server"
    )


class MCPServerConfig(BaseModel):
    """Configuration for a single MCP server."""

    command: str = Field(..., description="Command to execute the server")
    args: list[str] = Field(..., description="Arguments for the command")
    env: dict[str, str] | None = Field(
        None, description="Environment variables for the server"
    )


class MCPServersConfig(BaseModel):
    """Configuration for multiple MCP servers."""

    mcpServers: dict[str, MCPServerConfig] = Field(
        ..., description="Dictionary of server configurations"
    )
