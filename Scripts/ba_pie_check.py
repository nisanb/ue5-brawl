import unreal
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
world = ues.get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
unreal.log(f"PIE pawn = {pawn} class={pawn.get_class().get_name() if pawn else None}")
if pawn:
    comps = pawn.get_components_by_class(unreal.SkeletalMeshComponent)
    unreal.log(f"PIE pawn skeletal comps = {len(comps)}: {[c.get_name() for c in comps]}")
    unreal.log(f"PIE pawn loc = {pawn.get_actor_location()}")
    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    sub = unreal.EnhancedInputLocalPlayerSubsystem  # just to confirm class exists
    unreal.log(f"PIE controller = {pc}")
unreal.AutomationLibrary.take_high_res_screenshot(1280, 720, "ba_pie_mage.png")
unreal.log("PIE inspect+shot done")
