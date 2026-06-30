"""Test WidgetBlueprintFactory for asset creation."""
import unreal
import traceback

def test_widget_blueprint():
    print("Testing WidgetBlueprintFactory...")
    try:
        # Create WidgetBlueprintFactory
        factory = unreal.WidgetBlueprintFactory()

        # Set parent class to UserWidget
        parent_class = unreal.load_class(None, "/Script/Engine.UserWidget")
        factory.set_editor_property("parent_class", parent_class)

        print("WidgetBlueprintFactory created with parent_class:", parent_class)

        # Create the Blueprint asset
        bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            name="BP_TestWidget",
            package_path="/Game/Test",
            asset_class=unreal.WidgetBlueprint,
            factory=factory
        )

        if bp:
            print("SUCCESS: Widget Blueprint created:", bp)
            return True
        else:
            print("FAILED: create_asset returned None")
            return False

    except Exception as e:
        print(f"ERROR: {e}")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    result = test_widget_blueprint()
    print(f"Result: {'PASS' if result else 'FAIL'}")
