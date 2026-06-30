"""
Test: create an Actor-based Blueprint from inside the editor.
Pushed via ba_remote_run.py.
"""
import unreal
import os
import time

def ok(msg):
    print(f"OK: {msg}")

def warn(msg):
    print(f"WARN: {msg}")

def die(msg):
    print(f"FAIL: {msg}")
    return False

def test_creation():
    """Create an Actor-based Blueprint using BlueprintFactory."""

    # 1. Load the parent class
    parent_class_path = "/Script/Engine.Actor"
    parent_class = unreal.load_class(None, parent_class_path)
    if not parent_class:
        return die(f"Could not find parent class: {parent_class_path}")

    ok(f"Loaded parent class: {parent_class}")

    # 2. Create the factory
    factory = unreal.BlueprintFactory()
    if factory is None:
        return die("BlueprintFactory is None")

    ok(f"Created factory: {factory}")

    # 3. Set parent class on the factory
    factory.set_editor_property("ParentClass", parent_class)

    ok(f"Set parent class on factory")

    # 4. Create the asset
    pkg = "/Game/Test"
    name = "BP_TestActor"
    full_path = f"{pkg}/{name}"

    ok(f"Attempting to create asset at: {full_path}")

    # Check if it already exists
    if unreal.EditorAssetLibrary.does_asset_exist(full_path):
        warn(f"Asset already exists: {full_path}")
        return unreal.load_asset(full_path)

    # This is the critical call - it returns None in the previous test
    bp_asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name=name,
        package_path=pkg,
        asset_class=unreal.Blueprint,
        factory=factory
    )

    if bp_asset is None:
        return die("create_asset() returned None!")

    ok(f"Successfully created: {full_path}")

    # 5. Save it
    unreal.EditorAssetLibrary.save_asset(full_path)
    ok(f"Saved: {full_path}")

    # 6. Return the asset
    return bp_asset

# Run the test
if __name__ == "__main__":
    print("=" * 60)
    print("TEST: Creating Actor Blueprint via BlueprintFactory")
    print("=" * 60)

    result = test_creation()

    if result:
        print("=" * 60)
        print("SUCCESS!")
        print(f"Created: {result.get_path_name()}")
        print("=" * 60)
    else:
        print("=" * 60)
        print("FAILED - see above")
        print("=" * 60)
