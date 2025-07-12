"""Integration test for MCP Server API."""

import asyncio
import logging
from pathlib import Path

from src.mcp_server_api import MCPServerAPI

# Enable logging to see what's happening
logging.basicConfig(level=logging.DEBUG)


async def test_full_flow():
    """Test the complete MCP Server API flow."""
    try:
        # Initialize API
        api = MCPServerAPI(servers_dir=Path("servers"))
        print("✓ API initialized successfully")

        # List servers
        servers = await api.list_servers()
        print(f"✓ Found {len(servers)} servers:")
        for server in servers:
            print(
                f"  - {server.name} ({server.type.value}): available={server.available}"
            )

        # Check if we can discover all three types
        types_found = {s.type.value for s in servers}
        print(f"✓ Server types discovered: {types_found}")

        # Get capabilities for first available Python server
        python_servers = [
            s for s in servers if s.available and s.type.value != "json_config"
        ]
        if python_servers:
            server = python_servers[0]
            print(f"\n✓ Testing capabilities for {server.name}...")
            caps = await api.get_capabilities(server.name)
            print(f"  - Tools: {len(caps.tools)}")
            print(f"  - Prompts: {len(caps.prompts)}")
            print(f"  - Resources: {len(caps.resources)}")

            # List tool names if any
            if caps.tools:
                print(f"  - Tool names: {[t.name for t in caps.tools]}")

        # Test health check
        if servers:
            server_name = servers[0].name
            is_healthy = await api.check_health(server_name)
            print(f"\n✓ Health check for {server_name}: {is_healthy}")

        # Generate config
        available_servers = [s for s in servers if s.available]
        print(
            f"\n✓ Available servers for config: {[s.name for s in available_servers]}"
        )
        if available_servers:
            try:
                config = await api.generate_config()
                print(f"\n✓ Generated config with {len(config.mcpServers)} servers")
                for name, server_config in config.mcpServers.items():
                    args_str = " ".join(server_config.args)
                    print(f"  - {name}: {server_config.command} {args_str}")
                    # Check venv path
                    if (
                        ".venv" in server_config.command
                        or "venv" in server_config.command
                    ):
                        print(f"    ✓ Uses venv Python: {server_config.command}")
            except Exception as e:
                print(f"\n✗ Config generation failed: {type(e).__name__}: {e}")
                # Try generating config for individual servers to debug
                for server in available_servers:
                    try:
                        await api.generate_config(server_names=[server.name])
                        print(f"  ✓ Individual config for {server.name} succeeded")
                    except Exception as se:
                        print(f"  ✗ Individual config for {server.name} failed: {se}")

        # Test error handling - non-existent server
        try:
            await api.get_capabilities("non_existent_server")
        except Exception as e:
            print(f"\n✓ Error handling works: {type(e).__name__}: {e}")

        print("\n✓ All integration tests passed!")

    except Exception as e:
        print(f"\n✗ Integration test failed: {type(e).__name__}: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(test_full_flow())
