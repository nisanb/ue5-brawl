# Games by Hyper 2026.

"""Asset graph and metadata convenience tools."""

import json
import os


def register_asset_graph_tools(server, ue5):

    @server.tool()
    async def get_references(asset_path: str) -> str:
        """Get assets that reference and are referenced by an asset."""
        return await ue5.send_formatted("search_all_references", {"asset_path": asset_path})

    @server.tool()
    async def get_dependencies(asset_path: str) -> str:
        """Get dependencies for an asset."""
        return await ue5.send_formatted("search_all_references", {"asset_path": asset_path})

    @server.tool()
    async def validate_references(asset_path: str = "/Game") -> str:
        """Validate references under a content path."""
        return await ue5.send_formatted("validate_asset_references", {"path": asset_path})

    @server.tool()
    async def get_asset_package_size(asset_path: str) -> str:
        """Estimate the on-disk package size for a content asset."""
        code = f"""
import os
import unreal
package = {asset_path!r}
filename = unreal.PackageTools.find_package_file_without_extension(package)
size = os.path.getsize(filename) if filename and os.path.exists(filename) else 0
{{'asset_path': package, 'package_file': filename, 'bytes': size, 'mb': round(size / 1024 / 1024, 3)}}
"""
        return await ue5.send_formatted("execute_python", {"code": code})

    @server.tool()
    async def set_asset_metadata(asset_path: str, key: str, value: str) -> str:
        """Set editor metadata on an asset."""
        code = f"""
import unreal
asset = unreal.EditorAssetLibrary.load_asset({asset_path!r})
if asset:
    unreal.EditorAssetLibrary.set_metadata_tag(asset, {key!r}, {value!r})
    unreal.EditorAssetLibrary.save_loaded_asset(asset)
{{'success': bool(asset), 'asset_path': {asset_path!r}, 'key': {key!r}, 'value': {value!r}}}
"""
        return await ue5.send_formatted("execute_python", {"code": code})

    @server.tool()
    async def get_asset_metadata(asset_path: str, key: str = "") -> str:
        """Read editor metadata from an asset."""
        code = f"""
import unreal
asset = unreal.EditorAssetLibrary.load_asset({asset_path!r})
if asset and {key!r}:
    data = {{'key': {key!r}, 'value': unreal.EditorAssetLibrary.get_metadata_tag(asset, {key!r})}}
else:
    data = {{'tags': unreal.EditorAssetLibrary.get_metadata_tag_values(asset) if asset else {{}}}}
{{'success': bool(asset), 'asset_path': {asset_path!r}, 'metadata': data}}
"""
        return await ue5.send_formatted("execute_python", {"code": code})

    @server.tool()
    async def move_asset(asset_path: str, destination_path: str) -> str:
        """Move/rename an asset to a new content path."""
        return await ue5.send_formatted("rename_asset", {"asset_path": asset_path, "new_path": destination_path})

    @server.tool()
    async def save_asset(asset_path: str) -> str:
        """Save one loaded asset."""
        code = f"""
import unreal
asset = unreal.EditorAssetLibrary.load_asset({asset_path!r})
saved = unreal.EditorAssetLibrary.save_loaded_asset(asset) if asset else False
{{'success': bool(saved), 'asset_path': {asset_path!r}}}
"""
        return await ue5.send_formatted("execute_python", {"code": code})
