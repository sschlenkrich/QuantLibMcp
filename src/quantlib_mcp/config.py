"""Server configuration constants (port of DiffFusionServerMcp.jl src/lib/Config.jl)."""

COPY_OP = "COPY"
BUILD_OP = "BUILD"
OPERATIONS = (COPY_OP, BUILD_OP)

# If True, two additional MCP tools (list_resources_tool, get_resource_tool)
# are registered in resources.py. They delegate to the same functions that
# back the @mcp.resource definitions, exposing the static resources
# (config://, schema://, example://) as ordinary tool calls for MCP clients
# that do not implement the resources capability (e.g. Mistral Le Chat /
# Studio). Clients with resource support do not need these tools.
SERVE_RESOURCE_TOOLS = True
