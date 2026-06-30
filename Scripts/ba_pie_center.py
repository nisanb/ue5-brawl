import unreal
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
world = ues.get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
if pawn:
    pawn.set_actor_location(unreal.Vector(700, 700, 130), False, True)
    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    pc.set_control_rotation(unreal.Rotator(0, 200, 0))
    unreal.log(f"centered pawn at {pawn.get_actor_location()}")
unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, "ba_pie_center.png")
unreal.log("center shot requested")
