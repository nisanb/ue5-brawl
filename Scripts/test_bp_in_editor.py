"""
Test blueprint creation inside the editor.
"""
import unreal
import os

def test_creation():
    """Test creating a simple blueprint."""
    print("Testing blueprint creation...")

    # Try to create a simple Blueprint from Actor
    parent_class = unreal.load_class(None, "/Script/Engine.Actor")
    if not parent_class:
        print("ERROR: Could not find Actor class")
        return

    print(f"Found class: {parent_class.get_name()}")

    # Try multiple factory methods
    try:
        factory = unreal.BlueprintFactory()
        print(f"Factory type: {type(factory)}")
        if factory is None:
            print("ERROR: BlueprintFactory is None")
            return
    except Exception as e:
        print(f"ERROR creating factory: {e}")
        return

    print(f"Factory: {factory}")

    # Create a test blueprint
    try:
        test_bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            "TestBlueprint",
            "/Game/Test",
            parent_class,
            factory
        )
        if test_bp:
            print(f"Created test blueprint: {test_bp.get_name()}")

            # Save it
            unreal.EditorAssetLibrary.save_asset(
                "/Game/Test/TestBlueprint",
                True, False, False
            )
            print("Saved test blueprint")
        else:
            print("Failed to create test blueprint")
    except Exception as e:
        print(f"ERROR creating blueprint: {e}")

if __name__ == "__main__":
    test_creation()
else:
    # For editor execution, just run the test
    test_creation()