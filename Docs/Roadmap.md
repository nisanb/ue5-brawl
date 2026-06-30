# BrawlArena — Development Roadmap

Milestones from empty project → first playable 3v3 match. Each milestone ends with a **playable,
verified** state (see Definition of Done in [TechnicalArchitecture.md](TechnicalArchitecture.md#definition-of-done)).

---

## M0 — Foundations (engine setup) ✅ in progress
- [x] UE 5.8 project created, MCP plugin enabled, MCP server reachable.
- [x] Documentation set + dev agent + AgentSkills authored.
- [ ] Enable plugins: GameplayAbilities, GameplayTags, GameplayTasks, EnhancedInput, Niagara.
- [ ] Create C++ module + base classes (`ABACharacter`, `ABAGameMode`, `ABAGameState`,
      `ABAPlayerState`, `UBAAttributeSet`, `UBAGameplayAbility`).
- [ ] Content folder structure + naming conventions in place.
- **Exit:** project compiles, empty map runs in PiE with custom GameMode.

## M1 — Movement & camera
- [ ] `ABACharacter` with CharacterMovement, top-down/over-shoulder camera + spring arm.
- [ ] Enhanced Input: desktop mapping (WASD + mouse) first.
- [ ] Replicated movement verified with 2 PiE clients.
- **Exit:** two players move around a greybox arena in PiE, smooth & replicated.

## M2 — GAS skeleton + basic attack
- [ ] ASC on PlayerState, AttributeSet (Health/MaxHealth/Super), init via GE.
- [ ] `UGA_EmberBolt` basic attack: server-spawned replicated projectile, damage GE on hit.
- [ ] Death/respawn flow (3s respawn at spawn point).
- [ ] Health bars over heroes; damage application replicated.
- **Exit:** two players can shoot and kill each other; HP replicates; respawn works.

## M3 — The Mage, fully realized (Pyra)
- [ ] Import Paragon caster mesh + anims (or Mixamo) → `BP_Pyra`, AnimBP.
- [ ] `UGA_FlameDash` (dash + burning trail GE) and `UGA_Meteor` (Super, charge-gated AoE).
- [ ] Super charge attribute + meter; charge from damage dealt/taken.
- [ ] Niagara VFX via GameplayCues: ember bolt + trail, flame dash trail, meteor telegraph + impact.
- [ ] SFX per ability.
- **Exit:** Pyra plays great in PiE multiplayer — basic, dash, super all juicy & replicated.

## M4 — Gem Grab mode + arena
- [ ] `ABAGameMode`/`ABAGameState` for Gem Grab: central gem spawner, pickup, carry, drop on death,
      hold-10-for-15s win condition, match timer, scoring.
- [ ] Arena_01: symmetric layout, cover, bushes (stealth), team spawns.
- [ ] Bots (AIController + Behavior Tree) to fill to 3v3.
- **Exit:** a full 3v3 Gem Grab match (humans + bots) completes with a winner, no log errors.

## M5 — Mobile UI & touch controls
- [ ] Virtual joysticks (move + aim/fire), ability/super buttons (UMG).
- [ ] HUD: health, cooldowns, super meter, score, timer.
- [ ] Menus: main, hero select, match end + rewards.
- [ ] Touch InputMappingContext.
- **Exit:** playable end-to-end with touch input in Mobile Preview.

## M6 — Mobile optimization & device test
- [ ] Mobile renderer/forward settings, lighting pass, particle/material budgets.
- [ ] Package Development build to Android/iOS device; profile (`stat unit`, GPU).
- [ ] Hit 60 FPS mid-tier target / 30 FPS floor low-end.
- **Exit:** runs on a real phone at target frame rate; build size reasonable.

## M7 — Polish & content expansion (post-MVP)
- [ ] Game feel pass (hit-stop, shake, damage numbers, team outlines).
- [ ] Second hero (Warrior/axe or Knight/sword) using the now-proven hero pipeline.
- [ ] Additional mode (Brawl Ball or Knockout), second arena.
- [ ] Progression/economy hooks, audio/music pass.

---

### Working agreement
- One milestone at a time; don't start the next until the current **Exit** criteria pass.
- Every feature delegated to the **`brawlarena-dev`** agent; verify in multiplayer PiE before "done".
- Update this file's checkboxes as work lands.
