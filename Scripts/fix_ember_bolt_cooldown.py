import unreal


ABILITY_PATH = "/Game/BrawlArena/GAS/Abilities/BP_GA_EmberBolt"
COOLDOWN_CLASS_PATH = "/Script/BrawlArena.BAEmberBoltCooldownEffect"


ability = unreal.EditorAssetLibrary.load_asset(ABILITY_PATH)
if not ability:
    raise RuntimeError(f"Could not load {ABILITY_PATH}")

cooldown_class = unreal.load_class(None, COOLDOWN_CLASS_PATH)
if not cooldown_class:
    raise RuntimeError(f"Could not load {COOLDOWN_CLASS_PATH}")

cdo = unreal.get_default_object(ability.generated_class())
cdo.set_editor_property("cooldown_gameplay_effect_class", cooldown_class)

if not unreal.EditorAssetLibrary.save_asset(ABILITY_PATH, only_if_is_dirty=False):
    raise RuntimeError(f"Could not save {ABILITY_PATH}")

unreal.log(f"Set {ABILITY_PATH} cooldown_gameplay_effect_class to {COOLDOWN_CLASS_PATH}")
