import unreal
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
world = ues.get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
pawn.set_actor_location(unreal.Vector(0, 0, 300), False, True)
sa = pawn.get_components_by_class(unreal.SpringArmComponent)[0]
sa.set_editor_property("target_arm_length", 5000.0)
sa.set_editor_property("do_collision_test", False)
r = unreal.Rotator(); r.pitch = -89.0
sa.set_editor_property("relative_rotation", r)
sa.set_editor_property("relative_location", unreal.Vector(0, 0, 0))
unreal.AutomationLibrary.take_high_res_screenshot(1400, 1400, "ba_topdown.png")
unreal.log("TOPDOWN shot")
