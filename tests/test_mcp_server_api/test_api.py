"""Tests for the main MCP Server API."""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from mcp_server_api.api import MCPServerAPI
from mcp_server_api.exceptions import ServerNotFoundError, VirtualEnvironmentError
from mcp_server_api.models import ServerCapabilities, ServerInfo, ServerType


class TestMCPServerAPI:
    """Test the main MCP Server API."""

    @pytest.mark.asyncio
    async def test_init_with_venv(self, tmp_path: Path) -> None:
        """Test API initialization with virtual environment."""
        # Create mock venv
        venv_python = tmp_path / ".venv" / "bin" / "python"
        venv_python.parent.mkdir(parents=True)
        venv_python.touch()

        # Create servers directory
        servers_dir = tmp_path / "servers"
        servers_dir.mkdir()

        # Change to tmp directory for venv discovery
        import os

        original_cwd = os.getcwd()
        try:
            os.chdir(tmp_path)
            api = MCPServerAPI(servers_dir)
            assert api.servers_dir == servers_dir.absolute()
            assert api.venv_python == venv_python.absolute()
        finally:
            os.chdir(original_cwd)

    def test_init_no_venv(self, tmp_path: Path) -> None:
        """Test API initialization without virtual environment."""
        # Create servers directory but no venv
        servers_dir = tmp_path / "servers"
        servers_dir.mkdir()

        # Change to tmp directory
        import os

        original_cwd = os.getcwd()
        try:
            os.chdir(tmp_path)
            with pytest.raises(VirtualEnvironmentError) as exc_info:
                MCPServerAPI(servers_dir)
            assert "Virtual environment not found" in str(exc_info.value)
        finally:
            os.chdir(original_cwd)

    @pytest.mark.asyncio
    @patch("mcp_server_api.api.discover_servers")
    @patch("mcp_server_api.api.check_server_health")
    async def test_list_servers(
        self, mock_check_health: AsyncMock, mock_discover: AsyncMock, tmp_path: Path
    ) -> None:
        """Test listing servers with health checks."""
        # Setup mocks
        mock_servers = [
            ServerInfo(
                name="server1",
                path=tmp_path / "server1.py",
                type=ServerType.PYTHON_FILE,
            ),
            ServerInfo(
                name="server2",
                path=tmp_path / "server2.py",
                type=ServerType.PYTHON_FILE,
            ),
        ]
        mock_discover.return_value = mock_servers
        mock_check_health.side_effect = [True, False]

        # Create API with mocked venv
        with patch.object(MCPServerAPI, "_ensure_venv"):
            api = MCPServerAPI()
            api.venv_python = tmp_path / ".venv" / "bin" / "python"

            # List servers
            servers = await api.list_servers()

            # Verify results
            assert len(servers) == 2
            assert servers[0].available is True
            assert servers[0].error is None
            assert servers[1].available is False
            assert servers[1].error == "Health check failed"

    @pytest.mark.asyncio
    @patch("mcp_server_api.api.discover_servers")
    @patch("mcp_server_api.api.check_server_health")
    async def test_check_health_server_found(
        self, mock_check_health: AsyncMock, mock_discover: AsyncMock, tmp_path: Path
    ) -> None:
        """Test health check for existing server."""
        # Setup mocks
        mock_server = ServerInfo(
            name="test_server",
            path=tmp_path / "test_server.py",
            type=ServerType.PYTHON_FILE,
        )
        mock_discover.return_value = [mock_server]
        mock_check_health.return_value = True

        # Create API
        with patch.object(MCPServerAPI, "_ensure_venv"):
            api = MCPServerAPI()
            api.venv_python = tmp_path / ".venv" / "bin" / "python"

            # Check health
            is_healthy = await api.check_health("test_server")
            assert is_healthy is True

    @pytest.mark.asyncio
    @patch("mcp_server_api.api.discover_servers")
    async def test_check_health_server_not_found(
        self, mock_discover: AsyncMock
    ) -> None:
        """Test health check for non-existent server."""
        # Setup mock
        mock_discover.return_value = []

        # Create API
        with patch.object(MCPServerAPI, "_ensure_venv"):
            api = MCPServerAPI()
            api.venv_python = Path(".venv/bin/python")

            # Check health should raise error
            with pytest.raises(ServerNotFoundError) as exc_info:
                await api.check_health("nonexistent")
            assert "Server 'nonexistent' not found" in str(exc_info.value)

    @pytest.mark.asyncio
    @patch("mcp_server_api.api.discover_servers")
    @patch("mcp_server_api.api.inspect_server")
    async def test_get_capabilities(
        self, mock_inspect: AsyncMock, mock_discover: AsyncMock, tmp_path: Path
    ) -> None:
        """Test getting server capabilities."""
        # Setup mocks
        mock_server = ServerInfo(
            name="test_server",
            path=tmp_path / "test_server.py",
            type=ServerType.PYTHON_FILE,
        )
        mock_discover.return_value = [mock_server]

        mock_capabilities = ServerCapabilities(
            server_name="test_server", tools=[], prompts=[], resources=[]
        )
        mock_inspect.return_value = mock_capabilities

        # Create API
        with patch.object(MCPServerAPI, "_ensure_venv"):
            api = MCPServerAPI()
            api.venv_python = tmp_path / ".venv" / "bin" / "python"

            # Get capabilities
            capabilities = await api.get_capabilities("test_server")
            assert capabilities.server_name == "test_server"

    @pytest.mark.asyncio
    @patch("mcp_server_api.api.check_server_health")
    @patch("mcp_server_api.api.discover_servers")
    @patch("mcp_server_api.api.generate_servers_config")
    async def test_generate_config_all_servers(
        self,
        mock_generate: MagicMock,
        mock_discover: AsyncMock,
        mock_check_health: AsyncMock,
        tmp_path: Path,
    ) -> None:
        """Test generating config for all servers."""
        # Setup mocks
        mock_servers = [
            ServerInfo(
                name="server1",
                path=tmp_path / "server1.py",
                type=ServerType.PYTHON_FILE,
                available=True,
            ),
            ServerInfo(
                name="server2",
                path=tmp_path / "server2.py",
                type=ServerType.PYTHON_FILE,
                available=True,
            ),
        ]
        mock_discover.return_value = mock_servers
        mock_check_health.return_value = True  # All servers healthy

        mock_config = MagicMock()
        mock_generate.return_value = mock_config

        # Create API
        with patch.object(MCPServerAPI, "_ensure_venv"):
            api = MCPServerAPI()
            api.venv_python = tmp_path / ".venv" / "bin" / "python"

            # Generate config
            config = await api.generate_config()

            # Verify all servers included
            mock_generate.assert_called_once()
            call_args = mock_generate.call_args[0]
            assert len(call_args[0]) == 2  # Both servers
            assert config == mock_config

    @pytest.mark.asyncio
    @patch("mcp_server_api.api.discover_servers")
    @patch("mcp_server_api.api.generate_servers_config")
    @patch("mcp_server_api.api.save_config")
    async def test_generate_config_with_output(
        self,
        mock_save: MagicMock,
        mock_generate: MagicMock,
        mock_discover: AsyncMock,
        tmp_path: Path,
    ) -> None:
        """Test generating config with file output."""
        # Setup mocks
        mock_servers = [
            ServerInfo(
                name="server1",
                path=tmp_path / "server1.py",
                type=ServerType.PYTHON_FILE,
                available=True,
            )
        ]
        mock_discover.return_value = mock_servers

        mock_config = MagicMock()
        mock_generate.return_value = mock_config

        # Create API
        with patch.object(MCPServerAPI, "_ensure_venv"):
            api = MCPServerAPI()
            api.venv_python = tmp_path / ".venv" / "bin" / "python"

            # Generate config with output
            output_path = tmp_path / "config.json"
            await api.generate_config(output_path=output_path)

            # Verify save was called
            mock_save.assert_called_once_with(mock_config, output_path)

    @pytest.mark.asyncio
    @patch("mcp_server_api.api.discover_servers")
    @patch("mcp_server_api.api.generate_servers_config")
    async def test_generate_config_filtered_servers(
        self, mock_generate: MagicMock, mock_discover: AsyncMock, tmp_path: Path
    ) -> None:
        """Test generating config for specific servers."""
        # Setup mocks
        mock_servers = [
            ServerInfo(
                name="server1",
                path=tmp_path / "server1.py",
                type=ServerType.PYTHON_FILE,
                available=True,
            ),
            ServerInfo(
                name="server2",
                path=tmp_path / "server2.py",
                type=ServerType.PYTHON_FILE,
                available=True,
            ),
        ]
        mock_discover.return_value = mock_servers

        # Create API
        with patch.object(MCPServerAPI, "_ensure_venv"):
            api = MCPServerAPI()
            api.venv_python = tmp_path / ".venv" / "bin" / "python"

            # Generate config for specific server
            await api.generate_config(server_names=["server1"])

            # Verify filter was passed
            call_args = mock_generate.call_args[0]
            assert call_args[2] == ["server1"]  # server_names argument

    @pytest.mark.asyncio
    @patch("mcp_server_api.api.discover_servers")
    @patch("mcp_server_api.api.check_server_health")
    async def test_get_server_info(
        self, mock_check_health: AsyncMock, mock_discover: AsyncMock, tmp_path: Path
    ) -> None:
        """Test getting detailed server information."""
        # Setup mocks
        mock_server = ServerInfo(
            name="test_server",
            path=tmp_path / "test_server.py",
            type=ServerType.PYTHON_FILE,
        )
        mock_discover.return_value = [mock_server]
        mock_check_health.return_value = True

        # Create API
        with patch.object(MCPServerAPI, "_ensure_venv"):
            api = MCPServerAPI()
            api.venv_python = tmp_path / ".venv" / "bin" / "python"

            # Get server info
            info = await api.get_server_info("test_server")

            # Verify
            assert info.name == "test_server"
            assert info.available is True
            mock_check_health.assert_called_once()

    @pytest.mark.asyncio
    @patch("mcp_server_api.api.discover_servers")
    async def test_get_server_info_not_found(self, mock_discover: AsyncMock) -> None:
        """Test getting info for non-existent server."""
        # Setup mock
        mock_discover.return_value = []

        # Create API
        with patch.object(MCPServerAPI, "_ensure_venv"):
            api = MCPServerAPI()
            api.venv_python = Path(".venv/bin/python")

            # Should raise error
            with pytest.raises(ServerNotFoundError) as exc_info:
                await api.get_server_info("nonexistent")
            assert "Server 'nonexistent' not found" in str(exc_info.value)
