import unreal


PYRA_PATH = "/Game/BrawlArena/Characters/Pyra/BP_PyraCharacter"
FIRE_ACTION_PATH = "/Game/BrawlArena/Input/IA_Fire"
PROJECTILE_CLASS_PATHS = [
    "/Game/BrawlArena/GAS/Abilities/BP_EmberBoltProjectile_Runtime.BP_EmberBoltProjectile_Runtime_C",
    "/Game/BrawlArena/GAS/Abilities/BP_EmberBoltProjectile.BP_EmberBoltProjectile_C",
    "/Script/BrawlArena.BAProjectile",
]


def set_first_existing(obj, names, value):
    for name in names:
        try:
            obj.set_editor_property(name, value)
            unreal.log(f"Set {name} = {value}")
            return True
        except Exception:
            pass
    unreal.log_warning(f"Could not set any of: {', '.join(names)}")
    return False


pyra_bp = unreal.EditorAssetLibrary.load_asset(PYRA_PATH)
if not pyra_bp:
    raise RuntimeError(f"Could not load {PYRA_PATH}")

fire_action = unreal.EditorAssetLibrary.load_asset(FIRE_ACTION_PATH)
if not fire_action:
    raise RuntimeError(f"Could not load {FIRE_ACTION_PATH}")

projectile_class = None
for class_path in PROJECTILE_CLASS_PATHS:
    projectile_class = unreal.load_class(None, class_path)
    if projectile_class:
        break

if not projectile_class:
    raise RuntimeError("Could not load Ember Bolt projectile class")

cdo = unreal.get_default_object(pyra_bp.generated_class())
set_first_existing(cdo, ["fire_action", "FireAction"], fire_action)
set_first_existing(cdo, ["cast_action", "CastAction"], fire_action)
set_first_existing(cdo, ["ember_bolt_projectile_class", "EmberBoltProjectileClass"], projectile_class)
set_first_existing(cdo, ["ember_bolt_damage", "EmberBoltDamage"], 25.0)
set_first_existing(cdo, ["ember_bolt_cooldown", "EmberBoltCooldown"], 0.5)

unreal.EditorAssetLibrary.save_asset(PYRA_PATH, only_if_is_dirty=False)
unreal.log("Pyra fire wiring complete")
