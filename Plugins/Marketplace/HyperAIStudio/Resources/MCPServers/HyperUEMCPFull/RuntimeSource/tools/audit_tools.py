# Games by Hyper 2026.

"""Structured read-only project audits for production review."""

import json


def register_audit_tools(server, ue5):

    async def _run_audit(name: str, code: str) -> str:
        script = f"""
import json, os, traceback
import unreal

out_dir = os.path.join(unreal.Paths.project_saved_dir(), "HyperAgent", "audits")
os.makedirs(out_dir, exist_ok=True)
out_path = os.path.join(out_dir, "{name}.json")

try:
{code}
    payload = {{"success": True, "audit": "{name}", "path": out_path, "data": data}}
except Exception as exc:
    payload = {{"success": False, "audit": "{name}", "path": out_path, "error": str(exc), "traceback": traceback.format_exc()}}

with open(out_path, "w", encoding="utf-8") as f:
    json.dump(payload, f, indent=2, default=str)

payload
"""
        return await ue5.send_formatted("execute_python", {"code": script})

    @server.tool()
    async def read_audit(name: str) -> str:
        """Read a HyperAgent audit JSON file from Saved/HyperAgent/audits."""
        state = await ue5.send_command("get_editor_state", {})
        if not state.get("success"):
            return f"Error: {state.get('error', 'Could not resolve project state')}"
        saved = state.get("result", {}).get("saved_dir", "")
        return await ue5.send_formatted("read_file_content", {
            "file_path": f"{saved}/HyperAgent/audits/{name}.json",
            "max_size": 240000,
        })

    @server.tool()
    async def export_gas_audit() -> str:
        """Audit Gameplay Ability System assets and likely ability/effect coverage."""
        return await _run_audit("gas", """
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = registry.get_assets_by_path("/Game", recursive=True)
    keywords = ["GameplayAbility", "GameplayEffect", "AttributeSet", "GameplayCue", "GameplayTag"]
    items = []
    for a in assets:
        cls = str(a.asset_class_path.asset_name)
        path = str(a.package_name)
        name = str(a.asset_name)
        if any(k.lower() in cls.lower() or k.lower() in path.lower() or k.lower() in name.lower() for k in keywords):
            items.append({"name": name, "path": path, "class": cls})
    data = {
        "count": len(items),
        "assets": items[:3000],
        "signals": {
            "abilities": len([x for x in items if "ability" in (x["class"] + x["path"]).lower()]),
            "effects": len([x for x in items if "effect" in (x["class"] + x["path"]).lower()]),
            "attribute_sets": len([x for x in items if "attributeset" in (x["class"] + x["path"]).lower()]),
        },
    }
""")

    @server.tool()
    async def export_replication_rpc_audit() -> str:
        """Audit replicated actors in the current editor world."""
        return await _run_audit("replication_rpc", """
    actors = unreal.EditorLevelLibrary.get_all_level_actors()
    replicated = []
    warnings = []
    for actor in actors:
        try:
            replicates = bool(actor.get_editor_property("replicates"))
        except Exception:
            replicates = False
        try:
            always_relevant = bool(actor.get_editor_property("always_relevant"))
        except Exception:
            always_relevant = False
        if replicates:
            cls = actor.get_class().get_name()
            entry = {
                "label": actor.get_actor_label(),
                "name": actor.get_name(),
                "class": cls,
                "always_relevant": always_relevant,
            }
            replicated.append(entry)
            if always_relevant:
                warnings.append({"severity": "info", "actor": actor.get_actor_label(), "message": "Actor is always relevant; review bandwidth impact."})
    data = {"replicated_actor_count": len(replicated), "replicated_actors": replicated[:3000], "warnings": warnings}
""")

    @server.tool()
    async def export_collision_audit() -> str:
        """Audit collision settings for current level primitive components."""
        return await _run_audit("collision", """
    actors = unreal.EditorLevelLibrary.get_all_level_actors()
    components = []
    warnings = []
    for actor in actors:
        for comp in actor.get_components_by_class(unreal.PrimitiveComponent):
            try:
                collision_enabled = str(comp.get_collision_enabled())
                profile = comp.get_collision_profile_name()
            except Exception:
                continue
            entry = {
                "actor": actor.get_actor_label(),
                "component": comp.get_name(),
                "class": comp.get_class().get_name(),
                "collision_enabled": collision_enabled,
                "profile": str(profile),
            }
            components.append(entry)
            if "QueryAndPhysics" in collision_enabled and str(profile) in ("BlockAll", "BlockAllDynamic"):
                warnings.append({"severity": "info", "actor": actor.get_actor_label(), "component": comp.get_name(), "message": "Broad blocking collision; verify intended."})
    data = {"component_count": len(components), "components": components[:5000], "warnings": warnings[:1000]}
""")

    @server.tool()
    async def export_input_mapping_audit() -> str:
        """Audit Enhanced Input actions and mapping-context assets."""
        return await _run_audit("input_mapping", """
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = registry.get_assets_by_path("/Game", recursive=True)
    actions = []
    contexts = []
    other = []
    for a in assets:
        cls = str(a.asset_class_path.asset_name)
        item = {"name": str(a.asset_name), "path": str(a.package_name), "class": cls}
        lowered = cls.lower()
        if "inputaction" in lowered:
            actions.append(item)
        elif "inputmappingcontext" in lowered:
            contexts.append(item)
        elif "input" in lowered:
            other.append(item)
    data = {"actions": actions[:2000], "mapping_contexts": contexts[:1000], "other_input_assets": other[:1000], "counts": {"actions": len(actions), "mapping_contexts": len(contexts), "other": len(other)}}
""")

    @server.tool()
    async def export_localization_audit() -> str:
        """Audit localization target folders and PO/archive files."""
        return await _run_audit("localization_audit", """
    roots = [
        os.path.join(unreal.Paths.project_content_dir(), "Localization"),
        os.path.join(unreal.Paths.project_dir(), "Content", "Localization"),
    ]
    files = []
    targets = []
    for root in roots:
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            rel = os.path.relpath(dirpath, root)
            if rel == ".":
                targets.extend(sorted(dirnames))
            for filename in filenames:
                if filename.endswith((".po", ".archive", ".manifest", ".locres")):
                    files.append({"path": os.path.join(dirpath, filename), "type": filename.rsplit(".", 1)[-1]})
    data = {"roots": roots, "targets": sorted(set(targets)), "file_count": len(files), "files": files[:3000]}
""")

    @server.tool()
    async def export_pcg_world_partition_audit() -> str:
        """Audit PCG and World Partition/Data Layer signals."""
        return await _run_audit("pcg_world_partition", """
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = registry.get_assets_by_path("/Game", recursive=True)
    pcg_assets = []
    for a in assets:
        cls = str(a.asset_class_path.asset_name)
        if "PCG" in cls or "Procedural" in cls:
            pcg_assets.append({"name": str(a.asset_name), "path": str(a.package_name), "class": cls})
    actors = unreal.EditorLevelLibrary.get_all_level_actors()
    data_layer_actors = []
    partition_actors = []
    for actor in actors:
        cls = actor.get_class().get_name()
        label = actor.get_actor_label()
        if "DataLayer" in cls or "DataLayer" in label:
            data_layer_actors.append({"label": label, "name": actor.get_name(), "class": cls})
        if "Partition" in cls or "HLOD" in cls:
            partition_actors.append({"label": label, "name": actor.get_name(), "class": cls})
    world = unreal.EditorLevelLibrary.get_editor_world()
    data = {
        "world": world.get_name() if world else "",
        "world_partition_enabled_signal": bool(world and getattr(world, "world_partition", None)),
        "pcg_asset_count": len(pcg_assets),
        "pcg_assets": pcg_assets[:2000],
        "data_layer_actors": data_layer_actors[:1000],
        "partition_actors": partition_actors[:1000],
    }
""")

    @server.tool()
    async def export_cook_build_audit() -> str:
        """Audit recent build, cook, stage, and automation output files."""
        return await _run_audit("cook_build", """
    saved = unreal.Paths.project_saved_dir()
    roots = ["Cooked", "StagedBuilds", "Logs", "Automation"]
    outputs = []
    for rel in roots:
        root = os.path.join(saved, rel)
        total_size = 0
        file_count = 0
        latest = None
        if os.path.isdir(root):
            for dirpath, _, filenames in os.walk(root):
                for filename in filenames:
                    path = os.path.join(dirpath, filename)
                    try:
                        stat = os.stat(path)
                    except OSError:
                        continue
                    file_count += 1
                    total_size += stat.st_size
                    if latest is None or stat.st_mtime > latest["modified"]:
                        latest = {"path": path, "modified": stat.st_mtime, "size": stat.st_size}
        outputs.append({"name": rel, "path": root, "exists": os.path.isdir(root), "file_count": file_count, "total_size": total_size, "latest": latest})
    data = {"saved_dir": saved, "outputs": outputs}
""")

    @server.tool()
    async def export_perf_budget_audit(max_actors_warning: int = 5000, max_components_warning: int = 20000) -> str:
        """Audit lightweight editor performance-budget signals."""
        return await _run_audit("perf_budget", f"""
    actors = unreal.EditorLevelLibrary.get_all_level_actors()
    component_count = 0
    class_counts = {{}}
    for actor in actors:
        cls = actor.get_class().get_name()
        class_counts[cls] = class_counts.get(cls, 0) + 1
        try:
            component_count += len(actor.get_components_by_class(unreal.ActorComponent))
        except Exception:
            pass
    warnings = []
    if len(actors) > {int(max_actors_warning)}:
        warnings.append({{"severity": "warning", "message": "Actor count exceeds configured warning threshold.", "value": len(actors), "threshold": {int(max_actors_warning)}}})
    if component_count > {int(max_components_warning)}:
        warnings.append({{"severity": "warning", "message": "Component count exceeds configured warning threshold.", "value": component_count, "threshold": {int(max_components_warning)}}})
    data = {{"actor_count": len(actors), "component_count": component_count, "top_actor_classes": sorted(class_counts.items(), key=lambda x: x[1], reverse=True)[:50], "warnings": warnings}}
""")

    @server.tool()
    async def export_blueprint_health_audit() -> str:
        """Audit Blueprint assets for naming, class, and generated-class signals."""
        return await _run_audit("blueprint_health", """
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = registry.get_assets_by_path("/Game", recursive=True)
    blueprints = []
    warnings = []
    for a in assets:
        cls = str(a.asset_class_path.asset_name)
        if "Blueprint" not in cls:
            continue
        name = str(a.asset_name)
        path = str(a.package_name)
        blueprints.append({"name": name, "path": path, "class": cls})
        if not name.startswith(("BP_", "BPI_", "BFL_", "WBP_", "ABP_")):
            warnings.append({"severity": "info", "asset": path, "message": "Blueprint name does not use a common UE prefix."})
    data = {"count": len(blueprints), "blueprints": blueprints[:3000], "warnings": warnings[:1000]}
""")

    @server.tool()
    async def export_asset_reference_audit() -> str:
        """Audit asset dependency/reference graph summary."""
        return await _run_audit("asset_references", """
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = registry.get_assets_by_path("/Game", recursive=True)
    entries = []
    for a in assets[:3000]:
        package_name = str(a.package_name)
        try:
            deps = registry.get_dependencies(package_name)
            refs = registry.get_referencers(package_name)
        except Exception:
            deps = []
            refs = []
        entries.append({"path": package_name, "class": str(a.asset_class_path.asset_name), "dependencies": len(deps), "referencers": len(refs)})
    data = {"asset_count_scanned": len(entries), "assets": entries}
""")

    @server.tool()
    async def export_config_audit() -> str:
        """Audit project config files and important config sections."""
        return await _run_audit("config_audit", """
    cfg_dir = unreal.Paths.project_config_dir()
    files = []
    if os.path.isdir(cfg_dir):
        for filename in sorted(os.listdir(cfg_dir)):
            if not filename.endswith(".ini"):
                continue
            path = os.path.join(cfg_dir, filename)
            try:
                size = os.path.getsize(path)
            except OSError:
                size = 0
            files.append({"name": filename, "path": path, "size": size})
    data = {"config_dir": cfg_dir, "files": files}
""")

    @server.tool()
    async def export_all_audits() -> str:
        """Run the standard production audit suite and return per-audit results."""
        audits = [
            ("gas", export_gas_audit),
            ("replication_rpc", export_replication_rpc_audit),
            ("collision", export_collision_audit),
            ("input_mapping", export_input_mapping_audit),
            ("localization_audit", export_localization_audit),
            ("pcg_world_partition", export_pcg_world_partition_audit),
            ("cook_build", export_cook_build_audit),
            ("perf_budget", export_perf_budget_audit),
            ("blueprint_health", export_blueprint_health_audit),
            ("asset_references", export_asset_reference_audit),
            ("config_audit", export_config_audit),
        ]
        results = []
        for name, func in audits:
            try:
                results.append({"audit": name, "result": await func()})
            except Exception as exc:
                results.append({"audit": name, "error": str(exc)})
        return json.dumps({"success": True, "count": len(results), "results": results}, indent=2)
