import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/BrawlArena/Maps/Arena_01")
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
known = ("BA_Floor", "Floor_Collision", "Cover_", "Bush_", "Banner_", "Gameplay_")
for a in eas.get_all_level_actors():
    if not isinstance(a, unreal.StaticMeshActor):
        continue
    lbl = a.get_actor_label()
    loc = a.get_actor_location()
    o, e = a.get_actor_bounds(False)
    bot = round(o.z - e.z)
    # report walls/pillars and anything floating or outside
    if lbl.startswith("Wall_") or any(lbl.startswith(k) for k in known):
        if bot > 30 or abs(loc.x) > 2360 or abs(loc.y) > 2360:
            unreal.log(f"REV2 OFF {lbl} x={round(loc.x)} y={round(loc.y)} bot={bot}")
    else:
        unreal.log(f"REV2 OTHER {lbl} x={round(loc.x)} y={round(loc.y)} bot={bot} mesh={a.get_component_by_class(unreal.StaticMeshComponent).get_editor_property('static_mesh').get_name() if a.get_component_by_class(unreal.StaticMeshComponent).get_editor_property('static_mesh') else None}")
unreal.log("REV2 DONE")
