"""MCP server inspection logic."""

import json
import logging
from contextlib import AsyncExitStack
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from .exceptions import ServerInspectionError
from .models import (
    MCPPrompt,
    MCPResource,
    MCPTool,
    ServerCapabilities,
    ServerInfo,
    ServerType,
)

logger = logging.getLogger(__name__)


async def inspect_server(  # type: ignore[return]
    server_info: ServerInfo, venv_python: Path | None = None
) -> ServerCapabilities:
    """Inspect an MCP server to discover its capabilities.

    Args:
        server_info: Information about the server to inspect
        venv_python: Path to virtual environment Python executable

    Returns:
        ServerCapabilities object with discovered tools, prompts, and resources

    Raises:
        ServerInspectionError: If server inspection fails
    """
    logger.info(f"Inspecting server: {server_info.name}")

    if server_info.type == ServerType.JSON_CONFIG:
        # Parse JSON config to extract capabilities
        return await parse_json_capabilities(server_info)

    # For Python servers, connect via STDIO
    if venv_python is None:
        venv_python = Path(".venv/bin/python").absolute()

    if not venv_python.exists():
        raise ServerInspectionError(
            f"Virtual environment Python not found: {venv_python}"
        )

    # Create server parameters
    server_params = StdioServerParameters(
        command=str(venv_python), args=[str(server_info.path)], env=None
    )

    try:
        # Use AsyncExitStack for proper resource cleanup
        async with AsyncExitStack() as stack:
            # Connect to server
            logger.debug(f"Connecting to server via STDIO: {server_info.name}")
            read, write = await stack.enter_async_context(stdio_client(server_params))

            # Create session
            session = await stack.enter_async_context(ClientSession(read, write))

            # Initialize connection
            logger.debug("Initializing MCP session")
            await session.initialize()

            # Discover capabilities
            logger.debug("Listing server tools")
            tools_response = await session.list_tools()
            tools = [
                MCPTool(
                    name=tool.name,
                    description=tool.description,
                    inputSchema=tool.inputSchema,
                )
                for tool in tools_response.tools
            ]

            logger.debug("Listing server prompts")
            prompts_response = await session.list_prompts()
            prompts = [
                MCPPrompt(
                    name=prompt.name,
                    description=prompt.description,
                    arguments=prompt.arguments,
                )
                for prompt in prompts_response.prompts
            ]

            logger.debug("Listing server resources")
            resources_response = await session.list_resources()
            resources = [
                MCPResource(
                    uri=resource.uri,
                    name=resource.name,
                    description=resource.description,
                )
                for resource in resources_response.resources
            ]

            logger.info(
                f"Server {server_info.name} capabilities: "
                f"{len(tools)} tools, {len(prompts)} prompts, "
                f"{len(resources)} resources"
            )

            return ServerCapabilities(
                server_name=server_info.name,
                tools=tools,
                prompts=prompts,
                resources=resources,
            )

    except Exception as e:
        logger.error(f"Failed to inspect server {server_info.name}: {e}")
        raise ServerInspectionError(f"Failed to inspect server: {str(e)}") from e


async def parse_json_capabilities(server_info: ServerInfo) -> ServerCapabilities:
    """Parse capabilities from a JSON config file.

    Args:
        server_info: Information about the JSON server config

    Returns:
        ServerCapabilities object (empty for JSON configs as they
        don't expose capabilities)

    Raises:
        ServerInspectionError: If JSON parsing fails
    """
    logger.debug(f"Parsing JSON config: {server_info.path}")

    try:
        with open(server_info.path) as f:
            config = json.load(f)

        # Validate JSON structure
        if "mcpServers" not in config:
            logger.warning(f"JSON config missing 'mcpServers' key: {server_info.path}")

        # JSON configs don't expose capabilities directly
        # They just define how to run servers
        return ServerCapabilities(
            server_name=server_info.name, tools=[], prompts=[], resources=[]
        )

    except json.JSONDecodeError as e:
        raise ServerInspectionError(f"Invalid JSON in {server_info.path}: {e}") from e
    except Exception as e:
        raise ServerInspectionError(
            f"Failed to parse JSON config {server_info.path}: {e}"
        ) from e


async def check_server_health(
    server_info: ServerInfo, venv_python: Path | None = None
) -> bool:
    """Check if a server is healthy/executable.

    Args:
        server_info: Information about the server to check
        venv_python: Path to virtual environment Python executable

    Returns:
        True if server is healthy, False otherwise
    """
    logger.debug(f"Checking health for server: {server_info.name}")

    try:
        if server_info.type == ServerType.JSON_CONFIG:
            # For JSON configs, just check if file is valid JSON
            with open(server_info.path) as f:
                json.load(f)
            return True
        else:
            # For Python servers, try to connect and initialize
            await inspect_server(server_info, venv_python)
            return True

    except Exception as e:
        logger.warning(f"Server {server_info.name} health check failed: {e}")
        return False
