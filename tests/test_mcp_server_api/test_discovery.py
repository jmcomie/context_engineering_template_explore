"""Tests for server discovery functionality."""

from pathlib import Path

import pytest

from mcp_server_api.discovery import discover_servers
from mcp_server_api.models import ServerType


class TestDiscovery:
    """Test server discovery functionality."""

    @pytest.mark.asyncio
    async def test_discover_python_file(self, tmp_path: Path) -> None:
        """Test discovery of standalone Python files."""
        # Create a test server file
        server_file = tmp_path / "servers" / "test_server.py"
        server_file.parent.mkdir()
        server_file.write_text("# MCP server")

        # Discover servers
        servers = await discover_servers(tmp_path / "servers")

        # Verify discovery
        assert len(servers) == 1
        assert servers[0].name == "test_server"
        assert servers[0].type == ServerType.PYTHON_FILE
        assert servers[0].path == server_file

    @pytest.mark.asyncio
    async def test_discover_directory_server(self, tmp_path: Path) -> None:
        """Test discovery of directory with main.py."""
        # Create a directory server
        server_dir = tmp_path / "servers" / "dir_server"
        server_dir.mkdir(parents=True)
        main_file = server_dir / "main.py"
        main_file.write_text("# MCP server main")

        # Discover servers
        servers = await discover_servers(tmp_path / "servers")

        # Verify discovery
        assert len(servers) == 1
        assert servers[0].name == "dir_server"
        assert servers[0].type == ServerType.PYTHON_DIRECTORY
        assert servers[0].path == main_file

    @pytest.mark.asyncio
    async def test_discover_json_server(self, tmp_path: Path) -> None:
        """Test discovery of JSON configuration files."""
        # Create a JSON server config
        server_file = tmp_path / "servers" / "json_config.json"
        server_file.parent.mkdir()
        server_file.write_text('{"mcpServers": {}}')

        # Discover servers
        servers = await discover_servers(tmp_path / "servers")

        # Verify discovery
        assert len(servers) == 1
        assert servers[0].name == "json_config"
        assert servers[0].type == ServerType.JSON_CONFIG
        assert servers[0].path == server_file

    @pytest.mark.asyncio
    async def test_discover_multiple_servers(self, tmp_path: Path) -> None:
        """Test discovery of multiple server types."""
        servers_dir = tmp_path / "servers"
        servers_dir.mkdir()

        # Create different server types
        (servers_dir / "server1.py").write_text("# Server 1")

        server2_dir = servers_dir / "server2"
        server2_dir.mkdir()
        (server2_dir / "main.py").write_text("# Server 2")

        (servers_dir / "config.json").write_text('{"mcpServers": {}}')

        # Discover servers
        servers = await discover_servers(servers_dir)

        # Verify all servers discovered
        assert len(servers) == 3
        server_names = {s.name for s in servers}
        assert server_names == {"server1", "server2", "config"}

    @pytest.mark.asyncio
    async def test_discover_empty_directory(self, tmp_path: Path) -> None:
        """Test discovery in empty directory."""
        servers_dir = tmp_path / "servers"
        servers_dir.mkdir()

        servers = await discover_servers(servers_dir)
        assert len(servers) == 0

    @pytest.mark.asyncio
    async def test_discover_nonexistent_directory(self, tmp_path: Path) -> None:
        """Test discovery with non-existent directory."""
        servers = await discover_servers(tmp_path / "nonexistent")
        assert len(servers) == 0

    @pytest.mark.asyncio
    async def test_skip_non_server_files(self, tmp_path: Path) -> None:
        """Test that non-server files are skipped."""
        servers_dir = tmp_path / "servers"
        servers_dir.mkdir()

        # Create various non-server files
        (servers_dir / "README.md").write_text("# README")
        (servers_dir / "data.txt").write_text("Some data")
        (servers_dir / "config.yaml").write_text("config: true")

        # Create one valid server
        (servers_dir / "valid_server.py").write_text("# MCP server")

        # Discover servers
        servers = await discover_servers(servers_dir)

        # Only the valid server should be discovered
        assert len(servers) == 1
        assert servers[0].name == "valid_server"

    @pytest.mark.asyncio
    async def test_discover_directory_without_main(self, tmp_path: Path) -> None:
        """Test that directories without main.py are skipped."""
        servers_dir = tmp_path / "servers"
        servers_dir.mkdir()

        # Create directory without main.py
        sub_dir = servers_dir / "not_a_server"
        sub_dir.mkdir()
        (sub_dir / "other.py").write_text("# Not main.py")

        # Discover servers
        servers = await discover_servers(servers_dir)

        # Directory should be skipped
        assert len(servers) == 0

    @pytest.mark.asyncio
    async def test_servers_sorted_by_name(self, tmp_path: Path) -> None:
        """Test that discovered servers are sorted by name."""
        servers_dir = tmp_path / "servers"
        servers_dir.mkdir()

        # Create servers in non-alphabetical order
        (servers_dir / "zebra.py").write_text("# Z")
        (servers_dir / "alpha.py").write_text("# A")
        (servers_dir / "beta.py").write_text("# B")

        # Discover servers
        servers = await discover_servers(servers_dir)

        # Verify sorted order
        assert len(servers) == 3
        assert [s.name for s in servers] == ["alpha", "beta", "zebra"]
