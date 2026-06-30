# Games by Hyper 2026.

"""Convenience reflection/introspection tools."""


def register_reflection_extra_tools(server, ue5):

    async def _py(code: str) -> str:
        return await ue5.send_formatted("execute_python", {"code": code})

    @server.tool()
    async def get_prop(asset_path: str, property_name: str) -> str:
        """Read one reflected editor property from an asset."""
        return await _py(f"""
import unreal
asset = unreal.EditorAssetLibrary.load_asset({asset_path!r})
value = asset.get_editor_property({property_name!r}) if asset else None
{{'exists': bool(asset), 'asset_path': {asset_path!r}, 'property': {property_name!r}, 'value': str(value)}}
""")

    @server.tool()
    async def set_prop(asset_path: str, property_name: str, value: str) -> str:
        """Set one reflected editor property on an asset as a string value."""
        return await _py(f"""
import unreal
asset = unreal.EditorAssetLibrary.load_asset({asset_path!r})
if asset:
    asset.set_editor_property({property_name!r}, {value!r})
    unreal.EditorAssetLibrary.save_loaded_asset(asset)
{{'success': bool(asset), 'asset_path': {asset_path!r}, 'property': {property_name!r}, 'value': {value!r}}}
""")

    @server.tool()
    async def list_functions(object_path: str) -> str:
        """List callable function names on an asset/object."""
        return await _py(f"""
import unreal
obj = unreal.EditorAssetLibrary.load_asset({object_path!r})
names = [n for n in dir(obj) if callable(getattr(obj, n, None))] if obj else []
{{'exists': bool(obj), 'object_path': {object_path!r}, 'functions': names[:1000]}}
""")

    @server.tool()
    async def list_properties(object_path: str) -> str:
        """List reflected property names on an asset/object."""
        return await _py(f"""
import unreal
obj = unreal.EditorAssetLibrary.load_asset({object_path!r})
props = []
if obj:
    props = [p for p in dir(obj) if not p.startswith('_')]
{{'exists': bool(obj), 'object_path': {object_path!r}, 'properties': props[:1000]}}
""")

    @server.tool()
    async def call_utility_function(object_path: str, function_name: str) -> str:
        """Call a no-argument Python-exposed function on an asset/object."""
        return await _py(f"""
import unreal
obj = unreal.EditorAssetLibrary.load_asset({object_path!r})
result = None
if obj:
    result = getattr(obj, {function_name!r})()
{{'success': bool(obj), 'object_path': {object_path!r}, 'function': {function_name!r}, 'result': str(result)}}
""")

    @server.tool()
    async def query_editor_subsystem(subsystem_class: str) -> str:
        """Inspect an Unreal editor subsystem by Python class name."""
        return await _py(f"""
import unreal
cls = getattr(unreal, {subsystem_class!r}, None)
subsystem = unreal.get_editor_subsystem(cls) if cls else None
members = [n for n in dir(subsystem) if not n.startswith("_")] if subsystem else []
{{"success": bool(subsystem), "subsystem_class": {subsystem_class!r}, "members": members[:1000]}}
""")

    @server.tool()
    async def list_subsystem_functions(subsystem_class: str) -> str:
        """List callable functions on an Unreal editor subsystem."""
        return await _py(f"""
import unreal
cls = getattr(unreal, {subsystem_class!r}, None)
subsystem = unreal.get_editor_subsystem(cls) if cls else None
functions = [n for n in dir(subsystem) if callable(getattr(subsystem, n, None)) and not n.startswith("_")] if subsystem else []
{{"success": bool(subsystem), "subsystem_class": {subsystem_class!r}, "functions": functions[:1000]}}
""")

    @server.tool()
    async def call_subsystem_function(subsystem_class: str, function_name: str) -> str:
        """Call a no-argument Python-exposed editor subsystem function."""
        return await _py(f"""
import unreal
cls = getattr(unreal, {subsystem_class!r}, None)
subsystem = unreal.get_editor_subsystem(cls) if cls else None
result = None
if subsystem:
    fn = getattr(subsystem, {function_name!r}, None)
    if callable(fn):
        result = fn()
{{"success": bool(subsystem), "subsystem_class": {subsystem_class!r}, "function": {function_name!r}, "result": str(result)}}
""")
