"""
List all assets in the GAS/Attributes folder to verify creation.
"""
import unreal

def list_assets():
    """List all assets in /Game/BrawlArena/GAS/Attributes"""
    print("Listing assets in /Game/BrawlArena/GAS/Attributes...")

    package_path = "/Game/BrawlArena/GAS/Attributes"

    # Get all assets in the package
    assets = unreal.EditorAssetLibrary.list_assets(package_path, True, True)

    if not assets:
        print("No assets found")
        return

    print(f"Found {len(assets)} assets:")
    for asset in assets:
        print(f"  {asset.asset_path}")

if __name__ == "__main__":
    list_assets()