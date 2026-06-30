# Hyper UE MCP Full

This folder contains the isolated bundled MCP runtime for the full Hyper UE tool surface.

It is not a standalone Unreal plugin. HyperAIStudio will ship and configure it as a standalone MCP server that external agents can launch through generated config.

Current layout:

- `RuntimeSource/server.py` is the copied full UE5MCP FastMCP server source.
- `RuntimeSource/http_bridge.py` is the included local HTTP automation bridge.
- `RuntimeSource/tool_manifest.json` advertises 534 tools across 82 modules.
- `RuntimeSource/hyper_ue_mcp_stdio.py` is the packaged dependency-light 534-tool stdio MCP entrypoint.
- `Runtime/hyper-agent-server.exe` is intentionally not kept in source. The launcher uses it only with `-UseRuntimeExe` after a new guarded runtime build is placed there.

HyperAIStudio provides the Unreal-side local editor bridge for the default stdio runtime:

- UE bridge endpoint: `127.0.0.1:55557` by default, with fallback bind attempts through `55566`.
- The bridge is loopback-only and currently exposes read-only editor checks used by the bundled runtime, such as health, level info, actors, editor state, and selected actors.
- The optional HTTP fallback bridge remains available at `http://127.0.0.1:8765` when launched directly from `RuntimeSource/hyper_ue_http_bridge.py`.

Default stdio launch:

```text
python RuntimeSource/hyper_ue_mcp_stdio.py --manifest RuntimeSource/tool_manifest.json --config RuntimeSource/config.json
```

Advanced source mode runs the copied FastMCP `RuntimeSource/server.py` and requires the Python `mcp` package. Omit source mode for the default bundled stdio runtime.

Future HyperAIStudio UI behavior:

- Enabled by default for generated agent configs, but lower priority than Epic `unreal-mcp`.
- Disable removes it from generated config without deleting the bundled files.
- Stop terminates only a HyperAIStudio-managed process. If an external agent owns a stdio process, HyperAIStudio can disable future exports but cannot forcibly stop that client-owned process.
- The local UE bridge and HTTP fallback bridge must remain localhost-only unless the user explicitly enables remote binding.
