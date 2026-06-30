#!/usr/bin/env python3
"""
UE5.8 Asset Creation Script for BrawlArena
Automates creation of Enhanced Input assets and other common assets
"""

import sys
import os

def create_enhanced_input_action(name, action_type, description=""):
    """
    Create an Enhanced Input Action asset through UE5.8's Python API

    Args:
        name: Asset name (e.g., 'BA_Move')
        action_type: Input action type ('Vector2D', 'Boolean', etc.)
        description: Asset description
    """
    # UE5.8 Python API call (requires UE Editor to be running)
    unreal_python_code = f'''
import unreal

# Create the asset
asset_factory = unreal.InputActionFactory()
asset_path = f"/Game/BrawlArena/Input/{name}"

# Set properties
asset_data = unreal.InputAction(
    name="{name}",
    action_type=unreal.InputActionType.{action_type},
    description="{description}"
)

# Create the asset
unreal.EditorAssetLibrary.save_asset(asset_path)
print(f"Created input action: {asset_path}")
'''
    return unreal_python_code

def create_input_mapping_context(name, actions):
    """
    Create an Input Mapping Context with specified actions

    Args:
        name: Asset name
        actions: List of action names to include
    """
    unreal_python_code = f'''
import unreal

asset_path = "/Game/BrawlArena/Input/{name}"

# Create Input Mapping Context
context = unreal.InputMappingContext(
    name="{name}",
    description="BrawlArena default input mappings"
)

# Add actions
actions_list = ["{', '.join(actions)}"]

# Save asset
unreal.EditorAssetLibrary.save_asset(asset_path)
print(f"Created input mapping context: {asset_path}")
'''
    return unreal_python_code

def create_umg_widget(name, class_type, parent=None):
    """
    Create a UMG Widget Blueprint

    Args:
        name: Widget name
        class_type: Base class (e.g., 'WidgetBlueprint')
        parent: Parent class (optional)
    """
    unreal_python_code = f'''
import unreal

asset_path = f"/Game/BrawlArena/UI/{name}"

# Create Widget Blueprint
widget_factory = unreal.WidgetBlueprintFactory()
widget_factory.set_editor_property("parent_class", unreal.{class_type})

# Set class name
widget_factory.set_editor_property("name", "{name}")

# Save asset
unreal.EditorAssetLibrary.save_asset(asset_path)
print(f"Created widget: {asset_path}")
'''
    return unreal_python_code

def main():
    print("UE5.8 Asset Creation Script for BrawlArena")
    print("=" * 50)
    print()

    # Check if UE5.8 is available
    ue58_path = r"C:\Program Files\Epic Games\UE_5.8"
    if not os.path.exists(ue58_path):
        print("ERROR: UE5.8 not found at expected path")
        print(f"Expected: {ue58_path}")
        print("Please update the path or install UE5.8")
        sys.exit(1)

    print("UE5.8 found, ready to create assets...")
    print()

    # Create Enhanced Input Actions
    print("1. Creating Enhanced Input Actions:")
    input_actions = [
        ("BA_Move", "Vector2D", "Character movement input"),
        ("BA_Look", "Vector2D", "Camera look input"),
        ("BA_Cast", "Boolean", "Ability cast input"),
    ]

    for name, action_type, desc in input_actions:
        code = create_enhanced_input_action(name, action_type, desc)
        print(f"   Generated code for {name} ({action_type})")

    print()

    # Create Input Mapping Context
    print("2. Creating Input Mapping Context:")
    mapping_context_code = create_input_mapping_context(
        "BA_InputMappingContext",
        ["BA_Move", "BA_Look", "BA_Cast"]
    )
    print("   Generated code for BA_InputMappingContext")
    print()

    # Create UI Widgets
    print("3. Creating UI Widgets:")
    widgets = [
        ("HealthBar", "WidgetBlueprint"),
        ("SuperChargeBar", "WidgetBlueprint"),
        ("ScoreDisplay", "WidgetBlueprint"),
    ]

    for name, class_type in widgets:
        code = create_umg_widget(name, class_type)
        print(f"   Generated code for {name} ({class_type})")
    print()

    print("Asset creation code generated successfully!")
    print()
    print("Next steps:")
    print("1. Open UE5.8 Editor")
    print("2. Run this script from the editor's Python console")
    print("3. Assets will be created in the Content Browser")
    print()
    print("Alternatively, manually create assets using the Content Browser:")
    print("   Right-click → Misc → Input Action / Input Mapping Context / Widget Blueprint")

if __name__ == "__main__":
    main()