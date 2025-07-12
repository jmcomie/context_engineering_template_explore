"""Example MCP server using FastMCP."""

from mcp.server.fastmcp import FastMCP

# Create server instance
mcp = FastMCP("example-server")


@mcp.tool()
async def hello_world(name: str = "World") -> str:
    """Say hello to someone.

    Args:
        name: Name to greet (default: World)

    Returns:
        Greeting message
    """
    return f"Hello, {name}!"


@mcp.tool()
async def add_numbers(a: int, b: int) -> int:
    """Add two numbers together.

    Args:
        a: First number
        b: Second number

    Returns:
        Sum of a and b
    """
    return a + b


@mcp.resource("resource://example/info")
async def get_info() -> str:
    """Get server information."""
    return "This is an example MCP server with tools and resources."


@mcp.prompt("greeting")
async def greeting_prompt(name: str) -> str:
    """Generate a greeting prompt.

    Args:
        name: Name to include in prompt

    Returns:
        Greeting prompt text
    """
    return f"Please write a friendly greeting for {name}."


if __name__ == "__main__":
    mcp.run()
