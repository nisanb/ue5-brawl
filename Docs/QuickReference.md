# BrawlArena Quick Reference Card

## Enhanced Input Setup

### Input Actions
| Asset Name | Type | Purpose |
|------------|------|---------|
| `BA_Move` | Vector2D | Movement input |
| `BA_Look` | Vector2D | Camera look input |
| `BA_Cast` | Boolean | Ability cast input |

### Input Mapping Context
| Asset Name | Purpose |
|------------|---------|
| `BA_InputMappingContext` | Maps physical inputs to actions |

### Character Configuration
| Property | Value |
|----------|-------|
| `DefaultMappingContext` | `BA_InputMappingContext` |
| `MoveAction` | `BA_Move` |
| `LookAction` | `BA_Look` |
| `CastAction` | `BA_Cast` |

---

## Core Classes

### BACharacter
- **Parent**: ACharacter
- **Purpose**: Base playable character
- **Components**: SpringArm, Camera, Enhanced Input, Modular Mesh
- **Methods**: `Move()`, `Look()`, `Tick()`

### BAASC
- **Parent**: UAbilitySystemComponent
- **Purpose**: Ability System Component
- **Methods**: `ApplyDamage()`, `HealSelf()`, `AddSuperCharge()`, `IsDead()`, `Respawn()`

### BAAttributeSet
- **Parent**: UAttributeSet
- **Attributes**:
  - `Health` - Current health
  - `MaxHealth` - Maximum health (default 1000)
  - `SuperCharge` - Current super charge (0-100)
  - `Damage` - Damage multiplier (0-10)

### BAProjectile
- **Parent**: AActor
- **Components**: Sphere collision (18 radius), Mesh (0.35 scale), Point light (5000 intensity), Niagara trail, Projectile movement (2200 speed)

---

## Ability Implementation Pattern

### Creating an Ability Blueprint
1. Right-click → Gameplay Abilities → Gameplay Ability
2. Name: `BP_Pyra_[AbilityName]`
3. Details panel:
   - Instanced = true
   - bActivateAbilityOnGranted = false
   - Configure cooldown/cost

### Event Graph Pattern
```
OnActivate
    ↓
Get Ability System Component (K2)
    ↓
Cast to BAASC
    ↓
Call methods (ApplyDamage, AddSuperCharge, etc.)
    ↓
EndAbility
```

---

## Common Blueprint Macros

### Get BAASC
```
K2_GetAbilitySystemComponentFromActor → Cast to BAASC
```

### Apply Damage
```
Target → Get BAASC → ApplyDamage(DamageAmount)
```

### Add SuperCharge
```
Self → Get BAASC → AddSuperCharge(ChargeAmount)
```

### Check if Dead
```
Self → Get BAASC → IsDead()
```

---

## Python Scripts

### Create Input Actions
```python
# Run in UE5.8 Python Console
exec(open("Scripts/create_input_actions.py").read())
```

### Create Input Mapping Context
```python
# Run in UE5.8 Python Console
exec(open("Scripts/create_input_mapping_context.py").read())
```

---

## File Paths

### Assets
- `/Game/BrawlArena/Input/BA_Move`
- `/Game/BrawlArena/Input/BA_Look`
- `/Game/BrawlArena/Input/BA_Cast`
- `/Game/BrawlArena/Input/BA_InputMappingContext`

### Documentation
- `Docs/EnhancedInputSetup.md` - Enhanced Input guide
- `Docs/Phase1_EnhancedInput.md` - Implementation checklist
- `Docs/ClassReference.md` - Core classes reference
- `Docs/PyraAbilitiesBlueprint.md` - Ability Blueprint guide
- `Docs/ImplementationPlan.md` - Implementation plan
- `Docs/SessionSummary.md` - Session summary

### Scripts
- `Scripts/create_input_actions.py` - Create input actions
- `Scripts/create_input_mapping_context.py` - Create mapping context
- `Scripts/create_ue_assets.py` - Create UE assets

---

## Implementation Order

### Phase 1: Enhanced Input (Start Here)
1. Create input action assets
2. Create input mapping context
3. Configure BP_PyraCharacter
4. Test movement and camera

### Phase 2: Core Abilities
1. M1 Ember Bolt
2. M2 Flame Dash
3. M3 Fire Nova
4. M4 Inferno Burst

### Phase 3: Systems
1. SuperCharge system
2. Death/Respawn system
3. Team spawn points

### Phase 4: UI
1. Health bar
2. SuperCharge bar
3. Score display

### Phase 5: AI
1. Bot AI base class
2. Bot integration with GameMode

---

## Troubleshooting

### Character doesn't move
- Verify mapping context assigned to character
- Verify actions assigned to character
- Compile Blueprint
- Check Output Log for errors

### Camera doesn't rotate
- Verify LookAction assigned
- Check mouse input enabled
- Verify Look() method bound

### Cast action doesn't fire
- Verify CastAction assigned
- Check ability is granted
- Verify ability ready to activate

### Python script fails
- Ensure UE5.8 editor running
- Check Python Console for errors
- Verify C++ project compiled
- Manually create assets as fallback

---

## Success Criteria

- [ ] Character moves with WASD
- [ ] Camera rotates with mouse
- [ ] M1 projectile spawns and deals damage
- [ ] SuperCharge accumulates
- [ ] Character dies and respawns
- [ ] Team spawn points work
- [ ] UI displays health and SuperCharge
- [ ] No errors in Output Log

---

## Resources

- [UE5.8 Documentation](https://docs.unrealengine.com/5.8/)
- [Enhanced Input System](https://docs.unrealengine.com/5.3/en-US/enhanced-input-in-unreal-engine/)
- [GAS Documentation](https://docs.unrealengine.com/5.3/en-US/gameplay-ability-system-in-unreal-engine/)
- `Docs/EnhancedInputSetup.md` - Detailed guide
- `Docs/Phase1_EnhancedInput.md` - Implementation checklist

---

**Quick Start**: Open UE5.8 editor → Window → Python Console → Run `create_input_actions.py` → Follow Phase 1 guide