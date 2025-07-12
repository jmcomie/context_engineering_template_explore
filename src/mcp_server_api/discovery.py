"""Server discovery logic for MCP Server API."""

import logging
from pathlib import Path

from .models import ServerInfo, ServerType

logger = logging.getLogger(__name__)


async def discover_servers(servers_path: Path) -> list[ServerInfo]:
    """Discover all MCP servers in the given directory.

    Args:
        servers_path: Path to the servers directory

    Returns:
        List of ServerInfo objects for discovered servers
    """
    servers: list[ServerInfo] = []

    if not servers_path.exists():
        logger.warning(f"Servers directory does not exist: {servers_path}")
        return servers

    if not servers_path.is_dir():
        logger.error(f"Servers path is not a directory: {servers_path}")
        return servers

    logger.info(f"Discovering servers in: {servers_path}")

    for item in servers_path.iterdir():
        try:
            if item.suffix == ".py":
                # Standalone Python file
                servers.append(
                    ServerInfo(name=item.stem, path=item, type=ServerType.PYTHON_FILE)
                )
                logger.debug(f"Found Python server: {item.name}")

            elif item.is_dir() and (item / "main.py").exists():
                # Directory with main.py
                servers.append(
                    ServerInfo(
                        name=item.name,
                        path=item / "main.py",
                        type=ServerType.PYTHON_DIRECTORY,
                    )
                )
                logger.debug(f"Found directory server: {item.name}")

            elif item.suffix == ".json":
                # JSON config file
                servers.append(
                    ServerInfo(name=item.stem, path=item, type=ServerType.JSON_CONFIG)
                )
                logger.debug(f"Found JSON server config: {item.name}")

            else:
                logger.debug(f"Skipping non-server file: {item.name}")

        except Exception as e:
            logger.error(f"Error processing {item}: {e}")
            continue

    logger.info(f"Discovered {len(servers)} servers")
    return sorted(servers, key=lambda s: s.name)
