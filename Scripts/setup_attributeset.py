"""
Setup BAAttributeSet blueprint with initial attribute values.
"""
import unreal

def setup_attribute_set():
    """Setup BAAttributeSet with Health, MaxHealth, SuperCharge, and Damage attributes."""
    print("Setting up BAAttributeSet...")

    # Load the BAAttributeSet blueprint
    ba_attribute_set = unreal.load_asset("/Game/BrawlArena/GAS/Attributes/BAAttributeSet")
    if not ba_attribute_set:
        print("ERROR: Could not find BAAttributeSet blueprint")
        return False

    # Get the generated class
    generated_class = ba_attribute_set.get_editor_property("GeneratedClass")
    if not generated_class:
        print("ERROR: Could not find GeneratedClass")
        return False

    # Get the default object
    default_object = unreal.get_default_object(generated_class)
    if not default_object:
        print("ERROR: Could not find default object")
        return False

    # Set attribute values
    print("Setting attribute values...")
    unreal.PropertyEditorLibrary.set_property_value(default_object, "Health", 1000.0)
    unreal.PropertyEditorLibrary.set_property_value(default_object, "MaxHealth", 1000.0)
    unreal.PropertyEditorLibrary.set_property_value(default_object, "SuperCharge", 0.0)
    unreal.PropertyEditorLibrary.set_property_value(default_object, "Damage", 0.0)

    print("Attribute values set successfully")

    # Save the asset
    unreal.EditorAssetLibrary.save_asset(ba_attribute_set.get_path_name(), True, False, False)
    print("BAAttributeSet saved")

    return True

def main():
    success = setup_attribute_set()
    if success:
        print("\nBAAttributeSet setup complete!")
    else:
        print("\nERROR: BAAttributeSet setup failed")

if __name__ == "__main__":
    main()