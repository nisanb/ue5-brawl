import unreal

def create_folder(path):
    """Create a folder in the content browser."""
    unreal.EditorAssetLibrary.make_directory(path)
    print(f"Created folder: {path}")

def create_blueprint(parent_class, asset_path):
    """Create a new Blueprint asset."""
    # Try to load the parent class using load_asset
    try:
        parent_class_asset = unreal.EditorAssetLibrary.load_asset(parent_class)
        if not parent_class_asset:
            print(f"Error: Could not load parent class {parent_class}")
            return None
    except Exception as e:
        print(f"Error loading parent class {parent_class}: {e}")
        return None

    # Create the Blueprint
    try:
        asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
        blueprint = asset_tools.create_asset(
            asset_name=asset_path.split("/")[-1],
            asset_path="/".join(asset_path.split("/")[:-1]),
            asset_class=parent_class_asset.asset_class,
            factory=unreal.BlueprintFactory()
        )
        print(f"Created Blueprint: {asset_path}")
        return blueprint
    except Exception as e:
        print(f"Error creating Blueprint {asset_path}: {e}")
        return None

def create_data_asset(parent_class, asset_path):
    """Create a new Data Asset."""
    # Try to load the parent class using load_asset
    try:
        parent_class_asset = unreal.EditorAssetLibrary.load_asset(parent_class)
        if not parent_class_asset:
            print(f"Error: Could not load parent class {parent_class}")
            return None
    except Exception as e:
        print(f"Error loading parent class {parent_class}: {e}")
        return None

    # Create the Data Asset
    try:
        asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
        data_asset = asset_tools.create_asset(
            asset_name=asset_path.split("/")[-1],
            asset_path="/".join(asset_path.split("/")[:-1]),
            asset_class=parent_class_asset.asset_class,
            factory=unreal.DataAssetFactory()
        )
        print(f"Created Data Asset: {asset_path}")
        return data_asset
    except Exception as e:
        print(f"Error creating Data Asset {asset_path}: {e}")
        return None

def setup_attribute_set(blueprint):
    """Setup the BAAttributeSet with Health, MaxHealth, SuperCharge, and Damage attributes."""
    # Get the default object
    default_object = blueprint.get_editor_property("GeneratedClass")

    # Add attributes
    unreal.PropertyEditorLibrary.set_property_value(default_object, "Health", 1000.0)
    unreal.PropertyEditorLibrary.set_property_value(default_object, "MaxHealth", 1000.0)
    unreal.PropertyEditorLibrary.set_property_value(default_object, "SuperCharge", 0.0)
    unreal.PropertyEditorLibrary.set_property_value(default_object, "MaxSuperCharge", 100.0)
    unreal.PropertyEditorLibrary.set_property_value(default_object, "Damage", 0.0)

    print("Setup attribute set properties")

def setup_perks_data(data_asset):
    """Setup the BAPerksData with initial perks."""
    # Get the default object
    default_object = data_asset.get_editor_property("DefaultObject")

    # Add initial perks
    perks = ["Brawl", "Charge", "Stun"]
    unreal.PropertyEditorLibrary.set_property_value(default_object, "InitialPerks", perks)

    print("Setup perks data")

def setup_melee_component(blueprint):
    """Setup the BAMeleeComponent with basic melee settings."""
    # Get the default object
    default_object = blueprint.get_editor_property("GeneratedClass")

    # Add properties
    unreal.PropertyEditorLibrary.set_property_value(default_object, "Damage", 10.0)
    unreal.PropertyEditorLibrary.set_property_value(default_object, "AttackRange", 200.0)
    unreal.PropertyEditorLibrary.set_property_value(default_object, "AttackSpeed", 1.0)
    unreal.PropertyEditorLibrary.set_property_value(default_object, "HitEffectEnabled", True)

    print("Setup melee component properties")

def main():
    # Create folders
    create_folder("/Game/BrawlArena/GAS/Attributes")
    create_folder("/Game/BrawlArena/GAS/Components")
    create_folder("/Game/BrawlArena/GAS/Abilities")
    create_folder("/Game/BrawlArena/GAS/Effects")
    create_folder("/Game/BrawlArena/GAS/Perks")

    # Create BAAttributeSet Blueprint
    print("\nCreating BAAttributeSet Blueprint...")
    ba_attribute_set = create_blueprint(
        "/Script/GameplayAbilities.AttributeSet",
        "/Game/BrawlArena/GAS/Attributes/BAAttributeSet"
    )
    if ba_attribute_set:
        setup_attribute_set(ba_attribute_set)

    # Create BAPerksData Data Asset
    print("\nCreating BAPerksData Data Asset...")
    ba_perks_data = create_data_asset(
        "/Script/Engine.DataAsset",
        "/Game/BrawlArena/GAS/Perks/BAPerksData"
    )
    if ba_perks_data:
        setup_perks_data(ba_perks_data)

    # Create BAMeleeComponent Blueprint
    print("\nCreating BAMeleeComponent Blueprint...")
    ba_melee_component = create_blueprint(
        "/Script/Engine.ActorComponent",
        "/Game/BrawlArena/GAS/Components/BAMeleeComponent"
    )
    if ba_melee_component:
        setup_melee_component(ba_melee_component)

    print("\nM2 asset creation complete!")

if __name__ == "__main__":
    main()