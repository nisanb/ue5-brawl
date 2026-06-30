import unreal

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/BrawlArena/Maps/Arena_01")
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

# verify IMC mappings actually present
imc = unreal.load_asset("/Game/BrawlArena/Input/IMC_Default")
try:
    n = len(imc.get_editor_property("mappings"))
    unreal.log(f"SHOT IMC mappings count = {n}")
except Exception as e:
    unreal.log_warning(f"SHOT imc read err {e}")

gen = unreal.load_class(None, "/Game/BrawlArena/Characters/Pyra/BP_PyraCharacter.BP_PyraCharacter_C")
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "PreviewMage":
        eas.destroy_actor(a)
actor = eas.spawn_actor_from_class(gen, unreal.Vector(0, 0, 100), unreal.Rotator(0, 0, 0))
actor.set_actor_label("PreviewMage")
comps = actor.get_components_by_class(unreal.SkeletalMeshComponent)
unreal.log(f"SHOT skeletal-mesh components on spawned mage = {len(comps)}: {[c.get_name() for c in comps]}")

# frame the camera on the mage
ues.set_level_viewport_camera_info(unreal.Vector(350, -350, 230), unreal.Rotator(-18, 135, 0))
unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(), "HighResShot 1280x720")
unreal.log("SHOT requested HighResShot")
