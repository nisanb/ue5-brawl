# BrawlArena — Game Design Document (GDD)

## 1. High concept
A 3v3 real-time arena brawler for mobile. Players control a single hero from a slightly
top-down, over-the-shoulder camera, fighting in compact symmetric arenas. Combat is built on
**aim-and-shoot skill shots**, **cooldown abilities**, and a charged **ultimate (Super)**.
Matches are short (90–180s), readable at a glance, and visually loud (magic particles, weapon
trails, screen juice).

## 2. Design pillars
1. **Readable at a glance** — every ability telegraphs clearly; silhouettes and VFX colors
   communicate team and danger even on a 6" screen.
2. **Skill expression** — landing skill-shots and dodging matters more than stats.
3. **Short & repeatable** — a match fits in a coffee break; loss/win loops are fast and fair.
4. **Spectacle** — satisfying hits, magic particles, weapon trails, and impactful Supers.
5. **Mobile-first** — twin-stick touch controls, 60 FPS target on mid-tier phones, small build.

## 3. Target platform & controls
- **Platforms:** Android + iOS (primary). Editor/PC for development & playtests.
- **Controls (touch):**
  - Left virtual joystick → movement.
  - Right virtual joystick → aim + auto-fire on release (drag-to-aim, release-to-shoot), or
    tap for auto-target nearest enemy.
  - Ability button(s) → tap to cast; drag for aimed abilities.
  - Super button → enabled when charge meter is full.
- **Dev/PC mapping:** WASD move, mouse aim, LMB attack, Q/E/Space abilities, R Super.

## 4. Core loop
```
Enter match → Move/aim/shoot → Use abilities → Charge Super → Cast Super →
Score objective / KO enemies → Win/Lose → Rewards (currency, trophies) → Upgrade/unlock → Repeat
```

## 5. Game modes (MVP → later)
| Mode | Players | Win condition | Status |
|------|---------|---------------|--------|
| **Gem Grab** (flagship) | 3v3 | First team to hold 10 gems for a 15s countdown | MVP target |
| **Brawl Ball** | 3v3 | Score 2 goals with the ball | Phase 2 |
| **Knockout** | 3v3 | Best of 3 rounds, eliminate enemy team | Phase 2 |
| **Solo Showdown** | 1v1v1.. | Last hero standing | Later |

**MVP scope:** Build **Gem Grab** with a single arena and a single playable character (Mage).

## 6. Combat model
- **Health:** Heroes have HP; out-of-combat regen after ~2s without taking damage.
- **Damage:** Mostly via projectiles (skill shots) and ability hits. No hit-scan for the Mage —
  projectiles travel so they can be dodged.
- **Respawn:** Fixed respawn timer (~3s) at team spawn; no permadeath in Gem Grab.
- **Super charge:** Builds from dealing/taking damage; full meter unlocks the Super.
- **Status effects:** Slow, stun, knockback, burn (DoT), shield. Implemented as Gameplay Effects.

## 7. Characters (roster strategy)
Start with **one** fully polished hero, then expand. Each hero has:
- A signature **basic attack** (auto-fireable projectile/melee).
- One **active ability** (cooldown).
- One **Super** (charged ultimate).
- A clear **archetype** and color identity.

### Launch hero: **Pyra, the Ember Mage** (ranged caster)
See [Characters/Mage_Pyra.md](Characters/Mage_Pyra.md). Summary:
- **Basic:** *Ember Bolt* — fast fireball projectile, small AoE on impact.
- **Ability:** *Flame Dash* — short dash leaving a burning trail (mobility + zone DoT).
- **Super:** *Meteor* — targeted AoE meteor with big knockback + burn.

### Planned next heroes (post-MVP, design only)
- **Warrior (melee, axe):** spinning axe cleave + leap-slam Super, weapon trail VFX.
- **Knight (sword/shield):** sword skill-shots, raise-shield ability, blade-storm Super.
- **Archer/Ranger:** piercing arrows, trap ability, arrow-rain Super.

## 8. Arena design
- Compact symmetric maps (~40m × 40m) with cover blocks, bushes (stealth), and a central
  contested zone (gem mine for Gem Grab).
- **Bushes:** hide heroes from enemies not inside them — core to ambush gameplay.
- **Walls/cover:** block projectiles, create skill-shot angles.
- Mirror symmetry for fairness; clear team-colored spawn zones.

## 9. Progression & economy (lightweight for MVP)
- **Trophies:** per-hero ranked-ish ladder (win = +, loss = −).
- **Coins/currency:** earned per match, spend to unlock/upgrade heroes.
- **Hero unlocks:** roster gated behind currency or progression.
- *MVP does not need monetization*; design hooks only. Keep economy server-authoritative later.

## 10. UX / UI screens (MVP)
- Main menu (Play, Hero select, Settings).
- Hero select (1 hero at MVP, but build the grid).
- In-match HUD: health, ability cooldowns, Super meter, score, timer, virtual joysticks.
- Match end: result, rewards, rematch.

## 11. Audio direction
- Punchy, arcade-y SFX for casts/impacts; distinct audio cue per ability and per Super.
- Light, energetic music; ducking under big moments (Super casts).

## 12. Art direction
- **Stylized, slightly toon** (think readable, saturated, soft). Brawl-Stars-adjacent but 3D.
- Strong team color coding (Blue vs Red). Enemy = red outline/tint, ally = blue.
- VFX is a first-class citizen: magic particles, glowing projectiles, weapon trails, impact
  flashes, and dramatic Supers. Built in **Niagara**.

## 13. Success criteria for the MVP
- A full 3v3 Gem Grab match playable end-to-end (with bots if no players) on PC, then mobile.
- Mage hero fully functional: basic + ability + Super, all with VFX and SFX.
- Stable 60 FPS in PiE on a dev machine; profiled path to mobile.
- Networked & server-authoritative (listen server or dedicated) — see Technical Architecture.

## 14. Out of scope (for MVP)
Monetization, social systems, clans, multiple maps, full roster, ranked seasons, live-ops.
