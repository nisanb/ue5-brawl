# BrawlArena — MCP & AgentSkills Workflow

How the UE 5.8 **ModelContextProtocol** plugin, **AgentSkills**, the **`brawlarena-dev`** Claude Code
subagent, and the human developer fit together.

---

## 1. What the MCP currently exposes (verified 2026-06-27)
The MCP server is live at `http://127.0.0.1:8000/mcp` (config in `.mcp.json`). Probing it:

- `list_toolsets` → returns **only** `ToolsetRegistry.AgentSkillToolset`.
- `AgentSkillToolset` tools: **ListSkills, GetSkills, CreateSkill, UpdateSkill**.
- `ListMcpResources` → none.

**Implication:** there is currently **no direct editor-actuation toolset** (no "spawn actor",
"create blueprint", "set property" tools exposed). The MCP's available surface today is
**authoring AgentSkills** — instruction assets stored in the project that the in-editor AI assistant
(and humans/agents) read to know *how* to perform tasks consistently.

> If/when more toolsets are registered (Epic is expanding the plugin), re-run `list_toolsets` and
> `describe_toolset` and update this doc. Build the workflow to take advantage of them when present.

## 1b. Unlocking the native actuation tools (FREE — no paid plugin needed)
We only saw `AgentSkillToolset` because the native `ModelContextProtocol` plugin **does not implement
tools itself** — it discovers them from the **Toolset Registry**, and the **`AllToolsets`** plugin must
be enabled to expose them. The shipped toolsets are largely **Python-authored**, so the Python plugin
is required too. Once enabled, UE 5.8 natively exposes **hundreds of tools across 30+ toolsets**:
actors, blueprints, materials, Niagara, **Gameplay Ability System**, Sequencer, widgets, Control Rig,
State Trees, automation testing, and more.

**Do NOT buy the Fab/ArtStation "Unreal MCP Server — 370+ tools" ($99).** The built-in plugin covers
the same ground for free. (Free OSS alternative if ever needed: **VibeUE**.)

**Enable steps (done in `BrawlArena.uproject`):** added plugins `AllToolsets`, `PythonScriptPlugin`,
`EditorScriptingUtilities` (alongside the already-enabled `ModelContextProtocol`).
**Then:** restart the Unreal Editor so the plugins load (verify in *Edit → Plugins*). Ensure the MCP
server is running (*Edit → Editor Preferences → Model Context Protocol*, enable auto-start, or run
console `ModelContextProtocol.StartServer`). To (re)generate the client config:
`ModelContextProtocol.GenerateClientConfig ClaudeCode`.
**Verify:** re-run `mcp__unreal-mcp__list_toolsets` — it should now list many toolsets (SceneTools,
ActorTools, MaterialInstanceTools, ObjectTools, GAS, Niagara, etc.). Then `describe_toolset` each one
you need before calling its tools.

## 2. The division of labor
```
┌─────────────────────┐   delegates feature work   ┌──────────────────────────┐
│  You + Claude Code  │ ─────────────────────────▶ │  brawlarena-dev (sonnet)  │
│  (orchestrator)     │                            │  UE BP/C++ engineer agent │
└─────────────────────┘                            └──────────┬───────────────┘
        │ creates/updates                                      │ reads
        ▼                                                      ▼
┌─────────────────────┐    consumed by    ┌──────────────────────────────────┐
│  AgentSkills (MCP)  │ ────────────────▶ │  In-editor UE AI assistant /      │
│  project conventions│                   │  human dev performing edits       │
└─────────────────────┘                   └──────────────────────────────────┘
```

- **AgentSkills** = the *shared playbook* living inside the UE project. They encode conventions
  (naming, GAS patterns, VFX-via-GameplayCue, Definition of Done) and step-by-step procedures
  (create a hero, add an ability, set up Niagara). They are the durable "memory" the editor's
  assistant uses.
- **`brawlarena-dev`** = the Claude Code subagent that actually writes C++/Blueprint, runs the
  editor/build, and tests. It reads the Docs + AgentSkills and follows them.
- **Human/Launcher** = does the things automation can't yet: acquiring Fab/Mixamo assets, on-device
  packaging, GUI-only editor actions when no MCP tool exists.

## 3. Using the AgentSkillToolset (call signature)
Via Claude Code's MCP bridge:
```
tool: mcp__unreal-mcp__call_tool
  toolset_name: "ToolsetRegistry.AgentSkillToolset"
  tool_name:    "ListSkills" | "GetSkills" | "CreateSkill" | "UpdateSkill"
  arguments:    { ...matching the tool's input schema... }
```
- `CreateSkill(folderPath, assetName, description, details.instructions)` → creates
  `/Game/<folder>/<assetName>.<assetName>_C`.
- `UpdateSkill(skillPath, description, details.instructions)` — **only after explicit user OK.**
- Skills are stored under `/Game/Skills/` by convention here.

## 4. Authored AgentSkills (current set)
Created in `/Game/Skills/`:
- **BrawlArena_ProjectOverview** — what the game is, conventions, Definition of Done, where docs live.
- **CreateHeroCharacter** — procedure to add a new playable hero (C++ base → BP, AnimBP, data asset).
- **CreateGASAbility** — procedure to author a GAS ability (class, GE, tags, cue) end-to-end.
- **SetupNiagaraGameplayCueVFX** — how to make combat VFX that replicate (Niagara + GameplayCue).

Keep these in sync with `Docs/` — the Docs are the long form, the skills are the actionable checklist.

## 5. Recommended day-to-day loop
1. Pick the current milestone task from [Roadmap.md](Roadmap.md).
2. Delegate to `brawlarena-dev` with a precise goal + acceptance criteria.
3. Agent reads relevant Doc + AgentSkill, implements (C++/BP), and **tests in multiplayer PiE**.
4. Agent reports back with what it changed and verification evidence.
5. You review; update Roadmap checkboxes; if a new repeatable procedure emerged, capture it as a new
   AgentSkill (with your OK).

## 5b. MCP gotchas discovered in practice (keep current)
- **No `create_level` tool.** To make a new level: build in the currently-open level, then
  `AssetTools.move("/Temp/Untitled_1", "/Game/BrawlArena/Maps/<Name>")` (after `save_assets`).
  Both calls return true; the level lands at the target path.
- **Default new level is the Open World template** (Landscape + World Partition + HLOD + streaming
  proxies) — *not ideal for a compact mobile arena*. Either delete the `Landscape`/`LandscapeStreamingProxy`
  actors after building, or start from a Blank/Default level. Revisit non-WP level choice in the M6 mobile pass.
- **`SceneTools.CaptureViewport` requires `captureTransform`** even though it reads as optional; always pass it.
  The returned base64 PNG is huge (~1.4M chars) — extract metadata separately, don't dump the image into context.
- **Standard PIE exits immediately with no GameMode.** Until `ABAGameMode` exists, verify level load with
  **PIE Simulate** mode instead.
- **`UMGToolSet`/widgets:** always `ObjectTools.list_properties(widget)` first — property names vary per
  widget class and cannot be guessed; `set_properties` silently fails on wrong names.

## 6. When you need an editor action the MCP can't do
Until actuation toolsets exist, the agent should:
- Write the **C++** (fully automatable via files + build) — prefer pushing logic into code.
- For Blueprint/asset GUI steps, produce a **precise click-by-click checklist** for the human, OR
  generate the asset via C++/Python (`py` automation / Editor Utility) where possible.
- Note the gap in the relevant doc so we can automate it once a tool lands.
