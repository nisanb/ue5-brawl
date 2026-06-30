import unreal
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
world = ues.get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
pawn.set_actor_location(unreal.Vector(1000, 0, 40), False, True)
sa = pawn.get_components_by_class(unreal.SpringArmComponent)[0]
sa.set_editor_property("target_arm_length", 950.0)
r = unreal.Rotator(); r.pitch = -55.0
sa.set_editor_property("relative_rotation", r)
sa.set_editor_property("relative_location", unreal.Vector(0, 0, 60))
sa.set_editor_property("do_collision_test", False)
unreal.log(f"CAMTEST teleported, arm=950 pitch=-55 pivotZ=60")
