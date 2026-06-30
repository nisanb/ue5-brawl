"""
Check if the GAS/Attributes folder exists and what's in it.
"""
import unreal

def check_folder():
    """Check if /Game/BrawlArena/GAS/Attributes exists"""
    package_path = "/Game/BrawlArena/GAS/Attributes"

    print(f"Checking if folder exists: {package_path}")
    folder_exists = unreal.EditorAssetLibrary.does_directory_exist(package_path)
    print(f"Folder exists: {folder_exists}")

    if folder_exists:
        # List all assets in the package
        assets = unreal.EditorAssetLibrary.list_assets(package_path, True, True)
        print(f"Found {len(assets)} assets:")
        for asset in assets:
            print(f"  {asset.asset_path}")
    else:
        print("Folder does not exist")

        # Try to find where GAS folder is
        print("\nChecking /Game/BrawlArena/GAS...")
        gas_exists = unreal.EditorAssetLibrary.does_directory_exist("/Game/BrawlArena/GAS")
        print(f"Gas folder exists: {gas_exists}")

        if gas_exists:
            gas_assets = unreal.EditorAssetLibrary.list_assets("/Game/BrawlArena/GAS", True, True)
            print(f"Found {len(gas_assets)} assets in GAS:")
            for asset in gas_assets:
                print(f"  {asset.asset_path}")

if __name__ == "__main__":
    check_folder()