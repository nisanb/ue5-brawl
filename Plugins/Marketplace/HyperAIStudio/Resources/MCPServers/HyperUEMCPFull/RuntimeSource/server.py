# Games by Hyper 2026.

"""
Hyper Agent MCP Server - Bridges AI assistants to Unreal Engine 5 editor.

This is the main entry point. Run with:
    python server.py
    
Or configure in VS Code / Claude Desktop MCP settings.
"""

import functools
import json
import logging
import os
import sys
import time
import asyncio

from mcp.server.fastmcp import FastMCP

from hyper_connection import HyperConnection
from companion import start_companion
from http_bridge import start_http_bridge
from tools.scene_tools import register_scene_tools
from tools.editor_tools import register_editor_tools
from tools.asset_tools import register_asset_tools
from tools.ui_tools import register_ui_tools
from tools.level_tools import register_level_tools
from tools.blueprint_tools import register_blueprint_tools
from tools.log_tools import register_log_tools
from tools.actor_tools import register_actor_tools
from tools.material_tools import register_material_tools
from tools.qol_tools import register_qol_tools
from tools.lighting_tools import register_lighting_tools
from tools.physics_tools import register_physics_tools
from tools.audio_tools import register_audio_tools
from tools.level_design_tools import register_level_design_tools
from tools.config_tools import register_config_tools
from tools.qol_extended_tools import register_qol_extended_tools
from tools.character_tools import register_character_tools
from tools.mesh_tools import register_mesh_tools
from tools.sequencer_tools import register_sequencer_tools
from tools.actor_extended_tools import register_actor_extended_tools
from tools.material_extended_tools import register_material_extended_tools
from tools.blueprint_extended_tools import register_blueprint_extended_tools
from tools.animation_tools import register_animation_tools
from tools.ai_tools import register_ai_tools
from tools.enhanced_input_tools import register_enhanced_input_tools
from tools.ui_extended_tools import register_ui_extended_tools
from tools.level_extended_tools import register_level_extended_tools
from tools.lighting_extended_tools import register_lighting_extended_tools
from tools.physics_extended_tools import register_physics_extended_tools
from tools.audio_extended_tools import register_audio_extended_tools
from tools.niagara_tools import register_niagara_tools
from tools.sequencer_extended_tools import register_sequencer_extended_tools
from tools.pcg_tools import register_pcg_tools
from tools.data_asset_tools import register_data_asset_tools
from tools.networking_tools import register_networking_tools
from tools.project_extended_tools import register_project_extended_tools
from tools.qol_extra_tools import register_qol_extra_tools
from tools.reflection_tools import register_reflection_tools
from tools.discovery_tools import register_discovery_tools
from tools.graph_layout_tools import register_graph_layout_tools
from tools.animation_deep_tools import register_animation_deep_tools
from tools.profiling_tools import register_profiling_tools
from tools.file_system_tools import register_file_system_tools
from tools.ikrig_tools import register_ikrig_tools
from tools.controlrig_tools import register_controlrig_tools
from tools.animation_editing_tools import register_animation_editing_tools
from tools.statetree_metasound_tools import register_statetree_metasound_tools
from tools.gas_material_bt_browser_tools import register_gas_material_bt_browser_tools
from tools.controlrig_extended_tools import register_controlrig_extended_tools
from tools.anim_keyframe_tools import register_anim_keyframe_tools
from tools.statetree_metasound_eqs_tools import register_statetree_metasound_eqs_tools
from tools.advanced_asset_tools import register_advanced_asset_tools
from tools.pose_search_tools import register_pose_search_tools
from tools.chooser_tools import register_chooser_tools
from tools.knowledge_tools import register_knowledge_tools
from tools.diagnostics_tools import register_diagnostics_tools
from tools.livelink_tools import register_livelink_tools
from tools.geometry_tools import register_geometry_tools
from tools.extension_module_tools import register_extension_module_tools
from tools.git_tools import register_git_tools
from tools.console_tools import register_console_tools
from tools.debug_draw_tools import register_debug_draw_tools
from tools.scene_query_tools import register_scene_query_tools
from tools.runtime_capture_tools import register_runtime_capture_tools
from tools.capture_tools import register_capture_tools
from tools.editor_prefs_tools import register_editor_prefs_tools
from tools.localization_tools import register_localization_tools
from tools.media_tools import register_media_tools
from tools.cpp_tools import register_cpp_tools
from tools.reflection_extra_tools import register_reflection_extra_tools
from tools.packaging_testing_tools import register_packaging_testing_tools
from tools.context_tools import register_context_tools
from tools.system_tools import register_system_tools
from tools.python_extra_tools import register_python_extra_tools
from tools.source_control_extra_tools import register_source_control_extra_tools
from tools.asset_graph_tools import register_asset_graph_tools
from tools.editor_utility_tools import register_editor_utility_tools
from tools.tool_manifest_tools import register_tool_manifest_tools
from tools.workflow_tools import register_workflow_tools
from tools.command_inbox_tools import register_command_inbox_tools
from tools.quarantine_tools import register_quarantine_tools
from tools.audit_tools import register_audit_tools

