# Games by Hyper 2026.

"""Tool manifest and surface validation helpers."""

import ast
import json
import sys
from pathlib import Path


TOOLS_DIR = Path(__file__).resolve().parent
STATIC_MANIFEST_NAME = "tool_manifest.json"


TOOLSET_DEFINITIONS = {
    "scene": {
        "title": "Scene and Actors",
        "description": "Inspect, spawn, transform, group, query, and capture actors in the active level.",
        "modules": ["actor_tools", "actor_extended_tools", "scene_tools", "scene_query_tools", "level_tools", "level_extended_tools", "level_design_tools", "editor_tools", "qol_tools", "qol_extra_tools", "qol_extended_tools"],
        "workflow": [
            "Inspect actors before editing transforms or properties.",
            "Use author_scene_plan for multi-actor level edits so spawn, transform, material, component, attachment, and selection changes stay together.",
            "Prefer scene query tools for spatial selection instead of broad actor dumps.",
            "Use batch or transaction-aware commands for multi-actor edits.",
        ],
    },
    "editor": {
        "title": "Editor Control",
        "description": "Control editor state, plugins, config, subsystems, viewport camera, console commands, and extension modules.",
        "modules": ["config_tools", "extension_module_tools", "editor_prefs_tools", "python_extra_tools"],
        "workflow": [
            "Check editor state before commands that depend on the active map or selection.",
            "Prefer explicit config tools over ad hoc Python for project settings.",
            "Use extension-module tools only after confirming the relevant plugin is enabled.",
        ],
    },
    "blueprint": {
        "title": "Blueprint Authoring",
        "description": "Create, inspect, wire, validate, compile, and lay out Blueprint graphs.",
        "modules": ["blueprint_tools", "blueprint_extended_tools", "graph_layout_tools", "reflection_tools", "reflection_extra_tools"],
        "workflow": [
            "Inspect graph structure and exact pin names before editing.",
            "Run validation after graph edits and compile before reporting success.",
            "Use reflection/property discovery before setting unknown asset fields.",
        ],
    },
    "ui": {
        "title": "UMG and UI",
        "description": "Create and edit Widget Blueprints, widget trees, layout, bindings, and UI properties.",
        "modules": ["ui_tools", "ui_extended_tools", "editor_utility_tools"],
        "workflow": [
            "Inspect widget tree and slot classes before changing layout.",
            "Use author_widget_plan for full screens or menus instead of many separate widget/property calls.",
            "Discover exact widget and slot property names before setting them.",
            "Compile Widget Blueprints after structural edits.",
        ],
    },
    "assets": {
        "title": "Assets and Content Browser",
        "description": "Browse, inspect, import, create, modify, and audit project assets.",
        "modules": ["asset_tools", "advanced_asset_tools", "asset_graph_tools", "data_asset_tools", "file_system_tools", "media_tools", "mesh_tools", "geometry_tools"],
        "workflow": [
            "Use filtered asset browsing before loading or deep-inspecting assets.",
            "Use inspect_asset_context before edits when an agent needs info, references, size, and optional validation together.",
            "Use author_data_plan for DataTable, DataAsset, CurveTable, StringTable, GameplayTag, row, and ability setup.",
            "Prefer structured asset info for follow-up edits.",
            "Save dirty packages after creation or import workflows.",
        ],
    },
    "rendering": {
        "title": "Materials, Lighting, and Capture",
        "description": "Edit materials, lighting, post-process, captures, debug drawing, and rendering-related assets.",
        "modules": ["material_tools", "material_extended_tools", "lighting_tools", "lighting_extended_tools", "capture_tools", "runtime_capture_tools", "debug_draw_tools"],
        "workflow": [
            "Inspect material parameters before setting values.",
            "Use author_material_plan for create-instance-parameter-assign workflows so agents do not drift across many small calls.",
            "Use author_lighting_plan for sky, fog, reflection, light-color, atmosphere, skylight, and lighting-build workflows.",
            "Use captures for visual verification after lighting or material changes.",
            "Keep broad render changes grouped so they can be undone together.",
        ],
    },
    "animation": {
        "title": "Animation and Characters",
        "description": "Work with characters, animation assets, IK, Control Rig, Pose Search, Motion Matching, and retargeting.",
        "modules": ["character_tools", "animation_tools", "animation_deep_tools", "animation_editing_tools", "anim_keyframe_tools", "ikrig_tools", "controlrig_tools", "controlrig_extended_tools", "pose_search_tools", "chooser_tools", "livelink_tools"],
        "workflow": [
            "Inspect skeletons, rigs, and schemas before creating dependent assets.",
            "Use author_animation_plan for multi-step animation setup involving assets, notifies, root motion, playback, IK, or retarget checks.",
            "Validate generated animation assets after structural edits.",
            "Use focused search tools for bones, notifies, curves, and retarget data.",
        ],
    },
    "cinematics": {
        "title": "Sequencer and Cinematics",
        "description": "Create and edit sequences, cameras, movie-render workflows, camera rigs, subsequences, and cinematic timing.",
        "modules": ["sequencer_tools", "sequencer_extended_tools"],
        "workflow": [
            "Inspect sequence bindings and tracks before adding or modifying sections.",
            "Use author_sequence_plan for cinematic creation flows that create/open a sequence, bind actors, configure settings, and add transform keys.",
            "Use camera/capture verification after cinematic edits.",
            "Keep render and sequencing settings explicit in the tool call.",
        ],
    },
    "systems": {
        "title": "Gameplay Systems",
        "description": "AI, GAS, StateTree, MetaSound, EQS, networking, enhanced input, PCG, and gameplay data systems.",
        "modules": ["ai_tools", "gas_material_bt_browser_tools", "statetree_metasound_tools", "statetree_metasound_eqs_tools", "networking_tools", "enhanced_input_tools", "pcg_tools", "audio_tools", "audio_extended_tools", "physics_tools", "physics_extended_tools"],
        "workflow": [
            "Use validate/info operations before and after edits to stateful systems.",
            "Use author_input_plan for Enhanced Input setup, author_ai_plan for AI setup, author_pcg_plan for PCG setup, author_audio_plan for level audio, author_physics_plan for collision/physics, and author_networking_plan for replication/networking.",
            "Prefer domain-specific tools over generic property writes for complex assets.",
            "Keep creation and validation in the same workflow where possible.",
        ],
    },
    "vfx": {
        "title": "Niagara and VFX",
        "description": "Create, inspect, and edit Niagara systems and visual effect assets.",
        "modules": ["niagara_tools"],
        "workflow": [
            "Inspect system emitters/modules before changing parameters.",
            "Use author_niagara_plan for VFX creation flows that create systems/emitters, spawn actors, set parameters, and inspect readiness.",
            "Validate or compile after stack/module edits when available.",
            "Prefer small targeted edits over broad system rewrites.",
        ],
    },
    "project": {
        "title": "Project, Build, and Diagnostics",
        "description": "Run health checks, logs, packaging, testing, source control, console commands, localization, and C++ helpers.",
        "modules": ["system_tools", "diagnostics_tools", "log_tools", "console_tools", "packaging_testing_tools", "project_extended_tools", "profiling_tools", "git_tools", "source_control_extra_tools", "localization_tools", "cpp_tools", "editor_prefs_tools"],
        "workflow": [
            "Run health checks before expensive build or packaging steps.",
            "Read the latest log after failed compile, PIE, or automation actions.",
            "Keep source-control operations explicit and user-visible.",
        ],
    },
    "knowledge": {
        "title": "Knowledge and Workflows",
        "description": "Use project knowledge, contextual memory, workflow recipes, command inbox, quarantine, and audit helpers.",
        "modules": ["knowledge_tools", "context_tools", "workflow_tools", "command_inbox_tools", "quarantine_tools", "audit_tools", "tool_manifest_tools", "discovery_tools"],
        "workflow": [
            "Search existing knowledge before broad rescans.",
            "Use workflows for repeated multi-step editor tasks.",
            "Use audit/quarantine tools when changes need traceability.",
        ],
    },
}


