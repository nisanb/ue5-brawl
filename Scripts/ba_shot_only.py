import unreal
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
world = ues.get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
loc = pawn.get_actor_location(); vel = pawn.get_velocity()
unreal.log(f"SHOTONLY pawn z={loc.z:.0f} vel_z={vel.z:.1f}")
unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, "ba_cam_test.png")
unreal.log("SHOTONLY done")
