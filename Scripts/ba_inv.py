import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/BrawlArena/Maps/Arena_01")
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
wall_rot = {}
for a in eas.get_all_level_actors():
    smc = a.get_component_by_class(unreal.StaticMeshComponent)
    if not smc:
        continue
    sm = smc.get_editor_property("static_mesh")
    if not sm:
        continue
    lbl = a.get_actor_label()
    loc = a.get_actor_location(); rot = a.get_actor_rotation(); scl = a.get_actor_scale3d()
    o, e = a.get_actor_bounds(False)
    line = (f"INV {lbl} | mesh={sm.get_name()} | loc=({round(loc.x)},{round(loc.y)},{round(loc.z)}) "
            f"rot=(p{round(rot.pitch)},y{round(rot.yaw)},r{round(rot.roll)}) scale=({scl.x:.0f},{scl.y:.0f},{scl.z:.0f}) "
            f"wbot={round(o.z - e.z)} wtop={round(o.z + e.z)}")
    if lbl.startswith("Wall_"):
        key = (round(rot.pitch), round(rot.roll))
        wall_rot[key] = wall_rot.get(key, 0) + 1
        continue  # summarized below
    unreal.log(line)
unreal.log(f"INV WALLS pitch/roll histogram: {wall_rot}")
unreal.log("INV DONE")
