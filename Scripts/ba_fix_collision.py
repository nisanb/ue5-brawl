import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if les.is_in_play_in_editor():
    les.editor_request_end_play()
les.load_level("/Game/BrawlArena/Maps/Arena_01")
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
smes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)

meshes = set()
for a in eas.get_all_level_actors():
    lbl = a.get_actor_label()
    if any(lbl.startswith(p) for p in ("FloorTile", "Wall_", "Cover_", "Bush_", "Gameplay_", "Banner_")):
        smc = a.get_component_by_class(unreal.StaticMeshComponent)
        if smc:
            sm = smc.get_editor_property("static_mesh")
            if sm:
                meshes.add(sm.get_path_name())

for mp in sorted(meshes):
    sm = unreal.load_asset(mp)
    existing = smes.get_simple_collision_count(sm)
    if existing == 0:
        smes.add_simple_collisions(sm, unreal.ScriptCollisionShapeType.BOX)
    cnt = smes.get_simple_collision_count(sm)
    unreal.EditorAssetLibrary.save_asset(mp, False)
    unreal.log(f"COL {mp.split('/')[-1]}: prims now={cnt}")
unreal.log(f"COL total={len(meshes)}")
unreal.log("FIXCOL2 DONE")
