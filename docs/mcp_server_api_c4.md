# MCP Server API - C4 Diagrams

## Context Diagram

```mermaid
graph TB
    subgraph "MCP Ecosystem"
        User["User/Developer<br/>(Person)<br/><br/>Uses the API to manage<br/>and inspect MCP servers"]
        MCPClient["MCP Client Applications<br/>(Software System)<br/><br/>AI assistants that use<br/>the generated configs"]
    end
    
    MCPServerAPI["MCP Server API<br/>(Software System)<br/><br/>Discovers, inspects, and manages<br/>MCP servers in a directory"]
    
    MCPServers["MCP Servers<br/>(External System)<br/><br/>Individual servers providing<br/>tools, prompts, and resources"]
    
    FileSystem["File System<br/>(External System)<br/><br/>Stores server files and<br/>generated configurations"]
    
    User -->|"Lists, inspects,<br/>generates configs"| MCPServerAPI
    MCPServerAPI -->|"Connects via STDIO,<br/>inspects capabilities"| MCPServers
    MCPServerAPI -->|"Reads server files,<br/>writes configs"| FileSystem
    MCPClient -->|"Reads generated<br/>MCP configs"| FileSystem
    
    classDef system fill:#1168bd,stroke:#0b4884,color:#fff
    classDef external fill:#999,stroke:#666,color:#fff
    classDef person fill:#08427b,stroke:#052e56,color:#fff
    
    class MCPServerAPI system
    class MCPServers,FileSystem,MCPClient external
    class User person
```

## Container Diagram

```mermaid
graph TB
    subgraph "MCP Server API System"
        API["API Module<br/>(Python Module)<br/><br/>Main MCPServerAPI class<br/>orchestrating operations"]
        
        Discovery["Discovery Module<br/>(Python Module)<br/><br/>Finds servers in directory:<br/>.py files, dirs with main.py, .json"]
        
        Inspector["Inspector Module<br/>(Python Module)<br/><br/>Connects to servers via MCP<br/>protocol to get capabilities"]
        
        ConfigGen["Config Generator<br/>(Python Module)<br/><br/>Generates MCP JSON configs<br/>with proper venv paths"]
        
        Models["Models Module<br/>(Python Module)<br/><br/>Pydantic models for<br/>type-safe data structures"]
    end
    
    User["User"]
    MCPServers["MCP Servers"]
    VEnv["Virtual Environment<br/>(File System)<br/><br/>.venv/bin/python"]
    ServersDir["Servers Directory<br/>(File System)<br/><br/>Contains server files"]
    ConfigFile["Config Files<br/>(File System)<br/><br/>Generated JSON configs"]
    
    User -->|"Uses"| API
    API -->|"Orchestrates"| Discovery
    API -->|"Orchestrates"| Inspector
    API -->|"Orchestrates"| ConfigGen
    API -->|"Uses"| Models
    
    Discovery -->|"Scans"| ServersDir
    Discovery -->|"Returns ServerInfo"| API
    
    Inspector -->|"STDIO connection"| MCPServers
    Inspector -->|"Uses Python from"| VEnv
    Inspector -->|"Returns capabilities"| API
    
    ConfigGen -->|"Writes"| ConfigFile
    ConfigGen -->|"Uses venv path from"| VEnv
    
    classDef container fill:#1168bd,stroke:#0b4884,color:#fff
    classDef external fill:#999,stroke:#666,color:#fff
    classDef person fill:#08427b,stroke:#052e56,color:#fff
    
    class API,Discovery,Inspector,ConfigGen,Models container
    class MCPServers,VEnv,ServersDir,ConfigFile external
    class User person
```

## Component Diagram (API Module)

