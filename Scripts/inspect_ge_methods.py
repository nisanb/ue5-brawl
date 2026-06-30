import json
import unreal

bp = unreal.EditorAssetLibrary.load_asset("/Game/BrawlArena/GAS/Effects/GE_CooldownEmberBolt")
cdo = unreal.get_default_object(bp.generated_class())
component_class = unreal.load_class(None, "/Script/GameplayAbilities.TargetTagsGameplayEffectComponent")

data = {
    "methods": [name for name in dir(cdo) if "component" in name.lower() or "tag" in name.lower()],
    "target_component_class": str(component_class),
    "tag_class": str(unreal.GameplayTag),
}

print(json.dumps(data, indent=2))
