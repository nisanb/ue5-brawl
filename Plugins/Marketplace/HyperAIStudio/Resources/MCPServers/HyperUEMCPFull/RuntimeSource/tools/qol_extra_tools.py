# Games by Hyper 2026.

"""Quality-of-Life Extra tools for UE5 MCP - batch commands, blueprint search, copy-paste actors."""

import json


def register_qol_extra_tools(server, ue5):

    @server.tool()
    async def batch_commands(commands: str) -> str:
        """Execute multiple UE5 commands in a single round-trip (much faster than individual calls).

        Each command is the same as a standalone tool call. Results are returned per-command.
        If one command fails, the rest still execute — failures are reported individually.

        Args:
            commands: JSON array of command objects. Each object has:
                      - "command": the tool/command name (e.g. "remove_widget", "spawn_actor")
                      - "params": object with the command parameters
                      Example: [
                        {"command":"remove_widget","params":{"blueprint_path":"/Game/UI/WBP_Menu","widget_name":"Btn_Play"}},
                        {"command":"remove_widget","params":{"blueprint_path":"/Game/UI/WBP_Menu","widget_name":"Btn_Settings"}}
                      ]

        Returns:
            Summary with success count and per-command results.
        """
        try:
            cmd_list = json.loads(commands) if isinstance(commands, str) else commands
        except json.JSONDecodeError as e:
            return f"Error: Invalid JSON for commands: {e}"
        if not isinstance(cmd_list, list):
            return "Error: commands must be a JSON array"

        response = await ue5.send_command("batch_commands", {"commands": cmd_list})
        if not response.get("success"):
            return f"Error: {response.get('error', 'Unknown error')}"

        # Compact summary: show message + per-command status
        msg = response.get("message", "")
        results = response.get("results", [])
        lines = [msg]
        for i, r in enumerate(results):
            if isinstance(r, dict):
                # New compact format: {ok: "..."} or {err: "..."}
                if "ok" in r:
                    lines.append(f"  [{i}] OK: {r['ok']}")
                elif "err" in r:
                    lines.append(f"  [{i}] FAIL: {r['err']}")
                else:
                    # Legacy format fallback
                    ok = r.get("success", False)
                    detail = r.get("message", r.get("error", ""))
                    lines.append(f"  [{i}] {'OK' if ok else 'FAIL'}: {detail}")
            else:
                lines.append(f"  [{i}] {r}")
        return "\n".join(lines)

    @server.tool()
    async def blueprint_search(search_query: str, max_results: int = 50) -> str:
        """Search Blueprint asset names and paths under /Game.

        Args:
            search_query: Text to search for
            max_results: Maximum number of matching assets to return
        """
        return await ue5.send_formatted("blueprint_search", {"search_query": search_query, "max_results": max_results})

    @server.tool()
    async def copy_paste_actors(source_actor: str, count: int = 1, offset_x: float = 0.0, offset_y: float = 0.0, offset_z: float = 100.0) -> str:
        """Duplicate one actor one or more times with an offset.

        Args:
            source_actor: Actor name to duplicate
            count: Number of copies to create
            offset_x: X offset for pasted copies
            offset_y: Y offset for pasted copies
            offset_z: Z offset for pasted copies
        """
        return await ue5.send_formatted(
            "copy_paste_actors",
            {"source_actor": source_actor, "count": count, "offset_x": offset_x, "offset_y": offset_y, "offset_z": offset_z},
        )
