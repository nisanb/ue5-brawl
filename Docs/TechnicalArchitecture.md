# BrawlArena — Technical Architecture

UE **5.8**, C++ + Blueprint hybrid, **Gameplay Ability System (GAS)** for all combat,
multiplayer-replicated and server-authoritative, mobile-optimized.

---

## 1. C++ vs Blueprint policy
**Rule of thumb:** *Systems, data, and networking in C++. Composition, tuning, and content in Blueprint.*

| In **C++** | In **Blueprint** |
|------------|------------------|
| Base classes (`ABACharacter`, `ABAPlayerState`, `ABAGameMode`, `ABAGameState`) | Derived hero BPs (`BP_Pyra`) |
| GAS abilities' core logic (`UGameplayAbility` subclasses) | Ability tuning (cooldowns, magnitudes) via curves/data |
| Attribute Set (`UBAAttributeSet`) | UI widgets (UMG) |
| Replication, networking, RPCs | VFX/SFX wiring, Niagara params |
| Data structures / `UDataAsset` schemas | Data asset *instances* (hero/ability configs) |

**Why:** C++ gives us reliable replication, performance, and refactorable systems; Blueprint gives
designers fast iteration on feel and content. Keep BPs thin — no heavy per-tick logic in BP.

---

## 2. Core class architecture

```
ABAGameMode (server)         ── rules, spawning, win conditions (Gem Grab)
ABAGameState (replicated)    ── score, timer, gem count, match phase
ABAPlayerState (replicated)  ── owns AbilitySystemComponent + AttributeSet, trophies
ABAPlayerController          ── input → abilities, camera, HUD ownership
ABACharacter (Pawn)          ── movement, mesh, mounts ASC from PlayerState
  └─ BP_Pyra                 ── mesh, anim BP, ability set, VFX hookups
UBAAbilitySystemComponent    ── (thin subclass of UAbilitySystemComponent)
UBAAttributeSet              ── Health, MaxHealth, MoveSpeed, SuperCharge, Damage...
UBAGameplayAbility (base)    ── shared ability plumbing (cost/cooldown/tags helpers)
  ├─ UGA_EmberBolt (basic)
  ├─ UGA_FlameDash (ability)
  └─ UGA_Meteor (super)
UBAHeroDataAsset             ── DataAsset: mesh, abilities, base attributes, VFX refs
```

**ASC placement:** AbilitySystemComponent lives on **PlayerState** (standard for player-controlled,
respawning pawns) so ability state survives pawn death/respawn. AttributeSet is owned by PlayerState too.

---

## 3. Gameplay Ability System (GAS)
GAS is the backbone of all combat. Enable plugin **GameplayAbilities** (+ GameplayTags, GameplayTasks).

- **Attributes** (`UBAAttributeSet`): `Health`, `MaxHealth`, `MovementSpeed`, `SuperCharge`,
  `MaxSuperCharge`, `AttackDamage`. Use `ATTRIBUTE_ACCESSORS` macro pattern.
- **Abilities** (`UGameplayAbility`): each hero ability is a class; granted on possession via the
  hero's ability set. Activated by input-bound `GameplayTag` (e.g. `Input.Ability.Basic`).
- **Gameplay Effects (GE):** damage, burn DoT, slow, stun, shield, Super-charge gain. Magnitudes
  driven by `Curve Tables`/`Scalable Floats` for easy tuning.
- **Gameplay Tags:** drive state (`State.Stunned`, `State.Dashing`), targeting, and cooldowns.
  Maintain a central tag list (`Config/Tags/GameplayTags.ini` or native tags).
- **Gameplay Cues:** trigger VFX/SFX (Niagara, sounds) in a replicated, fire-and-forget way.
  All combat VFX should be **GameplayCues** so they replicate correctly to all clients.

**Targeting:** projectile abilities spawn replicated projectile actors (server-spawned). Aimed
abilities use `AbilityTask_WaitTargetData` with a custom mobile-friendly targeting reticle.

---

## 4. Networking & replication
- **Model:** Server-authoritative. Start with a **listen server** for dev/playtest; design for
  **dedicated server** for production.
- **What replicates:** PlayerState (ASC, attributes, trophies), GameState (score/timer/phase),
  pawn transform (CharacterMovement), GameplayCues, projectile actors.
