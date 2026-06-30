"""Test copying an existing Blueprint asset."""
import unreal

def test_copy_blueprint():
    print("Testing Blueprint copy approach...")
    try:
        # Copy an existing Blueprint
        source_path = "/Game/Blueprints/BAProjectile"
        dest_path = "/Game/Test/BP_TestCopy"

        result = unreal.EditorAssetLibrary.copy_asset(
            source_path,
            dest_path,
            copy_option=unreal.AssetCopyOption.COPY_ASSET_NO_OPTIONS
        )

        if result:
            print("SUCCESS: Blueprint copied to:", dest_path)
            # Rename the new asset
            unreal.EditorAssetLibrary.rename_asset(
                dest_path + "_1",
                dest_path
            )
            print("Renamed to:", dest_path)
            return True
        else:
            print("FAILED: copy_asset returned False")
            return False

    except Exception as e:
        print(f"ERROR: {e}")
        return False

if __name__ == "__main__":
    result = test_copy_blueprint()
    print(f"Result: {'PASS' if result else 'FAIL'}")
