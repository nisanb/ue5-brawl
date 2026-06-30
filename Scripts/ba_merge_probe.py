import unreal
at = unreal.AssetToolsHelpers.get_asset_tools()
base = "/Game/BrawlArena/Characters/Pyra/Mage/SkeletalMeshes"
parts = ["Mage_Body", "Mage_Head", "Mage_ArmLeft", "Mage_ArmRight", "Mage_LegLeft", "Mage_LegRight"]
meshes = [unreal.load_asset(f"{base}/{n}.{n}") for n in parts]
skel = meshes[0].skeleton
params = unreal.SkeletalMeshMergeParams()
params.set_editor_property("meshes_to_merge", meshes)
params.set_editor_property("skeleton", skel)
params.set_editor_property("skeleton_before", True)
merged = unreal.SkeletalMergingLibrary.merge_meshes(params)
unreal.log(f"MERGE transient path={merged.get_path_name() if merged else None}")

dst_dir = "/Game/BrawlArena/Characters/Pyra"
dst = f"{dst_dir}/SK_Mage"
if unreal.EditorAssetLibrary.does_asset_exist(dst):
    unreal.EditorAssetLibrary.delete_asset(dst)

# Method A: AssetTools.duplicate_asset(name, path, source_object) — works for transient sources
saved = None
try:
    saved = at.duplicate_asset("SK_Mage", dst_dir, merged)
    unreal.log(f"MERGE AssetTools.duplicate_asset -> {saved}")
except Exception as e:
    unreal.log_warning(f"MERGE duplicate_asset(obj) failed: {e}")

# Method B fallback: rename the transient object into the package
if not saved:
    try:
        ok = unreal.EditorAssetLibrary.rename_loaded_asset(merged, dst)
        unreal.log(f"MERGE rename_loaded_asset -> {ok}")
        if ok:
            saved = unreal.load_asset(dst)
    except Exception as e:
        unreal.log_warning(f"MERGE rename_loaded_asset failed: {e}")

if saved:
    unreal.EditorAssetLibrary.save_asset(dst, only_if_is_dirty=False)
    m = unreal.load_asset(dst)
    unreal.log(f"MERGE SAVED ok: {dst} exists={unreal.EditorAssetLibrary.does_asset_exist(dst)} skel={m.skeleton.get_name()}")
else:
    unreal.log_warning("MERGE could not persist merged mesh")
unreal.log("MERGE DONE")
