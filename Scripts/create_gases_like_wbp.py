"""
Create GAS blueprints following the WBP_HealthBar pattern that worked.
"""
import unreal

def make_asset(name, pkg, asset_class, factory):
    """Create an asset, saving it if it exists."""
    full = f"{pkg}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(full):
        print(f"Already exists: {full}")
        return unreal.load_asset(full)

    asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, pkg, asset_class, factory)
    if asset:
        print(f"Created: {full}")
        # Save the asset
        unreal.EditorAssetLibrary.save_asset(full, True, False, False)
        print(f"Saved: {full}")
    else:
        print(f"Failed to create: {full}")
    return asset

def main():
    # Create BAAttributeSet
    print("Creating BAAttributeSet...")
    folder_path = "/Game/BrawlArena/GAS/Attributes"

    # Load the parent class
    parent_class = unreal.load_class(None, "/Script/GameplayAbilities.AttributeSet")
    if parent_class:
        print(f"Found class: {parent_class.get_name()}")

        # Create the blueprint
        bp = make_asset("BAAttributeSet", folder_path, parent_class, unreal.BlueprintFactory())
        if bp:
            print("BAAttributeSet created successfully")

    # Create BAASC
    print("\nCreating BAASC...")
    parent_class = unreal.load_class(None, "/Script/GameplayAbilities.AbilitySystemComponent")
    if parent_class:
        print(f"Found class: {parent_class.get_name()}")

        # Create the blueprint
        bp = make_asset("BAASC", folder_path, parent_class, unreal.BlueprintFactory())
        if bp:
            print("BAASC created successfully")

    print("\nDone!")

if __name__ == "__main__":
    main()