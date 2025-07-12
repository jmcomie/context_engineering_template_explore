"""Main API class for MCP Server management."""

import logging
from pathlib import Path

from .config_generator import generate_servers_config, save_config
from .discovery import discover_servers
from .exceptions import ServerNotFoundError, VirtualEnvironmentError
from .inspector import check_server_health, inspect_server
from .models import MCPServersConfig, ServerCapabilities, ServerInfo

logger = logging.getLogger(__name__)


class MCPServerAPI:
    """Main API for managing MCP servers."""

    def __init__(self, servers_dir: Path = Path("servers")):
        """Initialize MCP Server API.

        Args:
            servers_dir: Path to the directory containing MCP servers

        Raises:
            VirtualEnvironmentError: If virtual environment is not properly configured
        """
        self.servers_dir = servers_dir.absolute()
        self._ensure_venv()
        logger.info(
            f"Initialized MCP Server API with servers directory: {self.servers_dir}"
        )

    def _ensure_venv(self) -> None:
        """Ensure virtual environment exists and is accessible.

        Raises:
            VirtualEnvironmentError: If virtual environment is not found
        """
        self.venv_python = Path(".venv/bin/python").absolute()
        if not self.venv_python.exists():
            # Try alternative location
            alt_venv = Path("venv/bin/python").absolute()
            if alt_venv.exists():
                self.venv_python = alt_venv
            else:
                raise VirtualEnvironmentError(
                    "Virtual environment not found at .venv/bin/python or "
                    "venv/bin/python"
                )
        logger.debug(f"Using virtual environment Python: {self.venv_python}")

    async def list_servers(self) -> list[ServerInfo]:
        """List all available servers in the servers directory.

        Returns:
            List of ServerInfo objects with availability status

        Note:
            This method also performs health checks on each server
        """
        logger.info("Listing all servers")

        # Discover all servers
        servers = await discover_servers(self.servers_dir)

        # Check health for each server
        for server in servers:
            try:
                server.available = await check_server_health(server, self.venv_python)
                if not server.available:
                    server.error = "Health check failed"
            except Exception as e:
                server.available = False
                server.error = str(e)
                logger.warning(f"Health check failed for {server.name}: {e}")

        return servers

    async def check_health(self, server_name: str) -> bool:
        """Check if a specific server is healthy/executable.

        Args:
            server_name: Name of the server to check

        Returns:
            True if server is healthy, False otherwise

        Raises:
            ServerNotFoundError: If server is not found
        """
        logger.info(f"Checking health for server: {server_name}")

        # Find the server
        servers = await discover_servers(self.servers_dir)
        server = next((s for s in servers if s.name == server_name), None)

        if not server:
            raise ServerNotFoundError(f"Server '{server_name}' not found")

        return await check_server_health(server, self.venv_python)

    async def get_capabilities(self, server_name: str) -> ServerCapabilities:
        """Get capabilities (tools, prompts, resources) for a specific server.

        Args:
            server_name: Name of the server to inspect

        Returns:
            ServerCapabilities object with discovered capabilities

        Raises:
            ServerNotFoundError: If server is not found
            ServerInspectionError: If inspection fails
        """
        logger.info(f"Getting capabilities for server: {server_name}")

        # Find the server
        servers = await discover_servers(self.servers_dir)
        server = next((s for s in servers if s.name == server_name), None)

        if not server:
            raise ServerNotFoundError(f"Server '{server_name}' not found")

        # Inspect server to get capabilities
        return await inspect_server(server, self.venv_python)

    async def generate_config(
        self,
        server_names: list[str] | None = None,
        output_path: Path | None = None,
    ) -> MCPServersConfig:
        """Generate MCP Server JSON configuration.

        Args:
            server_names: Optional list of server names to include.
                If None, include all servers.
            output_path: Optional path to save the config.
                If provided, saves to file.

        Returns:
            MCPServersConfig object with generated configurations

        Raises:
            ConfigGenerationError: If config generation fails
        """
        logger.info(f"Generating config for servers: {server_names or 'all'}")

        # Discover all servers and check their health
        servers = await self.list_servers()

        # Filter to available servers only
        available_servers = [s for s in servers if s.available]

        # Generate config
        config = generate_servers_config(
            available_servers, self.venv_python, server_names
        )

        # Save if output path provided
        if output_path:
            save_config(config, output_path)

        return config

    async def get_server_info(self, server_name: str) -> ServerInfo:
        """Get detailed information about a specific server.

        Args:
            server_name: Name of the server

        Returns:
            ServerInfo object with server details

        Raises:
            ServerNotFoundError: If server is not found
        """
        logger.info(f"Getting info for server: {server_name}")

        servers = await discover_servers(self.servers_dir)
        server = next((s for s in servers if s.name == server_name), None)

        if not server:
            raise ServerNotFoundError(f"Server '{server_name}' not found")

        # Update health status
        server.available = await check_server_health(server, self.venv_python)

        return server
