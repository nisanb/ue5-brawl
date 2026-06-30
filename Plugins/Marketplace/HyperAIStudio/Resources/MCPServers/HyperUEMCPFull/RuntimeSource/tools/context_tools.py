# Games by Hyper 2026.

"""Persistent context/attention helpers for multi-step editor workflows."""

import json
import time

_context = {
    "target_asset": "",
    "target_umg_asset": "",
    "target_graph": "",
    "cursor_node": "",
    "active_widget": "",
    "animation_scope": "",
    "notes": "",
    "updated_at": 0.0,
}


def _set_context(**updates) -> str:
    for key, value in updates.items():
        if key in _context:
            _context[key] = value or ""
    _context["updated_at"] = time.time()
    return json.dumps(_context, indent=2)


def register_context_tools(server, ue5):

    @server.tool()
    async def set_target_asset(asset_path: str) -> str:
        """Remember the primary asset for follow-up tool calls."""
        return _set_context(target_asset=asset_path)

    @server.tool()
    async def get_target_asset() -> str:
        """Get the remembered primary asset path."""
        return json.dumps({"target_asset": _context["target_asset"]}, indent=2)

    @server.tool()
    async def set_target_umg_asset(widget_path: str) -> str:
        """Remember the target Widget Blueprint asset."""
        return _set_context(target_umg_asset=widget_path, target_asset=widget_path)

    @server.tool()
    async def get_target_umg_asset() -> str:
        """Get the remembered Widget Blueprint asset."""
        return json.dumps({"target_umg_asset": _context["target_umg_asset"]}, indent=2)

    @server.tool()
    async def set_target_graph(graph_name: str, asset_path: str = "") -> str:
        """Remember the target graph/function name for graph editing."""
        updates = {"target_graph": graph_name}
        if asset_path:
            updates["target_asset"] = asset_path
        return _set_context(**updates)

    @server.tool()
    async def get_target_graph() -> str:
        """Get the remembered target graph/function name."""
        return json.dumps({"target_graph": _context["target_graph"], "target_asset": _context["target_asset"]}, indent=2)

    @server.tool()
    async def set_cursor_node(node_id: str) -> str:
        """Remember the current graph cursor/focus node id."""
        return _set_context(cursor_node=node_id)

    @server.tool()
    async def get_cursor_node() -> str:
        """Get the remembered graph cursor/focus node id."""
        return json.dumps({"cursor_node": _context["cursor_node"]}, indent=2)

    @server.tool()
    async def set_active_widget(widget_name: str, widget_path: str = "") -> str:
        """Remember the active widget name/path during UMG work."""
        updates = {"active_widget": widget_name}
        if widget_path:
            updates["target_umg_asset"] = widget_path
            updates["target_asset"] = widget_path
        return _set_context(**updates)

    @server.tool()
    async def get_active_widget() -> str:
        """Get the remembered active widget context."""
        return json.dumps({"active_widget": _context["active_widget"], "target_umg_asset": _context["target_umg_asset"]}, indent=2)

    @server.tool()
    async def set_animation_scope(asset_path: str, animation_name: str = "") -> str:
        """Remember the target animation scope for animation/UMG animation work."""
        return _set_context(animation_scope=f"{asset_path}:{animation_name}" if animation_name else asset_path, target_asset=asset_path)

    @server.tool()
    async def get_animation_scope() -> str:
        """Get the remembered animation scope."""
        return json.dumps({"animation_scope": _context["animation_scope"]}, indent=2)

    @server.tool()
    async def set_context_notes(notes: str) -> str:
        """Remember short workflow notes for follow-up calls."""
        return _set_context(notes=notes)

    @server.tool()
    async def get_workflow_context(include_editor_attention: bool = True) -> str:
        """Get remembered context plus optional live editor attention context."""
        payload = dict(_context)
        if include_editor_attention:
            response = await ue5.send_command("get_attention_context", {})
            payload["editor_attention"] = response.get("result", {}) if response.get("success") else {"error": response.get("error", "")}
        return json.dumps(payload, indent=2)

    @server.tool()
    async def clear_workflow_context() -> str:
        """Clear remembered workflow context."""
        return _set_context(
            target_asset="",
            target_umg_asset="",
            target_graph="",
            cursor_node="",
            active_widget="",
            animation_scope="",
            notes="",
        )
