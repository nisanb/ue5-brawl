# Games by Hyper 2026.

"""Reflection-based universal property tools for UE5 MCP — configure_asset, read_asset_properties."""

import json
from tools.markdown_format import asset_properties_md


def register_reflection_tools(server, ue5):

    @server.tool()
    async def configure_asset(asset_path: str, mode: str, property_name: str = "", value: str = "", target: str = "", filter: str = "", depth: int = 0, all: bool = False) -> str:
        """Universal reflection-based property GET/LIST/SET for any UE5 asset.

        This is the most powerful property tool — it works on ANY asset type using Unreal's
        reflection system (FProperty). Supports dot-notation for nested struct properties.

        Args:
            asset_path: Content path to asset (e.g. "/Game/Blueprints/BP_Player")
            mode: Operation mode:
                  - "list": List all editable properties (with optional filter)
                  - "get": Get a specific property's value
                  - "set": Set a specific property's value
            property_name: For get/set mode. Supports dot-notation (e.g. "RelativeLocation.X")
            value: For set mode. The value to set (as string — uses UE ImportText)
            target: Optional subobject path (e.g. component name) to target within the asset
            filter: For list mode. Only show properties containing this substring
            depth: For list mode. 0=names only, 1+=include current values
            all: For list mode. If true, show all properties (not just editable ones)

        Returns:
            Property information or confirmation of set operation.
        """
        params = {"asset_path": asset_path, "mode": mode}
        if property_name:
            params["property_name"] = property_name
        if value:
            # Try to parse as JSON for numeric/bool values
            try:
                parsed = json.loads(value)
                params["value"] = parsed
            except (json.JSONDecodeError, TypeError):
                params["value"] = value
        if target:
            params["target"] = target
        if filter:
            params["filter"] = filter
        if depth > 0:
            params["depth"] = depth
        if all:
            params["all"] = True

        return await ue5.send_formatted("configure_asset", params)

    @server.tool()
    async def read_asset_properties(asset_path: str, depth: int = 1, filter: str = "", all: bool = False, format: str = "text") -> str:
        """Deep introspection of any asset — reads class hierarchy, properties, and type-specific info.

        Provides comprehensive info about any asset: Blueprint variables/functions/components,
        AnimSequence notifies/curves, Material expressions/parameters, BehaviorTree structure,
        MaterialInstance parameters, and more.

        Args:
            asset_path: Content path to asset (e.g. "/Game/Blueprints/BP_Player")
            depth: Property recursion depth (0=names, 1=values, 2+=nested structs)
            filter: Only show properties containing this substring
            all: If true, show all properties (not just editable ones)
            format: "text" (compact, default), "md" (Markdown table), "json" (structured)

        Returns:
            Comprehensive asset info including class hierarchy, properties, and type-specific details.
        """
        params = {"asset_path": asset_path, "depth": depth}
        if filter:
            params["filter"] = filter
        if all:
            params["all"] = True
        if format == "text":
            params["format"] = "text"

        response = await ue5.send_command("read_asset_properties", params)
        if not response.get("success"):
            return f"Error: {response.get('error', 'Unknown error')}"
        if format == "text":
            return response.get("message", "")
        if format == "md":
            return asset_properties_md(response.get("result", {}))
        return await ue5.send_formatted("read_asset_properties", params)
