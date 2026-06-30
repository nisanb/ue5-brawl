"""
Create and save BAAttributeSet and BAASC blueprints.
"""
import unreal

def create_and_save_blueprint(asset_name, class_path, folder_path):
    """Create a blueprint and save it."""
    print(f"Creating {asset_name}...")

    # Load the parent class
    parent_class = unreal.load_class(None, class_path)
    if not parent_class:
        print(f"ERROR: Could not find class {class_path}")
        return None

    print(f"Found class: {parent_class.get_name()}")

    # Create the folder if it doesn't exist
    if not unreal.EditorAssetLibrary.does_directory_exist(folder_path):
        unreal.EditorAssetLibrary.make_directory(folder_path)
        print(f"Created folder: {folder_path}")

    # Create the blueprint
    blueprint = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name,
        folder_path,
        parent_class,
        unreal.BlueprintFactory()
    )

    if not blueprint:
        print(f"ERROR: Failed to create blueprint {asset_name}")
        return None

    print(f"Created blueprint: {asset_name}")

    # Save the blueprint
    asset_path = f"{folder_path}/{asset_name}"
    unreal.EditorAssetLibrary.save_asset(asset_path, True, False, False)
    print(f"Saved blueprint to: {asset_path}")

    return blueprint

def main():
    # Create BAAttributeSet
    ba_attr_set = create_and_save_blueprint(
        "BAAttributeSet",
        "/Script/GameplayAbilities.AttributeSet",
        "/Game/BrawlArena/GAS/Attributes"
    )

    # Create BAASC
    ba_asc = create_and_save_blueprint(
        "BAASC",
        "/Script/GameplayAbilities.AbilitySystemComponent",
        "/Game/BrawlArena/GAS/Attributes"
    )

    print("\nDone!")

if __name__ == "__main__":
    main()