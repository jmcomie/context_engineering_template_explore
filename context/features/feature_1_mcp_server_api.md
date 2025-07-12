# Feature description for: MCP Server library

## FEATURE


Implement a thin python API that wraps a directory of MCP servers and provides information about them.  This directory tree is not a server runtime substrate as such but a thin library on top of a group of MCP servers to inspect and collate the servers for use by clients the output of which will be used by MCP clients or by a user.

The python code for the library should live next to a servers directory and provide API calls for:

- Listing the servers available.
- Checking basic server health / that they are executable.
- Listing the server tools, prompts, and resources via the MCP protocol.
- Returning an MCP Server JSON config filtered parameterized for selecting only user requested servers.  In the case of a STDIO transport, the "command" field in the config should run under the environment created for the project. e.g. use the project .venv/bin/python as the command to ensure that the dependencies installed are available in the runtime.

The library should NOT run a server in a persistent way.  It will only ever invoke a server for the purpose of inspecting it for an API call (e.g. to get tools available), after which the server is turned off / disconnected.

The structure of a server in the server directory is one of:

servers/
    {server_name}/main.py
    {server_name}.py
    {server_name}.json

Directories with main.py file or standalone python files are to be interfaced with using MCP STDIO transport. Python files that contain servers are to be runnable directly from the python in the virtual environment.  When running the python command that lives within the virtual environment a given server using STDIO transport can be started like so:

.venv/bin/python $PATH_TO_LIBRARY_ROOT/servers/{server_name}.py

OR

.venv/bin/python $PATH_TO_LIBRARY_ROOT/servers/{server_name}/main.py


If the server is represented as a JSON it should be formatted as a complete valid mcpServer config file, adhering to a specification like the following:

{
  "mcpServers": {
    "server-name": {
      "command": "executable",
      "args": ["arg1", "arg2"],
      "env": {
        "VAR": "value"
      }
    }
  }
}


Accordingly, when servers are collated for a unified JSON file, all servers should be collated under a common mcpServers dictionary key in the JSON.
The names of the entries in the servers directory correspond to the names of the servers as described by the API. If a server is a JSON specification, the name of the entry in the servers (without the file's extension, if there is one) will correspond to the key in the mcpServers dictionary.  If this is not the case have the API print a warning.

Use pydantic models for complex function inputs and outputs.

## DOCUMENTATION

Use Context 7 to find documentation for MCP Servers, JSON file format specifications, etc.

