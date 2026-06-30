# Games by Hyper 2026.

"""Asset references, behavior tree layout, preview, and screenshot tools."""

from typing import Optional


def register_advanced_asset_tools(server, ue5):

    @server.tool()
    async def get_asset_references(
        asset_path: str,
        direction: str = "both",
        recursive: bool = False
    ) -> str:
        """Get dependency and referencer chains for an asset.

        Args:
            asset_path: Path to the asset
            direction: 'dependencies', 'referencers', or 'both'
            recursive: Whether to search recursively
        """
        params = {"asset_path": asset_path, "direction": direction, "recursive": recursive}
        return await ue5.send_formatted("get_asset_references", params)

    @server.tool()
    async def edit_behavior_tree_layout(
        asset_path: str,
        x_spacing: float = 300,
        y_spacing: float = 150
    ) -> str:
        """Auto-layout a Behavior Tree graph using BFS ordering from root.

        Args:
            asset_path: Path to the Behavior Tree asset
            x_spacing: Horizontal spacing between nodes
            y_spacing: Vertical spacing between levels
        """
        params = {"asset_path": asset_path, "x_spacing": x_spacing, "y_spacing": y_spacing}
        return await ue5.send_formatted("edit_behavior_tree_layout", params)

    @server.tool()
    async def preview_material(
        asset_path: str,
        width: int = 256,
        height: int = 256
    ) -> str:
        """Render a material thumbnail preview and return as base64 PNG.

        Args:
            asset_path: Path to the asset to preview
            width: Image width (max 1024)
            height: Image height (max 1024)
        """
        params = {"asset_path": asset_path, "width": width, "height": height}
        return await ue5.send_formatted("preview_material", params)

    @server.tool()
    async def take_screenshot_resized(
        width: int = 512,
        height: int = 512
    ) -> str:
        """Capture the active viewport and return a resized screenshot as base64 PNG.

        Args:
            width: Output width (max 2048)
            height: Output height (max 2048)
        """
        params = {"width": width, "height": height}
        return await ue5.send_formatted("take_screenshot_resized", params)