def _toolset_for_module(module: str) -> str:
    for name, info in TOOLSET_DEFINITIONS.items():
        if module in info["modules"]:
            return name
    return "misc"


def _build_toolsets(tools: list[dict]) -> dict:
    grouped: dict[str, dict] = {}
    for tool in tools:
        name = _toolset_for_module(tool.get("module", ""))
        definition = TOOLSET_DEFINITIONS.get(name, {
            "title": "Miscellaneous",
            "description": "Tools that are not yet assigned to a curated toolset.",
            "modules": [],
            "workflow": [],
        })
        entry = grouped.setdefault(name, {
            "name": name,
            "title": definition["title"],
            "description": definition["description"],
            "modules": [],
            "tool_count": 0,
            "tools": [],
            "workflow": definition["workflow"],
        })
        module = tool.get("module", "")
        if module and module not in entry["modules"]:
            entry["modules"].append(module)
        entry["tool_count"] += 1
        entry["tools"].append({
            "name": tool.get("name", ""),
            "module": module,
            "input_schema": tool.get("input_schema", {}),
            "output_schema": tool.get("output_schema", {}),
            "summary": tool.get("summary", ""),
        })

    for entry in grouped.values():
        entry["modules"].sort()
        entry["tools"].sort(key=lambda item: (item["module"], item["name"]))

    return dict(sorted(grouped.items()))


