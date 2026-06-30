# Games by Hyper 2026.

"""
Blueprint graph manipulation tools for UE5 MCP.
Add nodes, connect pins, inspect graphs, set values, remove nodes, compile.
"""

import json
from mcp.server.fastmcp import FastMCP
from hyper_connection import HyperConnection


_MAX_OUTPUT_CHARS = 20_000  # Keep under Copilot CLI's output limit (~24 KB)


_NODE_TYPE_ALIASES = {
    "call": "CallFunction",
    "callfunction": "CallFunction",
    "call_function": "CallFunction",
    "function": "CallFunction",
    "event": "Event",
    "customevent": "CustomEvent",
    "custom_event": "CustomEvent",
    "variableget": "VariableGet",
    "variable_get": "VariableGet",
    "get": "VariableGet",
    "variableset": "VariableSet",
    "variable_set": "VariableSet",
    "set": "VariableSet",
    "branch": "Branch",
    "if": "Branch",
    "createwidget": "CreateWidget",
    "create_widget": "CreateWidget",
    "self": "Self",
    "cast": "Cast",
    "macro": "MacroInstance",
    "macroinstance": "MacroInstance",
    "macro_instance": "MacroInstance",
    "return": "FunctionResult",
    "functionresult": "FunctionResult",
    "function_result": "FunctionResult",
}


def _load_json(value, default, field_name: str):
    if value in (None, ""):
        return default
    if isinstance(value, str):
        try:
            return json.loads(value)
        except Exception as exc:
            raise ValueError(f"Invalid JSON for {field_name}: {exc}") from exc
    return value


def _normalize_graph_node(node: dict) -> dict:
    """Accept agent-friendly graph node aliases and emit the native schema."""
    if not isinstance(node, dict):
        return node
    out = dict(node)
    if "temp_id" not in out:
        for key in ("id", "node_id", "ref", "name"):
            if out.get(key):
                out["temp_id"] = str(out[key])
                break
    if "node_type" not in out:
        for key in ("type", "kind", "node"):
            if out.get(key):
                raw_type = str(out[key])
                out["node_type"] = _NODE_TYPE_ALIASES.get(raw_type.replace(" ", "").lower(), raw_type)
                break
    else:
        raw_type = str(out["node_type"])
        out["node_type"] = _NODE_TYPE_ALIASES.get(raw_type.replace(" ", "").lower(), raw_type)
    if "function_name" not in out:
        for key in ("function", "call", "method"):
            if out.get(key):
                out["function_name"] = str(out[key])
                break
    if "event_name" not in out and out.get("event"):
        out["event_name"] = str(out["event"])
    if "variable_name" not in out and out.get("variable"):
        out["variable_name"] = str(out["variable"])
    if "target_class" not in out:
        for key in ("class", "owner_class", "target"):
            if out.get(key):
                out["target_class"] = str(out[key])
                break
    return out


def _normalize_connection(conn: dict) -> dict:
    if not isinstance(conn, dict):
        return conn
    out = dict(conn)
    if "source_node" not in out:
        for key in ("from_node", "from", "src_node", "source"):
            if out.get(key):
                out["source_node"] = out[key]
                break
    if "target_node" not in out:
        for key in ("to_node", "to", "dst_node", "target", "dest_node"):
            if out.get(key):
                out["target_node"] = out[key]
                break
    if "source_pin" not in out:
        for key in ("from_pin", "src_pin", "output_pin", "out"):
            if out.get(key):
                out["source_pin"] = out[key]
                break
    if "target_pin" not in out:
        for key in ("to_pin", "dst_pin", "input_pin", "dest_pin", "in"):
            if out.get(key):
                out["target_pin"] = out[key]
                break
    return out


