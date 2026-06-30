# BrawlArena Core Classes Quick Reference

## Overview
This document provides a quick reference for the core C++ classes in BrawlArena and how they interact with Blueprints.

## Core Classes

### ABACharacter (BACharacter.h/cpp)
**Purpose**: Base playable character pawn
**Parent**: ACharacter

**Key Components**:
- `SpringArm` - Third-person camera spring arm
- `Camera` - Camera component
- `DefaultMappingContext` - Enhanced Input mapping context
- `MoveAction` - Enhanced Input action for movement
- `LookAction` - Enhanced Input action for camera look
- `CastAction` - Enhanced Input action for ability casting
- `WandMesh`, `HatMesh`, `CapeMesh` - Modular KayKit equipment
- `IdleAnim`, `WalkAnim`, `CastAnim` - Placeholder animations

**Key Methods**:
- `Move(FInputActionValue)` - Handle movement input
- `Look(FInputActionValue)` - Handle camera look input
- `PostInitializeComponents()` - Setup modular mesh parts
- `BeginPlay()` - Register Enhanced Input
- `Tick(float)` - Animation state management

**Blueprint Usage**:
- Create `BP_PyraCharacter` as child
- Assign input actions in Details panel
- Add abilities via Blueprint events
- Modify camera and movement parameters

---

### UBAASC (BAASC.h/cpp)
**Purpose**: Ability System Component for GAS integration
**Parent**: UAbilitySystemComponent

**Key Methods**:
- `ApplyDamage(AActor*, float)` - Apply damage to target
- `HealSelf(float)` - Heal self
- `AddSuperCharge(float)` - Add SuperCharge
- `IsDead() const` - Check if dead
- `Respawn()` - Respawn character
- `InitializeRespawnData()` - Get spawn location from GameMode
- `DelayedRespawn(float)` - Delayed respawn with timer

**Key Properties**:
- `RespawnLocation` - FVector for respawn position
- `RespawnRotation` - FRotator for respawn rotation
- `RespawnTimerHandle` - Timer handle for delayed respawn

**Blueprint Usage**:
- Attach to `BP_PyraCharacter` or `BP_BAPlayerState`
- Call methods in Blueprint events
- Use for attribute management
- Handle death/respawn logic

---

### UBAAttributeSet (BAAttributeSet.h/cpp)
**Purpose**: AttributeSet for character attributes
**Parent**: UAttributeSet

**Attributes**:
- `Health` - Current health (0 to MaxHealth)
- `MaxHealth` - Maximum health (default 1000)
- `SuperCharge` - Current super charge (0 to 100)
- `Damage` - Damage multiplier (0 to 10)

**Key Methods**:
- `SetHealth(float)` - Set health with clamping
- `SetMaxHealth(float)` - Set max health with clamping
- `SetSuperCharge(float)` - Set SuperCharge with clamping
- `SetDamage(float)` - Set damage multiplier with clamping
- `ApplyDamage(float)` - Apply damage (Health -= DamageAmount * Damage)
- `Heal(float)` - Heal (Health += HealAmount, clamped)
- `AddSuperCharge(float)` - Add SuperCharge (clamped to 100)

**Blueprint Usage**:
- Access attributes via BAASC
- Modify in Blueprint events
- Use for UI binding
- Calculate final damage with multiplier

---

### ABAProjectile (BAProjectile.h/cpp)
**Purpose**: Reusable magic projectile
**Parent**: AActor

**Key Components**:
- `Collision` - Sphere collision (18 radius)
- `Mesh` - Static mesh (0.35 scale)
- `Glow` - Point light (5000 intensity)
- `Trail` - Niagara trail VFX
- `Movement` - Projectile movement (2200 speed)

**Key Properties**:
- `InitialLifeSpan` - 3.0 seconds
- `Movement->InitialSpeed` - 2200 units/sec
- `Movement->MaxSpeed` - 2200 units/sec
- `Movement->ProjectileGravityScale` - 0 (no gravity)

**Blueprint Usage**:
- Create `BP_Pyra_EmberBolt` as child
- Customize mesh, colors, and VFX
- Add damage logic on hit
- Modify movement parameters

---

## Game Mode Classes

