import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if les.is_in_play_in_editor():
    les.editor_request_end_play()
gen = unreal.load_class(None, "/Game/BrawlArena/Characters/Pyra/BP_PyraCharacter.BP_PyraCharacter_C")
cdo = unreal.get_default_object(gen)
sa = cdo.get_components_by_class(unreal.SpringArmComponent)[0]
sa.set_editor_property("target_arm_length", 1300.0)
r = unreal.Rotator(); r.pitch = -55.0
sa.set_editor_property("relative_rotation", r)
sa.set_editor_property("do_collision_test", False)
sa.set_editor_property("relative_location", unreal.Vector(0, 0, 90))
bp = unreal.load_asset("/Game/BrawlArena/Characters/Pyra/BP_PyraCharacter")
unreal.BlueprintEditorLibrary.compile_blueprint(bp)
unreal.EditorAssetLibrary.save_asset(bp.get_path_name(), False)
unreal.log(f"CAM set arm={sa.get_editor_property('target_arm_length')} pitch=-55 collision_off pivotZ=90")