def _annotation_to_string(node: ast.AST | None) -> str:
    if node is None:
        return ""
    try:
        return ast.unparse(node)
    except Exception:
        return ""


def _default_to_string(node: ast.AST | None) -> str:
    if node is None:
        return ""
    try:
        return ast.literal_eval(node)
    except Exception:
        try:
            return ast.unparse(node)
        except Exception:
            return ""


def _schema_type_for(annotation: str) -> str:
    normalized = annotation.replace("typing.", "").replace(" | None", "").replace("None | ", "")
    lowered = normalized.lower()
    if lowered in ("str", "string"):
        return "string"
    if lowered in ("int",):
        return "integer"
    if lowered in ("float", "double"):
        return "number"
    if lowered in ("bool", "boolean"):
        return "boolean"
    if lowered.startswith(("list", "tuple", "set")) or lowered == "array":
        return "array"
    if lowered.startswith(("dict", "mapping")):
        return "object"
    return "string"


def _extract_arg_descriptions(docstring: str) -> dict[str, str]:
    descriptions: dict[str, str] = {}
    in_args = False
    current_name = ""
    for raw_line in docstring.splitlines():
        stripped = raw_line.strip()
        if stripped in ("Args:", "Arguments:", "Parameters:"):
            in_args = True
            current_name = ""
            continue
        if in_args and stripped.endswith(":") and not raw_line.startswith((" ", "\t")):
            break
        if not in_args or not stripped:
            continue

        if ":" in stripped and not stripped.startswith("-"):
            name, desc = stripped.split(":", 1)
            name = name.strip()
            if name.isidentifier():
                current_name = name
                descriptions[current_name] = desc.strip()
                continue

        if current_name:
            descriptions[current_name] = (descriptions[current_name] + " " + stripped).strip()
    return descriptions


def _signature_for(node: ast.AsyncFunctionDef | ast.FunctionDef) -> list[dict]:
    args = node.args.args
    defaults = [None] * (len(args) - len(node.args.defaults)) + list(node.args.defaults)
    descriptions = _extract_arg_descriptions(ast.get_docstring(node) or "")
    params = []
    for arg, default in zip(args, defaults):
        annotation = _annotation_to_string(arg.annotation)
        param = {
            "name": arg.arg,
            "type": annotation,
            "required": default is None,
            "default": _default_to_string(default),
        }
        if descriptions.get(arg.arg):
            param["description"] = descriptions[arg.arg]
        params.append(param)
    return params


def _input_schema_for(parameters: list[dict]) -> dict:
    properties = {}
    required = []
    for param in parameters:
        name = param["name"]
        schema = {"type": _schema_type_for(param.get("type", ""))}
        if param.get("description"):
            schema["description"] = param["description"]
        if param.get("default") not in ("", None):
            schema["default"] = param["default"]
        properties[name] = schema
        if param.get("required"):
            required.append(name)

    result = {
        "type": "object",
        "properties": properties,
        "additionalProperties": False,
    }
    if required:
        result["required"] = required
    return result


def _output_schema_for(return_type: str) -> dict:
    return {"type": _schema_type_for(return_type or "str")}


