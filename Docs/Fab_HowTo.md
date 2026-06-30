# Fab Asset Workflow for BrawlArena

Fab is Epic's current marketplace/library flow for Unreal Engine content. In this UE 5.8 install, the Fab plugin is already present at:

`C:\Program Files\Epic Games\UE_5.8\Engine\Plugins\Fab\Fab.uplugin`

This means the preferred import path is the in-editor Fab panel, not manual zip downloads.

## What Requires the User

Codex can inspect imported assets, move them into project folders, wire them into maps/Blueprints, and test the project. Codex cannot buy, claim, or authenticate marketplace items because Fab uses the user's Epic account session.

The user should claim or add assets to the Epic/Fab library first. After the asset is available in the project, Codex can integrate it.

## Import From Fab in UE 5.8

1. Open the project in Unreal Editor.
2. Open `Window > Fab`, or use the `Fab` button in the Content Drawer.
3. Sign in with the Epic Games account if prompted.
4. Use `My Library` for owned assets, or browse/search Fab from the panel.
5. Pick assets that support Unreal Engine 5.x, preferably explicitly 5.8 or 5.6+.
6. Use the add/download button on the asset tile to add it to the current project.
7. If Fab asks for a destination folder, import to a temporary vendor folder such as `Content/_FabIncoming/<AssetName>`.

## Import From Epic Games Launcher

Use this when the in-editor panel is unavailable:

1. Open `Epic Games Launcher > Unreal Engine > Fab Library`.
2. Choose the asset.
3. Select `Add to Project`.
4. Pick `BrawlArena` and UE `5.8`.
5. Let Unreal convert older supported assets on first open, then run validation.

## BrawlArena Intake Rules

Use this staging flow for every asset pack:

1. Import into `Content/_FabIncoming/<VendorOrAssetName>`.
2. Open the project and check for missing shaders/materials/Blueprint load errors.
3. Move only the useful content into BrawlArena-owned folders:
   - `Content/BrawlArena/Characters/<Name>`
   - `Content/BrawlArena/Environment/<SetName>`
   - `Content/BrawlArena/VFX/<SetName>`
   - `Content/BrawlArena/Audio/<SetName>`
   - `Content/BrawlArena/Materials/<SetName>`
4. Run `Fix Up Redirectors` on moved folders.
5. Delete unused demo maps, example Blueprints, oversized textures, and duplicate materials unless they are needed.
6. Record source and license in `Docs/AssetLicenses.md`.
7. Run validation before committing.

## Recommended Asset Types for This Project

For the arena:

- Stylized modular walls, crates, barrels, fences, banners, grass/bushes, and floor tiles.
- Top-down readable assets with clean silhouettes.
- Low to medium poly count. Avoid photoreal megascans as the main arena style unless the whole art direction changes.

For Pyra and combat:

- Fire magic VFX, impact bursts, projectile trails, charge-up effects, hit sparks.
- Humanoid caster animations: idle, run, attack, hit react, death.
- Skeletal meshes compatible with UE mannequins or assets that include retargetable skeletons.

For UI/audio:

- Short attack and impact SFX.
- Match timer, gem pickup, hit confirm, death/respawn sounds.
- Simple readable icon packs for abilities and status effects.

## Validation Commands

Run these after importing and moving assets:

```powershell
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Build\BatchFiles\Build.bat' BrawlArenaEditor Win64 Development -Project='C:\Users\sk8r\Documents\Unreal Projects\BrawlArena\BrawlArena.uproject' -WaitMutex -NoHotReloadFromIDE
```

If the editor with MCP is already running, stop it before `CompileAllBlueprints`; otherwise the commandlet can fail because both processes try to bind MCP to `127.0.0.1:8000`.

```powershell
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'C:\Users\sk8r\Documents\Unreal Projects\BrawlArena\BrawlArena.uproject' -run=CompileAllBlueprints -Unattended -NoLogTimes
```

Useful MCP checks after import:

- `SceneTools.get_current_level`
- `SceneTools.get_folders`
- `EditorAppToolset.CaptureViewport`
- `EditorAppToolset.StartPIE`
- `SceneTools.find_actors`
- `EditorAppToolset.StopPIE`

## Good Search Terms

Use Fab filters for `Free`, `Unreal Engine`, and the closest supported UE version. Useful searches:

- `stylized arena modular`
- `stylized dungeon props`
- `stylized barrels crates`
- `fire niagara`
- `magic projectile vfx`
- `caster animation`
- `top down environment`
- `arena props`

## Sources

- Epic documentation: `Fab Window in Unreal Engine`
- Epic documentation: `Purchasing and Downloading Assets in Fab`
- Epic documentation: `Free Epic Games Content for Unreal Engine`
- Fab free asset search: `https://www.fab.com/search?ui_filter_price=1&is_free=1`
