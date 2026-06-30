import unreal


pyra_bp = unreal.EditorAssetLibrary.load_asset("/Game/BrawlArena/Characters/Pyra/BP_PyraCharacter")
cdo = unreal.get_default_object(pyra_bp.generated_class())
prop_names = [p for p in dir(cdo) if "ember" in p.lower() or "fire" in p.lower() or "cast" in p.lower()]
unreal.log("Pyra relevant properties: " + ", ".join(prop_names))

projectile_bp = unreal.EditorAssetLibrary.load_asset("/Game/BrawlArena/GAS/Abilities/BP_EmberBoltProjectile")
if projectile_bp:
    unreal.log(f"Projectile generated class: {projectile_bp.generated_class()}")
    unreal.log(f"Projectile parent class: {projectile_bp.generated_class().get_super_class()}")

native_projectile = unreal.load_class(None, "/Script/BrawlArena.BAProjectile")
unreal.log(f"Native projectile class: {native_projectile}")
