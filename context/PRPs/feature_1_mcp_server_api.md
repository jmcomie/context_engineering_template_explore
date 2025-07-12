# "MCP Server Library API - Context-Rich PRP"

## Purpose

Product Requirements Prompt (PRP) for implementing a Python library that wraps a directory of MCP servers, providing inspection and configuration APIs without running servers persistently.

## Core Principles

1. **Context is King**: Include ALL necessary documentation, examples, and caveats
2. **Validation Loops**: Provide executable tests/lints the AI can run and fix
3. **Information Dense**: Use keywords and patterns from the codebase
4. **Progressive Success**: Start simple, validate, then enhance
5. **Global rules**: Be sure to follow all rules in CLAUDE.md

---

## Goal

Build a thin Python API that wraps a directory of MCP servers and provides information about them. The library should live next to a servers directory and provide APIs for listing servers, checking health, listing capabilities via MCP protocol, and returning MCP Server JSON configs. Critically, it should NOT run servers persistently - only inspect them temporarily for API calls.

## Why

- **Business value**: Enables dynamic discovery and management of MCP servers for AI agents
- **Integration**: Allows MCP clients to discover available servers and their capabilities
- **Problems solved**: Simplifies MCP server management, provides health checks, and generates proper configs

## What

A Python library that discovers and inspects MCP servers in a directory structure, supporting:
- Python files (.py) and directories with main.py - interfaced via STDIO transport
- JSON configuration files (.json) - parsed and validated
- Health checking by attempting to connect/initialize
- Tool/prompt/resource discovery via MCP protocol
- Dynamic JSON config generation with proper virtual environment paths

### Success Criteria

- [ ] Can list all available servers in the servers directory
- [ ] Can check if servers are executable/healthy
- [ ] Can list tools, prompts, and resources for each server
- [ ] Generates valid MCP Server JSON configs with correct venv paths
- [ ] Handles all three server types (standalone .py, directory/main.py, .json)
- [ ] Properly manages server lifecycle (start, inspect, stop)
- [ ] Uses Pydantic models for all complex inputs/outputs

## All Needed Context

### Documentation & References

```yaml
# MUST READ - Include these in your context window
- url: https://github.com/modelcontextprotocol/python-sdk
  why: Official Python SDK for MCP servers and clients
  
- file: examples/mcp-server-client/src/mcp_client/transport.py
  why: Shows STDIO transport implementation pattern
  
- file: examples/mcp-server-client/src/mcp_client/client.py
  why: Shows client connection and tool invocation patterns
  
- file: examples/mcp-server-client/src/mcp_server/server.py
  why: Example of FastMCP server implementation
  
- file: examples/mcp-server-client/src/mcp_client/models/responses.py
  why: Pydantic model patterns for responses

- doc: https://modelcontextprotocol.io/quickstart/client
  section: Client implementation with STDIO
  critical: Must use StdioServerParameters and proper session management

- doc: https://www.philschmid.de/mcp-introduction
  section: STDIO transport explanation
  critical: STDIO is for local integrations, client/server on same machine
```

### Current Codebase tree

```bash
.
├── Makefile
├── pyproject.toml
├── src/
│   ├── __init__.py
│   ├── main.py
│   └── py.typed
├── tests/
└── examples/
    └── mcp-server-client/
        └── src/
            ├── mcp_client/
            │   ├── client.py
            │   ├── transport.py
            │   └── models/
            └── mcp_server/
                ├── server.py
                └── tools/
```

### Desired Codebase tree with files to be added

```bash
.
├── src/
│   ├── __init__.py
│   ├── main.py
│   ├── mcp_server_api/
│   │   ├── __init__.py
│   │   ├── api.py              # Main API class
│   │   ├── models.py           # Pydantic models
│   │   ├── discovery.py        # Server discovery logic
│   │   ├── inspector.py        # Server inspection via MCP
│   │   ├── config_generator.py # JSON config generation
│   │   └── exceptions.py       # Custom exceptions
│   └── py.typed
├── servers/                     # Directory containing MCP servers
│   ├── example_server.py
│   ├── another_server/
│   │   └── main.py
│   └── json_server.json
└── tests/
    └── test_mcp_server_api/
        ├── __init__.py
        ├── test_api.py
        ├── test_discovery.py
        ├── test_inspector.py
        └── fixtures/
```

### Known Gotchas & Library Quirks

```python
# CRITICAL: MCP SDK requires Python 3.10+
# CRITICAL: Must use project's virtual environment for STDIO commands
# Example: Use .venv/bin/python not just 'python'
# CRITICAL: AsyncExitStack must be used for proper resource cleanup
# CRITICAL: JSON servers must have mcpServers key at root level
# CRITICAL: Server names from filenames must match JSON keys (warn if not)
# CRITICAL: STDIO transport requires proper session initialization
# CRITICAL: Must handle server startup failures gracefully
```

## Implementation Blueprint

### Data models and structure

