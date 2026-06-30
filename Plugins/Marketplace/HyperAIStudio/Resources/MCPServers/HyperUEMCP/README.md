# Hyper UE MCP Legacy Wrapper

Legacy compatibility MCP profile for the earlier lightweight Hyper UE wrapper.

The default bundled Hyper UE MCP route is now `Resources/MCPServers/HyperUEMCPFull`, which carries the standalone 534-tool runtime and local HTTP bridge. Keep this legacy folder only for older profile compatibility.

- Epic `unreal-mcp` remains the primary live Unreal Editor server.
- This profile is packaged under `Resources/MCPServers/HyperUEMCP`.
- The stdio entrypoint is `../Shared/mcp_stdio_server.py` with this folder's `manifest.json`.
- No secrets belong in this profile.

Current packaged implementation exposes real stdio MCP tools that call the live local Epic Unreal MCP endpoint:

- `hyper_ue_status`
- `hyper_ue_tools_list`
- `hyper_ue_list_toolsets`
- `hyper_ue_describe_toolset`
- `hyper_ue_call_tool`

The target imported surface remains 534 tools across 82 modules, but it is reached through Epic tool-search dispatch instead of copying another repository.
