# Games by Hyper 2026.

"""PCG (Procedural Content Generation) tools for UE5 MCP."""

import json


def register_pcg_tools(server, ue5):

    @server.tool()
    async def author_pcg_plan(plan_json: str) -> str:
        """Apply a PCG setup plan through one agent tool call.

        Use this for PCG setup instead of separate graph, volume, parameter,
        execute, and inspect calls.

        Args:
            plan_json: JSON object with optional keys: graphs, volumes, parameters,
                       execute, inspect.

        Returns:
            JSON summary with per-step command results.
        """
        try:
            plan = json.loads(plan_json) if isinstance(plan_json, str) else plan_json
        except Exception as exc:
            return f"Error: Invalid JSON for plan_json: {exc}"
        if not isinstance(plan, dict):
            return "Error: plan_json must be a JSON object"

        steps = []

        async def _record(step: str, command: str, params: dict):
            response = await ue5.send_command(command, params)
            entry = {"step": step, "command": command, "success": bool(response.get("success"))}
            if response.get("success"):
                entry["result"] = response.get("result", response.get("message", "OK"))
            else:
                entry["error"] = response.get("error", "Unknown error")
            steps.append(entry)
            return response

        for index, item in enumerate(plan.get("graphs", []) or []):
            if isinstance(item, dict):
                await _record(f"graph[{index}]", "create_pcg_graph", {
                    "asset_path": str(item.get("asset_path") or item.get("path") or "/Game/PCG"),
                    "asset_name": str(item.get("graph_name") or item.get("asset_name") or item.get("name") or "PCG_New"),
                })

        for index, item in enumerate(plan.get("volumes", []) or []):
            if isinstance(item, dict):
                await _record(f"volume[{index}]", "spawn_pcg_volume", {
                    "graph_path": str(item.get("graph_path") or item.get("graph") or ""),
                    "x": float(item.get("x", 0.0) or 0.0),
                    "y": float(item.get("y", 0.0) or 0.0),
                    "z": float(item.get("z", 0.0) or 0.0),
                    "extent_x": float(item.get("extent_x", 5000.0) or 5000.0),
                    "extent_y": float(item.get("extent_y", 5000.0) or 5000.0),
                    "extent_z": float(item.get("extent_z", 1000.0) or 1000.0),
                })

        for index, item in enumerate(plan.get("parameters", []) or []):
            if isinstance(item, dict):
                params = {"actor_name": str(item.get("actor_name") or item.get("actor") or "")}
                if item.get("seed") is not None:
                    params["seed"] = int(item.get("seed"))
                if item.get("generate_on_load") is not None:
                    params["generate_on_load"] = bool(item.get("generate_on_load"))
                await _record(f"parameters[{index}]", "set_pcg_parameters", params)

        for index, actor_name in enumerate(plan.get("execute", []) or []):
            await _record(f"execute[{index}]", "execute_pcg", {"actor_name": str(actor_name)})

        for index, target in enumerate(plan.get("inspect", []) or []):
            await _record(f"inspect[{index}]", "add_pcg_node", {"graph_path": str(target)})

        return json.dumps({"success": all(step.get("success") for step in steps), "step_count": len(steps), "steps": steps}, indent=2, default=str)

    @server.tool()
    async def create_pcg_graph(asset_path: str, graph_name: str) -> str:
        """Create a PCG Graph asset.
        Args:
            asset_path: Directory path (e.g. /Game/PCG)
            graph_name: Name for the PCG graph
        """
        return await ue5.send_formatted("create_pcg_graph", {"asset_path": asset_path, "asset_name": graph_name})

    @server.tool()
    async def add_pcg_node(graph_path: str) -> str:
        """Inspect a PCG Graph and confirm it is available for PCG-volume use.

        Note: direct PCG node creation is not exposed by the current editor-side
        handler yet. This tool is intentionally honest so agents do not pretend
        they can add PCG nodes when the C++ side only supports graph inspection.

        Args:
            graph_path: Content path to the PCG graph
        """
        return await ue5.send_formatted("add_pcg_node", {"graph_path": graph_path})

    @server.tool()
    async def set_pcg_parameters(actor_name: str, seed: int = -1, generate_on_load: str = "") -> str:
        """Set supported runtime parameters on a PCG component actor.

        Args:
            actor_name: Name of the actor that owns the PCG component
            seed: PCG seed to apply; use -1 to leave unchanged
            generate_on_load: Optional true/false string to update generated state
        """
        params = {"actor_name": actor_name}
        if seed >= 0:
            params["seed"] = seed
        if generate_on_load:
            params["generate_on_load"] = generate_on_load.strip().lower() in {"1", "true", "yes", "on"}
        return await ue5.send_formatted("set_pcg_parameters", params)

    @server.tool()
    async def inspect_pcg_graph(graph_path: str) -> str:
        """Inspect a PCG Graph asset without modifying it.

        Args:
            graph_path: Content path to the PCG graph
        """
        return await ue5.send_formatted("add_pcg_node", {"graph_path": graph_path})

    @server.tool()
    async def spawn_pcg_volume(graph_path: str, x: float = 0.0, y: float = 0.0, z: float = 0.0, extent_x: float = 5000.0, extent_y: float = 5000.0, extent_z: float = 1000.0) -> str:
        """Spawn a PCG Volume actor linked to a PCG Graph.
        Args:
            graph_path: Content path to the PCG graph
            x: Position X
            y: Position Y
            z: Position Z
            extent_x: Half-extent X
            extent_y: Half-extent Y
            extent_z: Half-extent Z
        """
        return await ue5.send_formatted("spawn_pcg_volume", {"graph_path": graph_path, "x": x, "y": y, "z": z, "extent_x": extent_x, "extent_y": extent_y, "extent_z": extent_z})

    @server.tool()
    async def execute_pcg(actor_name: str) -> str:
        """Execute/generate a PCG component on a PCG volume actor.
        Args:
            actor_name: Name of the PCG volume actor
        """
        return await ue5.send_formatted("execute_pcg", {"actor_name": actor_name})

    @server.tool()
    async def configure_pcg_data(actor_name: str = "", graph_path: str = "") -> str:
        """Inspect/configure the PCG component data state on a PCG actor.

        Note: current editor-side support reports the PCG component's graph, seed, and generated state.
        The graph_path parameter is accepted as a deprecated actor_name alias for older callers.

        Args:
            actor_name: Name of the actor that owns the PCG component
            graph_path: Deprecated alias accepted by older callers
        """
        target_actor = actor_name or graph_path
        return await ue5.send_formatted(
            "configure_pcg_data",
            {
                "actor_name": target_actor,
                "graph_path": graph_path,
            },
        )
