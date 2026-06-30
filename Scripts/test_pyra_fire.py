import unreal


MAP_PATH = "/Game/BrawlArena/Maps/Arena_01"
PYRA_CLASS_PATH = "/Game/BrawlArena/Characters/Pyra/BP_PyraCharacter.BP_PyraCharacter_C"


level_editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
level_editor.load_level(MAP_PATH)

actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
pyra_class = unreal.load_class(None, PYRA_CLASS_PATH)
if not pyra_class:
    raise RuntimeError(f"Could not load {PYRA_CLASS_PATH}")

pyra = actor_subsystem.spawn_actor_from_class(pyra_class, unreal.Vector(0, -600, 120), unreal.Rotator(0, 90, 0))
if not pyra:
    raise RuntimeError("Could not spawn BP_PyraCharacter")

projectile = pyra.fire_ember_bolt_for_test()
if not projectile:
    raise RuntimeError("fire_ember_bolt_for_test returned None")

projectile_class = unreal.load_class(None, "/Script/BrawlArena.BAProjectile")
if not projectile_class:
    raise RuntimeError("Could not load native BAProjectile class")

projectiles = [
    actor for actor in actor_subsystem.get_all_level_actors()
    if actor.get_class().is_child_of(projectile_class)
]

unreal.log(f"PYRA_FIRE_TEST projectile={projectile.get_path_name()} count={len(projectiles)}")
if len(projectiles) < 1:
    raise RuntimeError("No BAProjectile actors found after firing")

actor_subsystem.destroy_actor(projectile)
actor_subsystem.destroy_actor(pyra)
unreal.EditorAssetLibrary.save_asset(MAP_PATH, only_if_is_dirty=False)