```python
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Literal
from pathlib import Path

class ServerType(str, Enum):
    PYTHON_FILE = "python_file"
    PYTHON_DIRECTORY = "python_directory"  
    JSON_CONFIG = "json_config"

class MCPTool(BaseModel):
    name: str
    description: Optional[str] = None
    inputSchema: Optional[Dict[str, Any]] = None

class MCPPrompt(BaseModel):
    name: str
    description: Optional[str] = None
    arguments: Optional[List[Dict[str, Any]]] = None

class MCPResource(BaseModel):
    uri: str
    name: Optional[str] = None
    description: Optional[str] = None

class ServerInfo(BaseModel):
    name: str
    path: Path
    type: ServerType
    available: bool = Field(default=False, description="Whether server is executable")
    error: Optional[str] = None

class ServerCapabilities(BaseModel):
    server_name: str
    tools: List[MCPTool] = Field(default_factory=list)
    prompts: List[MCPPrompt] = Field(default_factory=list)
    resources: List[MCPResource] = Field(default_factory=list)
    
class MCPServerConfig(BaseModel):
    command: str
    args: List[str]
    env: Optional[Dict[str, str]] = None

class MCPServersConfig(BaseModel):
    mcpServers: Dict[str, MCPServerConfig]
```

### List of tasks to be completed in order

```yaml
Task 1:
CREATE src/mcp_server_api/__init__.py:
  - Export main API class and models
  - Follow pattern from examples/mcp-server-client/src/__init__.py

Task 2:
CREATE src/mcp_server_api/exceptions.py:
  - Define custom exceptions (ServerNotFoundError, ServerHealthCheckError, etc.)
  - MIRROR pattern from: examples/mcp-server-client/src/mcp_client/client.py (lines 149-165)

Task 3:
CREATE src/mcp_server_api/models.py:
  - Define all Pydantic models (see data models section above)
  - PATTERN: Use Field() for descriptions like in examples/mcp-server-client/src/mcp_client/models/responses.py

Task 4:
CREATE src/mcp_server_api/discovery.py:
  - Implement server discovery logic
  - Scan servers/ directory for .py files, directories with main.py, and .json files
  - Return list of ServerInfo objects

Task 5:
CREATE src/mcp_server_api/inspector.py:
  - Implement MCP connection and inspection logic
  - PATTERN: Follow examples/mcp-server-client/src/mcp_client/transport.py
  - Use AsyncExitStack for resource management
  - Connect, list tools/prompts/resources, disconnect

Task 6:
CREATE src/mcp_server_api/config_generator.py:
  - Generate MCP Server JSON configs
  - Use project's venv python path
  - Handle all three server types

Task 7:
CREATE src/mcp_server_api/api.py:
  - Main API class with methods: list_servers, check_health, get_capabilities, generate_config
  - Orchestrate discovery, inspection, and config generation
  - Use async/await patterns throughout

Task 8:
CREATE tests/test_mcp_server_api/test_discovery.py:
  - Test server discovery for all three types
  - Test edge cases (empty directory, invalid files)

Task 9:
CREATE tests/test_mcp_server_api/test_inspector.py:
  - Test MCP inspection with mock servers
  - Test error handling (connection failures, timeouts)

Task 10:
CREATE tests/test_mcp_server_api/test_api.py:
  - Integration tests for the full API
  - Test with fixture servers
```

### Per task pseudocode

```python
# Task 4 - Discovery
async def discover_servers(servers_path: Path) -> List[ServerInfo]:
    # PATTERN: Use pathlib for file operations
    servers = []
    
    for item in servers_path.iterdir():
        if item.suffix == '.py':
            # Standalone Python file
            servers.append(ServerInfo(
                name=item.stem,
                path=item,
                type=ServerType.PYTHON_FILE
            ))
        elif item.is_dir() and (item / 'main.py').exists():
            # Directory with main.py
            servers.append(ServerInfo(
                name=item.name,
                path=item / 'main.py',
                type=ServerType.PYTHON_DIRECTORY
            ))
        elif item.suffix == '.json':
            # JSON config file
            servers.append(ServerInfo(
                name=item.stem,
                path=item,
                type=ServerType.JSON_CONFIG
            ))
    
    return servers

# Task 5 - Inspector
async def inspect_server(server_info: ServerInfo) -> ServerCapabilities:
    # PATTERN: Follow transport.py connection pattern
    venv_python = Path('.venv/bin/python').absolute()
    
    if server_info.type == ServerType.JSON_CONFIG:
        # Parse JSON and extract capabilities
        # No MCP connection needed
        return parse_json_capabilities(server_info)
    
    # CRITICAL: Use StdioServerParameters
    server_params = StdioServerParameters(
        command=str(venv_python),
        args=[str(server_info.path)],
        env=None
    )
    
    # PATTERN: Use AsyncExitStack for cleanup
    async with AsyncExitStack() as stack:
        # Connect to server
        read, write = await stack.enter_async_context(
            stdio_client(server_params)
        )
        
        session = await stack.enter_async_context(
            ClientSession(read, write)
        )
        
        # Initialize connection
        await session.initialize()
        
        # Discover capabilities
        tools = await session.list_tools()
        prompts = await session.list_prompts()
        resources = await session.list_resources()
        
        return ServerCapabilities(
            server_name=server_info.name,
            tools=[MCPTool(name=t.name, description=t.description) for t in tools.tools],
            prompts=[MCPPrompt(name=p.name, description=p.description) for p in prompts.prompts],
            resources=[MCPResource(uri=r.uri, name=r.name) for r in resources.resources]
        )

# Task 7 - Main API
class MCPServerAPI:
    def __init__(self, servers_dir: Path = Path("servers")):
        self.servers_dir = servers_dir
        self._ensure_venv()
    
    def _ensure_venv(self):
        # CRITICAL: Check virtual environment exists
        self.venv_python = Path('.venv/bin/python').absolute()
        if not self.venv_python.exists():
            raise RuntimeError("Virtual environment not found at .venv/bin/python")
    
    async def list_servers(self) -> List[ServerInfo]:
        # Discover all servers
        servers = await discover_servers(self.servers_dir)
        
        # Check health for each
        for server in servers:
            server.available = await self._check_server_health(server)
        
        return servers
    
    async def get_capabilities(self, server_name: str) -> ServerCapabilities:
        # Find server
        servers = await discover_servers(self.servers_dir)
        server = next((s for s in servers if s.name == server_name), None)
        
        if not server:
            raise ServerNotFoundError(f"Server '{server_name}' not found")
        
        # Inspect server
        return await inspect_server(server)
```

