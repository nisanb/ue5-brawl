# Games by Hyper 2026.

"""Structured project capture/audit tools.

These tools export focused JSON snapshots through Unreal's Python API where
available. They are intentionally read-only.
"""

import json


def register_capture_tools(server, ue5):

    async def _run_capture(name: str, code: str) -> str:
        script = f"""
import json, os, traceback
import unreal

out_dir = os.path.join(unreal.Paths.project_saved_dir(), "HyperAgent", "context")
os.makedirs(out_dir, exist_ok=True)
out_path = os.path.join(out_dir, "{name}.json")

try:
{code}
    payload = {{"success": True, "capture": "{name}", "path": out_path, "data": data}}
except Exception as exc:
    payload = {{"success": False, "capture": "{name}", "path": out_path, "error": str(exc), "traceback": traceback.format_exc()}}

with open(out_path, "w", encoding="utf-8") as f:
    json.dump(payload, f, indent=2, default=str)

payload
"""
        return await ue5.send_formatted("execute_python", {"code": script})

    @server.tool()
    async def read_capture_file(name: str) -> str:
        """Read a HyperAgent capture file from Saved/HyperAgent/context."""
        state = await ue5.send_command("get_editor_state", {})
        if not state.get("success"):
            return f"Error: {state.get('error', 'Could not resolve project state')}"
        saved = state.get("result", {}).get("saved_dir", "")
        return await ue5.send_formatted("read_file_content", {
            "file_path": f"{saved}/HyperAgent/context/{name}.json",
            "max_size": 200000,
        })

    @server.tool()
    async def export_asset_registry_capture() -> str:
        """Export asset registry summary to JSON."""
        return await _run_capture("asset_registry", """
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = registry.get_assets_by_path("/Game", recursive=True)
    data = {"total_assets": len(assets), "assets": [
        {"name": str(a.asset_name), "path": str(a.package_name), "class": str(a.asset_class_path.asset_name)}
        for a in assets[:5000]
    ]}
""")

    @server.tool()
    async def export_blueprint_capture() -> str:
        """Export Blueprint assets and generated classes to JSON."""
        return await _run_capture("blueprints", """
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = registry.get_assets_by_path("/Game", recursive=True)
    bps = [a for a in assets if "Blueprint" in str(a.asset_class_path.asset_name)]
    data = {"count": len(bps), "blueprints": [
        {"name": str(a.asset_name), "path": str(a.package_name), "class": str(a.asset_class_path.asset_name)}
        for a in bps[:2000]
    ]}
""")

    @server.tool()
    async def export_material_capture() -> str:
        """Export material/material instance inventory to JSON."""
        return await _run_capture("materials", """
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = registry.get_assets_by_path("/Game", recursive=True)
    mats = [a for a in assets if "Material" in str(a.asset_class_path.asset_name)]
    data = {"count": len(mats), "materials": [
        {"name": str(a.asset_name), "path": str(a.package_name), "class": str(a.asset_class_path.asset_name)}
        for a in mats[:2000]
    ]}
""")

    @server.tool()
    async def export_umg_capture() -> str:
        """Export Widget Blueprint inventory to JSON."""
        return await _run_capture("umg", """
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = registry.get_assets_by_path("/Game", recursive=True)
    widgets = [a for a in assets if "WidgetBlueprint" in str(a.asset_class_path.asset_name)]
    data = {"count": len(widgets), "widgets": [
        {"name": str(a.asset_name), "path": str(a.package_name), "class": str(a.asset_class_path.asset_name)}
        for a in widgets[:2000]
    ]}
""")

    @server.tool()
    async def export_niagara_capture() -> str:
        """Export Niagara asset inventory to JSON."""
        return await _run_capture("niagara", """
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = registry.get_assets_by_path("/Game", recursive=True)
    items = [a for a in assets if "Niagara" in str(a.asset_class_path.asset_name)]
    data = {"count": len(items), "niagara_assets": [
        {"name": str(a.asset_name), "path": str(a.package_name), "class": str(a.asset_class_path.asset_name)}
        for a in items[:2000]
    ]}
""")

    @server.tool()
    async def export_input_capture() -> str:
        """Export Enhanced Input action/context inventory to JSON."""
        return await _run_capture("input", """
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = registry.get_assets_by_path("/Game", recursive=True)
    items = [a for a in assets if "Input" in str(a.asset_class_path.asset_name)]
    data = {"count": len(items), "input_assets": [
        {"name": str(a.asset_name), "path": str(a.package_name), "class": str(a.asset_class_path.asset_name)}
        for a in items[:2000]
    ]}
""")

    @server.tool()
    async def export_collision_profile_capture() -> str:
        """Export collision profile config sections to JSON."""
        return await _run_capture("collision_profiles", """
    data = {"note": "Collision profiles are stored in project config.", "config_files": [
        unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_config_dir() + "DefaultEngine.ini")
    ]}
""")

    @server.tool()
    async def export_localization_coverage_capture() -> str:
        """Export a lightweight localization coverage snapshot."""
        return await _run_capture("localization", """
    loc_dir = os.path.join(unreal.Paths.project_content_dir(), "Localization")
    cultures = []
    if os.path.isdir(loc_dir):
        cultures = sorted([p for p in os.listdir(loc_dir) if os.path.isdir(os.path.join(loc_dir, p))])
    data = {"localization_dir": loc_dir, "cultures_or_targets": cultures, "exists": os.path.isdir(loc_dir)}
""")

    @server.tool()
    async def export_symbol_index_capture() -> str:
        """Export a lightweight C++ source/header symbol index."""
        return await _run_capture("symbols", """
    source_dir = os.path.join(unreal.Paths.project_dir(), "Source")
    symbols = []
    for root, _, files in (os.walk(source_dir) if os.path.isdir(source_dir) else []):
        for filename in files:
            if filename.endswith((".h", ".cpp")):
                symbols.append(os.path.relpath(os.path.join(root, filename), unreal.Paths.project_dir()))
    data = {"source_dir": source_dir, "file_count": len(symbols), "files": symbols[:2000]}
""")

    @server.tool()
    async def export_level_actor_capture() -> str:
        """Export current level actors to JSON."""
        return await _run_capture("level_actors", """
    actors = unreal.EditorLevelLibrary.get_all_level_actors()
    data = {"count": len(actors), "actors": [
        {"label": a.get_actor_label(), "name": a.get_name(), "class": a.get_class().get_name()}
        for a in actors[:5000]
    ]}
""")

    @server.tool()
    async def export_plugin_capture() -> str:
        """Export enabled project/plugin inventory to JSON."""
        return await _run_capture("plugins", """
    data = {"project_plugins_dir": unreal.Paths.project_plugins_dir(), "engine_plugins_dir": unreal.Paths.engine_plugins_dir()}
""")

    @server.tool()
    async def export_config_capture() -> str:
        """Export project config file inventory to JSON."""
        return await _run_capture("config", """
    cfg_dir = unreal.Paths.project_config_dir()
    files = sorted([f for f in os.listdir(cfg_dir) if f.endswith(".ini")]) if os.path.isdir(cfg_dir) else []
    data = {"config_dir": cfg_dir, "files": files}
""")

    @server.tool()
    async def export_packaging_capture() -> str:
        """Export packaging/cook-related saved output inventory to JSON."""
        return await _run_capture("packaging", """
    saved = unreal.Paths.project_saved_dir()
    candidates = []
    for rel in ["Cooked", "StagedBuilds", "Logs"]:
        path = os.path.join(saved, rel)
        candidates.append({"name": rel, "path": path, "exists": os.path.exists(path)})
    data = {"saved_dir": saved, "outputs": candidates}
""")

    @server.tool()
    async def export_heightmap_capture() -> str:
        """Export landscape/heightmap-related actor metadata to JSON."""
        return await _run_capture("heightmaps", """
    actors = unreal.EditorLevelLibrary.get_all_level_actors()
    landscapes = []
    for actor in actors:
        cls = actor.get_class().get_name()
        if "Landscape" in cls:
            loc = actor.get_actor_location()
            landscapes.append({
                "label": actor.get_actor_label(),
                "name": actor.get_name(),
                "class": cls,
                "location": {"x": loc.x, "y": loc.y, "z": loc.z},
            })
    data = {
        "count": len(landscapes),
        "landscapes": landscapes,
        "note": "JSON landscape inventory. Native PNG heightmap export depends on editor landscape APIs/plugins.",
    }
""")

    @server.tool()
    async def export_weather_capture() -> str:
        """Export sky, fog, atmosphere, cloud, and post-process actor state to JSON."""
        return await _run_capture("weather", """
    actors = unreal.EditorLevelLibrary.get_all_level_actors()
    keywords = ["Sky", "Atmosphere", "Fog", "Cloud", "Sun", "DirectionalLight", "PostProcess", "ExponentialHeightFog", "SkyLight"]
    items = []
    for actor in actors:
        cls = actor.get_class().get_name()
        label = actor.get_actor_label()
        if any(k.lower() in cls.lower() or k.lower() in label.lower() for k in keywords):
            loc = actor.get_actor_location()
            rot = actor.get_actor_rotation()
            items.append({
                "label": label,
                "name": actor.get_name(),
                "class": cls,
                "location": {"x": loc.x, "y": loc.y, "z": loc.z},
                "rotation": {"pitch": rot.pitch, "yaw": rot.yaw, "roll": rot.roll},
            })
    data = {"count": len(items), "weather_actors": items}
""")

    @server.tool()
    async def export_worldgen_capture() -> str:
        """Export PCG, World Partition, data layer, and world-generation state to JSON."""
        return await _run_capture("worldgen", """
    actors = unreal.EditorLevelLibrary.get_all_level_actors()
    keywords = ["PCG", "WorldPartition", "DataLayer", "Landscape", "HLOD", "Partition", "Procedural"]
    world = unreal.EditorLevelLibrary.get_editor_world()
    items = []
    for actor in actors:
        cls = actor.get_class().get_name()
        label = actor.get_actor_label()
        if any(k.lower() in cls.lower() or k.lower() in label.lower() for k in keywords):
            items.append({"label": label, "name": actor.get_name(), "class": cls})
    data = {
        "world": world.get_name() if world else "",
        "world_partition": bool(world and getattr(world, "world_partition", None)),
        "count": len(items),
        "worldgen_actors": items,
    }
""")

    @server.tool()
    async def export_performance_capture() -> str:
        """Export a lightweight editor/runtime performance snapshot to JSON."""
        return await _run_capture("performance", """
    world = unreal.EditorLevelLibrary.get_editor_world()
    actors = unreal.EditorLevelLibrary.get_all_level_actors()
    data = {
        "world": world.get_name() if world else "",
        "actor_count": len(actors),
        "game_time_seconds": float(unreal.SystemLibrary.get_game_time_in_seconds(world)) if world else 0.0,
        "engine_version": unreal.SystemLibrary.get_engine_version(),
        "note": "Use profile_runtime for deeper FPS/memory/stat samples when PIE is active.",
    }
""")

    @server.tool()
    async def capture_runtime_variables(actor_name: str = "", max_properties: int = 80) -> str:
        """Capture selected/current actor runtime-visible properties to JSON."""
        actor_filter = actor_name
        prop_limit = max(1, min(int(max_properties), 300))
        return await _run_capture("runtime_variables", f"""
    actors = unreal.EditorLevelLibrary.get_selected_level_actors()
    if {actor_filter!r}:
        actors = [a for a in unreal.EditorLevelLibrary.get_all_level_actors() if a.get_name() == {actor_filter!r} or a.get_actor_label() == {actor_filter!r}]
    entries = []
    for actor in actors[:50]:
        props = []
        for name in [n for n in dir(actor) if not n.startswith("_")][: {prop_limit}]:
            try:
                value = getattr(actor, name)
                if not callable(value):
                    props.append({{"name": name, "value": str(value)}})
            except Exception:
                pass
        entries.append({{"label": actor.get_actor_label(), "name": actor.get_name(), "class": actor.get_class().get_name(), "properties": props}})
    data = {{"count": len(entries), "actors": entries}}
""")

    @server.tool()
    async def export_cloth_lod_capture() -> str:
        """Export skeletal mesh and cloth/LOD inventory to JSON."""
        return await _run_capture("cloth_lod", """
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = registry.get_assets_by_path("/Game", recursive=True)
    skeletal = [a for a in assets if "SkeletalMesh" in str(a.asset_class_path.asset_name)]
    entries = []
    for item in skeletal[:1000]:
        entries.append({
            "name": str(item.asset_name),
            "path": str(item.package_name),
            "class": str(item.asset_class_path.asset_name),
        })
    data = {
        "count": len(skeletal),
        "skeletal_meshes": entries,
        "note": "Inventory capture. Deep cloth section/LOD extraction depends on loaded mesh editor APIs.",
    }
""")

    @server.tool()
    async def export_network_capture() -> str:
        """Export replication/network-relevant actor inventory to JSON."""
        return await _run_capture("network", """
    actors = unreal.EditorLevelLibrary.get_all_level_actors()
    entries = []
    for actor in actors:
        try:
            replicates = bool(actor.get_editor_property("replicates"))
        except Exception:
            replicates = False
        if replicates:
            entries.append({"label": actor.get_actor_label(), "name": actor.get_name(), "class": actor.get_class().get_name()})
    data = {"replicated_actor_count": len(entries), "replicated_actors": entries[:2000]}
""")

    @server.tool()
    async def export_datatable_capture() -> str:
        """Export DataTable asset inventory to JSON."""
        return await _run_capture("datatables", """
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = registry.get_assets_by_path("/Game", recursive=True)
    items = [a for a in assets if "DataTable" in str(a.asset_class_path.asset_name)]
    data = {"count": len(items), "datatables": [
        {"name": str(a.asset_name), "path": str(a.package_name), "class": str(a.asset_class_path.asset_name)}
        for a in items[:2000]
    ]}
""")

    @server.tool()
    async def export_animation_capture() -> str:
        """Export animation asset inventory to JSON."""
        return await _run_capture("animation", """
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = registry.get_assets_by_path("/Game", recursive=True)
    keywords = ["Anim", "Skeleton", "SkeletalMesh", "BlendSpace", "Montage"]
    items = [a for a in assets if any(k in str(a.asset_class_path.asset_name) for k in keywords)]
    data = {"count": len(items), "animation_assets": [
        {"name": str(a.asset_name), "path": str(a.package_name), "class": str(a.asset_class_path.asset_name)}
        for a in items[:3000]
    ]}
""")

    @server.tool()
    async def export_all_captures() -> str:
        """Run the standard HyperAgent capture suite and return per-capture results."""
        captures = [
            ("asset_registry", export_asset_registry_capture),
            ("blueprints", export_blueprint_capture),
            ("materials", export_material_capture),
            ("umg", export_umg_capture),
            ("niagara", export_niagara_capture),
            ("input", export_input_capture),
            ("collision_profiles", export_collision_profile_capture),
            ("localization", export_localization_coverage_capture),
            ("symbols", export_symbol_index_capture),
            ("level_actors", export_level_actor_capture),
            ("plugins", export_plugin_capture),
            ("config", export_config_capture),
            ("packaging", export_packaging_capture),
            ("heightmaps", export_heightmap_capture),
            ("weather", export_weather_capture),
            ("worldgen", export_worldgen_capture),
            ("performance", export_performance_capture),
            ("runtime_variables", capture_runtime_variables),
            ("cloth_lod", export_cloth_lod_capture),
            ("network", export_network_capture),
            ("datatables", export_datatable_capture),
            ("animation", export_animation_capture),
        ]
        results = []
        for name, func in captures:
            try:
                results.append({"capture": name, "result": await func()})
            except Exception as exc:
                results.append({"capture": name, "error": str(exc)})
        return json.dumps({"success": True, "count": len(results), "results": results}, indent=2)

    @server.tool()
    async def read_blueprint_capture() -> str:
        """Read the latest Blueprint capture JSON."""
        return await read_capture_file("blueprints")

    @server.tool()
    async def read_material_capture() -> str:
        """Read the latest material capture JSON."""
        return await read_capture_file("materials")

    @server.tool()
    async def read_umg_capture() -> str:
        """Read the latest UMG capture JSON."""
        return await read_capture_file("umg")

    @server.tool()
    async def read_niagara_capture() -> str:
        """Read the latest Niagara capture JSON."""
        return await read_capture_file("niagara")

    @server.tool()
    async def read_input_capture() -> str:
        """Read the latest input capture JSON."""
        return await read_capture_file("input")

    @server.tool()
    async def read_heightmap_capture() -> str:
        """Read the latest heightmap/landscape capture JSON."""
        return await read_capture_file("heightmaps")

    @server.tool()
    async def read_weather_capture() -> str:
        """Read the latest weather capture JSON."""
        return await read_capture_file("weather")

    @server.tool()
    async def read_worldgen_capture() -> str:
        """Read the latest worldgen capture JSON."""
        return await read_capture_file("worldgen")

    @server.tool()
    async def read_perf_capture() -> str:
        """Read the latest performance capture JSON."""
        return await read_capture_file("performance")

    @server.tool()
    async def read_network_capture() -> str:
        """Read the latest network capture JSON."""
        return await read_capture_file("network")

    @server.tool()
    async def read_datatable_capture() -> str:
        """Read the latest datatable capture JSON."""
        return await read_capture_file("datatables")

    @server.tool()
    async def read_animation_capture() -> str:
        """Read the latest animation capture JSON."""
        return await read_capture_file("animation")
