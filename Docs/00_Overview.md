# BrawlArena — Documentation Index

**BrawlArena** is a 3v3, top-down/over-the-shoulder 3D arena brawler for mobile (iOS/Android),
inspired by *Brawl Stars* but rendered in full 3D with Unreal Engine 5.8. Fast matches
(~2–3 min), character-based combat with unique abilities, flashy magic/weapon VFX, and a
roster that starts with a single **Mage** character.

## Vision in one line
> Pick a hero, drop into a small arena, and out-play two enemies with skill-shots, dashes, and
> ultimate abilities in matches short enough for a bus ride.

## Document map

| Doc | Purpose |
|-----|---------|
| [GameDesignDocument.md](GameDesignDocument.md) | The "what & why" — pillars, modes, combat, economy, UX |
| [TechnicalArchitecture.md](TechnicalArchitecture.md) | The "how" — C++/Blueprint split, GAS, replication, mobile perf |
| [AssetSourcingGuide.md](AssetSourcingGuide.md) | Where to get free art/anim/VFX and how to import it |
| [Fab_HowTo.md](Fab_HowTo.md) | Step-by-step: browse free assets on Fab.com & install into the project |
| [Roadmap.md](Roadmap.md) | Milestones from prototype to first playable |
| [Characters/Mage_Pyra.md](Characters/Mage_Pyra.md) | Full spec of the first character + abilities + VFX |
| [MCP_Workflow.md](MCP_Workflow.md) | How the UE5.8 MCP + AgentSkills + the dev agent fit together |

## Current project status (as of 2026-06-27)
- UE 5.8 project scaffolded at `BrawlArena.uproject` (Modeling Tools, **ModelContextProtocol**, Terminal plugins enabled).
- MCP server live at `http://127.0.0.1:8000/mcp`. **Only the `AgentSkillToolset` is currently exposed**
  (list/get/create/update AgentSkills). No direct actor/blueprint actuation tools are registered yet —
  see [MCP_Workflow.md](MCP_Workflow.md) for what this means and the fallback workflow.
- No game code/Blueprints yet. This documentation set is the blueprint for building it.

## How to use this repo with Claude Code
1. The **`brawlarena-dev`** subagent (`.claude/agents/brawlarena-dev.md`) is your in-project UE engineer.
   Delegate feature work to it.
2. In-editor work is captured as **AgentSkills** (created through the MCP) so the UE assistant and the
   dev agent share the same conventions.
3. Always follow the **Definition of Done** in [TechnicalArchitecture.md](TechnicalArchitecture.md#definition-of-done)
   before marking a feature complete.