- **Prediction:** GAS local prediction for responsive casts; server validates and reconciles.
- **RPCs:** keep minimal — prefer GAS (predicted) + replicated GameState. Validate all inputs server-side.
- **Relevancy / bandwidth:** small arenas + few actors → manageable. Use net update frequency tuning,
  quantized movement, and dormancy for static objects.
- **Bots:** AIController + Behavior Tree so matches fill to 3v3 when short on players.

---

## 5. Input
- Use **Enhanced Input**. `InputMappingContext` per platform (TouchIMC vs DesktopIMC).
- Mobile: on-screen virtual joysticks (UMG) feeding Enhanced Input via injected values, or the
  `Mobile` touch interface. Right stick = aim + release-to-fire.
- Input actions map to GameplayTags that activate abilities (`Input.Move`, `Input.Aim`,
  `Input.Ability.Basic/Active/Super`).

---

## 6. VFX (Niagara) & feel
- All combat visuals via **Niagara**, triggered through **GameplayCues** for replication.
- Standard VFX library to build: muzzle/cast flash, projectile core + trail (ribbon), impact burst,
  burning ground (looping), dash trail, shield bubble, Super telegraph + payload.
- "Game feel": hit-stop on impactful hits, camera shake (subtle on mobile), screen flash on Super,
  damage numbers, hit markers, team-colored outlines (post-process or custom depth).
- Keep particle counts mobile-sane; LOD particles and cull off-screen.

---

## 7. Mobile performance budget (targets)
- **60 FPS** on mid-tier (e.g. Snapdragon 7-series / A13-class), 30 FPS floor on low-end.
- Renderer: **Mobile renderer / Forward shading**, MSAA, no heavy post. Consider Lumen OFF for mobile;
  use baked/simple lighting. Test with **Mobile Preview** + on-device.
- Triangle/material budgets per hero; texture atlases; 1-2 materials per character where possible.
- Niagara particle caps; pooled projectiles; no per-tick BP logic.
- Build size lean: strip unused content, compress textures (ASTC), audio compression.

---

## 8. Project / content organization
```
Content/
  BrawlArena/
    Core/            (GameMode, GameState, PlayerState BPs derived from C++)
    Characters/
      Pyra/          (BP_Pyra, mesh, AnimBP, materials, ability assets)
    Abilities/       (GA_* BPs/data, GameplayEffects, GameplayCues)
    VFX/             (Niagara systems, materials)
    UI/              (UMG widgets, HUD, menus)
    Maps/            (Arena_01, Menu)
    Data/            (DataAssets: heroes, abilities, curve tables)
    Input/           (IMCs, InputActions)
Source/BrawlArena/   (C++ module: classes above)
```
Naming: `BP_`, `WBP_` (widget), `GA_` (ability), `GE_` (effect), `GC_` (cue), `NS_` (Niagara system),
`DA_` (data asset), `BT_`/`BB_` (AI). Prefix C++ classes with `BA`.

---

## 9. Testing strategy
1. **Compile gate:** C++ compiles clean; Blueprints have no compile errors (Asset Audit / "Compile All").
2. **Play-in-Editor (PiE):** run with **Net Mode = Play As Listen Server, 3+ players** to test replication.
3. **Functional tests:** UE Functional Testing / Gauntlet for automated ability + match-flow tests.
4. **Stat & profiling:** `stat fps`, `stat unit`, `stat game`, Niagara perf, network profiler.
5. **On-device smoke test:** package Development build to a phone for each milestone.
6. **Bot match:** a full Gem Grab vs bots must complete without errors before "done".

---

## 10. Definition of Done
A feature is **done** only when:
- [ ] Code compiles (C++) and all Blueprints compile with **zero errors/warnings**.
- [ ] Works in **multiplayer PiE** (listen server, ≥2 clients) — not just standalone.
- [ ] Server-authoritative; no client can cheat the outcome.
- [ ] VFX/SFX present via **GameplayCues** and visible to all clients.
- [ ] No new per-frame BP hot loops; particle counts within budget.
- [ ] Manually verified in a bot match; no log errors/warnings (`Output Log` clean).
- [ ] Documented: updated the relevant doc + any new AgentSkill.

---

## 11. Required plugins (enable in .uproject)
- `GameplayAbilities`, `GameplayTags`, `GameplayTasks` (GAS)
- `EnhancedInput`
- `Niagara`
- `ModelContextProtocol` (already enabled — MCP/AgentSkills)
- (Dev) `FunctionalTesting`, `GauntletAutomation`
- Existing: `ModelingToolsEditorMode`, `Terminal`
