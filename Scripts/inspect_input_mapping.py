import unreal


imc = unreal.EditorAssetLibrary.load_asset("/Game/BrawlArena/Input/IMC_Default")
if not imc:
    raise RuntimeError("Could not load IMC_Default")

for prop in dir(imc):
    if "mapping" in prop.lower() or prop.lower() in ("mappings",):
        try:
            unreal.log(f"{prop}: {imc.get_editor_property(prop)}")
        except Exception:
            pass
