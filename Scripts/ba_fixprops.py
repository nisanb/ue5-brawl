import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/BrawlArena/Maps/Arena_01")
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def ground(a):
    o, e = a.get_actor_bounds(False)
    bot = o.z - e.z
    loc = a.get_actor_location()
    a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z - bot), False, True)


fixed = []
for a in eas.get_all_level_actors():
    lbl = a.get_actor_label()
    rot = unreal.Rotator(); rot.roll = 90.0          # stand the long Y axis up
    if lbl.startswith("Bush_Tree"):
        a.set_actor_scale3d(unreal.Vector(250.0, 250.0, 250.0))  # ~3m instead of ~8m
        a.set_actor_rotation(rot, False)
        a.modify(True); ground(a); a.modify(True); fixed.append(lbl)
    elif lbl.startswith("Corner_"):
        a.set_actor_rotation(rot, False)
        a.modify(True); ground(a); a.modify(True); fixed.append(lbl)
    elif lbl.startswith("Banner_"):
        a.set_actor_rotation(rot, False)
        a.modify(True); ground(a); a.modify(True); fixed.append(lbl)

unreal.log(f"FIX rotated+grounded {len(fixed)}: {sorted(fixed)}")
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
unreal.log("FIXPROPS DONE")
