#!/usr/bin/env python3
"""Quick example of MCP Server API usage."""

import asyncio
from pathlib import Path
from src.mcp_server_api import MCPServerAPI


async def quick_demo():
    # Initialize API
    api = MCPServerAPI(servers_dir=Path("servers"))
    
    # List servers with health status
    servers = await api.list_servers()
    for s in servers:
        print(f"{s.name}: {'✓' if s.available else '✗'}")
    
    # Get capabilities for a specific server
    if servers:
        caps = await api.get_capabilities(servers[0].name)
        print(f"\nTools: {[t.name for t in caps.tools]}")
    
    # Generate and save config
    config = await api.generate_config(output_path=Path("mcp_config.json"))
    print(f"\nGenerated config with {len(config.mcpServers)} servers")


# Run it
asyncio.run(quick_demo())