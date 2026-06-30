#!/usr/bin/env python3
"""
Create Input Mapping Context for BrawlArena.
Run this script inside the UE5.8 Editor Python Console.
"""

import unreal


def create_input_mapping_context(name, display_name, description=""):
    """
    Create an Enhanced Input Mapping Context asset using UE5.8 Python API.

    Args:
        name: Asset name (e.g., 'BA_InputMappingContext')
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
        asset_class=unreal.InputMappingContext,
        factory=unreal.InputMappingContextFactory()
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
    print("Creating Input Mapping Context for BrawlArena...")
    print()

    # Create the mapping context
    mapping_context = create_input_mapping_context(
        "BA_InputMappingContext",
        "BrawlArena Input",
        "Default input mapping context for BrawlArena"
    )

    print("\nDone! Input Mapping Context created:")
    print("  /Game/BrawlArena/Input/BA_InputMappingContext")
    print("\nNext: Add input actions to the mapping context and configure BP_PyraCharacter.")


if __name__ == "__main__":
    main()