# Pyra's Abilities Blueprint Documentation

## Overview
This document describes how to create Pyra's abilities in UE5.8 using Blueprints.

## Base Class: BP_PyraCharacter
- **Parent**: BACharacter
- **Purpose**: Pyra's playable character with all abilities
- **Key Components**:
  - BAASC (Ability System Component)
  - Enhanced Input actions
  - Modular KayKit mesh parts

---

## Ability 1: M1 - Ember Bolt
### Blueprint Class: BP_Pyra_M1Attack
**Type**: Instanced Ability (from GAS)

### Properties:
- **Cooldown**: 0.5 seconds
- **Cast Time**: 0.3 seconds
- **Damage**: 25 base damage
- **Super Charge Bonus**: +50% damage when SuperCharge = 100

### Implementation:
1. **Cast Animation**: Play CastAnim on mesh
2. **Spawn Projectile**:
   - Create BP_Pyra_EmberBolt projectile
   - Set spawn location to weapon socket
   - Set rotation to face camera forward
   - Apply damage on hit
3. **Add Super Charge**: +10 per hit
4. **Sound**: Play "FireBall_Single" sound effect

### Event Graph:
```
OnAbilityActivated → PlayCastAnimation → SpawnProjectile → AddSuperCharge
OnHit → ApplyDamage → AddSuperCharge
```

---

## Ability 2: M2 - Flame Dash
### Blueprint Class: BP_Pyra_M2Dash
**Type**: Instanced Ability (from GAS)

### Properties:
- **Cooldown**: 3 seconds
- **Cast Time**: 0.2 seconds
- **Dash Speed**: 1500 units/sec
- **Duration**: 0.5 seconds
- **Damage**: 15 base damage on impact
- **Super Charge Bonus**: +30% speed when SuperCharge = 100

### Implementation:
1. **Cast Animation**: Play dash animation
2. **Movement**:
   - Apply impulse in camera forward direction
   - Set movement speed for duration
   - Track movement path for trail VFX
3. **Collision Detection**: Check for enemies in dash path
4. **Add Super Charge**: +15 on successful dash
5. **Sound**: Play "Dash" sound effect

### Event Graph:
```
OnAbilityActivated → PlayDashAnimation → ApplyImpulse → TrackMovement
OnImpact → ApplyDamage → AddSuperCharge
```

---

## Ability 3: M3 - Fire Nova
### Blueprint Class: BP_Pyra_FireNova
**Type**: Instanced Ability (from GAS)

### Properties:
- **Cooldown**: 8 seconds
- **Cast Time**: 0.8 seconds
- **Damage**: 40 base damage (AoE 300 radius)
- **Super Charge Bonus**: +100% damage when SuperCharge = 100

### Implementation:
1. **Cast Animation**: Play Nova cast animation
2. **Charge Indicator**: Show growing circle VFX
3. **Release**:
   - Spawn explosion VFX at character location
   - Apply damage to all enemies in radius
   - Apply knockback to nearby enemies
4. **Add Super Charge**: +25 on cast
5. **Sound**: Play "Explosion_Large" sound effect

### Event Graph:
```
OnAbilityActivated → PlayCastAnimation → StartChargeTimer
OnChargeComplete → SpawnExplosionVFX → ApplyAoEDamage → AddKnockback
```

---

## Ability 4: M4 - Inferno Burst
### Blueprint Class: BP_Pyra_InfernoBurst
**Type**: Instanced Ability (from GAS)

### Properties:
- **Cooldown**: 15 seconds
- **Cast Time**: 0.5 seconds
- **Damage**: 80 base damage (single target)
- **Super Charge Bonus**: +200% damage when SuperCharge = 100

### Implementation:
1. **Cast Animation**: Play ultimate cast animation
2. **Aim Indicator**: Show raycast to target
3. **Fire**:
   - Spawn large projectile toward target
   - Apply massive damage on hit
   - Spawn death explosion VFX
4. **Add Super Charge**: +50 on cast (resets SuperCharge)
5. **Sound**: Play "Ultimate_Cast" sound effect

### Event Graph:
```
OnAbilityActivated → PlayUltimateAnimation → RaycastForTarget
OnTargetFound → SpawnUltimateProjectile → ApplyMassiveDamage
OnHit → SpawnDeathExplosion → ResetSuperCharge
```

---

## SuperCharge System
### Blueprint Class: BP_Pyra_SuperCharge
**Type**: Instanced Ability (from GAS)

### Properties:
- **Accumulation Rate**: +1 per hit
- **Maximum**: 100
- **Effect**: When full, all abilities deal bonus damage

### Implementation:
1. **Listen for Hit Events**: From all abilities
2. **Accumulate Charge**: Call AddSuperCharge on BAASC
3. **Visual Indicator**: Update SuperCharge bar in UI
4. **Apply Bonus**: When SuperCharge = 100, multiply ability damage

### Event Graph:
```
OnHit → AddSuperCharge → CheckIfFull → ApplyDamageBonus
```

---

## Death and Respawn System
### Blueprint Class: BP_Pyra_Death
**Type**: Instanced Ability (from GAS)

### Properties:
- **Death Delay**: 3 seconds
- **Respawn Location**: Team spawn point
- **Respawn Rotation**: Face enemy team

### Implementation:
1. **Detect Death**: When health ≤ 0
2. **Death Animation**: Play death animation
3. **Death VFX**: Spawn particle effect
4. **Delay**: Wait 3 seconds
5. **Respawn**:
   - Move to team spawn point
   - Reset health to max
   - Reset SuperCharge
   - Resume gameplay

### Event Graph:
```
OnDeath → PlayDeathAnimation → SpawnDeathVFX → Delay(3s) → RespawnCharacter
```

---

## Team System
### Properties:
- **Blue Team**: Team ID 1
- **Red Team**: Team ID 2
- **Friendly Fire**: Off
- **Team Spawn Points**: Defined in level

### Implementation:
1. **Team Assignment**: Based on player start location
2. **Spawn Point Selection**: Use team-specific spawn points
3. **Kill Tracking**: Record kills per team
4. **Win Condition**: First team to reach score limit wins

---

## UI Elements
### Health Bar:
- **Widget**: BP_HealthBar
- **Binding**: BAASC.Health / BAASC.MaxHealth
- **Visual**: Green bar that decreases with damage

### SuperCharge Bar:
- **Widget**: BP_SuperChargeBar
- **Binding**: BAASC.SuperCharge
- **Visual**: Orange bar that fills up to 100

### Score Display:
- **Widget**: BP_ScoreDisplay
- **Binding**: Team kill counts
- **Visual**: Blue vs Red team scores

---

## Notes
- All abilities use GAS (Gameplay Ability System) for consistency
- Damage calculations use BAASC.Damage attribute
- SuperCharge effects are applied multiplicatively
- Death/respawn is handled through BAASC system
- Team-based gameplay requires level design with spawn points