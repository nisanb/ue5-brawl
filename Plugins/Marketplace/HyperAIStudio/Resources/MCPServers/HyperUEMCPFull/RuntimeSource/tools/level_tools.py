# Games by Hyper 2026.

"""
Level and Blueprint management tools for UE5 MCP.
Handles creating levels, opening levels, creating blueprints, setting game mode.
"""

import json
from mcp.server.fastmcp import FastMCP
from hyper_connection import HyperConnection


def register_level_tools(server: FastMCP, ue5: HyperConnection):
    """Register all level/blueprint management MCP tools."""

    @server.tool()
    async def create_level(level_name: str, path: str = "/Game/Maps") -> str:
        """Create a new empty level in the UE5 project.

        Args:
            level_name: Name for the new level (e.g. "MainMenu").
            path: Content path (default: "/Game/Maps").

        Returns:
            JSON with the level name and path.
        """
        response = await ue5.send_command("create_level", {
            "level_name": level_name,
            "path": path,
        })
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def open_level(level_path: str) -> str:
        """Open an existing level in the UE5 editor.

        Args:
            level_path: Full content path to the level (e.g. "/Game/Maps/MainMenu").

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("open_level", {
            "level_path": level_path,
        })
        if response.get("success"):
            return response.get("result", {}).get("message", "Level opened")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def create_blueprint(
        name: str,
        parent_class: str = "Actor",
        path: str = "/Game/Blueprints",
    ) -> str:
        """Create a new Blueprint asset in UE5.

        Args:
            name: Name for the blueprint (e.g. "BP_MainMenuGameMode").
            parent_class: Parent class name (e.g. "Actor", "GameModeBase", "PlayerController", "HUD").
            path: Content path (default: "/Game/Blueprints").

        Returns:
            JSON with the blueprint name, path, and parent class.
        """
        response = await ue5.send_command("create_blueprint", {
            "name": name,
            "path": path,
            "parent_class": parent_class,
        })
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def set_game_mode(game_mode_class: str) -> str:
        """Set the GameMode for the currently open level.

        Args:
            game_mode_class: Path or name of the GameMode class/blueprint to use.

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("set_game_mode", {
            "game_mode_class": game_mode_class,
        })
        if response.get("success"):
            return response.get("result", {}).get("message", "Game mode set")
        return f"Error: {response.get('error', 'Unknown error')}"
