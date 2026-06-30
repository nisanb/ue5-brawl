# Games by Hyper 2026.

"""
Editor quality-of-life tools for UE5 MCP.
Handles PIE, undo/redo, world settings, asset import/delete.
"""

import json
from mcp.server.fastmcp import FastMCP
from hyper_connection import HyperConnection


def register_qol_tools(server: FastMCP, ue5: HyperConnection):
    """Register all editor QoL MCP tools."""

    @server.tool()
    async def play_in_editor(simulate: bool = False) -> str:
        """Start Play in Editor (PIE) or Simulate in Editor.

        Args:
            simulate: If True, simulate instead of full PIE.

        Returns:
            Confirmation message or error.
        """
        params = {}
        if simulate:
            params["simulate"] = True

        response = await ue5.send_command("play_in_editor", params)
        if response.get("success"):
            return response.get("result", {}).get("message", "PIE started")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def stop_pie() -> str:
        """Stop the current Play in Editor session.

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("stop_pie")
        if response.get("success"):
            return response.get("result", {}).get("message", "PIE stopped")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def undo() -> str:
        """Undo the last editor action.

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("undo")
        if response.get("success"):
            return response.get("result", {}).get("message", "Undo performed")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def redo() -> str:
        """Redo the last undone editor action.

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("redo")
        if response.get("success"):
            return response.get("result", {}).get("message", "Redo performed")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def get_world_settings() -> str:
        """Get the current level's world settings.

        Returns:
            JSON with game mode, gravity, kill Z, bounds checks, nav mesh settings.
        """
        response = await ue5.send_command("get_world_settings")
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def set_world_settings(
        kill_z: float | None = None,
        enable_world_bounds_checks: bool | None = None,
        game_mode: str | None = None,
    ) -> str:
        """Modify the current level's world settings.

        Args:
            kill_z: The Z height at which actors are destroyed.
            enable_world_bounds_checks: Enable/disable world bounds checking.
            game_mode: Optional GameMode class path, or "None" to clear.

        Returns:
            Confirmation message or error.
        """
        params = {}
        if kill_z is not None:
            params["kill_z"] = kill_z
        if enable_world_bounds_checks is not None:
            params["enable_world_bounds_checks"] = enable_world_bounds_checks
        if game_mode is not None:
            params["game_mode"] = game_mode

        response = await ue5.send_command("set_world_settings", params)
        if response.get("success"):
            return response.get("result", {}).get("message", "World settings updated")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def import_asset(
        source_path: str,
        destination_path: str = "/Game/Imported",
    ) -> str:
        """Import an external file as a UE5 asset.

        Supports meshes (FBX, OBJ), textures (PNG, TGA, JPG), audio (WAV), etc.

        Args:
            source_path: Full path to the file on disk.
            destination_path: Content path where to import (default "/Game/Imported").

        Returns:
            JSON with imported asset names, paths, and classes.
        """
        response = await ue5.send_command("import_asset", {
            "source_path": source_path,
            "destination_path": destination_path,
        })
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def delete_asset(asset_path: str) -> str:
        """Delete a content asset from the project.

        Args:
            asset_path: Content path of the asset to delete (e.g. "/Game/Materials/M_Old").

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("delete_asset", {"asset_path": asset_path})
        if response.get("success"):
            return response.get("result", {}).get("message", "Asset deleted")
        return f"Error: {response.get('error', 'Unknown error')}"
