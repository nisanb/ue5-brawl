import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/BrawlArena/Maps/Arena_01")
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
shown = set()
for a in eas.get_all_level_actors():
    lbl = a.get_actor_label()
    key = lbl.split("_")[0] + ("_"+lbl.split("_")[1] if "_" in lbl else "")
    if any(lbl.startswith(p) for p in ("FloorTile_0_0", "Floor_Collision", "Cover_Crates", "Cover_Barrel", "Bush_Tree_CR", "Bush_Rock_Blue", "Wall_S", "Gameplay_GemChest")):
        if lbl in shown:
            continue
        shown.add(lbl)
        org, ext = a.get_actor_bounds(False)
        unreal.log(f"VZ {lbl}: actorZ={a.get_actor_location().z:.0f} botZ={org.z-ext.z:.0f} topZ={org.z+ext.z:.0f}")
unreal.log("VZ DONE")