def _normalize_graph_build(build: dict) -> dict:
    out = dict(build)
    nodes = _load_json(out.get("nodes", []), [], "nodes")
    connections = _load_json(out.get("connections", []), [], "connections")
    comments = _load_json(out.get("comments", []), [], "comments")
    if not isinstance(nodes, list):
        raise ValueError("nodes must be a JSON array")
    if not isinstance(connections, list):
        raise ValueError("connections must be a JSON array")
    if not isinstance(comments, list):
        raise ValueError("comments must be a JSON array")
    out["nodes"] = [_normalize_graph_node(node) for node in nodes]
    out["connections"] = [_normalize_connection(conn) for conn in connections]
    out["comments"] = comments
    return out


def _summarize_graph(data: dict) -> dict:
    """Reduce a full blueprint graph response to a compact summary.

    Includes ALL pins with their direction and connection status so the AI
    knows what pins are available for wiring.
    """
    compact = {"blueprint": data.get("blueprint", ""), "graph_count": data.get("graph_count", 0), "graphs": []}
    for g in data.get("graphs", []):
        cg = {"name": g.get("name", ""), "nodes": []}
        for n in g.get("nodes", []):
            cn = {
                "id": n.get("node_id", ""),
                "class": n.get("node_class", ""),
                "title": n.get("title", ""),
                "x": n.get("x", 0),
                "y": n.get("y", 0),
            }
            # Include ALL pins so the AI knows available connections
            pins = []
            for p in n.get("pins", []):
                pin_info = {
                    "name": p.get("name", ""),
                    "dir": p.get("direction", "?")[0],  # I/O
                }
                if p.get("is_connected"):
                    pin_info["connected"] = True
                    # Show what it's connected to
                    links = p.get("connected_to", [])
                    if links:
                        pin_info["links"] = links
                pins.append(pin_info)
            if pins:
                cn["pins"] = pins
            cg["nodes"].append(cn)
        compact["graphs"].append(cg)
    return compact


