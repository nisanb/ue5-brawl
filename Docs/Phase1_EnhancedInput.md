# Phase 1: Enhanced Input Setup

**Estimated Time**: 1-2 hours
**Status**: Ready to implement

## Overview

This phase sets up the Enhanced Input System for BrawlArena. Enhanced Input is UE5's modern input handling system that provides:
- Consistent input handling across platforms
- Input action abstraction
- Input mapping contexts
- Event-driven input processing

## Prerequisites

- UE5.8 Editor open
- BrawlArena project loaded
- C++ foundation classes compiled (BACharacter, BAASC, etc.)

## Step 1: Create Input Action Assets

### Using Python Script (Automated)

**Option A**: Run the automation script

1. Open UE5.8 Editor
2. Window → Python Console
3. Open `Scripts/create_input_actions.py`
4. Click "Run Script" or press Ctrl+Enter

**Option B**: Manual creation in Editor

1. Right-click in Content Browser → Enhanced Input → Input Action
2. Name: `BA_Move`
   - Display Name: "Move"
   - Description: "Primary movement input - Vector2D"
3. Right-click → Enhanced Input → Input Action
4. Name: `BA_Look`
   - Display Name: "Look"
   - Description: "Camera look input - Vector2D"
5. Right-click → Enhanced Input → Input Action
6. Name: `BA_Cast`
   - Display Name: "Cast"
   - Description: "Ability cast input - Boolean"

### Verify Assets

- Navigate to `Content/BrawlArena/Input/`
- Should see:
  - `BA_Move.uasset`
  - `BA_Look.uasset`
  - `BA_Cast.uasset`

---

## Step 2: Create Input Mapping Context

### Using Python Script (Automated)

1. Open UE5.8 Editor
2. Window → Python Console
3. Open `Scripts/create_input_mapping_context.py`
4. Click "Run Script"

### Manual Creation in Editor

1. Right-click in Content Browser → Enhanced Input → Input Mapping Context
2. Name: `BA_InputMappingContext`
3. Display Name: "BrawlArena Input"
4. Open the asset
5. In Details panel:
   - Click "Add" under Default Mappings
   - Select `BA_Move` action
   - Click "Add" again
   - Select `BA_Look` action
   - Click "Add" again
   - Select `BA_Cast` action
6. Save asset (Ctrl+S)

---

## Step 3: Configure BP_PyraCharacter

1. In Content Browser, find `BP_PyraCharacter`
2. Open Blueprint editor
3. In Details panel (top-left):
   - Search for "Default Mapping Context"
   - Set to: `BA_InputMappingContext`
4. Search for "Move Action"
   - Set to: `BA_Move`
5. Search for "Look Action"
   - Set to: `BA_Look`
6. Search for "Cast Action"
   - Set to: `BA_Cast`
7. Save Blueprint (Ctrl+S)

---

## Step 4: Test Input Configuration

### Compile Blueprint
- Click "Compile" button in Blueprint editor
- Fix any errors (should be none if C++ compiled correctly)

### Play in Editor
- Click "Play" button
- Test controls:
  - WASD should move character
  - Mouse should rotate camera
  - E or trigger should fire ability (if Cast event is bound)

### Check Output Log
- Look for: "Enhanced Input System initialized"
- Should see no errors

---

## Troubleshooting

### Issue: Character doesn't move when pressing WASD

**Solution**:
1. Verify `BA_InputMappingContext` is assigned to `DefaultMappingContext`
2. Verify `BA_Move` is assigned to `MoveAction`
3. Check that `BACharacter::Move()` is bound to the action
4. Ensure C++ project compiled successfully

### Issue: Camera doesn't rotate with mouse

**Solution**:
1. Verify `BA_Look` is assigned to `LookAction`
2. Check that `BACharacter::Look()` is bound to the action
3. Ensure mouse is enabled for input (Window → Enable Mouse)

### Issue: Cast action doesn't fire

**Solution**:
1. Verify `BA_Cast` is assigned to `CastAction`
2. Check that ability casting is implemented in Blueprint
3. Ensure ability is granted and ready to activate

### Issue: Python script fails to create assets

**Solution**:
1. Ensure UE5.8 Editor is running (script must run inside editor)
2. Check Python Console for error messages
3. Verify C++ project is compiled
4. Manually create assets using editor as fallback

---

## Verification Checklist

- [ ] `BA_Move` asset created
- [ ] `BA_Look` asset created
- [ ] `BA_Cast` asset created
- [ ] `BA_InputMappingContext` asset created
- [ ] All three actions added to mapping context
- [ ] `BP_PyraCharacter` configured with mapping context
- [ ] `BP_PyraCharacter` configured with individual actions
- [ ] Blueprint compiles without errors
- [ ] Character moves with WASD in Play mode
- [ ] Camera rotates with mouse in Play mode
- [ ] No errors in Output Log

---

## Next Steps

After completing Phase 1, proceed to **Phase 2: Core Abilities**.

The Enhanced Input System is now set up, and you can bind Blueprint events to:
- `On Move Started/Completed` - Movement handling
- `On Look Started/Completed` - Camera look handling
- `On Cast Started/Completed` - Ability casting

These events will be used to implement the character's abilities.

---

## Additional Resources

- [UE5 Enhanced Input Documentation](https://docs.unrealengine.com/5.1/en-US/enhanced-input-in-unreal-engine/)
- [Enhanced Input System Tutorials](https://www.unrealengine.com/en-US/search?query=enhanced+input)
- `Docs/EnhancedInputSetup.md` - Detailed guide with screenshots

---

## Notes

- Enhanced Input is required for UE5.8
- Input actions can be modified at runtime
- Multiple mapping contexts can be stacked
- Input actions work across all input devices (keyboard, mouse, gamepad, touch)
- Input modifiers can be added to actions for advanced features

---

**Estimated Completion Time**: 30 minutes (automated) to 2 hours (manual)
**Difficulty**: Easy
**Dependencies**: C++ foundation classes compiled