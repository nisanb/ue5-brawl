#!/usr/bin/env python3
"""
Create Enhanced Input Action assets for BrawlArena.
Run this script inside the UE5.8 Editor Python Console.
"""

import unreal


def create_input_action(name, display_name, description=""):
    """
    Create an Enhanced Input Action asset using UE5.8 Python API.

    Args:
        name: Asset name (e.g., 'BA_Move')
        display_name: Display name shown in editor
        description: Description shown in editor
    """
    asset_path = f"/Game/BrawlArena/Input/{name}"

    # Check if asset already exists
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        print(f"  {name} already exists, skipping...")
        return unreal.EditorAssetLibrary.load_asset(name)

    # Create the asset
    asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name=name,
        asset_path="/Game/BrawlArena/Input",
        asset_class=unreal.InputAction,
        factory=unreal.InputActionFactory()
    )

    if not asset:
        print(f"  Failed to create {name}")
        return None

    # Set properties
    asset.display_name = display_name
    asset.description = description

    # Save the asset
    unreal.EditorAssetLibrary.save_asset(asset_path)
    print(f"  Created {name}")

    return asset


def main():
    print("Creating Enhanced Input Action assets for BrawlArena...")
    print()

    # Create BA_Move (Vector2D)
    move_action = create_input_action(
        "BA_Move",
        "Move",
        "Primary movement input - Vector2D"
    )

    # Create BA_Look (Vector2D)
    look_action = create_input_action(
        "BA_Look",
        "Look",
        "Camera look input - Vector2D"
    )

    # Create BA_Cast (Boolean)
    cast_action = create_input_action(
        "BA_Cast",
        "Cast",
        "Ability cast input - Boolean"
    )

    print("\nDone! Assets created:")
    print("  /Game/BrawlArena/Input/BA_Move")
    print("  /Game/BrawlArena/Input/BA_Look")
    print("  /Game/BrawlArena/Input/BA_Cast")
    print("\nNext: Create Input Mapping Context with these actions.")


if __name__ == "__main__":
    main()