def _discover_tools() -> list[dict]:
    tools = []
    for path in sorted(TOOLS_DIR.glob("*.py")):
        if path.name == "__init__.py":
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError as exc:
            tools.append({
                "module": path.stem,
                "name": "__syntax_error__",
                "error": str(exc),
            })
            continue

        for node in tree.body:
            if not isinstance(node, (ast.AsyncFunctionDef, ast.FunctionDef)) or not node.name.startswith("register_"):
                continue
            for child in node.body:
                if not isinstance(child, (ast.AsyncFunctionDef, ast.FunctionDef)) or child.name.startswith("_"):
                    continue
                docstring = ast.get_docstring(child) or ""
                parameters = _signature_for(child)
                return_type = _annotation_to_string(child.returns)
                tools.append({
                    "module": path.stem,
                    "toolset": _toolset_for_module(path.stem),
                    "name": child.name,
                    "summary": docstring.strip().splitlines()[0] if docstring else "",
                    "docstring": docstring,
                    "parameters": parameters,
                    "input_schema": _input_schema_for(parameters),
                    "return_type": return_type,
                    "output_schema": _output_schema_for(return_type),
                    "line": child.lineno,
                })
    return tools


def _manifest() -> dict:
    tools = _discover_tools()
    if not tools:
        static = _load_static_manifest()
        if static:
            static.setdefault("source", "static_manifest")
            static.setdefault("toolsets", _build_toolsets(static.get("tools", [])))
            return static

    duplicate_names = sorted(name for name in {t["name"] for t in tools} if sum(1 for t in tools if t["name"] == name) > 1)
    modules = sorted({t["module"] for t in tools})
    missing_summaries = sorted(t["name"] for t in tools if not t.get("summary"))
    return {
        "source": "filesystem_scan",
        "tool_count": len(tools),
        "module_count": len(modules),
        "duplicate_names": duplicate_names,
        "missing_summaries": missing_summaries,
        "modules": modules,
        "toolsets": _build_toolsets(tools),
        "tools": tools,
    }


def _load_static_manifest() -> dict | None:
    candidates = [
        TOOLS_DIR.parent / STATIC_MANIFEST_NAME,
        Path(getattr(sys, "_MEIPASS", "")) / STATIC_MANIFEST_NAME if getattr(sys, "_MEIPASS", "") else None,
        Path(sys.executable).resolve().parent / STATIC_MANIFEST_NAME if getattr(sys, "frozen", False) else None,
        Path(__file__).resolve().parent.parent / STATIC_MANIFEST_NAME,
    ]
    for candidate in candidates:
        if not candidate or not candidate.is_file():
            continue
        try:
            data = json.loads(candidate.read_text(encoding="utf-8"))
        except Exception:
            continue
        if int(data.get("tool_count", 0)) > 0 and isinstance(data.get("tools"), list):
            data["source"] = f"static_manifest:{candidate}"
            return data
    return None