```mermaid
graph TB
    subgraph "API Module Components"
        MCPServerAPI["MCPServerAPI<br/>(Class)<br/><br/>Main API interface"]
        
        ListServers["list_servers()<br/>(Method)<br/><br/>Lists all servers with<br/>health check status"]
        
        CheckHealth["check_health()<br/>(Method)<br/><br/>Checks if specific<br/>server is healthy"]
        
        GetCapabilities["get_capabilities()<br/>(Method)<br/><br/>Gets tools, prompts,<br/>resources from server"]
        
        GenerateConfig["generate_config()<br/>(Method)<br/><br/>Creates MCP JSON<br/>configuration"]
        
        GetServerInfo["get_server_info()<br/>(Method)<br/><br/>Gets detailed info<br/>about a server"]
    end
    
    subgraph "External Components"
        DiscoverServers["discover_servers<br/>(Function)<br/><br/>From discovery module"]
        InspectServer["inspect_server<br/>(Function)<br/><br/>From inspector module"]
        CheckServerHealth["check_server_health<br/>(Function)<br/><br/>From inspector module"]
        GenerateServersConfig["generate_servers_config<br/>(Function)<br/><br/>From config_generator"]
    end
    
    MCPServerAPI --> ListServers
    MCPServerAPI --> CheckHealth
    MCPServerAPI --> GetCapabilities
    MCPServerAPI --> GenerateConfig
    MCPServerAPI --> GetServerInfo
    
    ListServers --> DiscoverServers
    ListServers --> CheckServerHealth
    
    CheckHealth --> DiscoverServers
    CheckHealth --> CheckServerHealth
    
    GetCapabilities --> DiscoverServers
    GetCapabilities --> InspectServer
    
    GenerateConfig --> ListServers
    GenerateConfig --> GenerateServersConfig
    
    GetServerInfo --> DiscoverServers
    GetServerInfo --> CheckServerHealth
    
    classDef component fill:#85bbf0,stroke:#5a9fd4,color:#fff
    classDef external fill:#999,stroke:#666,color:#fff
    
    class MCPServerAPI,ListServers,CheckHealth,GetCapabilities,GenerateConfig,GetServerInfo component
    class DiscoverServers,InspectServer,CheckServerHealth,GenerateServersConfig external
```

## Code Diagram (Key Classes)

```mermaid
classDiagram
    class MCPServerAPI {
        -servers_dir: Path
        -venv_python: Path
        +__init__(servers_dir: Path)
        +list_servers() List~ServerInfo~
        +check_health(server_name: str) bool
        +get_capabilities(server_name: str) ServerCapabilities
        +generate_config(server_names: List~str~, output_path: Path) MCPServersConfig
        +get_server_info(server_name: str) ServerInfo
        -_ensure_venv() None
    }
    
    class ServerInfo {
        +name: str
        +path: Path
        +type: ServerType
        +available: bool
        +error: Optional~str~
    }
    
    class ServerCapabilities {
        +server_name: str
        +tools: List~MCPTool~
        +prompts: List~MCPPrompt~
        +resources: List~MCPResource~
    }
    
    class MCPServersConfig {
        +mcpServers: Dict~str, MCPServerConfig~
    }
    
    class ServerType {
        <<enumeration>>
        PYTHON_FILE
        PYTHON_DIRECTORY
        JSON_CONFIG
    }
    
    class MCPTool {
        +name: str
        +description: Optional~str~
        +inputSchema: Optional~Dict~
    }
    
    class MCPPrompt {
        +name: str
        +description: Optional~str~
        +arguments: Optional~List~
    }
    
    class MCPResource {
        +uri: str
        +name: Optional~str~
        +description: Optional~str~
    }
    
    MCPServerAPI --> ServerInfo : returns
    MCPServerAPI --> ServerCapabilities : returns
    MCPServerAPI --> MCPServersConfig : generates
    ServerInfo --> ServerType : uses
    ServerCapabilities --> MCPTool : contains
    ServerCapabilities --> MCPPrompt : contains
    ServerCapabilities --> MCPResource : contains
```

## Sequence Diagram (Get Capabilities Flow)

```mermaid
sequenceDiagram
    participant User
    participant API as MCPServerAPI
    participant Discovery
    participant Inspector
    participant Server as MCP Server
    
    User->>API: get_capabilities("server_name")
    API->>Discovery: discover_servers(servers_dir)
    Discovery->>Discovery: Scan directory
    Discovery-->>API: List[ServerInfo]
    
    API->>API: Find server by name
    alt Server not found
        API-->>User: ServerNotFoundError
    else Server found
        API->>Inspector: inspect_server(server_info, venv_python)
        Inspector->>Inspector: Create STDIO params
        Inspector->>Server: Connect via STDIO
        Server-->>Inspector: Connection established
        
        Inspector->>Server: session.initialize()
        Inspector->>Server: session.list_tools()
        Server-->>Inspector: Tools list
        Inspector->>Server: session.list_prompts()
        Server-->>Inspector: Prompts list
        Inspector->>Server: session.list_resources()
        Server-->>Inspector: Resources list
        
        Inspector->>Inspector: Close connection
        Inspector-->>API: ServerCapabilities
        API-->>User: ServerCapabilities
    end
```

These diagrams show:

1. **Context**: How the MCP Server API fits in the broader ecosystem
2. **Container**: The main modules within the system
3. **Component**: The detailed structure of the API module
4. **Code**: The key classes and their relationships
5. **Sequence**: The flow for getting server capabilities

The architecture follows a clean modular design with clear separation of concerns between discovery, inspection, and configuration generation.