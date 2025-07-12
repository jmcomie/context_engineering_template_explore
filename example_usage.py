#!/usr/bin/env python3
"""Example usage of the MCP Server API."""

import asyncio
from pathlib import Path

from src.mcp_server_api import MCPServerAPI


async def main():
    """Demonstrate key MCP Server API functionality."""

    # Initialize the API
    # By default, it looks for servers in the "servers" directory
    api = MCPServerAPI(servers_dir=Path("servers"))
    print("✅ MCP Server API initialized\n")

    # 1. List all available servers
    print("📋 Listing all servers:")
    servers = await api.list_servers()
    for server in servers:
        status = "✓" if server.available else "✗"
        print(f"  {status} {server.name} ({server.type.value})")
        if server.error:
            print(f"     Error: {server.error}")
    print()

    # 2. Check health of a specific server
    if servers:
        server_name = servers[0].name
        print(f"🏥 Checking health of '{server_name}':")
        try:
            is_healthy = await api.check_health(server_name)
            print(f"  Server is {'healthy' if is_healthy else 'unhealthy'}")
        except Exception as e:
            print(f"  Error: {e}")
        print()
    
    # 3. Get capabilities of a Python server
    python_servers = [s for s in servers if s.available and s.type.value != "json_config"]
    if python_servers:
        server = python_servers[0]
        print(f"🔧 Getting capabilities for '{server.name}':")
        try:
            capabilities = await api.get_capabilities(server.name)
            print(f"  Tools: {len(capabilities.tools)}")
            for tool in capabilities.tools:
                print(f"    - {tool.name}: {tool.description}")
            
            print(f"  Prompts: {len(capabilities.prompts)}")
            for prompt in capabilities.prompts:
                print(f"    - {prompt.name}: {prompt.description}")
                
            print(f"  Resources: {len(capabilities.resources)}")
            for resource in capabilities.resources:
                print(f"    - {resource.uri}: {resource.name}")
        except Exception as e:
            print(f"  Error: {e}")
        print()
    
    # 4. Get detailed info about a specific server
    if servers:
        server_name = servers[0].name
        print(f"ℹ️  Getting info for '{server_name}':")
        try:
            info = await api.get_server_info(server_name)
            print(f"  Name: {info.name}")
            print(f"  Type: {info.type.value}")
            print(f"  Path: {info.path}")
            print(f"  Available: {info.available}")
        except Exception as e:
            print(f"  Error: {e}")
        print()
    
    # 5. Generate MCP configuration
    print("⚙️  Generating MCP configuration:")
    try:
        # Generate config for all available servers
        config = await api.generate_config()
        print(f"  Generated config for {len(config.mcpServers)} servers:")
        
        for name, server_config in config.mcpServers.items():
            print(f"    - {name}:")
            print(f"      command: {server_config.command}")
            print(f"      args: {server_config.args}")
            if server_config.env:
                print(f"      env: {server_config.env}")
        
        # Save config to file
        output_path = Path("generated_mcp_config.json")
        config_with_output = await api.generate_config(output_path=output_path)
        print(f"\n  ✅ Config saved to: {output_path}")
        
    except Exception as e:
        print(f"  Error: {e}")
    print()
    
    # 6. Generate config for specific servers only
    print("🎯 Generating config for specific servers:")
    available_names = [s.name for s in servers if s.available]
    if available_names:
        try:
            # Generate config for just the first available server
            selective_config = await api.generate_config(
                server_names=[available_names[0]]
            )
            print(f"  Generated config for: {list(selective_config.mcpServers.keys())}")
        except Exception as e:
            print(f"  Error: {e}")


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