def register_blueprint_tools(server: FastMCP, ue5: HyperConnection):
    """Register all Blueprint graph manipulation MCP tools."""

    @server.tool()
    async def add_blueprint_node(
        blueprint_path: str,
        node_type: str,
        function_name: str = "",
        event_name: str = "",
        target_class: str = "",
        variable_name: str = "",
        component_name: str = "",
        delegate_name: str = "",
        delegate_class: str = "",
        macro_name: str = "",
        macro_library: str = "",
        graph_name: str = "EventGraph",
        x: int = 0,
        y: int = 0,
        connect_to_node_id: str = "",
        connect_to_pin: str = "",
        connect_from_pin: str = "",
    ) -> str:
        """Add a node to a Blueprint's event graph.

        Args:
            blueprint_path: Content path to the Blueprint (e.g. "/Game/Blueprints/BP_MyActor").
            node_type: Type of node. One of: CallFunction, Event, CustomEvent, VariableGet, VariableSet, Branch, CreateWidget, Self, Cast, ComponentBoundEvent, MacroInstance.
            function_name: For CallFunction - the function name (e.g. "AddToViewport", "SetShowMouseCursor", "GetPlayerController").
            event_name: For Event/CustomEvent - the event name (e.g. "ReceiveBeginPlay", "ReceiveTick").
            target_class: For CallFunction - class owning the function. For Cast - the class to cast to.
            variable_name: For VariableGet/VariableSet - name of the variable.
            component_name: For ComponentBoundEvent - name of the component/widget (e.g. "Btn_Play").
            delegate_name: For ComponentBoundEvent - name of the delegate (e.g. "OnClicked").
            delegate_class: For ComponentBoundEvent - class owning the delegate (default: Button).
            macro_name: For MacroInstance - name of the macro. Common: ForLoop, ForEachLoop, ForEachLoopWithBreak, WhileLoop, IsValid, FlipFlop, DoOnce, Gate, DoN, Sequence.
            macro_library: For MacroInstance - custom macro library path. Defaults to StandardMacros.
            graph_name: Which graph to add to (default: "EventGraph").
            x: X position in graph. Use 0 to auto-place below existing nodes. For manual layout: place connected nodes ~350 apart horizontally.
            y: Y position in graph. Use 0 to auto-place below existing nodes. For manual layout: place parallel chains ~300 apart vertically.
            connect_to_node_id: Auto-connect: GUID of an existing node to wire to on spawn. Saves a separate connect call.
            connect_to_pin: Auto-connect: pin name on the existing node to wire to.
            connect_from_pin: Auto-connect: pin name on the NEW node to wire from. If empty, auto-finds a compatible pin.

        Returns:
            JSON with node_id, node_type, title, x, y, list of pins, and auto_connected_pin if auto-connect was used.
        """
        params = {
            "blueprint_path": blueprint_path,
            "node_type": node_type,
            "graph_name": graph_name,
            "x": x,
            "y": y,
        }
        if function_name:
            params["function_name"] = function_name
        if event_name:
            params["event_name"] = event_name
        if target_class:
            params["target_class"] = target_class
        if variable_name:
            params["variable_name"] = variable_name
        if component_name:
            params["component_name"] = component_name
        if delegate_name:
            params["delegate_name"] = delegate_name
        if delegate_class:
            params["delegate_class"] = delegate_class
        if macro_name:
            params["macro_name"] = macro_name
        if macro_library:
            params["macro_library"] = macro_library
        if connect_to_node_id:
            params["connect_to_node_id"] = connect_to_node_id
        if connect_to_pin:
            params["connect_to_pin"] = connect_to_pin
        if connect_from_pin:
            params["connect_from_pin"] = connect_from_pin

        response = await ue5.send_command("add_blueprint_node", params)
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def connect_blueprint_pins(
        blueprint_path: str,
        source_node_id: str,
        source_pin_name: str,
        target_node_id: str,
        target_pin_name: str,
    ) -> str:
        """Connect two pins between Blueprint nodes.

        Args:
            blueprint_path: Content path to the Blueprint.
            source_node_id: GUID of the source node (from add_blueprint_node result).
            source_pin_name: Name of the output pin on the source node.
            target_node_id: GUID of the target node.
            target_pin_name: Name of the input pin on the target node.

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("connect_blueprint_pins", {
            "blueprint_path": blueprint_path,
            "source_node_id": source_node_id,
            "source_pin_name": source_pin_name,
            "target_node_id": target_node_id,
            "target_pin_name": target_pin_name,
        })
        if response.get("success"):
            return response.get("message", "Pins connected")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def connect_blueprint_nodes(
        blueprint_path: str,
        source: str,
        target: str,
    ) -> str:
        """Connect two Blueprint node pins using compact node.pin references.

        This is a friendlier wrapper over connect_blueprint_pins. Node references can be GUIDs,
        internal node names, or node titles when they are unique enough. Pin aliases such as
        execute/exec/input and then/output/completed are accepted by the editor side.

        Args:
            blueprint_path: Content path to the Blueprint.
            source: Source reference in "node.pin" form, e.g. "BeginPlay.then" or "<guid>.ReturnValue".
            target: Target reference in "node.pin" form, e.g. "PrintString.execute".

        Returns:
            Confirmation message or detailed connection error.
        """
        def _split_ref(value: str, label: str) -> tuple[str, str]:
            if "." not in value:
                raise ValueError(f"{label} must be in node.pin form")
            node, pin = value.rsplit(".", 1)
            node = node.strip()
            pin = pin.strip()
            if not node or not pin:
                raise ValueError(f"{label} must include both node and pin")
            return node, pin

        try:
            source_node, source_pin = _split_ref(source, "source")
            target_node, target_pin = _split_ref(target, "target")
        except ValueError as exc:
            return f"Error: {exc}"

        response = await ue5.send_command("connect_blueprint_pins", {
            "blueprint_path": blueprint_path,
            "source_node": source_node,
            "source_pin": source_pin,
            "target_node": target_node,
            "target_pin": target_pin,
        })
        if response.get("success"):
            return json.dumps(response.get("result", response), indent=2, default=str)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def build_blueprint_graph(
        blueprint_path: str,
        nodes: str,
        connections: str = "[]",
        comments: str = "[]",
        graph_name: str = "EventGraph",
        function_name: str = "",
        compile: bool = True,
        layout: str = "grid",
        start_x: int = 0,
        start_y: int = 0,
        x_spacing: int = 350,
        y_spacing: int = 250,
        columns: int = 4,
    ) -> str:
        """Build an entire Blueprint graph in one call: create nodes, wire pins, add comments, optionally compile.

        This is much faster than individual add_blueprint_node + connect_blueprint_pins calls.
        Each node gets a temp_id that connections reference (not GUIDs). Agent-friendly aliases
        are accepted: id/type/function/event/variable/class are normalized to the native fields.

        Args:
            blueprint_path: Content path to the Blueprint.
            nodes: JSON array of node definitions. Each: {"temp_id": "evt", "node_type": "Event", "event_name": "ReceiveBeginPlay", ...}
                   Supports all add_blueprint_node params plus temp_id.
            connections: JSON array of connections. Each: {"source_node": "evt", "source_pin": "then", "target_node": "print", "target_pin": "execute"}
                         Use temp_ids from nodes array. Pin aliases: "execute"/"exec" for input exec, "then"/"output" for output exec.
            comments: JSON array of comment boxes. Each: {"comment": "Setup", "node_ids": ["evt", "print"]} — auto-sizes around listed nodes.
            graph_name: Which graph to build in (default: "EventGraph"). For function graphs, use the function name.
            function_name: If building inside a function graph, pass the function name here. Overrides graph_name. Entry/return nodes are auto-mapped as "entry"/"return" for connections.
            compile: Whether to compile immediately. Set False when building multiple graphs/functions, then call compile_blueprint once at the end.
            layout: Auto-placement mode for nodes without explicit x/y. "grid" wraps after columns; "chain" places all nodes left-to-right.
            start_x: Optional X origin for auto-placement. 0 keeps the editor-side default below existing nodes.
            start_y: Optional Y origin for auto-placement. 0 keeps the editor-side default below existing nodes.
            x_spacing: Horizontal auto-placement spacing.
            y_spacing: Vertical auto-placement spacing.
            columns: Number of columns before wrapping in grid layout.

        Returns:
            Summary JSON with nodes_created, connections_made, compiled status, and per-node results with real node_ids.
        """
        try:
            build = _normalize_graph_build({
                "nodes": nodes,
                "connections": connections,
                "comments": comments,
            })
        except Exception as e:
            return f"Error: {e}"

        # If function_name is provided, use it as graph_name (function graphs are named by function)
        effective_graph = function_name if function_name else graph_name

        response = await ue5.send_command("build_blueprint_graph", {
            "blueprint_path": blueprint_path,
            "graph_name": effective_graph,
            "nodes": build["nodes"],
            "connections": build["connections"],
            "comments": build["comments"],
            "compile": compile,
            "layout": layout,
            "start_x": start_x,
            "start_y": start_y,
            "x_spacing": x_spacing,
            "y_spacing": y_spacing,
            "columns": columns,
        })
        if response.get("success"):
            result = response.get("result", {})
            out = json.dumps(result, indent=2)
            if len(out) > _MAX_OUTPUT_CHARS:
                # Return summary only
                summary = {k: v for k, v in result.items() if k not in ("nodes", "connection_details", "comment_details")}
                return json.dumps(summary, indent=2)
            return out
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def build_blueprint_graph_batch(
        blueprint_path: str,
        graph_builds: str,
        compile_at_end: bool = True,
        save: bool = True,
        default_layout: str = "grid",
    ) -> str:
        """Build multiple Blueprint graphs/functions in one tool call and compile once at the end.

        Use this for fast Blueprint generation when a task touches several functions or event graphs.
        Each graph build uses the same schema as build_blueprint_graph, but compile is forced off for
        intermediate graph edits so UE only compiles after the whole batch is assembled.

        Args:
            blueprint_path: Content path to the Blueprint.
            graph_builds: JSON array. Each item: {"graph_name": "EventGraph" or function name, "nodes": [...], "connections": [...], "comments": [...]}.
            compile_at_end: Whether to call compile_blueprint once after all graph builds.
            save: Whether the final compile_blueprint call should save the Blueprint.
            default_layout: Layout used by builds that do not set layout. "grid" or "chain".

        Returns:
            JSON with per-graph build results and the final compile result.
        """
        try:
            builds = _load_json(graph_builds, [], "graph_builds")
        except Exception as e:
            return f"Error: {e}"
        if not isinstance(builds, list):
            return "Error: graph_builds must be a JSON array"

        graph_results = []
        success_count = 0
        for index, build in enumerate(builds):
            if not isinstance(build, dict):
                return f"Error: graph_builds[{index}] must be an object"
            try:
                build = _normalize_graph_build(build)
            except ValueError as exc:
                return f"Error: {exc}"
            function_name_value = str(build.get("function_name", "") or "")
            graph_name_value = function_name_value or str(build.get("graph_name", "EventGraph") or "EventGraph")

            response = await ue5.send_command("build_blueprint_graph", {
                "blueprint_path": blueprint_path,
                "graph_name": graph_name_value,
                "nodes": build["nodes"],
                "connections": build["connections"],
                "comments": build["comments"],
                "compile": False,
                "layout": build.get("layout", default_layout),
                "start_x": int(build.get("start_x", 0) or 0),
                "start_y": int(build.get("start_y", 0) or 0),
                "x_spacing": int(build.get("x_spacing", 350) or 350),
                "y_spacing": int(build.get("y_spacing", 250) or 250),
                "columns": int(build.get("columns", 4) or 4),
            })

            graph_result = {
                "index": index,
                "graph_name": graph_name_value,
                "success": bool(response.get("success")),
            }
            if response.get("success"):
                success_count += 1
                graph_result["result"] = response.get("result", {})
            else:
                graph_result["error"] = response.get("error", "Unknown error")
                if "result" in response:
                    graph_result["result"] = response.get("result", {})
            graph_results.append(graph_result)

            if not response.get("success"):
                return json.dumps({
                    "success": False,
                    "error": f"Graph build {index} failed; compile was skipped.",
                    "blueprint_path": blueprint_path,
                    "graphs_requested": len(builds),
                    "graphs_built": success_count,
                    "graph_results": graph_results,
                    "compiled": False,
                }, indent=2, default=str)

        compile_response = None
        if compile_at_end:
            compile_response = await ue5.send_command("compile_blueprint", {
                "blueprint_path": blueprint_path,
                "save": save,
            })

        success = success_count == len(builds) and (not compile_at_end or bool(compile_response and compile_response.get("success")))
        return json.dumps({
            "success": success,
            "blueprint_path": blueprint_path,
            "graphs_requested": len(builds),
            "graphs_built": success_count,
            "compiled": bool(compile_at_end and compile_response and compile_response.get("success")),
            "graph_results": graph_results,
            "compile_result": compile_response,
        }, indent=2, default=str)

    @server.tool()
    async def author_blueprint_plan(
        blueprint_path: str,
        plan_json: str,
        compile_at_end: bool = True,
        save: bool = True,
    ) -> str:
        """Apply a full Blueprint authoring plan through one agent tool call.

        This is the fastest route for whole-Blueprint work because the agent provides one structured
        plan and HyperAgent creates variables, components, functions, graphs, defaults, layout hints,
        and the final compile in sequence. Graph node specs accept the same aliases as
        build_blueprint_graph: id/type/function/event/variable/class.

        Args:
            blueprint_path: Content path to the target Blueprint. If plan_json.create is supplied, this can be the expected path.
            plan_json: JSON object with optional keys: create, variables, components, functions, graphs, defaults.
                       functions items can include inputs/outputs/return_type plus nodes/connections/comments.
            compile_at_end: Whether to compile once after the whole plan.
            save: Whether the final compile should save the Blueprint.

        Returns:
            JSON summary with per-step results and final compile status.
        """
        try:
            plan = _load_json(plan_json, {}, "plan_json")
        except Exception as exc:
            return f"Error: {exc}"
        if not isinstance(plan, dict):
            return "Error: plan_json must be a JSON object"

        results: list[dict] = []
        effective_path = blueprint_path

        async def _record(step: str, command: str, params: dict):
            response = await ue5.send_command(command, params)
            entry = {
                "step": step,
                "command": command,
                "success": bool(response.get("success")),
            }
            if response.get("success"):
                entry["result"] = response.get("result", response.get("message", "OK"))
            else:
                entry["error"] = response.get("error", "Unknown error")
                if "result" in response:
                    entry["result"] = response.get("result")
            results.append(entry)
            return response

        create_spec = plan.get("create")
        if isinstance(create_spec, dict):
            name = str(create_spec.get("name") or create_spec.get("blueprint_name") or "").strip()
            path = str(create_spec.get("path") or create_spec.get("asset_path") or "").strip()
            parent_class = str(create_spec.get("parent_class") or "Actor").strip()
            if name:
                params = {"name": name, "parent_class": parent_class}
                if path:
                    params["path"] = path
                response = await _record("create", "create_blueprint", params)
                if response.get("success"):
                    result = response.get("result", {})
                    effective_path = result.get("path") or (f"{path}/{name}" if path else blueprint_path)
                elif create_spec.get("required", True):
                    return json.dumps({"success": False, "blueprint_path": effective_path, "steps": results}, indent=2, default=str)

        for index, variable in enumerate(plan.get("variables", []) or []):
            if not isinstance(variable, dict):
                continue
            name = variable.get("name") or variable.get("variable_name")
            if not name:
                continue
            params = {
                "blueprint_path": effective_path,
                "variable_name": str(name),
                "variable_type": str(variable.get("type") or variable.get("variable_type") or "bool"),
                "instance_editable": bool(variable.get("instance_editable", False)),
            }
            if variable.get("default_value") not in (None, ""):
                params["default_value"] = str(variable.get("default_value"))
            response = await _record(f"variable[{index}]", "create_blueprint_variable", params)
            if not response.get("success") and variable.get("required", True):
                return json.dumps({"success": False, "blueprint_path": effective_path, "steps": results}, indent=2, default=str)

        for index, component in enumerate(plan.get("components", []) or []):
            if not isinstance(component, dict):
                continue
            component_class = component.get("component_class") or component.get("class") or component.get("type")
            if not component_class:
                continue
            params = {"blueprint_path": effective_path, "component_class": str(component_class)}
            if component.get("component_name") or component.get("name"):
                params["component_name"] = str(component.get("component_name") or component.get("name"))
            response = await _record(f"component[{index}]", "add_blueprint_component", params)
            if not response.get("success") and component.get("required", True):
                return json.dumps({"success": False, "blueprint_path": effective_path, "steps": results}, indent=2, default=str)

        graph_builds: list[dict] = []
        for index, function in enumerate(plan.get("functions", []) or []):
            if not isinstance(function, dict):
                continue
            name = function.get("name") or function.get("function_name")
            if not name:
                continue
            params = {
                "blueprint_path": effective_path,
                "function_name": str(name),
                "pure": bool(function.get("pure", False)),
            }
            for key in ("inputs", "outputs"):
                if key in function:
                    try:
                        params[key] = _load_json(function.get(key), [], f"functions[{index}].{key}")
                    except Exception as exc:
                        return f"Error: {exc}"
            if function.get("return_type"):
                params["return_type"] = str(function.get("return_type"))
            response = await _record(f"function[{index}]", "create_blueprint_function", params)
            if not response.get("success") and function.get("required", True):
                return json.dumps({"success": False, "blueprint_path": effective_path, "steps": results}, indent=2, default=str)
            if any(key in function for key in ("nodes", "connections", "comments")):
                build = dict(function)
                build["function_name"] = str(name)
                graph_builds.append(build)

        for graph in plan.get("graphs", []) or []:
            if isinstance(graph, dict):
                graph_builds.append(graph)

        for index, build in enumerate(graph_builds):
            try:
                build = _normalize_graph_build(build)
            except ValueError as exc:
                return f"Error: {exc}"
            graph_name = str(build.get("function_name") or build.get("graph_name") or "EventGraph")
            response = await _record(f"graph[{index}]", "build_blueprint_graph", {
                "blueprint_path": effective_path,
                "graph_name": graph_name,
                "nodes": build["nodes"],
                "connections": build["connections"],
                "comments": build["comments"],
                "compile": False,
                "layout": build.get("layout", "grid"),
                "start_x": int(build.get("start_x", 0) or 0),
                "start_y": int(build.get("start_y", 0) or 0),
                "x_spacing": int(build.get("x_spacing", 350) or 350),
                "y_spacing": int(build.get("y_spacing", 250) or 250),
                "columns": int(build.get("columns", 4) or 4),
            })
            if not response.get("success") and build.get("required", True):
                return json.dumps({"success": False, "blueprint_path": effective_path, "steps": results, "compiled": False}, indent=2, default=str)

        defaults = plan.get("defaults")
        if isinstance(defaults, dict) and defaults:
            response = await _record("defaults", "set_blueprint_defaults", {
                "blueprint_path": effective_path,
                "properties": defaults,
            })
            if not response.get("success"):
                return json.dumps({"success": False, "blueprint_path": effective_path, "steps": results, "compiled": False}, indent=2, default=str)

        compile_response = None
        if compile_at_end:
            compile_response = await _record("compile", "compile_blueprint", {
                "blueprint_path": effective_path,
                "save": save,
            })

        success = all(step.get("success") for step in results) and (not compile_at_end or bool(compile_response and compile_response.get("success")))
        return json.dumps({
            "success": success,
            "blueprint_path": effective_path,
            "step_count": len(results),
            "compiled": bool(compile_at_end and compile_response and compile_response.get("success")),
            "steps": results,
        }, indent=2, default=str)

    @server.tool()
    async def auto_layout_blueprint_graph(
        blueprint_path: str,
        graph_name: str = "EventGraph",
    ) -> str:
        """Auto-layout nodes in a Blueprint graph using topological column placement.

        Arranges nodes left-to-right based on their connection flow (exec and data pins).
        Unconnected nodes are placed in the rightmost column.

        Args:
            blueprint_path: Content path to the Blueprint.
            graph_name: Which graph to layout (default: "EventGraph").

        Returns:
            Summary with number of nodes positioned and columns used.
        """
        response = await ue5.send_command("auto_layout_blueprint_graph", {
            "blueprint_path": blueprint_path,
            "graph_name": graph_name,
        })
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def get_blueprint_graph(
        blueprint_path: str,
        graph_name: str = "",
        format: str = "text",
        summary: bool = True,
    ) -> str:
        """Get the node graph of a Blueprint for inspection.

        format="text" (default) returns ultra-compact text: one line per node with short
        index references (#0, #1...) and only connected pins / defaults. ~70% smaller than JSON.
        format="md" returns same compact text (graphs are not table-friendly).
        format="json" returns structured JSON (use summary=True for compact, False for full detail).

        Args:
            blueprint_path: Content path to the Blueprint.
            graph_name: Specific graph name to inspect (empty = all graphs).
            format: "text" (compact, default), "md" (same as text for graphs), "json" (structured).
            summary: (JSON only) If True, return compact overview. If False, return full pin details.

        Returns:
            Graph data in the requested format.
        """
        params = {"blueprint_path": blueprint_path}
        if graph_name:
            params["graph_name"] = graph_name
        if format in ("text", "md"):
            params["format"] = "text"

        response = await ue5.send_command("get_blueprint_graph", params)
        if not response.get("success"):
            return f"Error: {response.get('error', 'Unknown error')}"

        # Text / Markdown format: C++ returns compact string directly in message
        if format in ("text", "md"):
            text = response.get("message", "")
            if len(text) > _MAX_OUTPUT_CHARS:
                text = text[:_MAX_OUTPUT_CHARS] + f"\n... [truncated — use graph_name to inspect one graph at a time]"
            return text

        data = response.get("result", {})
        if summary:
            data = _summarize_graph(data)
        out = json.dumps(data, indent=2)
        if len(out) > _MAX_OUTPUT_CHARS:
            out = out[:_MAX_OUTPUT_CHARS] + f"\n... [truncated — {len(out):,} chars, limit {_MAX_OUTPUT_CHARS:,}. Use graph_name to inspect one graph at a time]"
        return out

    @server.tool()
    async def set_pin_value(
        blueprint_path: str,
        node_id: str,
        pin_name: str,
        value: str,
    ) -> str:
        """Set a default value on a Blueprint node's pin.

        Args:
            blueprint_path: Content path to the Blueprint.
            node_id: GUID of the node.
            pin_name: Name of the pin to set the value on.
            value: The value to set (as string - e.g. "true", "1.0", class path, etc.).

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("set_pin_value", {
            "blueprint_path": blueprint_path,
            "node_id": node_id,
            "pin_name": pin_name,
            "value": value,
        })
        if response.get("success"):
            return response.get("message", "Pin value set")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def remove_blueprint_node(
        blueprint_path: str,
        node_id: str,
    ) -> str:
        """Remove a node from a Blueprint graph.

        Args:
            blueprint_path: Content path to the Blueprint.
            node_id: GUID of the node to remove.

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("remove_blueprint_node", {
            "blueprint_path": blueprint_path,
            "node_id": node_id,
        })
        if response.get("success"):
            return response.get("message", "Node removed")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def compile_blueprint(
        blueprint_path: str,
        save: bool = True,
    ) -> str:
        """Compile a Blueprint and optionally save it.

        Args:
            blueprint_path: Content path to the Blueprint.
            save: Whether to save the Blueprint after compiling (default: True).

        Returns:
            JSON with compile status and whether it was saved.
        """
        response = await ue5.send_command("compile_blueprint", {
            "blueprint_path": blueprint_path,
            "save": save,
        })
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def set_blueprint_defaults(
        blueprint_path: str,
        properties: str,
    ) -> str:
        """Set default property values on a Blueprint's Class Default Object (CDO).

        Supports: bool, int, float, string, name, enum, class references (TSubclassOf), object references.
        For class properties like DefaultPawnClass, use the full path with _C suffix.

        Args:
            blueprint_path: Content path to the Blueprint (e.g. /Game/Survival/Blueprints/BP_MyGameMode).
            properties: JSON string of property name-value pairs. Example: {"DefaultPawnClass": "/Game/Path/BP_Char.BP_Char_C", "bStartPlayersAsSpectators": false}

        Returns:
            List of properties that were set or errors.
        """
        import json as _json
        try:
            props = _json.loads(properties)
        except Exception as e:
            return f"Error: Invalid JSON for properties: {e}"
        response = await ue5.send_command("set_blueprint_defaults", {
            "blueprint_path": blueprint_path,
            "properties": props,
        })
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def search_blueprint_functions(
        query: str,
        class_filter: str = "",
        max_results: int = 30,
    ) -> str:
        """Search for Blueprint-callable functions by keyword. Use this BEFORE add_blueprint_node
        to find the correct function_name and target_class instead of guessing.

        Args:
            query: Space-separated keywords to search for (e.g. "mouse cursor", "input mode", "add viewport").
            class_filter: Optional class to search in (e.g. "PlayerController", "UWidgetBlueprintLibrary").
            max_results: Max results to return (default 30, max 100).

        Returns:
            JSON list of matching functions with function_name, class, pins, and whether it's pure.
        """
        params: dict = {"query": query, "max_results": max_results}
        if class_filter:
            params["class_filter"] = class_filter

        response = await ue5.send_command("search_blueprint_functions", params)
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"
