import unreal, json, os
# Reads pose from a sidecar json: {loc:[x,y,z], arm, pitch, yaw, pivotz, name}
cfg_path = os.path.join(os.path.dirname(__file__), "shot_pose.json")
cfg = json.load(open(cfg_path))
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
world = ues.get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
loc = cfg["loc"]
pawn.set_actor_location(unreal.Vector(loc[0], loc[1], loc[2]), False, True)
if "facing" in cfg:
    pawn.set_actor_rotation(unreal.Rotator(0, cfg["facing"], 0), False)
sa = pawn.get_components_by_class(unreal.SpringArmComponent)[0]
sa.set_editor_property("target_arm_length", float(cfg["arm"]))
sa.set_editor_property("do_collision_test", False)
r = unreal.Rotator(); r.pitch = float(cfg["pitch"]); r.yaw = float(cfg.get("yaw", 0))
sa.set_editor_property("relative_rotation", r)
sa.set_editor_property("relative_location", unreal.Vector(0, 0, float(cfg.get("pivotz", 60))))
unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, cfg["name"])
unreal.log(f"POSE shot {cfg['name']} at {loc}")
