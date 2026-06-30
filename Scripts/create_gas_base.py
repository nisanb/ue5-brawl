"""
Create the GAS base assets: BAAttributeSet and BAASC Blueprints.
These are the infrastructure classes that all character Blueprints will inherit from.
"""
import unreal

def create_ba_attribute_set():
    """Create BAAttributeSet Blueprint that inherits from UAttributeSet."""
    print("Creating BAAttributeSet...")

    # Create the folder
    folder_path = "/Game/BrawlArena/GAS/Attributes"
    unreal.EditorAssetLibrary.make_directory(folder_path)
    print(f"Created folder: {folder_path}")

    # Get the UAttributeSet class
    attribute_set_class_path = "/Script/GameplayAbilities.AttributeSet"

    # Load the class using unreal.load_class
    attribute_set_class = unreal.load_class(None, attribute_set_class_path)
    if not attribute_set_class:
        print("ERROR: Could not find UAttributeSet class")
        return None

    print(f"Found class: {attribute_set_class.get_name()}")

    # Create the Blueprint
    blueprint = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "BAAttributeSet",
        folder_path,
        attribute_set_class,
        unreal.BlueprintFactory()
    )

    print(f"Created BAAttributeSet Blueprint: {attribute_set_class_path}")
    return blueprint

def setup_attribute_set(blueprint):
    """Setup the BAAttributeSet with Health, MaxHealth, SuperCharge, and Damage attributes."""
    print("Setting up BAAttributeSet properties...")

    # Get the default object
    default_object = blueprint.get_editor_property("GeneratedClass")

    # Add attributes
    unreal.PropertyEditorLibrary.set_property_value(default_object, "Health", 1000.0)
    unreal.PropertyEditorLibrary.set_property_value(default_object, "MaxHealth", 1000.0)
    unreal.PropertyEditorLibrary.set_property_value(default_object, "SuperCharge", 0.0)
    unreal.PropertyEditorLibrary.set_property_value(default_object, "Damage", 0.0)

    print("Setup attribute set properties")
    return True

def create_ba_asc():
    """Create BAASC Blueprint that inherits from UAbilitySystemComponent."""
    print("\nCreating BAASC...")

    # Create the folder
    folder_path = "/Game/BrawlArena/GAS/Attributes"
    unreal.EditorAssetLibrary.make_directory(folder_path)

    # Get the UAbilitySystemComponent class
    asc_class_path = "/Script/GameplayAbilities.AbilitySystemComponent"

    # Load the class using unreal.load_class
    asc_class = unreal.load_class(None, asc_class_path)
    if not asc_class:
        print("ERROR: Could not find UAbilitySystemComponent class")
        return None

    print(f"Found class: {asc_class.get_name()}")

    # Create the Blueprint
    blueprint = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "BAASC",
        folder_path,
        asc_class,
        unreal.BlueprintFactory()
    )

    print(f"Created BAASC Blueprint: {asc_class_path}")
    return blueprint

def compile_blueprints():
    """Compile all blueprints in the project."""
    print("\nCompiling blueprints...")
    # Note: compile_blueprint requires individual blueprint references
    # For now, we'll skip automatic compilation and let the user compile manually
    print("Blueprint compilation skipped (manual compilation recommended)")

def main():
    # Create BAAttributeSet
    ba_attribute_set = create_ba_attribute_set()
    if ba_attribute_set:
        success = setup_attribute_set(ba_attribute_set)
        if success:
            print("BAAttributeSet created successfully")

    # Create BAASC
    ba_asc = create_ba_asc()
    if ba_asc:
        print("BAASC created successfully")

    # Compile all blueprints
    compile_blueprints()

    print("\nGAS base assets created!")

if __name__ == "__main__":
    main()