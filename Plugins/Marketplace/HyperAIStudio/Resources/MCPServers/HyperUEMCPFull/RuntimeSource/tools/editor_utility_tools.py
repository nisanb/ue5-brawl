# Games by Hyper 2026.

"""Editor Utility Widget/Blueprint helpers."""


def register_editor_utility_tools(server, ue5):

    async def _py(code: str) -> str:
        return await ue5.send_formatted("execute_python", {"code": code})

    @server.tool()
    async def list_editor_utilities() -> str:
        """List Editor Utility assets in /Game."""
        return await _py("""
import unreal
registry = unreal.AssetRegistryHelpers.get_asset_registry()
assets = registry.get_assets_by_path('/Game', recursive=True)
items = [a for a in assets if 'EditorUtility' in str(a.asset_class_path.asset_name)]
{'count': len(items), 'utilities': [{'name': str(a.asset_name), 'path': str(a.package_name), 'class': str(a.asset_class_path.asset_name)} for a in items[:1000]]}
""")

    @server.tool()
    async def run_editor_utility_widget(asset_path: str) -> str:
        """Attempt to run/spawn an Editor Utility Widget asset."""
        return await _py(f"""
import unreal
asset = unreal.EditorAssetLibrary.load_asset({asset_path!r})
subsystem = unreal.get_editor_subsystem(unreal.EditorUtilitySubsystem)
result = subsystem.spawn_and_register_tab(asset) if asset and subsystem else None
{{'success': bool(result), 'asset_path': {asset_path!r}}}
""")

    @server.tool()
    async def run_editor_utility_blueprint(asset_path: str) -> str:
        """Attempt to run an Editor Utility Blueprint asset."""
        return await _py(f"""
import unreal
asset = unreal.EditorAssetLibrary.load_asset({asset_path!r})
subsystem = unreal.get_editor_subsystem(unreal.EditorUtilitySubsystem)
result = subsystem.try_run(asset) if asset and subsystem else None
{{'success': bool(asset), 'asset_path': {asset_path!r}, 'result': str(result)}}
""")

    @server.tool()
    async def call_editor_utility_function(asset_path: str, function_name: str) -> str:
        """Call a no-argument Python-exposed function on an Editor Utility asset."""
        return await _py(f"""
import unreal
asset = unreal.EditorAssetLibrary.load_asset({asset_path!r})
result = getattr(asset, {function_name!r})() if asset else None
{{'success': bool(asset), 'asset_path': {asset_path!r}, 'function': {function_name!r}, 'result': str(result)}}
""")

    @server.tool()
    async def get_editor_utility_info(asset_path: str) -> str:
        """Read basic information about an Editor Utility asset."""
        return await _py(f"""
import unreal
asset = unreal.EditorAssetLibrary.load_asset({asset_path!r})
{{'exists': bool(asset), 'asset_path': {asset_path!r}, 'class': asset.get_class().get_name() if asset else ''}}
""")
