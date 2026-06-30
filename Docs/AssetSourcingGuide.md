# BrawlArena — Free Asset Sourcing Guide

All assets below are **free** and licensed for use in UE projects (verify each license at download
time). They cover characters, animations, VFX, and audio — enough to build the Mage and the arena
without buying anything.

> **Legal note:** Always confirm the license on the asset page before shipping commercially.
> Mixamo and Epic-distributed (Fab/Paragon/Infinity Blade) content are royalty-free for use in
> Unreal projects. Quaternius/Kenney are CC0. Keep a record in `Docs/AssetLicenses.md` as you add assets.

---

## 1. Characters & rigs

### Paragon characters (BEST fit — free, AAA, ability-ready) ⭐
Epic released ~$17M of **Paragon** hero assets for free. They are stylized 3D heroes that already
ship with skeletons, materials, **animations, and in many cases ability VFX** — ideal for a brawler.
- Source: **Fab** → filter Price = Free → search "Paragon". (Also the legacy Marketplace "Paragon" page.)
- For the **Mage (Pyra)**: good bases include casters like *Gideon*, *Countess*, *TwinBlast* (gunner),
  *Phase*, *Narbash*, etc. Pick a caster silhouette and recolor to ember/orange.
- Why: rigged + animated + on-theme magic VFX out of the box → fastest path to a polished hero.

### MetaHuman (optional, higher-end)
- For stylized mobile, MetaHuman is overkill/heavy. Skip for MVP; revisit only if going realistic.

### Quaternius / Kenney (ultra-light stylized, CC0)
- **Quaternius** (quaternius.com / itch.io): free CC0 stylized characters, weapons (axes, swords),
  and the **Universal Animation Library**. Great for placeholder heroes and low-poly mobile.
- **Kenney** (kenney.nl): CC0 prototype assets, UI, audio, simple 3D kits — perfect for greyboxing
  arenas and UI.

---

## 2. Animations
- **Mixamo** (mixamo.com): free rigged characters + thousands of animations (run, idle, cast,
  attack, hit, death). Auto-rigger lets you rig custom meshes. Retarget to your hero skeleton in UE.
- **Paragon animations:** come with the Paragon characters; combat-ready.
- **"5500+ Free Retargeted Animations for UE5"** community pack (Paragon + Infinity Blade) — large
  retargeted library; find via Epic Dev Community.
- **Quaternius Universal Animation Library:** CC0, retargetable.

**Workflow:** Standardize on one skeleton (e.g. UE5 Manny/Quinn or your Paragon hero's skeleton),
retarget everything to it via **IK Retargeter** so all heroes share animation assets.

---

## 3. VFX (magic particles, weapon trails, impacts)
- **Infinity Blade: Effects** (free, Epic/Fab): a huge **Niagara/Cascade VFX** library — fire,
  magic, energy, slashes, impacts, auras. **This is the go-to for Pyra's fire magic and weapon trails.**
- **Paragon VFX:** ability effects bundled with Paragon heroes (great references and reusable systems).
- **Fab free VFX packs:** filter Price = Free, category VFX/Niagara.
- Build custom Niagara on top of these for signature looks (ember bolt, meteor, flame dash trail).

---

## 4. Environments / arena
- **Fab free environment packs** (e.g. stylized nature/dungeon kits) — filter Free.
- **Kenney / Quaternius** modular kits for fast greybox arenas.
- For MVP: greybox the arena with BSP/Modeling Tools or Kenney blocks, then dress later.

---

## 5. Audio
- **Kenney audio** (CC0): UI clicks, impacts, casual SFX.
- **Fab free audio**, **Sonniss GDC Game Audio Bundle** (free yearly, royalty-free), **freesound.org**
  (check per-clip license).
- Epic's free **"Soundscape"/starter** audio in templates.

---

## 6. How to import / acquire (UE 5.8 workflow)

### Fab content (Paragon, Infinity Blade Effects, free packs)
1. Sign in with your Epic account on **fab.com** and **"Add to My Library"** the free items.
2. In the **Epic Games Launcher → Fab Library** (or the in-engine **Fab** plugin/Quixel Bridge
   successor), find the item → **Add to Project** → choose the BrawlArena project / UE 5.8.
3. Or download to library, then **Add to Project**. Content lands under `Content/`.

### Mixamo
1. Download character/animation as **FBX for Unreal** (or FBX 60fps, "Without Skin" for anims).
2. In UE: **Import** FBX → skeletal mesh / animation. For anims, target the existing skeleton.
3. Use **IK Retargeter** to retarget Mixamo (or any) animations onto the hero skeleton.

### Quaternius / Kenney / freesound
1. Download the pack (FBX/GLTF/PNG/WAV).
2. Drag into the Content Browser or **Import**; set up materials; create skeletal/anim assets.

### MCP-assisted import note
The current MCP server only exposes the **AgentSkillToolset** (no file/import actuation tool).
So **asset acquisition is a manual/launcher step** done by a human (or via the Epic Launcher).
Once assets are in `Content/`, the dev agent + AgentSkills can wire them into Blueprints/Niagara.
Record each added asset and its license in `Docs/AssetLicenses.md`.

---

## 7. Recommended starter shopping list (do these first)
1. **Infinity Blade: Effects** (Fab, free) → fire/magic/slash VFX for Pyra. ⭐
2. **One Paragon caster hero** (Fab, free) → Pyra base mesh + anims + ability VFX. ⭐
3. **Mixamo** idle/run/cast/hit/death animations as needed to fill gaps.
4. **Kenney** prototype kit → greybox Arena_01 + placeholder UI/SFX.
5. (Optional) **Quaternius** weapons (axe/sword) for future melee heroes.

## Sources
- [Free Epic Games Content for Unreal Engine](https://dev.epicgames.com/documentation/en-us/unreal-engine/free-epic-games-content-for-unreal-engine)
- [Free Assets on Fab](https://www.unrealengine.com/fabfreecontent)
- [$17,000,000 of Paragon content for FREE](https://www.unrealengine.com/en-US/paragon)
- [5500+ Free Retargeted Animations for UE5 (Paragon + Infinity Blade Effects)](https://dev.epicgames.com/community/learning/tutorials/qB07/unreal-engine-5500-free-retargeted-animations-for-ue5-paragon-infinity-blade-effects-2gb-pack)
- [Mixamo Animation Pack](https://www.unrealengine.com/marketplace/en-US/product/mixamo-animation-pack) · [mixamo.com](https://www.mixamo.com)
- [Quaternius Universal Animation Library](https://quaternius.itch.io/universal-animation-library) · [Kenney.nl](https://kenney.nl)
- [Unreal Engine 5.8 — what's new](https://www.unrealengine.com/news/unreal-engine-5-8-is-now-available)
