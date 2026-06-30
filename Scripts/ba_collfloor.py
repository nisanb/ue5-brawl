import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
if les.is_in_play_in_editor():
    les.editor_request_end_play()
les.load_level("/Game/BrawlArena/Maps/Arena_01")
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

for a in eas.get_all_level_actors():
    if a.get_actor_label() == "Floor_Collision":
        eas.destroy_actor(a)

cube = unreal.load_asset("/Engine/BasicShapes/Cube")
unreal.log(f"COLLFLOOR cube asset = {cube}")
actor = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, -158), unreal.Rotator(0, 0, 0))
smc = actor.get_component_by_class(unreal.StaticMeshComponent)
smc.set_mobility(unreal.ComponentMobility.MOVABLE)
smc.set_static_mesh(cube)
actor.set_actor_scale3d(unreal.Vector(50.0, 50.0, 1.0))
smc.set_collision_profile_name("BlockAll")
smc.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
actor.set_actor_hidden_in_game(True)
actor.set_actor_label("Floor_Collision")
les.save_current_level()
unreal.log(f"COLLFLOOR placed at {actor.get_actor_location()} scale {actor.get_actor_scale3d()} (top_z=-108)")
unreal.log("COLLFLOOR DONE")
