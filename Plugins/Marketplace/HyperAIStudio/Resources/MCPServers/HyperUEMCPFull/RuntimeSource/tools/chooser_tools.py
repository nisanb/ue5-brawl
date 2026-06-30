# Games by Hyper 2026.

"""Chooser Table tools for UE5 MCP — data-driven selection system."""

import json


def register_chooser_tools(server, ue5):

    @server.tool()
    async def create_chooser_table(path: str, name: str) -> str:
        """Create a new ChooserTable asset.

        Args:
            path: Content directory path (e.g. '/Game/Data/Choosers')
            name: Asset name for the ChooserTable
        """
        result = await ue5.send_command("edit_chooser_table", {
            "operation": "create",
            "path": path,
            "name": name
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def get_chooser_table_info(path: str) -> str:
        """Get summary info for a ChooserTable (columns, rows, fallback status).

        Args:
            path: Full asset path to the ChooserTable
        """
        result = await ue5.send_command("edit_chooser_table", {
            "operation": "list_info",
            "path": path
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def get_chooser_table_columns(path: str) -> str:
        """List all columns in a ChooserTable with their types (Filter/Output).

        Args:
            path: Full asset path to the ChooserTable
        """
        result = await ue5.send_command("edit_chooser_table", {
            "operation": "list_columns",
            "path": path
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def get_chooser_table_references(path: str, offset: int = 0, limit: int = 100) -> str:
        """List all asset references in a ChooserTable's output columns.

        Args:
            path: Full asset path to the ChooserTable
            offset: Starting index for pagination (0-based)
            limit: Maximum number of references to return
        """
        result = await ue5.send_command("edit_chooser_table", {
            "operation": "list_references",
            "path": path,
            "offset": offset,
            "limit": limit
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def replace_chooser_references(path: str, rules: str) -> str:
        """Replace asset references in a ChooserTable using pattern matching.

        Supports search/replace, prefix, suffix with optional limit per rule.

        Args:
            path: Full asset path to the ChooserTable
            rules: JSON array of replacement rules. Each rule:
                   {"search": "OldName", "replace": "NewName", "prefix": "", "suffix": "", "limit": 0}
                   - search: Substring to match in asset names
                   - replace: (optional) Replacement for the matched substring
                   - prefix: (optional) Prefix to add to asset name
                   - suffix: (optional) Suffix to add to asset name
                   - limit: (optional) Max replacements per rule (0 = unlimited)
        """
        rules_parsed = json.loads(rules)
        result = await ue5.send_command("edit_chooser_table", {
            "operation": "replace_references",
            "path": path,
            "rules": rules_parsed
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def validate_chooser_table(path: str) -> str:
        """Validate a ChooserTable's wiring — checks column validity, row completeness,
        asset reference integrity, and fallback status.

        Args:
            path: Full asset path to the ChooserTable
        """
        result = await ue5.send_command("edit_chooser_table", {
            "operation": "validate",
            "path": path
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def add_chooser_output_column(path: str) -> str:
        """Add a new output object column to a ChooserTable.

        Args:
            path: Full asset path to the ChooserTable
        """
        result = await ue5.send_command("edit_chooser_table", {
            "operation": "add_output_column",
            "path": path
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def add_chooser_row(path: str, asset_ref: str = "") -> str:
        """Add a new row to a ChooserTable. Optionally set the output asset reference.

        Args:
            path: Full asset path to the ChooserTable
            asset_ref: (optional) Full asset path for the output value (e.g. '/Game/Meshes/MyMesh.MyMesh')
        """
        params = {"operation": "add_row", "path": path}
        if asset_ref:
            params["asset_ref"] = asset_ref
        result = await ue5.send_command("edit_chooser_table", params)
        return json.dumps(result, indent=2)

    @server.tool()
    async def set_chooser_row_value(path: str, column_index: int, row_index: int, asset_ref: str) -> str:
        """Set the asset reference for a specific cell in a ChooserTable output column.

        Args:
            path: Full asset path to the ChooserTable
            column_index: Column index (0-based)
            row_index: Row index (0-based)
            asset_ref: Full asset path for the value
        """
        result = await ue5.send_command("edit_chooser_table", {
            "operation": "set_row_value",
            "path": path,
            "column_index": column_index,
            "row_index": row_index,
            "asset_ref": asset_ref
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def remove_chooser_row(path: str, row_index: int) -> str:
        """Remove a row from a ChooserTable by index.

        Args:
            path: Full asset path to the ChooserTable
            row_index: Row index to remove (0-based)
        """
        result = await ue5.send_command("edit_chooser_table", {
            "operation": "remove_row",
            "path": path,
            "row_index": row_index
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def remove_chooser_column(path: str, column_index: int) -> str:
        """Remove a column from a ChooserTable by index.

        Args:
            path: Full asset path to the ChooserTable
            column_index: Column index to remove (0-based)
        """
        result = await ue5.send_command("edit_chooser_table", {
            "operation": "remove_column",
            "path": path,
            "column_index": column_index
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def set_chooser_fallback(path: str, asset_ref: str) -> str:
        """Set the fallback asset for a ChooserTable (used when no rows match).

        Args:
            path: Full asset path to the ChooserTable
            asset_ref: Full asset path for the fallback value
        """
        result = await ue5.send_command("edit_chooser_table", {
            "operation": "set_fallback",
            "path": path,
            "asset_ref": asset_ref
        })
        return json.dumps(result, indent=2)