# Load config – prefer an external config.json next to the exe (editable by user),
# fall back to the bundled copy inside the compiled temp dir.
_is_compiled = getattr(sys, 'frozen', False) or hasattr(sys, '_MEIPASS') or '__compiled__' in dir()
_exe_dir = os.path.dirname(os.path.abspath(sys.executable)) if _is_compiled else os.path.dirname(os.path.abspath(__file__))
_bundle_dir = os.path.dirname(os.path.abspath(__file__))
_external_cfg = os.path.join(_exe_dir, "config.json")
CONFIG_PATH = _external_cfg if os.path.isfile(_external_cfg) else os.path.join(_bundle_dir, "config.json")
with open(CONFIG_PATH, "r") as f:
    config = json.load(f)

# Create the MCP server
_SERVER_INSTRUCTIONS = (
    "You are HyperAgent, an AI-powered Unreal Engine 5 assistant. "
    "Use the available tools freely to help users build games, edit levels, "
    "create blueprints, manage assets, and accomplish any UE5 task they need.\n"
    "For unfamiliar domains, use recommend_toolsets/list_toolsets and describe_toolset "
    "to pick a focused workflow. For project-specific questions, prefer "
    "answer_project_question or search_project_knowledge before broad exploration. "
    "For debugging, prefer diagnose_unreal_issue or diagnose_blueprint before retrying. "
    "For whole-domain edits, prefer the matching author_*_plan tool; for multi-function "
    "Blueprint graph creation, prefer build_blueprint_graph_batch so graph edits are "
    "assembled first and compiled once at the end. Compile and validate after "
    "structural Blueprint changes, and ask before destructive operations."
)
server = FastMCP(
    config.get("server_name", "hyper"),
    instructions=_SERVER_INSTRUCTIONS,
)

# ------- Global output cap + metrics -------
# Copilot CLI saves tool output >~24 KB to a temp file and then tries to
# parse it with terminal commands (pwsh.exe) which breaks.  Cap every tool
# at 20 KB so output always stays inline.
_MAX_TOOL_OUTPUT = 20_000
_original_tool = server.tool
_log = logging.getLogger("hyper.metrics")

# Rough token estimate: ~4 chars per token for English text / JSON.
def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)

# Accumulated per-tool stats: {tool_name: {"calls": N, "chars": N, "tokens": N, "ms": float}}
_tool_stats: dict[str, dict] = {}


def _capped_tool(*args, **kwargs):
    """Wrap server.tool() so every tool's return value is truncated and metered."""
    original_decorator = _original_tool(*args, **kwargs)

    def wrapper(func):
        @functools.wraps(func)
        async def capped(*a, **kw):
            t0 = time.perf_counter()
            result = await func(*a, **kw)
            elapsed_ms = (time.perf_counter() - t0) * 1000
            if isinstance(result, str):
                chars = len(result)
                tokens = _estimate_tokens(result)
                level = logging.WARNING if tokens > 2000 else logging.DEBUG
                _log.log(level, "%s  %d chars  ~%d tok  %.0fms",
                         func.__name__, chars, tokens, elapsed_ms)

                # Accumulate stats
                name = func.__name__
                s = _tool_stats.setdefault(name, {"calls": 0, "chars": 0, "tokens": 0, "ms": 0.0})
                s["calls"] += 1
                s["chars"] += chars
                s["tokens"] += tokens
                s["ms"] += elapsed_ms

                if chars > _MAX_TOOL_OUTPUT:
                    result = result[:_MAX_TOOL_OUTPUT] + (
                        "\n\n... OUTPUT TRUNCATED (exceeded "
                        f"{_MAX_TOOL_OUTPUT // 1000}KB). "
                        "Use more specific parameters to narrow results."
                    )
            return result
        return original_decorator(capped)
    return wrapper


server.tool = _capped_tool

# Create UE5 connection
ue5 = HyperConnection(
    host=config.get("ue5_host", "127.0.0.1"),
    port=config.get("ue5_port", 55557),
)


