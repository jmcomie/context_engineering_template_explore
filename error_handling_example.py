#!/usr/bin/env python3
"""Example showing error handling with MCP Server API."""

import asyncio
from pathlib import Path
from src.mcp_server_api import MCPServerAPI
from src.mcp_server_api.exceptions import (
    ServerNotFoundError,
    ServerInspectionError,
    ConfigGenerationError,
    VirtualEnvironmentError
)


async def error_handling_demo():
    """Demonstrate error handling patterns."""
    
    try:
        # This might raise VirtualEnvironmentError if no venv found
        api = MCPServerAPI(servers_dir=Path("servers"))
    except VirtualEnvironmentError as e:
        print(f"❌ Virtual environment error: {e}")
        return
    
    # Handle server not found
    try:
        await api.check_health("non_existent_server")
    except ServerNotFoundError as e:
        print(f"❌ Expected error - {e}")
    
    # Handle inspection errors
    try:
        # This will fail if server can't be inspected
        capabilities = await api.get_capabilities("problematic_server")
    except ServerNotFoundError:
        print("❌ Server not found")
    except ServerInspectionError as e:
        print(f"❌ Inspection failed: {e}")
    
    # Handle config generation errors
    try:
        # Generate config with invalid parameters
        config = await api.generate_config(server_names=["fake1", "fake2"])
    except ConfigGenerationError as e:
        print(f"❌ Config generation failed: {e}")
    
    # Safe pattern with full error handling
    servers = await api.list_servers()
    for server in servers:
        if server.available:
            try:
                caps = await api.get_capabilities(server.name)
                print(f"✅ {server.name} has {len(caps.tools)} tools")
            except Exception as e:
                print(f"⚠️  Failed to get capabilities for {server.name}: {e}")


if __name__ == "__main__":
    asyncio.run(error_handling_demo())