# Games by Hyper 2026.

"""Tools for isolating suspicious or broken assets without deleting them."""

import json


def register_quarantine_tools(server, ue5):

    async def _py(code: str) -> str:
        return await ue5.send_formatted("execute_python", {"code": code})

    @server.tool()
    async def quarantine_asset(asset_path: str, reason: str = "", dry_run: bool = True) -> str:
        """Move an asset to /Game/HyperAgent_Quarantine, defaulting to dry-run safety."""
        return await _py(f"""
import os, unreal
asset_path = {asset_path!r}
reason = {reason!r}
dry_run = {bool(dry_run)!r}
exists = unreal.EditorAssetLibrary.does_asset_exist(asset_path)
target = ""
success = False
if exists:
    asset_name = asset_path.rsplit("/", 1)[-1]
    target = "/Game/HyperAgent_Quarantine/" + asset_name
    if not dry_run:
        unreal.EditorAssetLibrary.make_directory("/Game/HyperAgent_Quarantine")
        success = bool(unreal.EditorAssetLibrary.rename_asset(asset_path, target))
{{"success": success if not dry_run else exists, "dry_run": dry_run, "asset_path": asset_path, "target_path": target, "exists": exists, "reason": reason}}
""")

    @server.tool()
    async def restore_quarantined_asset(asset_name: str, destination_folder: str = "/Game") -> str:
        """Restore an asset from /Game/HyperAgent_Quarantine to a destination folder."""
        return await _py(f"""
import unreal
asset_name = {asset_name!r}.split("/")[-1]
destination_folder = {destination_folder!r}.rstrip("/")
source = "/Game/HyperAgent_Quarantine/" + asset_name
target = destination_folder + "/" + asset_name
exists = unreal.EditorAssetLibrary.does_asset_exist(source)
success = False
if exists:
    unreal.EditorAssetLibrary.make_directory(destination_folder)
    success = bool(unreal.EditorAssetLibrary.rename_asset(source, target))
{{"success": success, "source": source, "target": target, "exists": exists}}
""")

    @server.tool()
    async def list_quarantined_assets() -> str:
        """List assets currently in /Game/HyperAgent_Quarantine."""
        return await _py("""
import unreal
folder = "/Game/HyperAgent_Quarantine"
assets = unreal.EditorAssetLibrary.list_assets(folder, recursive=True, include_folder=False) if unreal.EditorAssetLibrary.does_directory_exist(folder) else []
{"success": True, "folder": folder, "count": len(assets), "assets": assets}
""")

    @server.tool()
    async def quarantine_note(asset_path: str, note: str) -> str:
        """Attach a lightweight quarantine note as asset metadata where possible."""
        return await _py(f"""
import unreal
asset = unreal.EditorAssetLibrary.load_asset({asset_path!r})
ok = False
if asset:
    try:
        unreal.EditorAssetLibrary.set_metadata_tag(asset, "HyperAgentQuarantineNote", {note!r})
        unreal.EditorAssetLibrary.save_loaded_asset(asset)
        ok = True
    except Exception:
        ok = False
{{"success": ok, "asset_path": {asset_path!r}, "note": {note!r}}}
""")
