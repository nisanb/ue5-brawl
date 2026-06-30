# Games by Hyper 2026.

"""Media asset helper tools."""


def register_media_tools(server, ue5):

    async def _py(code: str) -> str:
        return await ue5.send_formatted("execute_python", {"code": code})

    @server.tool()
    async def create_media_player(asset_path: str = "/Game/Media/MP_HyperAgent", video_output_media_texture: bool = True) -> str:
        """Create a MediaPlayer asset with optional MediaTexture output."""
        return await _py(f"""
import unreal
tools = unreal.AssetToolsHelpers.get_asset_tools()
asset_path = {asset_path!r}
folder, name = asset_path.rsplit('/', 1)
factory = unreal.MediaPlayerFactoryNew()
factory.set_editor_property('video_output_media_texture', {video_output_media_texture})
asset = tools.create_asset(name, folder, unreal.MediaPlayer, factory)
{{'created': bool(asset), 'path': asset_path}}
""")

    @server.tool()
    async def create_media_texture(asset_path: str = "/Game/Media/MT_HyperAgent") -> str:
        """Create a MediaTexture asset."""
        return await _py(f"""
import unreal
tools = unreal.AssetToolsHelpers.get_asset_tools()
asset_path = {asset_path!r}
folder, name = asset_path.rsplit('/', 1)
asset = tools.create_asset(name, folder, unreal.MediaTexture, unreal.MediaTextureFactoryNew())
{{'created': bool(asset), 'path': asset_path}}
""")

    @server.tool()
    async def create_file_media_source(asset_path: str = "/Game/Media/FMS_HyperAgent", file_path: str = "") -> str:
        """Create a FileMediaSource asset."""
        return await _py(f"""
import unreal
tools = unreal.AssetToolsHelpers.get_asset_tools()
asset_path = {asset_path!r}
folder, name = asset_path.rsplit('/', 1)
asset = tools.create_asset(name, folder, unreal.FileMediaSource, unreal.FileMediaSourceFactoryNew())
if asset and {file_path!r}:
    asset.set_editor_property('file_path', {file_path!r})
{{'created': bool(asset), 'path': asset_path, 'file_path': {file_path!r}}}
""")

    @server.tool()
    async def get_media_info(asset_path: str) -> str:
        """Read basic info for a media asset."""
        return await _py(f"""
import unreal
asset = unreal.EditorAssetLibrary.load_asset({asset_path!r})
{{'exists': bool(asset), 'path': {asset_path!r}, 'class': asset.get_class().get_name() if asset else ''}}
""")

    @server.tool()
    async def list_media_assets() -> str:
        """List media-related assets in /Game."""
        return await _py("""
import unreal
registry = unreal.AssetRegistryHelpers.get_asset_registry()
assets = registry.get_assets_by_path('/Game', recursive=True)
items = [a for a in assets if 'Media' in str(a.asset_class_path.asset_name)]
{'count': len(items), 'assets': [{'name': str(a.asset_name), 'path': str(a.package_name), 'class': str(a.asset_class_path.asset_name)} for a in items[:1000]]}
""")
