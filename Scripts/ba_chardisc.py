import unreal
M = "/Game/BrawlArena/Characters/Pyra/Mage"

# 1. confirm equip static meshes
import_dir = f"{M}/StaticMeshes"
assets = unreal.EditorAssetLibrary.list_assets(import_dir, recursive=False, include_folder=False)
unreal.log(f"CD StaticMeshes: {[a.split('/')[-1].split('.')[0] for a in assets]}")

# 2. spellcast / attack anims
sk_dir = f"{M}/SkeletalMeshes"
anims = [a.split('/')[-1].split('.')[0] for a in unreal.EditorAssetLibrary.list_assets(sk_dir, recursive=False, include_folder=False)
         if unreal.EditorAssetLibrary.find_asset_data(a).asset_class_path.asset_name == "AnimSequence"]
casts = [a for a in anims if "Spell" in a or "Throw" in a or "Attack" in a]
unreal.log(f"CD cast/attack anims: {casts}")

# 3. skeleton bones + sockets
body = unreal.load_asset(f"{sk_dir}/Mage_Body")
smc = unreal.new_object(unreal.SkeletalMeshComponent)
smc.set_skeletal_mesh_asset(body)
try:
    nb = smc.get_num_bones()
    bones = [str(smc.get_bone_name(i)) for i in range(nb)]
    hand = [b for b in bones if "hand" in b.lower() or "wrist" in b.lower() or "head" in b.lower() or "spine" in b.lower() or "neck" in b.lower()]
    unreal.log(f"CD num_bones={nb} key bones={hand}")
    unreal.log(f"CD all bones={bones}")
except Exception as e:
    unreal.log_warning(f"CD bones err: {e}")
try:
    unreal.log(f"CD sockets={[str(s) for s in smc.get_all_socket_names()]}")
except Exception as e:
    unreal.log_warning(f"CD sockets err: {e}")
unreal.log("CD DONE")
