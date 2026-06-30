# Games by Hyper 2026.

"""Gameplay Ability System, Material Stats, Behavior Tree, and Asset Browser tools for UE5 MCP."""

import json
from typing import Optional


def register_gas_material_bt_browser_tools(server, ue5):

    @server.tool()
    async def create_gameplay_effect(
        asset_path: str,
        effect_name: str,
        duration_policy: str = "Instant"
    ) -> str:
        """Create a Gameplay Effect blueprint asset.

        Args:
            asset_path: Package path (e.g. /Game/GAS/)
            effect_name: Name for the new effect
            duration_policy: Instant, HasDuration, or Infinite
        """
        params = {
            "asset_path": asset_path,
            "effect_name": effect_name,
            "duration_policy": duration_policy
        }
        return await ue5.send_formatted("create_gameplay_effect", params)

    @server.tool()
    async def edit_attribute_set(
        asset_path: str,
        operation: str,
        attributes: Optional[str] = None
    ) -> str:
        """Edit a Gameplay Attribute Set - add attributes or get info.

        Operations:
        - add_attributes: Add new float attributes to the set
        - get_info: List all existing attributes

        Args:
            asset_path: Path to the AttributeSet blueprint
            operation: Operation to perform
            attributes: JSON array of attribute names (for add_attributes)
        """
        params = {"asset_path": asset_path, "operation": operation}
        if attributes:
            params["attributes"] = json.loads(attributes) if isinstance(attributes, str) else attributes
        return await ue5.send_formatted("edit_attribute_set", params)

    @server.tool()
    async def get_material_stats(
        asset_path: str
    ) -> str:
        """Get detailed material statistics including instruction counts, texture usage, shader complexity.

        Args:
            asset_path: Path to the material asset
        """
        params = {"asset_path": asset_path}
        return await ue5.send_formatted("get_material_stats", params)

    @server.tool()
    async def edit_behavior_tree(
        asset_path: str,
        operation: str,
        blackboard_path: Optional[str] = None
    ) -> str:
        """Inspect Behavior Tree assets or assign a Blackboard asset.

        Operations:
        - set_blackboard: Assign a Blackboard asset
        - get_info: Get BehaviorTree info (name, class, blackboard)
        - get_tree_structure: Return the native tree structure

        Args:
            asset_path: Path to the BehaviorTree asset
            operation: Operation to perform
            blackboard_path: Blackboard asset path for set_blackboard
        """
        # --- get_info: implemented via UE5 Python API since C++ handler lacks this op ---
        if operation == "get_info":
            safe_path = asset_path.replace("'", "")
            import uuid as _uuid
            marker = f"BTINFO_{_uuid.uuid4().hex[:8]}"
            py_cmd = (
                f"py import unreal,json; "
                f"bt = unreal.load_asset('{safe_path}'); "
                f"bb = bt.get_blackboard_asset() if bt else None; "
                f"print('{marker}|' + json.dumps({{"
                f"'name': bt.get_name() if bt else None, "
                f"'class': bt.get_class().get_name() if bt else None, "
                f"'blackboard': bb.get_path_name() if bb else None, "
                f"'path': bt.get_path_name() if bt else None"
                f"}}))"
            )
            await ue5.send_command("execute_console_command", {"command": py_cmd})
            # Read log to find our marked output
            log_resp = await ue5.send_command("get_log", {"lines": 10})
            if log_resp.get("success"):
                result_data = log_resp.get("result", {})
                lines = result_data.get("lines", []) if isinstance(result_data, dict) else []
                for line in lines:
                    if marker in str(line):
                        try:
                            json_part = str(line).split(marker + "|", 1)[1]
                            info = json.loads(json_part)
                            return json.dumps(info, indent=2)
                        except (IndexError, json.JSONDecodeError):
                            pass
            # Fallback: return basic info from read_asset_properties
            return await ue5.send_formatted("read_asset_properties", {"asset_path": asset_path})

        # --- set_blackboard and any future C++ ops: pass through to the plugin ---
        params = {"asset_path": asset_path, "operation": operation}
        if blackboard_path:
            params["blackboard_path"] = blackboard_path
        return await ue5.send_formatted("edit_behavior_tree", params)

    @server.tool()
    async def browse_assets(
        path: str,
        filter_class: Optional[str] = None,
        recursive: bool = False,
        search_query: Optional[str] = None,
        format: str = "text"
    ) -> str:
        """Browse the Content Browser - list, filter, and search assets.

        Args:
            path: Content path to browse (e.g. /Game/Blueprints)
            filter_class: Optional class filter (e.g. StaticMesh, Material)
            recursive: Whether to search subdirectories
            search_query: Optional text search within asset names
            format: "text" (compact, default), "md" (Markdown table), "json" (structured)
        """
        params = {"path": path}
        if filter_class:
            params["class_filter"] = filter_class
        if recursive:
            params["recursive"] = recursive
        if search_query:
            params["name_filter"] = search_query
        if format == "text":
            params["format"] = "text"

        response = await ue5.send_command("browse_assets", params)
        if not response.get("success"):
            return f"Error: {response.get('error', 'Unknown error')}"
        if format == "text":
            return response.get("message", "")
        if format == "md":
            from tools.markdown_format import browse_assets_md
            return browse_assets_md(response.get("result", {}))
        return await ue5.send_formatted("browse_assets", params)

    @server.tool()
    async def validate_asset(asset_path: str) -> str:
        """Validate an asset for errors, warnings, and missing references.

        Checks: load validity, reference integrity, blueprint compilation status.

        Args:
            asset_path: Path to the asset to validate
        """
        params = {"asset_path": asset_path}
        return await ue5.send_formatted("validate_asset", params)
