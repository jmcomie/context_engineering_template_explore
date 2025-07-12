"""Another example MCP server in a directory structure."""

from mcp.server.fastmcp import FastMCP

# Create server instance
mcp = FastMCP("another-server")


@mcp.tool()
async def get_time() -> str:
    """Get the current time."""
    from datetime import datetime

    return datetime.now().isoformat()


@mcp.tool()
async def echo(message: str) -> str:
    """Echo back a message.

    Args:
        message: Message to echo

    Returns:
        The same message
    """
    return message


if __name__ == "__main__":
    mcp.run()
