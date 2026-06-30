import json
import unreal

asset_path = "/Game/BrawlArena/GAS/Effects/GE_CooldownEmberBolt"
asset = unreal.EditorAssetLibrary.load_asset(asset_path)
target = asset
if asset and hasattr(asset, "generated_class"):
    try:
        target = unreal.get_default_object(asset.generated_class())
    except Exception:
        target = asset

def value_to_string(value):
    try:
        return str(value)
    except Exception as exc:
        return "<{}>".format(exc)

data = {
    "asset": asset_path,
    "class": target.get_class().get_name() if target else None,
    "properties": {},
}

if target:
    for name in sorted(dir(target)):
        if name.startswith("_"):
            continue
        try:
            value = target.get_editor_property(name)
        except Exception:
            continue
        data["properties"][name] = value_to_string(value)

print(json.dumps(data, indent=2, sort_keys=True))
