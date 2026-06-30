# BrawlArena Gameplay Implementation Plan

## Overview
This document outlines the complete implementation plan for BrawlArena's 3v3 3D mobile brawler gameplay using UE5.8 and Blueprint-only workflow.

## Current Status
- ✅ Base C++ framework established (BACharacter, BAASC, BAAttributeSet, BAProjectile)
- ✅ Modular KayKit mesh integration for Pyra
- ✅ Enhanced Input system structure in BACharacter
- ✅ GAS (Gameplay Ability System) foundation with attribute set
- 🔄 Enhanced Input assets need creation in editor
- 🔄 Abilities need Blueprint implementation
- 🔄 Team system and respawn mechanics need implementation
- 🔄 UI elements need creation
- 🔄 Map needs team spawn points

## Implementation Phases

### Phase 1: Enhanced Input Setup (Tasks 17-19)
**Duration**: 1-2 hours

1. **Create Input Action Assets** (Task 17)
   - BA_Move (Vector2D) - WASD/Left Stick
   - BA_Look (Vector2D) - Mouse/Right Stick
   - BA_Cast (Boolean) - Left Click/Face Button

2. **Create Input Mapping Context** (Task 18)
   - BA_InputMappingContext asset
   - Add all input actions
   - Configure default bindings

3. **Configure BP_PyraCharacter** (Task 19)
   - Assign input actions to variables
   - Assign input mapping context
   - Test input responsiveness

**Deliverable**: Working character movement and input system

### Phase 2: Core Abilities (Tasks 20-23)
**Duration**: 4-6 hours

1. **M1 - Ember Bolt** (Task 20)
   - Create BP_Pyra_M1Attack ability
   - Wire to Cast action
   - Spawn projectile on cast
   - Apply damage on hit
   - Add SuperCharge on hit

2. **M2 - Flame Dash** (Task 21)
   - Create BP_Pyra_M2Dash ability
   - Apply movement impulse
   - Detect impact with enemies
   - Apply damage on impact

3. **M3 - Fire Nova** (Task 22)
   - Create BP_Pyra_FireNova ability
   - AoE damage in radius
   - Apply knockback
   - Spawn VFX

4. **M4 - Inferno Burst** (Task 23)
   - Create BP_Pyra_InfernoBurst ability
   - Raycast for target
   - Massive single-target damage
   - Ultimate VFX

**Deliverable**: All four abilities functional with damage and VFX

### Phase 3: SuperCharge and Death Systems (Tasks 24-25)
**Duration**: 2-3 hours

1. **SuperCharge System** (Task 24)
   - Create BP_Pyra_SuperCharge ability
   - Accumulate charge on hits
   - Apply bonus damage at 100%
   - Visual feedback

2. **Death and Respawn** (Task 25)
   - Detect death (health ≤ 0)
   - Play death animation
   - Wait 3 seconds
   - Respawn at team spawn
   - Reset attributes

**Deliverable**: Complete death/respawn cycle with SuperCharge mechanics

### Phase 4: Team Gameplay (Tasks 26-28)
**Duration**: 3-4 hours

1. **Team Spawn Points** (Task 26)
   - Add BlueTeamStartSpot
   - Add RedTeamStartSpot
   - Configure BAGameMode

2. **UI Widgets** (Task 27)
   - HealthBar widget
   - SuperChargeBar widget
   - Bind to BAASC attributes

3. **Score Tracking** (Task 28)
   - Track kills per team
   - Display scores
   - Win condition logic

**Deliverable**: Complete 3v3 team gameplay with scoring

### Phase 5: Bot AI (Task 29)
**Duration**: 2-3 hours

1. **Create BAIBase** class
   - Movement toward enemies
   - Attack when in range
   - Respawn logic

2. **Integrate with GameMode**
   - Fill empty slots with bots
   - Balance team sizes

**Deliverable**: Single-player mode with AI opponents

## Technical Requirements

### UE5.8 Features Used
- **Enhanced Input System**: For input handling
- **Gameplay Ability System (GAS)**: For abilities and attributes
- **UMG (Unreal Motion Graphics)**: For UI elements
- **Niagara VFX**: For visual effects
- **MetaSounds**: For audio

### Blueprint Patterns
- **Event Dispatchers**: For cross-component communication
- **Custom Events**: For ability activation
- **Timers**: For delayed actions (respawn, charges)
- **Blutility**: For editor tools

### Performance Considerations
- **Object Pooling**: For projectiles
- **Level of Detail (LOD)**: For VFX
- **Net Update Frequency**: Optimized for multiplayer
- **Garbage Collection**: Proper asset management

## Testing Checklist

### Input System
- [ ] WASD movement works
- [ ] Mouse look works
- [ ] Gamepad movement works
- [ ] Gamepad look works

### Abilities
- [ ] M1 spawns projectile
- [ ] M1 applies damage
- [ ] M2 dash moves character
- [ ] M2 applies damage on impact
- [ ] M3 creates AoE explosion
- [ ] M3 applies knockback
- [ ] M4 targets and deals massive damage

### SuperCharge
- [ ] Charge accumulates on hit
- [ ] Bonus damage applies at 100%
- [ ] UI reflects charge level

### Death/Respawn
- [ ] Death animation plays
- [ ] Respawn occurs after delay
- [ ] Health resets to max
- [ ] SuperCharge resets

### Team Gameplay
- [ ] Blue team spawns correctly
- [ ] Red team spawns correctly
- [ ] Kills tracked per team
- [ ] Score display updates
- [ ] Win condition triggers

### UI
- [ ] Health bar updates
- [ ] SuperCharge bar updates
- [ ] Score display works

### Bot AI
- [ ] Bots move toward enemies
- [ ] Bots attack when in range
- [ ] Bots respawn after death

## Next Steps
1. Start with Enhanced Input setup (Phase 1)
2. Implement core abilities (Phase 2)
3. Add SuperCharge and death systems (Phase 3)
4. Set up team gameplay (Phase 4)
5. Add bot AI (Phase 5)
6. Polish and optimize

## Resources
- [Enhanced Input Setup Guide](EnhancedInputSetup.md)
- [Pyra Abilities Blueprint Doc](PyraAbilitiesBlueprint.md)
- [UE5.8 Documentation](https://docs.unrealengine.com/5.8/)
- [GAS Documentation](https://docs.unrealengine.com/5.3/en-US/gameplay-ability-system-in-unreal-engine/)

## Notes
- All implementation must use Blueprints (no C++ modifications)
- Use KayKit assets for character and environment
- Focus on mobile performance where possible
- Test regularly on target platforms (iOS/Android)
- Maintain clean Blueprint organization with folders