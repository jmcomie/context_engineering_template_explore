"""MCP Server JSON config generation."""

import json
import logging
from pathlib import Path

from .exceptions import ConfigGenerationError
from .models import MCPServerConfig, MCPServersConfig, ServerInfo, ServerType

logger = logging.getLogger(__name__)


def generate_server_config(
    server_info: ServerInfo, venv_python: Path | None = None
) -> MCPServerConfig:
    """Generate MCP server configuration for a single server.

    Args:
        server_info: Information about the server
        venv_python: Path to virtual environment Python executable

    Returns:
        MCPServerConfig for the server

    Raises:
        ConfigGenerationError: If config generation fails
    """
    if venv_python is None:
        venv_python = Path(".venv/bin/python").absolute()

    if not venv_python.exists():
        raise ConfigGenerationError(
            f"Virtual environment Python not found: {venv_python}"
        )

    if server_info.type == ServerType.JSON_CONFIG:
        # For JSON configs, parse and extract the config
        return parse_json_server_config(server_info)

    # For Python servers, generate config with venv python
    return MCPServerConfig(
        command=str(venv_python), args=[str(server_info.path.absolute())], env=None
    )


def parse_json_server_config(server_info: ServerInfo) -> MCPServerConfig:
    """Parse server config from a JSON file.

    Args:
        server_info: Information about the JSON server config

    Returns:
        MCPServerConfig extracted from JSON

    Raises:
        ConfigGenerationError: If parsing fails
    """
    try:
        with open(server_info.path) as f:
            config_data = json.load(f)

        if "mcpServers" not in config_data:
            raise ConfigGenerationError(
                f"JSON config missing 'mcpServers' key: {server_info.path}"
            )

        servers = config_data["mcpServers"]
        if not isinstance(servers, dict):
            raise ConfigGenerationError(
                f"'mcpServers' must be a dictionary: {server_info.path}"
            )

        # Check if server name matches filename
        if server_info.name not in servers:
            logger.warning(
                f"Server name '{server_info.name}' not found in JSON config. "
                f"Available servers: {list(servers.keys())}"
            )
            # Use the first server if name doesn't match
            if servers:
                server_key = list(servers.keys())[0]
                server_config = servers[server_key]
            else:
                raise ConfigGenerationError(
                    f"No servers defined in JSON config: {server_info.path}"
                )
        else:
            server_config = servers[server_info.name]

        # Validate and create MCPServerConfig
        if "command" not in server_config:
            raise ConfigGenerationError(
                f"Server config missing 'command': {server_info.path}"
            )

        return MCPServerConfig(
            command=server_config["command"],
            args=server_config.get("args", []),
            env=server_config.get("env"),
        )

    except json.JSONDecodeError as e:
        raise ConfigGenerationError(f"Invalid JSON in {server_info.path}: {e}") from e
    except Exception as e:
        raise ConfigGenerationError(
            f"Failed to parse JSON config {server_info.path}: {e}"
        ) from e


def generate_servers_config(
    servers: list[ServerInfo],
    venv_python: Path | None = None,
    server_names: list[str] | None = None,
) -> MCPServersConfig:
    """Generate MCP servers configuration for multiple servers.

    Args:
        servers: List of ServerInfo objects
        venv_python: Path to virtual environment Python executable
        server_names: Optional list of server names to include (if None, include all)

    Returns:
        MCPServersConfig with all server configurations

    Raises:
        ConfigGenerationError: If config generation fails for any server
    """
    logger.info(f"Generating config for {len(servers)} servers")

    # Filter servers if specific names requested
    if server_names is not None:
        servers = [s for s in servers if s.name in server_names]
        logger.debug(f"Filtered to {len(servers)} servers")

    configs: dict[str, MCPServerConfig] = {}

    for server_info in servers:
        try:
            config = generate_server_config(server_info, venv_python)
            configs[server_info.name] = config
            logger.debug(f"Generated config for server: {server_info.name}")
        except Exception as e:
            logger.error(f"Failed to generate config for {server_info.name}: {e}")
            # Continue with other servers instead of failing completely
            continue

    if not configs:
        raise ConfigGenerationError("No valid server configurations generated")

    return MCPServersConfig(mcpServers=configs)


def save_config(config: MCPServersConfig, output_path: Path) -> None:
    """Save MCP servers configuration to a JSON file.

    Args:
        config: MCPServersConfig to save
        output_path: Path where to save the JSON file

    Raises:
        ConfigGenerationError: If saving fails
    """
    try:
        # Ensure parent directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Convert to dict and save as JSON
        config_dict = config.model_dump()

        with open(output_path, "w") as f:
            json.dump(config_dict, f, indent=2)

        logger.info(f"Saved config to: {output_path}")

    except Exception as e:
        raise ConfigGenerationError(
            f"Failed to save config to {output_path}: {e}"
        ) from e
