"""
Test asset creation with different approaches.
"""
import unreal

def test_create_blueprint():
    """Try to create a Blueprint asset."""
    print("=" * 60)
    print("TEST: Creating Blueprint asset")
    print("=" * 60)

    # Try using WidgetBlueprintFactory as a reference (this works)
    print("\n1. Testing WidgetBlueprintFactory...")
    try:
        widget_fac = unreal.WidgetBlueprintFactory()
        print(f"   Created WidgetBlueprintFactory: {widget_fac}")

        # Try to get a widget class
        widget_class = unreal.load_class(None, "/Script/Engine.UserWidget")
        if widget_class:
            print(f"   Loaded UserWidget class: {widget_class}")
            widget_fac.set_editor_property("parent_class", widget_class)

            # Try creating the asset
            bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                "BP_TestWidget", "/Game/Test", unreal.WidgetBlueprint, widget_fac
            )
            if bp:
                print(f"   SUCCESS: Created {bp.get_path_name()}")
                unreal.EditorAssetLibrary.save_asset(bp.get_path_name())
                print(f"   Saved: {bp.get_path_name()}")
            else:
                print(f"   FAILED: create_asset returned None")
        else:
            print(f"   FAILED: Could not load UserWidget class")
    except Exception as e:
        print(f"   EXCEPTION: {type(e).__name__}: {e}")

    # Now try with regular BlueprintFactory
    print("\n2. Testing BlueprintFactory...")
    try:
        bp_fac = unreal.BlueprintFactory()
        print(f"   Created BlueprintFactory: {bp_fac}")

        actor_class = unreal.load_class(None, "/Script/Engine.Actor")
        if actor_class:
            print(f"   Loaded Actor class: {actor_class}")
            bp_fac.set_editor_property("ParentClass", actor_class)

            # Try creating the asset
            print("   Calling create_asset...")
            bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
                "BP_TestActor", "/Game/Test", unreal.Blueprint, bp_fac
            )
            if bp:
                print(f"   SUCCESS: Created {bp.get_path_name()}")
                unreal.EditorAssetLibrary.save_asset(bp.get_path_name())
                print(f"   Saved: {bp.get_path_name()}")
            else:
                print(f"   FAILED: create_asset returned None")
        else:
            print(f"   FAILED: Could not load Actor class")
    except Exception as e:
        print(f"   EXCEPTION: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_create_blueprint()