### ABAGameMode (BAGameMode.h/cpp)
**Purpose**: Base game mode for all match types
**Parent**: AGameModeBase

**Key Properties**:
- `PlayerStateClass` - ABAPlayerState
- `GameStateClass` - ABAGameState

**Blueprint Usage**:
- Create `BP_BAGameMode` as child
- Override DefaultPawnClass to BP_PyraCharacter
- Add team logic for 3v3

---

### ABAGameState (BAGameState.h)
**Purpose**: Replicates match state to all clients
**Parent**: AGameStateBase

**Blueprint Usage**:
- Create `BP_BAGameState` as child
- Add match timer, gem count, phase logic

---

### ABAPlayerState (BAPlayerState.h/cpp)
**Purpose**: Player state with high net update frequency
**Parent**: APlayerState

**Key Properties**:
- `SetNetUpdateFrequency(100.f)` - High update rate
- `SetMinNetUpdateFrequency(66.f)` - Minimum update rate

**Blueprint Usage**:
- Create `BP_BAPlayerState` as child
- Attach BAASC for ability state
- Manage player-specific data

---

## Class Relationships

```
ABACharacter
    ├── SpringArm
    ├── Camera
    ├── Enhanced Input (Move, Look, Cast actions)
    ├── Modular Mesh (Wand, Hat, Cape)
    └── Animation (Idle, Walk, Cast)

BAASC (attached to Character or PlayerState)
    ├── ApplyDamage()
    ├── HealSelf()
    ├── AddSuperCharge()
    ├── IsDead()
    └── Respawn()

UBAAttributeSet (attached to BAASC owner)
    ├── Health
    ├── MaxHealth
    ├── SuperCharge
    └── Damage

ABAProjectile
    ├── Collision (Sphere)
    ├── Mesh (Static)
    ├── Glow (Point Light)
    ├── Trail (Niagara)
    └── Movement (Projectile)

ABAGameMode
    ├── PlayerStateClass (ABAPlayerState)
    └── GameStateClass (ABAGameState)

ABAGameState
    └── Match state replication

ABAPlayerState
    └── High net update frequency
```

## Blueprint Implementation Pattern

### Creating an Ability
1. Create Blueprint Class → Gameplay Abilities → Gameplay Ability
2. Name it `BP_Pyra_[AbilityName]`
3. In Details panel:
   - Set Instanced = true
   - Set bActivateAbilityOnGranted = false
   - Configure Cooldown and Cost if needed
4. In Event Graph:
   - Use `OnActivate` event
   - Call BAASC methods via K2_GetAbilitySystemComponent
   - Spawn projectiles or apply effects
   - Use `EndAbility` to complete

### Applying Damage
1. Get target actor
2. Get BAASC from target: `K2_GetAbilitySystemComponentFromActor`
3. Call `ApplyDamage` on target's BAASC
4. Pass damage amount

### Adding SuperCharge
1. Get local BAASC
2. Call `AddSuperCharge` with charge amount
3. Attributes automatically update

### Death and Respawn
1. Check `IsDead` in tick or on health change
2. If dead:
   - Play death animation
   - Delay with timer
   - Call `DelayedRespawn`
   - Respawn at spawn point

## Common Blueprint Macros

### Get BAASC from Character
```
Get Ability System Component → Cast to BAASC
```

### Apply Damage
```
Target Actor → Get Ability System Component → Cast to BAASC
→ Apply Damage (Damage Amount)
```

### Add SuperCharge
```
Self → Get Ability System Component → Cast to BAASC
→ Add Super Charge (Charge Amount)
```

### Check if Dead
```
Self → Get Ability System Component → Cast to BAASC
→ Is Dead (returns boolean)
```

## Notes
- BAASC can be attached to either Character or PlayerState
- Attaching to PlayerState is standard GAS pattern (survives pawn death)
- Attributes are replicated automatically with GAS
- Damage calculation: `FinalDamage = BaseDamage * DamageMultiplier`
- SuperCharge clamps to 0-100 automatically
- Health clamps to 0-MaxHealth automatically

## Next Steps
1. Create BP_PyraCharacter in UE5.8 editor
2. Attach BAASC to PlayerState
3. Create input actions and mapping context
4. Implement first ability (M1)
5. Test and iterate