import unreal

def create_baattributeset():
    # Create the folder
    folder_path = "/Game/BrawlArena/GAS/Attributes"
    unreal.EditorAssetLibrary.make_directory(folder_path)
    print(f"Created folder: {folder_path}")

    # Get the UAttributeSet class - this is a C++ class, not a blueprint
    # We need to create a Blueprint that inherits from it
    attribute_set_class_path = "/Script/GameplayAbilities.AttributeSet"

    # Use asset registry to find the class
    asset_registry = unreal.AssetRegistryHelpers.get_asset_registry()

    # Search for the class by name
    search_result = asset_registry.find_assets_by_class("AttributeSet", False)
    if search_result:
        print(f"Found {len(search_result)} AttributeSet assets")
        # Try to get the base class
        for asset_info in search_result:
            print(f"  Found: {asset_info.asset_path}")
    else:
        print("No AttributeSet assets found in registry")

    # Try to load the class using load_class
    try:
        attribute_set_class = unreal.AssetToolsHelpers.get_asset_tools().find_asset_data(attribute_set_class_path)
        if attribute_set_class:
            print(f"Found asset data for {attribute_set_class_path}")
            print(f"Asset class: {attribute_set_class.asset_class}")
        else:
            print("Could not find asset data")
    except Exception as e:
        print(f"Error finding asset data: {e}")

    return

if __name__ == "__main__":
    create_baattributeset()