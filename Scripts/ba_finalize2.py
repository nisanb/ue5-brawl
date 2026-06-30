import unreal
M = "/Game/BrawlArena/Characters/Pyra/Mage/SkeletalMeshes"
gen = unreal.load_class(None, "/Game/BrawlArena/Characters/Pyra/BP_PyraCharacter.BP_PyraCharacter_C")
cdo = unreal.get_default_object(gen)
cdo.set_editor_property("idle_anim", unreal.load_asset(f"{M}/SK_MageIdle.SK_MageIdle"))
cdo.set_editor_property("walk_anim", unreal.load_asset(f"{M}/SK_MageWalking_A.SK_MageWalking_A"))
sa = cdo.get_components_by_class(unreal.SpringArmComponent)[0]
sa.set_editor_property("target_arm_length", 850.0)
r = unreal.Rotator(); r.pitch = -55.0
sa.set_editor_property("relative_rotation", r)
sa.set_editor_property("relative_location", unreal.Vector(0, 0, 60))
sa.set_editor_property("do_collision_test", False)
bp = unreal.load_asset("/Game/BrawlArena/Characters/Pyra/BP_PyraCharacter")
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_asset(bp.get_path_name(), False)
unreal.log(f"FINAL2 idle={cdo.get_editor_property('idle_anim')} walk={cdo.get_editor_property('walk_anim')} arm=850 pitch=-55")
unreal.log("FINAL2 DONE")