def register_tool_manifest_tools(server, ue5):

    @server.tool()
    async def list_tool_manifest(module: str = "") -> str:
        """List HyperAgent MCP tools with module, name, summary, and source line."""
        manifest = _manifest()
        if module:
            manifest["tools"] = [t for t in manifest["tools"] if t["module"] == module]
            manifest["tool_count"] = len(manifest["tools"])
        return json.dumps(manifest, indent=2)

    @server.tool()
    async def describe_tool(tool_name: str) -> str:
        """Describe one HyperAgent MCP tool by name."""
        matches = [t for t in _manifest()["tools"] if t["name"] == tool_name]
        return json.dumps({"tool_name": tool_name, "matches": matches}, indent=2)

    @server.tool()
    async def list_toolsets() -> str:
        """List curated HyperAgent toolsets with workflow guidance and tool counts."""
        manifest = _manifest()
        toolsets = manifest.get("toolsets", {})
        compact = {
            "toolset_count": len(toolsets),
            "tool_count": manifest.get("tool_count", 0),
            "toolsets": [
                {
                    "name": info["name"],
                    "title": info["title"],
                    "description": info["description"],
                    "tool_count": info["tool_count"],
                    "modules": info["modules"],
                    "workflow": info["workflow"],
                }
                for info in toolsets.values()
            ],
        }
        return json.dumps(compact, indent=2)

    @server.tool()
    async def describe_toolset(toolset_name: str) -> str:
        """Describe one curated toolset, including tools and recommended workflow."""
        manifest = _manifest()
        toolsets = manifest.get("toolsets", {})
        key = toolset_name.strip().lower()
        if key not in toolsets:
            return json.dumps({
                "success": False,
                "error": f"Unknown toolset: {toolset_name}",
                "available_toolsets": sorted(toolsets.keys()),
            }, indent=2)
        return json.dumps(toolsets[key], indent=2)

    @server.tool()
    async def recommend_toolsets(task: str) -> str:
        """Recommend likely HyperAgent toolsets for a task description."""
        manifest = _manifest()
        query = task.lower()
        scored = []
        for name, info in manifest.get("toolsets", {}).items():
            haystack = " ".join([
                name,
                info.get("title", ""),
                info.get("description", ""),
                " ".join(info.get("modules", [])),
                " ".join(tool.get("name", "") + " " + tool.get("summary", "") for tool in info.get("tools", [])),
            ]).lower()
            score = sum(1 for token in set(query.replace("_", " ").split()) if len(token) > 2 and token in haystack)
            if score:
                scored.append((score, info))
        scored.sort(key=lambda item: (-item[0], item[1]["name"]))
        return json.dumps({
            "task": task,
            "recommendations": [
                {
                    "name": info["name"],
                    "title": info["title"],
                    "description": info["description"],
                    "tool_count": info["tool_count"],
                    "workflow": info["workflow"],
                    "top_tools": info["tools"][:12],
                    "score": score,
                }
                for score, info in scored[:5]
            ],
        }, indent=2)

    @server.tool()
    async def export_tool_schema(module: str = "") -> str:
        """Export machine-readable tool names, summaries, parameters, and return types."""
        manifest = _manifest()
        tools = manifest["tools"]
        if module:
            tools = [t for t in tools if t["module"] == module]
        schema = {
            "tool_count": len(tools),
            "module": module,
            "tools": [
                {
                    "name": t["name"],
                    "module": t["module"],
                    "summary": t.get("summary", ""),
                    "parameters": t.get("parameters", []),
                    "input_schema": t.get("input_schema", {}),
                    "return_type": t.get("return_type", ""),
                    "output_schema": t.get("output_schema", {}),
                }
                for t in tools
            ],
        }
        return json.dumps(schema, indent=2)

    @server.tool()
    async def export_tool_manifest() -> str:
        """Write the current tool manifest to Saved/HyperAgent/context/tool_manifest.json."""
        state = await ue5.send_command("get_editor_state", {})
        if not state.get("success"):
            return f"Error: {state.get('error', 'Could not resolve editor state')}"
        saved_dir = Path(state["result"]["saved_dir"])
        out_dir = saved_dir / "HyperAgent" / "context"
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / "tool_manifest.json"
        out_path.write_text(json.dumps(_manifest(), indent=2), encoding="utf-8")
        return json.dumps({"success": True, "path": str(out_path), "tool_count": _manifest()["tool_count"]}, indent=2)

    @server.tool()
    async def validate_tool_surface() -> str:
        """Validate tool surface count, syntax-error scan, and duplicate tool names."""
        manifest = _manifest()
        syntax_errors = [t for t in manifest["tools"] if t["name"] == "__syntax_error__"]
        missing_schemas = sorted(t["name"] for t in manifest["tools"] if t["name"] != "__syntax_error__" and not t.get("input_schema"))
        uncategorized_modules = sorted({
            t.get("module", "")
            for t in manifest["tools"]
            if t.get("toolset") == "misc" or _toolset_for_module(t.get("module", "")) == "misc"
        })
        result = {
            "success": bool(manifest["tool_count"]) and not syntax_errors and not manifest["duplicate_names"] and not missing_schemas and not uncategorized_modules,
            "tool_count": manifest["tool_count"],
            "module_count": manifest["module_count"],
            "toolset_count": len(manifest.get("toolsets", {})),
            "source": manifest.get("source", ""),
            "duplicate_names": manifest["duplicate_names"],
            "missing_summaries": manifest["missing_summaries"],
            "missing_schemas": missing_schemas,
            "uncategorized_modules": uncategorized_modules,
            "syntax_errors": syntax_errors,
        }
        return json.dumps(result, indent=2)