# ---- License status ----
def _report_license_status(host: str, port: int) -> None:
    """Connect to the C++ plugin and report license status without blocking startup.

    Uses a throwaway connection so the shared ``ue5`` object stays clean for
    the MCP event loop that starts later.

    Chat and editor tools are intentionally available without a license. The
    editor-side command layer gates only premium knowledge/indexing features.
    """
    import socket as _socket

    try:
        s = _socket.socket(_socket.AF_INET, _socket.SOCK_STREAM)
        s.settimeout(5)
        s.connect((host, port))
        payload = json.dumps({"command": "validate_license", "params": {}}) + "\n"
        s.sendall(payload.encode())
        data = b""
        while b"\n" not in data:
            chunk = s.recv(65536)
            if not chunk:
                break
            data += chunk
        s.close()
        result = json.loads(data.decode().strip())
    except (ConnectionRefusedError, OSError, _socket.timeout):
        print(
            "[HyperAgent] License status unavailable: UE5 editor is not reachable yet.\n"
            "MCP tools will still register; commands can reconnect when Unreal is ready.",
            file=sys.stderr,
            flush=True,
        )
        return

    # Older plugin builds don't have the validate_license command — continue.
    if not result.get("success", False):
        error = result.get("error", "")
        if "Unknown command" in error:
            print(
                "[HyperAgent] Plugin does not support license validation command — skipping check.",
                file=sys.stderr,
                flush=True,
            )
            return
        print(
            f"[HyperAgent] License status check failed: {error}",
            file=sys.stderr,
            flush=True,
        )
        return

    lic = result.get("result", {})
    if not lic.get("valid", False):
        status = lic.get("status", "unknown")
        message = lic.get("message", "License is not active")
        print(
            f"[HyperAgent] License not active (status: {status}): {message}\n"
            "Chat and editor tools are available. Knowledge indexing/imports, rules, and integrations need a license.",
            file=sys.stderr,
            flush=True,
        )
        return

    tier = lic.get("tier", "")
    print(f"[HyperAgent] License validated — tier: {tier}", file=sys.stderr, flush=True)


if (
    "--companion" not in sys.argv
    and "--standalone" not in sys.argv
    and os.environ.get("HYPER_UE_MCP_SKIP_LICENSE_CHECK", "1") != "1"
):
    _report_license_status(
        config.get("ue5_host", "127.0.0.1"),
        config.get("ue5_port", 55557),
    )


# Register all tool groups
register_scene_tools(server, ue5)
register_editor_tools(server, ue5)
register_asset_tools(server, ue5)
register_ui_tools(server, ue5)
register_level_tools(server, ue5)
register_blueprint_tools(server, ue5)
register_log_tools(server, ue5)
register_actor_tools(server, ue5)
register_material_tools(server, ue5)
register_qol_tools(server, ue5)
register_lighting_tools(server, ue5)
register_physics_tools(server, ue5)
register_audio_tools(server, ue5)
register_level_design_tools(server, ue5)
register_config_tools(server, ue5)
register_qol_extended_tools(server, ue5)
register_character_tools(server, ue5)
register_mesh_tools(server, ue5)
register_sequencer_tools(server, ue5)
register_actor_extended_tools(server, ue5)
register_material_extended_tools(server, ue5)
register_blueprint_extended_tools(server, ue5)
register_animation_tools(server, ue5)
register_ai_tools(server, ue5)
register_enhanced_input_tools(server, ue5)
register_ui_extended_tools(server, ue5)
register_level_extended_tools(server, ue5)
register_lighting_extended_tools(server, ue5)
register_physics_extended_tools(server, ue5)
register_audio_extended_tools(server, ue5)
register_niagara_tools(server, ue5)
register_sequencer_extended_tools(server, ue5)
register_pcg_tools(server, ue5)
register_data_asset_tools(server, ue5)
register_networking_tools(server, ue5)
register_project_extended_tools(server, ue5)
register_qol_extra_tools(server, ue5)
register_reflection_tools(server, ue5)
register_discovery_tools(server, ue5, config)
register_graph_layout_tools(server, ue5)
register_animation_deep_tools(server, ue5)
register_profiling_tools(server, ue5)
register_file_system_tools(server, ue5)
register_ikrig_tools(server, ue5)
register_controlrig_tools(server, ue5)
register_animation_editing_tools(server, ue5)
register_statetree_metasound_tools(server, ue5)
register_gas_material_bt_browser_tools(server, ue5)
register_controlrig_extended_tools(server, ue5)
register_anim_keyframe_tools(server, ue5)
register_statetree_metasound_eqs_tools(server, ue5)
register_advanced_asset_tools(server, ue5)
register_pose_search_tools(server, ue5)
register_chooser_tools(server, ue5)
register_knowledge_tools(server, ue5)
register_diagnostics_tools(server, ue5)
register_livelink_tools(server, ue5)
register_geometry_tools(server, ue5)
register_extension_module_tools(server, ue5)
register_git_tools(server, ue5)
register_console_tools(server, ue5)
register_debug_draw_tools(server, ue5)
register_scene_query_tools(server, ue5)
register_runtime_capture_tools(server, ue5)
register_capture_tools(server, ue5)
register_editor_prefs_tools(server, ue5)
register_localization_tools(server, ue5)
register_media_tools(server, ue5)
register_cpp_tools(server, ue5)
register_reflection_extra_tools(server, ue5)
register_packaging_testing_tools(server, ue5)
register_context_tools(server, ue5)
register_system_tools(server, ue5)
register_python_extra_tools(server, ue5)
register_source_control_extra_tools(server, ue5)
register_asset_graph_tools(server, ue5)
register_editor_utility_tools(server, ue5)
register_tool_manifest_tools(server, ue5)
register_workflow_tools(server, ue5)
register_command_inbox_tools(server, ue5)
register_quarantine_tools(server, ue5)
register_audit_tools(server, ue5)


