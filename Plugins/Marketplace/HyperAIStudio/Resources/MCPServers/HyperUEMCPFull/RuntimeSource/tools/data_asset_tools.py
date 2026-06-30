# Games by Hyper 2026.

"""Data Asset tools for UE5 MCP - DataTables, DataAssets, CurveTables, GameplayTags, etc."""

import json


def register_data_asset_tools(server, ue5):

    @server.tool()
    async def author_data_plan(plan_json: str) -> str:
        """Apply a data asset/table setup plan through one agent tool call.

        Use this for data workflows instead of separate DataTable, DataAsset,
        CurveTable, StringTable, GameplayTag, row edit, and ability calls.

        Args:
            plan_json: JSON object with optional keys: data_tables, data_assets,
                       curve_tables, string_tables, gameplay_tags, table_rows,
                       gameplay_abilities, read_tables.

        Returns:
            JSON summary with per-step command results.
        """
        try:
            plan = json.loads(plan_json) if isinstance(plan_json, str) else plan_json
        except Exception as exc:
            return f"Error: Invalid JSON for plan_json: {exc}"
        if not isinstance(plan, dict):
            return "Error: plan_json must be a JSON object"

        steps = []

        async def _record(step: str, command: str, params: dict):
            response = await ue5.send_command(command, params)
            entry = {"step": step, "command": command, "success": bool(response.get("success"))}
            if response.get("success"):
                entry["result"] = response.get("result", response.get("message", "OK"))
            else:
                entry["error"] = response.get("error", "Unknown error")
            steps.append(entry)
            return response

        for index, item in enumerate(plan.get("data_tables", []) or []):
            if isinstance(item, dict):
                await _record(f"data_table[{index}]", "create_data_table", {
                    "asset_path": str(item.get("asset_path") or item.get("path") or "/Game/Data"),
                    "asset_name": str(item.get("table_name") or item.get("asset_name") or item.get("name") or "DT_New"),
                    "row_struct": str(item.get("row_struct") or ""),
                })

        for index, item in enumerate(plan.get("data_assets", []) or []):
            if isinstance(item, dict):
                await _record(f"data_asset[{index}]", "create_data_asset", {
                    "asset_path": str(item.get("asset_path") or item.get("path") or "/Game/Data"),
                    "asset_name": str(item.get("asset_name") or item.get("name") or "DA_New"),
                    "class_name": str(item.get("parent_class") or item.get("class_name") or "PrimaryDataAsset"),
                })

        for index, item in enumerate(plan.get("curve_tables", []) or []):
            if isinstance(item, dict):
                await _record(f"curve_table[{index}]", "create_curve_table", {
                    "asset_path": str(item.get("asset_path") or item.get("path") or "/Game/Data"),
                    "asset_name": str(item.get("table_name") or item.get("asset_name") or item.get("name") or "CT_New"),
                })

        for index, item in enumerate(plan.get("string_tables", []) or []):
            if isinstance(item, dict):
                await _record(f"string_table[{index}]", "create_string_table", {
                    "asset_path": str(item.get("asset_path") or item.get("path") or "/Game/Localization"),
                    "asset_name": str(item.get("table_name") or item.get("asset_name") or item.get("name") or "ST_New"),
                    "namespace": str(item.get("namespace") or ""),
                })

        for index, item in enumerate(plan.get("gameplay_tags", []) or []):
            if isinstance(item, dict):
                await _record(f"gameplay_tag[{index}]", "manage_gameplay_tags", {
                    "tag_name": str(item.get("tag_name") or item.get("name") or ""),
                    "action": str(item.get("action") or "add"),
                })

        for index, item in enumerate(plan.get("table_rows", []) or []):
            if isinstance(item, dict):
                row_data = item.get("row_data", "{}")
                if isinstance(row_data, (dict, list)):
                    row_data = json.dumps(row_data)
                await _record(f"table_row[{index}]", "edit_data_table", {
                    "table_path": str(item.get("table_path") or item.get("table") or ""),
                    "row_name": str(item.get("row_name") or item.get("name") or ""),
                    "action": str(item.get("action") or "add"),
                    "row_data": str(row_data),
                })

        for index, item in enumerate(plan.get("gameplay_abilities", []) or []):
            if isinstance(item, dict):
                await _record(f"gameplay_ability[{index}]", "create_gameplay_ability", {
                    "asset_path": str(item.get("asset_path") or item.get("path") or "/Game/Abilities"),
                    "ability_name": str(item.get("ability_name") or item.get("name") or "GA_New"),
                })

        for index, item in enumerate(plan.get("read_tables", []) or []):
            table_path = item.get("table_path") if isinstance(item, dict) else item
            if table_path:
                await _record(f"read_table[{index}]", "read_data_table", {"table_path": str(table_path)})

        return json.dumps({"success": all(step.get("success") for step in steps), "step_count": len(steps), "steps": steps}, indent=2, default=str)

    @server.tool()
    async def create_data_table(asset_path: str, table_name: str, row_struct: str) -> str:
        """Create a DataTable asset with a specified row struct.
        Args:
            asset_path: Directory path (e.g. /Game/Data)
            table_name: Name for the DataTable
            row_struct: Row struct name (e.g. 'FMyTableRow' or content path)
        """
        return await ue5.send_formatted("create_data_table", {"asset_path": asset_path, "asset_name": table_name, "row_struct": row_struct})

    @server.tool()
    async def read_data_table(table_path: str, row_name: str = "", max_results: int = 200, offset: int = 0) -> str:
        """Read DataTable metadata and row names, with optional row existence check.

        Args:
            table_path: Content path to the DataTable
            row_name: Specific row name to check (optional)
            max_results: Maximum row names to return
            offset: Row-name offset for paging
        """
        return await ue5.send_formatted(
            "read_data_table",
            {"table_path": table_path, "row_name": row_name, "max_results": max_results, "offset": offset},
        )

    @server.tool()
    async def edit_data_table(table_path: str, row_name: str, action: str = "add", row_data: str = "{}") -> str:
        """Add, edit, or remove a row in a DataTable, or get row info.
        Args:
            table_path: Content path to the DataTable
            row_name: Row name to operate on
            action: Action to perform: add, remove, info
            row_data: JSON string of column-value pairs (for add action)
        """
        return await ue5.send_formatted("edit_data_table", {"table_path": table_path, "row_name": row_name, "action": action, "row_data": row_data})

    @server.tool()
    async def create_data_asset(asset_path: str, asset_name: str, parent_class: str = "PrimaryDataAsset") -> str:
        """Create a Data Asset of a given class.
        Args:
            asset_path: Directory path
            asset_name: Name for the data asset
            parent_class: Parent class name (e.g. PrimaryDataAsset)
        """
        return await ue5.send_formatted("create_data_asset", {"asset_path": asset_path, "asset_name": asset_name, "class_name": parent_class})

    @server.tool()
    async def create_curve_table(asset_path: str, table_name: str) -> str:
        """Create a CurveTable asset.
        Args:
            asset_path: Directory path
            table_name: Name for the CurveTable
        """
        return await ue5.send_formatted("create_curve_table", {"asset_path": asset_path, "asset_name": table_name})

    @server.tool()
    async def manage_gameplay_tags(tag_name: str, action: str = "add") -> str:
        """Manage Gameplay Tags (add, remove, rename).
        Args:
            tag_name: Tag name in dot notation (e.g. 'Status.Burning')
            action: Action: add, remove, rename
        """
        return await ue5.send_formatted("manage_gameplay_tags", {"tag_name": tag_name, "action": action})

    @server.tool()
    async def create_string_table(asset_path: str, table_name: str, namespace: str = "") -> str:
        """Create a String Table asset for localization.
        Args:
            asset_path: Directory path
            table_name: Name of the string table
            namespace: Localization namespace (optional)
        """
        return await ue5.send_formatted("create_string_table", {"asset_path": asset_path, "asset_name": table_name, "namespace": namespace})

    @server.tool()
    async def create_gameplay_ability(asset_path: str, ability_name: str) -> str:
        """Create a Gameplay Ability Blueprint.
        Args:
            asset_path: Directory path
            ability_name: Name for the ability
        """
        return await ue5.send_formatted("create_gameplay_ability", {"asset_path": asset_path, "ability_name": ability_name})
