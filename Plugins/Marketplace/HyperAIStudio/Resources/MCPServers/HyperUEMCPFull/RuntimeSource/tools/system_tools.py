# Games by Hyper 2026.

"""System-level workflow helpers."""

import json
import os
import time


def register_system_tools(server, ue5):

    @server.tool()
    async def health_check() -> str:
        """Run a lightweight HyperAgent/editor health check."""
        checks = []

        state = await ue5.send_command("get_editor_state", {})
        checks.append({"name": "editor_state", "success": bool(state.get("success")), "error": state.get("error", "")})

        level = await ue5.send_command("get_level_info", {})
        checks.append({"name": "level_info", "success": bool(level.get("success")), "error": level.get("error", "")})

        attention = await ue5.send_command("get_attention_context", {})
        checks.append({"name": "attention_context", "success": bool(attention.get("success")), "error": attention.get("error", "")})

        payload = {
            "success": all(c["success"] for c in checks),
            "timestamp": time.time(),
            "checks": checks,
            "editor_state": state.get("result", {}) if state.get("success") else {},
        }
        return json.dumps(payload, indent=2)

    @server.tool()
    async def save_all() -> str:
        """Save all dirty assets and maps through Unreal Python."""
        code = """
import unreal
result = unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
{'saved': bool(result)}
"""
        return await ue5.send_formatted("execute_python", {"code": code})

    @server.tool()
    async def get_last_error(lines: int = 120) -> str:
        """Read the tail of the latest Unreal editor log."""
        state = await ue5.send_command("get_editor_state", {})
        if not state.get("success"):
            return f"Error: {state.get('error', 'Could not resolve editor state')}"
        logs = os.path.join(state["result"]["saved_dir"], "Logs")
        files = [os.path.join(logs, f) for f in os.listdir(logs)] if os.path.isdir(logs) else []
        files = [p for p in files if p.lower().endswith(".log")]
        if not files:
            return json.dumps({"logs_dir": logs, "latest_log": None}, indent=2)
        latest = max(files, key=os.path.getmtime)
        with open(latest, "r", encoding="utf-8", errors="ignore") as f:
            tail = f.readlines()[-max(1, min(lines, 2000)):]
        return json.dumps({"latest_log": latest, "tail": "".join(tail)}, indent=2)

    @server.tool()
    async def describe_hyperagent_capabilities() -> str:
        """Describe major HyperAgent capability groups for agent planning."""
        groups = {
            "authoring": ["actors", "blueprints", "widgets", "materials", "animation", "niagara", "pcg", "sequencer"],
            "inspection": ["asset search", "project knowledge", "captures", "scene queries", "reflection", "subsystems"],
            "workflow": ["git", "context memory", "workflow recipes", "command inbox", "debug draw", "cvars", "testing", "packaging", "live coding"],
            "safety": ["undo transactions", "permission prompts", "audit logs", "blueprint validation"],
        }
        discovery = {
            "tool_count": 534,
            "toolset_count": 12,
            "recommended_start": "Use recommend_toolsets for unfamiliar tasks, then describe_toolset for focused workflow and schemas. Use answer_project_question for project Q&A and diagnose_unreal_issue or diagnose_blueprint for debugging. Prefer author_*_plan tools for whole-domain edits: author_blueprint_plan, author_scene_plan, author_widget_plan, author_material_plan, author_lighting_plan, author_animation_plan, author_sequence_plan, author_input_plan, author_ai_plan, author_pcg_plan, author_niagara_plan, author_audio_plan, author_physics_plan, author_networking_plan, and author_data_plan. Use build_blueprint_graph_batch for multi-function Blueprint creation so UE compiles once at the end.",
            "toolsets": ["scene", "editor", "blueprint", "ui", "assets", "rendering", "animation", "cinematics", "systems", "vfx", "project", "knowledge"],
        }
        return json.dumps({"groups": groups, "discovery": discovery}, indent=2)

    @server.tool()
    async def transaction_batch_commands(commands_json: str) -> str:
        """Execute multiple editor commands through the native single-undo batch path."""
        try:
            commands = json.loads(commands_json) if isinstance(commands_json, str) else commands_json
            if not isinstance(commands, list):
                return json.dumps({"success": False, "error": "commands_json must be a JSON array"}, indent=2)
            response = await ue5.send_command("batch_commands", {"commands": commands})
            return json.dumps(response, indent=2, default=str)
        except Exception as exc:
            return json.dumps({"success": False, "error": str(exc)}, indent=2)
