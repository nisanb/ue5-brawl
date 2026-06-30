# Enhanced Input Setup Guide for BrawlArena

## Overview
This guide explains how to set up Enhanced Input for the Pyra character in BrawlArena using UE5.8.

## Required Input Actions

### 1. Move Action
- **Type**: Vector2D
- **Name**: BA_Move
- **Purpose**: Character movement (WASD or left stick)
- **Default Bindings**:
  - Keyboard: WASD
  - Gamepad: Left Stick

### 2. Look Action
- **Type**: Vector2D
- **Name**: BA_Look
- **Purpose**: Camera rotation (Right mouse or right stick)
- **Default Bindings**:
  - Mouse: Right Mouse
  - Gamepad: Right Stick

### 3. Cast Action
- **Type**: Boolean
- **Name**: BA_Cast
- **Purpose**: Ability activation (Left mouse or face button)
- **Default Bindings**:
  - Mouse: Left Mouse
  - Gamepad: Face Button 1 (Cross/ABC)

## Setup Steps

### Step 1: Create Input Actions in UE Editor

1. Open UE5.8 Editor
2. Navigate to **BrawlArena/Content/BrawlArena/Input/** folder
3. Right-click → **Miscellaneous** → **Input Action**
4. Create three assets:
   - `BA_Move` (Vector2D)
   - `BA_Look` (Vector2D)
   - `BA_Cast` (Boolean)

### Step 2: Create Input Mapping Context

1. Right-click in Content Browser → **Miscellaneous** → **Input Mapping Context**
2. Name it: `BA_InputMappingContext`
3. Open the asset and add:
   - **BA_Move** action
   - **BA_Look** action
   - **BA_Cast** action
4. Default mappings will auto-configure for keyboard/mouse and gamepad

### Step 3: Configure BP_PyraCharacter

1. Open **BP_PyraCharacter** Blueprint
2. In the **Defaults** tab, locate the **BA|Input** section
3. Assign the Input Actions:
   - **Move Action**: `BA_Move`
   - **Look Action**: `BA_Look`
   - **Cast Action**: `BA_Cast`
4. Assign the Input Mapping Context:
   - **Default Mapping Context**: `BA_InputMappingContext`

### Step 4: Test Input

1. Enter Play mode
2. Character should move with WASD
3. Camera should rotate with mouse
4. Cast action will be wired to abilities in M1 implementation

## Notes

- Enhanced Input is required for UE5.8 project
- The Input Mapping Context must be assigned to the character for input to work
- Input actions are reusable across different characters
- Default mappings work for both keyboard/mouse and gamepad

## Troubleshooting

- **No input response**: Verify Input Mapping Context is assigned in BP_PyraCharacter
- **Wrong input type**: Ensure Input Action type matches the expected type (Vector2D vs Boolean)
- **Bindings not working**: Check default mappings in Input Mapping Context asset