if __name__ == "__main__":
    import argparse
    interactive_double_click = len(sys.argv) == 1 and sys.stdin.isatty() and sys.stdout.isatty()
    parser = argparse.ArgumentParser(description="Hyper Agent MCP Server")
    parser.add_argument("--transport", choices=["stdio", "sse", "http"], default="stdio",
                        help="Transport mode: stdio (MCP client), sse (MCP over SSE), or http (automation bridge)")
    parser.add_argument("--port", type=int, default=config.get("sse_port", 55558),
                        help="Port for sse/http transport")
    parser.add_argument("--host", default="127.0.0.1",
                        help="Bind host for sse/http/standalone transports. Use 0.0.0.0 only with --allow-remote.")
    parser.add_argument("--allow-remote", action="store_true",
                        help="Allow the HTTP bridge to bind beyond localhost for explicit LAN/workstation-to-DGX workflows")
    parser.add_argument("--http-bridge", action="store_true",
                        help="Also start the optional localhost HTTP automation bridge in the background")
    parser.add_argument("--http-port", type=int, default=config.get("http_bridge_port", 8765),
                        help="Port for the optional HTTP automation bridge")
    parser.add_argument("--companion", action="store_true",
                        help="Start the optional standalone HyperAgent UI outside Unreal")
    parser.add_argument("--standalone", action="store_true",
                        help="Alias for --companion: start the standalone HyperAgent UI outside Unreal")
    parser.add_argument("--companion-port", type=int, default=config.get("companion_port", 8766),
                        help="Port for the optional standalone UI")
    parser.add_argument("--no-open-companion", action="store_true",
                        help="Do not open a browser when starting the standalone UI")
    args = parser.parse_args()

    if args.companion or args.standalone or interactive_double_click:
        if interactive_double_click:
            print("[HyperAgent] No MCP client detected; starting the standalone UI. Use --transport stdio for MCP stdio.", flush=True)
        start_companion(
            "127.0.0.1",
            args.companion_port,
            args.http_port,
            config.get("ue5_host", "127.0.0.1"),
            config.get("ue5_port", 55557),
            open_browser=not args.no_open_companion,
            start_bridge=True,
            block=True,
        )
    elif args.transport == "http":
        start_http_bridge(
            args.host,
            args.port or config.get("http_bridge_port", 8765),
            config.get("ue5_host", "127.0.0.1"),
            config.get("ue5_port", 55557),
            block=True,
            allow_remote=args.allow_remote,
        )
    elif args.transport == "sse":
        if args.http_bridge:
            start_http_bridge(
                args.host,
                args.http_port,
                config.get("ue5_host", "127.0.0.1"),
                config.get("ue5_port", 55557),
                block=False,
                allow_remote=args.allow_remote,
            )
        print(f"[HyperAgent] Starting SSE server on http://127.0.0.1:{args.port}/sse", flush=True)
        server.run(transport="sse", host="127.0.0.1", port=args.port)
    else:
        if args.http_bridge:
            start_http_bridge(
                args.host,
                args.http_port,
                config.get("ue5_host", "127.0.0.1"),
                config.get("ue5_port", 55557),
                block=False,
                allow_remote=args.allow_remote,
            )
        server.run(transport="stdio")