### Integration Points

```yaml
PYPROJECT:
  - add dependencies: mcp, pydantic>=2.0
  - pattern: Follow existing dependency format
  
MAKEFILE:
  - add test target: test_mcp_api
  - pattern: "test_mcp_api: uv run pytest tests/test_mcp_server_api/ -v"
  
ENVIRONMENT:
  - Must have .venv/bin/python available
  - Servers must be compatible with project's Python version
```

## Validation Loop

### Level 1: Syntax & Style

```bash
# Run these FIRST - fix any errors before proceeding
make ruff
make type_check

# Expected: No errors. If errors, READ the error and fix.
```

### Level 2: Unit Tests

```python
# test_discovery.py
async def test_discover_python_file(tmp_path):
    """Test discovery of standalone Python files"""
    server_file = tmp_path / "servers" / "test_server.py"
    server_file.parent.mkdir()
    server_file.write_text("# MCP server")
    
    servers = await discover_servers(tmp_path / "servers")
    assert len(servers) == 1
    assert servers[0].type == ServerType.PYTHON_FILE

async def test_discover_directory_server(tmp_path):
    """Test discovery of directory with main.py"""
    server_dir = tmp_path / "servers" / "dir_server"
    server_dir.mkdir(parents=True)
    (server_dir / "main.py").write_text("# MCP server")
    
    servers = await discover_servers(tmp_path / "servers")
    assert len(servers) == 1
    assert servers[0].type == ServerType.PYTHON_DIRECTORY

# test_api.py
async def test_list_servers_with_health_check():
    """Test listing servers includes health check"""
    api = MCPServerAPI(Path("tests/fixtures/servers"))
    servers = await api.list_servers()
    
    assert all(hasattr(s, 'available') for s in servers)
    assert any(s.available for s in servers)  # At least one should be healthy
```

```bash
# Run and iterate until passing:
make test_mcp_api
# If failing: Read error, understand root cause, fix code, re-run
```

### Level 3: Integration Test

```python
# Manual test script
async def test_full_flow():
    api = MCPServerAPI()
    
    # List servers
    servers = await api.list_servers()
    print(f"Found {len(servers)} servers")
    
    # Get capabilities for first available server
    available = [s for s in servers if s.available]
    if available:
        caps = await api.get_capabilities(available[0].name)
        print(f"Server {available[0].name} has {len(caps.tools)} tools")
    
    # Generate config
    config = await api.generate_config(server_names=[s.name for s in available])
    print(f"Generated config with {len(config.mcpServers)} servers")

# Run with: uv run python -m test_integration
```

## Final validation Checklist

- [ ] All tests pass: `make test_mcp_api`
- [ ] No linting errors: `make ruff`
- [ ] No type errors: `make type_check`
- [ ] Can discover Python files, directories, and JSON configs
- [ ] Health checks work correctly
- [ ] MCP inspection returns tools/prompts/resources
- [ ] Generated configs use correct venv paths
- [ ] Handles errors gracefully (timeouts, bad servers)
- [ ] No servers left running after API calls

---

## Anti-Patterns to Avoid

- ❌ Don't leave servers running after inspection
- ❌ Don't use system Python - always use venv Python
- ❌ Don't ignore AsyncExitStack for resource cleanup
- ❌ Don't parse JSON without validation
- ❌ Don't assume server will start successfully
- ❌ Don't hardcode paths - use Path objects
- ❌ Don't mix sync and async inappropriately

## Confidence Score: 9/10

This PRP provides comprehensive context including:
- Complete implementation blueprint with pseudocode
- References to existing patterns in the codebase
- MCP protocol documentation and examples
- Proper error handling strategies
- Full test coverage plan
- Clear validation gates

The only uncertainty is around specific MCP server behaviors in edge cases, but the error handling and testing approach should catch these during implementation.