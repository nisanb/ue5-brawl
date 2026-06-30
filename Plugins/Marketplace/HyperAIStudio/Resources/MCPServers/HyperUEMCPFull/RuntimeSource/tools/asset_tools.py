# Games by Hyper 2026.

"""
Asset browsing tools for UE5 MCP.
Handles listing assets, getting asset info, saving levels.
"""

import json
from mcp.server.fastmcp import FastMCP
from hyper_connection import HyperConnection


def register_asset_tools(server: FastMCP, ue5: HyperConnection):
    """Register all asset-related MCP tools."""

    @server.tool()
    async def inspect_asset_context(
        asset_path: str,
        include_references: bool = True,
        include_package_size: bool = True,
        validate: bool = False,
    ) -> str:
        """Inspect an asset with the follow-up context agents usually need.

        Use this before asset edits instead of separate info/reference/package-size calls.

        Args:
            asset_path: Full asset path to inspect.
            include_references: Include assets that reference and are referenced by this asset.
            include_package_size: Include an estimated on-disk package size.
            validate: Validate references for this asset/path.

        Returns:
            JSON summary with asset info, optional references, size, and validation.
        """
        result = {
            "asset_path": asset_path,
            "asset_info": await ue5.send_command("get_asset_info", {"asset_path": asset_path}),
        }
        if include_references:
            result["references"] = await ue5.send_command("search_all_references", {"asset_path": asset_path})
        if include_package_size:
            code = f"""
import os
import unreal
package = {asset_path!r}
filename = unreal.PackageTools.find_package_file_without_extension(package)
size = os.path.getsize(filename) if filename and os.path.exists(filename) else 0
{{'success': True, 'asset_path': package, 'package_file': filename, 'bytes': size, 'mb': round(size / 1024 / 1024, 3)}}
"""
            result["package_size"] = await ue5.send_command("execute_python", {"code": code})
        if validate:
            result["validation"] = await ue5.send_command("validate_asset_references", {"path": asset_path})
        result["success"] = bool(result["asset_info"].get("success"))
        return json.dumps(result, indent=2, default=str)

    @server.tool()
    async def list_assets(path: str = "/Game", class_filter: str = "") -> str:
        """List assets in a UE5 content directory.
        
        Args:
            path: Content path to search (e.g. "/Game", "/Game/Maps", "/Game/Meshes").
                  Defaults to "/Game" (the project's Content folder).
            class_filter: Optional class filter (e.g. "StaticMesh", "Material", "Blueprint").
        
        Returns:
            JSON with asset names, paths, and classes.
        """
        params = {"path": path}
        if class_filter:
            params["class_filter"] = class_filter

        response = await ue5.send_command("list_assets", params)
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def get_asset_info(asset_path: str) -> str:
        """Get detailed information about a specific UE5 asset.
        
        Args:
            asset_path: Full asset path (e.g. "/Game/Maps/MyLevel.MyLevel").
        
        Returns:
            JSON with asset name, class, package info, and metadata tags.
        """
        response = await ue5.send_command("get_asset_info", {"asset_path": asset_path})
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def save_current_level() -> str:
        """Save the currently open level in the UE5 editor.
        
        Returns:
            Confirmation message or error.
        """
        # Pre-check: block on untitled levels to avoid modal dialog that freezes the editor
        level_resp = await ue5.send_command("get_level_info")
        if level_resp.get("success"):
            result = level_resp.get("result", {})
            if isinstance(result, dict):
                level_path = result.get("level_path", "")
                if "/Temp/" in level_path or level_path.startswith("/Temp"):
                    return ("Error: Level is untitled/unsaved. A modal 'Save As' dialog would freeze the editor. "
                            "Use create_level(level_name, level_path) first to give it a path, then save_current_level will work.")
        response = await ue5.send_command("save_current_level")
        if response.get("success"):
            return "Level saved successfully"
        return f"Error: {response.get('error', 'Unknown error')}"
