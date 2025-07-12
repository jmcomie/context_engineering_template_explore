"""Tests for server inspection functionality."""

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from mcp_server_api.exceptions import ServerInspectionError
from mcp_server_api.inspector import (
    check_server_health,
    inspect_server,
    parse_json_capabilities,
)
from mcp_server_api.models import ServerInfo, ServerType


class TestInspector:
    """Test server inspection functionality."""

    @pytest.mark.asyncio
    async def test_parse_json_capabilities(self, tmp_path: Path) -> None:
        """Test parsing capabilities from JSON config."""
        # Create JSON config
        json_file = tmp_path / "server.json"
        json_config = {
            "mcpServers": {
                "test_server": {
                    "command": "python",
                    "args": ["server.py"],
                    "env": {"DEBUG": "true"},
                }
            }
        }
        json_file.write_text(json.dumps(json_config))

        # Create ServerInfo
        server_info = ServerInfo(
            name="test_server", path=json_file, type=ServerType.JSON_CONFIG
        )

        # Parse capabilities
        capabilities = await parse_json_capabilities(server_info)

        # JSON configs don't expose capabilities
        assert capabilities.server_name == "test_server"
        assert len(capabilities.tools) == 0
        assert len(capabilities.prompts) == 0
        assert len(capabilities.resources) == 0

    @pytest.mark.asyncio
    async def test_parse_json_invalid_json(self, tmp_path: Path) -> None:
        """Test parsing invalid JSON raises error."""
        # Create invalid JSON file
        json_file = tmp_path / "invalid.json"
        json_file.write_text("{ invalid json")

        server_info = ServerInfo(
            name="invalid", path=json_file, type=ServerType.JSON_CONFIG
        )

        # Should raise ServerInspectionError
        with pytest.raises(ServerInspectionError) as exc_info:
            await parse_json_capabilities(server_info)
        assert "Invalid JSON" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_parse_json_missing_mcpservers(self, tmp_path: Path) -> None:
        """Test parsing JSON without mcpServers key logs warning."""
        # Create JSON without mcpServers
        json_file = tmp_path / "no_servers.json"
        json_file.write_text('{"other": "data"}')

        server_info = ServerInfo(
            name="no_servers", path=json_file, type=ServerType.JSON_CONFIG
        )

        # Should not raise but log warning
        capabilities = await parse_json_capabilities(server_info)
        assert capabilities.server_name == "no_servers"

    @pytest.mark.asyncio
    @patch("mcp_server_api.inspector.stdio_client")
    @patch("mcp_server_api.inspector.ClientSession")
    async def test_inspect_python_server(
        self,
        mock_session_class: MagicMock,
        mock_stdio_client: MagicMock,
        tmp_path: Path,
    ) -> None:
        """Test inspecting a Python MCP server."""
        # Setup mocks
        mock_read = AsyncMock()
        mock_write = AsyncMock()
        mock_stdio_client.return_value.__aenter__.return_value = (mock_read, mock_write)

        mock_session = AsyncMock()
        mock_session_class.return_value.__aenter__.return_value = mock_session

        # Mock server responses
        mock_tool = MagicMock()
        mock_tool.name = "tool1"
        mock_tool.description = "Tool 1"
        mock_tool.inputSchema = {"type": "object"}

        mock_tools_response = MagicMock()
        mock_tools_response.tools = [mock_tool]
        mock_session.list_tools.return_value = mock_tools_response

        mock_prompt = MagicMock()
        mock_prompt.name = "prompt1"
        mock_prompt.description = "Prompt 1"
        mock_prompt.arguments = []

        mock_prompts_response = MagicMock()
        mock_prompts_response.prompts = [mock_prompt]
        mock_session.list_prompts.return_value = mock_prompts_response

        mock_resource = MagicMock()
        mock_resource.uri = "resource://test"
        mock_resource.name = "Test Resource"
        mock_resource.description = "Test"

        mock_resources_response = MagicMock()
        mock_resources_response.resources = [mock_resource]
        mock_session.list_resources.return_value = mock_resources_response

        # Create server info
        server_info = ServerInfo(
            name="test_server", path=tmp_path / "server.py", type=ServerType.PYTHON_FILE
        )

        # Create mock venv python
        venv_python = tmp_path / ".venv" / "bin" / "python"
        venv_python.parent.mkdir(parents=True)
        venv_python.touch()

        # Inspect server
        capabilities = await inspect_server(server_info, venv_python)

        # Verify results
        assert capabilities.server_name == "test_server"
        assert len(capabilities.tools) == 1
        assert capabilities.tools[0].name == "tool1"
        assert len(capabilities.prompts) == 1
        assert capabilities.prompts[0].name == "prompt1"
        assert len(capabilities.resources) == 1
        assert capabilities.resources[0].uri == "resource://test"

        # Verify session was initialized
        mock_session.initialize.assert_called_once()

    @pytest.mark.asyncio
    @patch("mcp_server_api.inspector.stdio_client")
    async def test_inspect_server_connection_failure(
        self, mock_stdio_client: MagicMock, tmp_path: Path
    ) -> None:
        """Test handling of server connection failure."""
        # Setup mock to raise exception
        mock_stdio_client.return_value.__aenter__.side_effect = Exception(
            "Connection failed"
        )

        server_info = ServerInfo(
            name="failing_server",
            path=tmp_path / "server.py",
            type=ServerType.PYTHON_FILE,
        )

        venv_python = tmp_path / ".venv" / "bin" / "python"
        venv_python.parent.mkdir(parents=True)
        venv_python.touch()

        # Should raise ServerInspectionError
        with pytest.raises(ServerInspectionError) as exc_info:
            await inspect_server(server_info, venv_python)
        assert "Failed to inspect server" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_inspect_server_no_venv(self, tmp_path: Path) -> None:
        """Test error when virtual environment not found."""
        server_info = ServerInfo(
            name="test_server", path=tmp_path / "server.py", type=ServerType.PYTHON_FILE
        )

        # Use non-existent venv path
        venv_python = tmp_path / "nonexistent" / "bin" / "python"

        with pytest.raises(ServerInspectionError) as exc_info:
            await inspect_server(server_info, venv_python)
        assert "Virtual environment Python not found" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_check_server_health_json(self, tmp_path: Path) -> None:
        """Test health check for JSON server."""
        # Create valid JSON config
        json_file = tmp_path / "server.json"
        json_file.write_text('{"mcpServers": {}}')

        server_info = ServerInfo(
            name="json_server", path=json_file, type=ServerType.JSON_CONFIG
        )

        # Check health
        is_healthy = await check_server_health(server_info)
        assert is_healthy is True

    @pytest.mark.asyncio
    async def test_check_server_health_invalid_json(self, tmp_path: Path) -> None:
        """Test health check for invalid JSON server."""
        # Create invalid JSON
        json_file = tmp_path / "invalid.json"
        json_file.write_text("{ invalid")

        server_info = ServerInfo(
            name="invalid_json", path=json_file, type=ServerType.JSON_CONFIG
        )

        # Check health
        is_healthy = await check_server_health(server_info)
        assert is_healthy is False

    @pytest.mark.asyncio
    @patch("mcp_server_api.inspector.inspect_server")
    async def test_check_server_health_python(
        self, mock_inspect: AsyncMock, tmp_path: Path
    ) -> None:
        """Test health check for Python server."""
        # Mock successful inspection
        mock_inspect.return_value = MagicMock()

        server_info = ServerInfo(
            name="python_server",
            path=tmp_path / "server.py",
            type=ServerType.PYTHON_FILE,
        )

        # Check health
        is_healthy = await check_server_health(server_info)
        assert is_healthy is True
        mock_inspect.assert_called_once()

    @pytest.mark.asyncio
    @patch("mcp_server_api.inspector.inspect_server")
    async def test_check_server_health_python_failure(
        self, mock_inspect: AsyncMock, tmp_path: Path
    ) -> None:
        """Test health check for failing Python server."""
        # Mock inspection failure
        mock_inspect.side_effect = Exception("Inspection failed")

        server_info = ServerInfo(
            name="failing_server",
            path=tmp_path / "server.py",
            type=ServerType.PYTHON_FILE,
        )

        # Check health
        is_healthy = await check_server_health(server_info)
        assert is_healthy is False
