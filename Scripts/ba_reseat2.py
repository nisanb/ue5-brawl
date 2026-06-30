import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/BrawlArena/Maps/Arena_01")
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def bot(a):
    o, e = a.get_actor_bounds(False); return o.z - e.z


sample = None
moved = 0
for a in eas.get_all_level_actors():
    lbl = a.get_actor_label()
    if any(lbl.startswith(p) for p in ("Wall_", "Cover_", "Bush_", "Banner_", "Gameplay_")):
        b = bot(a)
        loc = a.get_actor_location()
        a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z - b), False, True)
        a.modify(True)
        moved += 1
        if lbl.startswith("Wall_") and sample is None:
            sample = (lbl, round(b), round(bot(a)), round(a.get_actor_location().z))
unreal.log(f"RS moved={moved} sample wall (before_bot, after_bot, new_actorZ)={sample}")
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
unreal.log("RS save_dirty_packages done")
