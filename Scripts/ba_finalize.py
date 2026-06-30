import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if les.is_in_play_in_editor():
    les.editor_request_end_play()
# remove any leftover editor preview actor
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
les.load_level("/Game/BrawlArena/Maps/Arena_01")
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "PreviewMage":
        eas.destroy_actor(a)
les.save_current_level()
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
unreal.log("FINALIZE saved all")
