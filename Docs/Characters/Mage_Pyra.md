# Character Spec — Pyra, the Ember Mage (Launch Hero)

The first and (for MVP) only playable hero. A ranged fire caster: mobile, skill-shot focused, with
explosive area control. Designed to show off **magic particle VFX** and validate the full hero +
GAS + Niagara + networking pipeline.

---

## 1. Identity
- **Name:** Pyra
- **Archetype:** Ranged caster / skirmisher (mid-range damage + mobility)
- **Color identity:** Ember orange / deep red, warm glow. Team tint overlays this (blue/red).
- **Fantasy:** A nimble pyromancer who darts around leaving fire in her wake and calls down meteors.
- **Base mesh:** a Paragon caster hero (e.g. Gideon/Countess-class) recolored to ember, OR a Mixamo
  mage. See [../AssetSourcingGuide.md](../AssetSourcingGuide.md).

## 2. Base stats (tunable via DataAsset / curve tables)
| Attribute | Starting value | Notes |
|-----------|----------------|-------|
| MaxHealth | 2600 | Squishy-mid; dies to focused fire |
| MovementSpeed | 600 cm/s | Slightly above average |
| AttackDamage | 460 / bolt | Basic attack base |
| MaxSuperCharge | 100 | Fills from damage dealt & taken |
| Basic range | ~1500 cm | Mid range projectile travel |

*(Values are first-pass; balance in playtests. Keep all in a `DA_Hero_Pyra` data asset + curves.)*

---

## 3. Abilities

### 3.1 Basic Attack — **Ember Bolt** (`UGA_EmberBolt`)
- **Type:** Aimed projectile (skill shot), auto-fireable, short cooldown / ammo-style.
- **Behavior:** Launches a fast fireball that travels in the aimed direction; on hit (enemy or wall)
  it bursts in a small AoE dealing damage. Travels (dodgeable), not hit-scan.
- **GAS:** ability spawns a **server-spawned replicated projectile actor**; overlap → apply
  `GE_Damage_EmberBolt`. Charge Super on damage dealt.
- **VFX (GameplayCues / Niagara):**
  - `GC_EmberBolt_Muzzle` — cast flash at the hand/staff (ember sparks).
  - Projectile: glowing fire core + **ribbon trail** of embers + light.
  - `GC_EmberBolt_Impact` — fiery burst + sparks + brief light flash + decal scorch.
- **SFX:** whoosh cast, crackle in flight, impact pop.

### 3.2 Ability — **Flame Dash** (`UGA_FlameDash`)
- **Type:** Mobility + zone control. Cooldown ~6s.
- **Behavior:** Pyra dashes a fixed distance in the movement/aim direction, leaving a **burning
  trail** on the ground for ~3s that damages enemies standing in it (DoT). Grants brief
  `State.Dashing` (small i-frames optional, or just speed).
- **GAS:** `AbilityTask` for the dash motion (root-motion or velocity); spawn a trail actor that
  periodically applies `GE_Burn` (DoT) to overlapping enemies via tick/timer GE.
- **VFX:** dash leaves a **flame trail ribbon + ground fire Niagara** (`GC_FlameDash_Trail`),
  ember burst at start/end. Looping burning-ground effect, culled when expired.
- **SFX:** ignite whoosh on dash, looping fire crackle on the trail.

### 3.3 Super — **Meteor** (`UGA_Meteor`)
- **Type:** Charged ultimate (needs full Super meter). Targeted AoE.
- **Behavior:** Pyra targets a location (aimed/reticle); after a short **telegraph** (warning ring),
  a meteor crashes down dealing heavy AoE damage + **knockback** and leaving a short burning patch.
- **GAS:** `AbilityTask_WaitTargetData` for the ground target (mobile reticle); on confirm, server
  spawns the meteor, applies `GE_Damage_Meteor` + `GE_Knockback` + brief `GE_Burn` in radius;
  consumes Super charge.
- **VFX (the showpiece):**
  - `GC_Meteor_Telegraph` — pulsing warning ring/decal at target.
  - `GC_Meteor_Cast` — Pyra cast animation + screen/audio cue.
  - `GC_Meteor_Impact` — falling fireball + big impact explosion, shockwave, embers, light flash,
    camera shake, lingering smoke + burning ground.
- **SFX:** rising charge, incoming whistle, large boom + rumble.

---

## 4. Animations needed
idle, run/strafe (8-dir or aim-offset), basic cast, ability (dash), super cast, hit react,
death, respawn/spawn. Source from the Paragon hero's set + fill gaps with Mixamo; retarget via IK Retargeter.

## 5. Implementation order (matches Roadmap M2→M3)
1. `UGA_EmberBolt` + projectile + damage GE + impact cue (validates GAS + replication).
2. Super-charge attribute + meter UI hook.
3. `UGA_FlameDash` + burn trail.
4. `UGA_Meteor` Super + telegraph + big impact VFX.
5. Mesh/AnimBP swap from placeholder → Paragon/Mixamo Pyra; wire all cues to real VFX.
6. SFX pass + game-feel (hit-stop on Meteor, shake, damage numbers).

## 6. Acceptance criteria (Pyra "done")
- All three abilities work in **multiplayer PiE** (listen server, ≥2 clients), server-authoritative.
- VFX & SFX visible/audible to all clients via GameplayCues.
- Super charges and gates correctly; cooldowns enforced.
- No log errors; particle counts within mobile budget; feels responsive (GAS prediction on basics).
