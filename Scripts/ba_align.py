import unreal
F = 0.0  # common floor surface Z
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/BrawlArena/Maps/Arena_01")
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def wb(a):
    org, ext = a.get_actor_bounds(False)
    return org.z - ext.z, org.z + ext.z


def move_z(a, dz):
    loc = a.get_actor_location()
    a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + dz), False, True)


props = walls = floors = starts = 0
for a in eas.get_all_level_actors():
    lbl = a.get_actor_label()
    cls = a.get_class().get_name()
    if lbl.startswith("FloorTile"):
        bot, top = wb(a); move_z(a, F - top); floors += 1            # tile top -> floor
    elif lbl == "Floor_Collision":
        loc = a.get_actor_location()
        a.set_actor_location(unreal.Vector(0, 0, F - 50), False, True)  # box top -> floor
    elif any(lbl.startswith(p) for p in ("Wall_", "Cover_", "Bush_", "Banner_", "Gameplay_")):
        bot, top = wb(a); move_z(a, F - bot); props += 1            # prop base -> floor
        if lbl.startswith("Wall_"):
            walls += 1
    elif cls == "PlayerStart":
        loc = a.get_actor_location()
        a.set_actor_location(unreal.Vector(loc.x, loc.y, F + 110), False, True)
        starts += 1

les.save_current_level()
unreal.log(f"ALIGN floors={floors} props={props} (walls={walls}) starts={starts} -> floor F={F}")
unreal.log("ALIGN DONE")
