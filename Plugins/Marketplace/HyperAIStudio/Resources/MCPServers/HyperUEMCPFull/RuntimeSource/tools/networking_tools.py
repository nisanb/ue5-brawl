# Games by Hyper 2026.

"""Networking tools for UE5 MCP - replication, RPCs, sessions, dedicated server."""

import json


def register_networking_tools(server, ue5):

    @server.tool()
    async def author_networking_plan(plan_json: str) -> str:
        """Apply a networking setup/audit plan through one agent tool call.

        Use this for Blueprint networking workflows instead of separate replication,
        RPC, relevancy, priority, audit, server, and subsystem calls.

        Args:
            plan_json: JSON object with optional keys: replicated_variables, rpc_functions,
                       relevancy, net_priority, audits, server_travel, dedicated_server,
                       inspect_session, inspect_online_subsystem, inspect_player_state.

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

        for index, item in enumerate(plan.get("replicated_variables", []) or []):
            if isinstance(item, dict):
                await _record(f"replicated_variable[{index}]", "set_replicated", {
                    "blueprint_path": str(item.get("blueprint_path") or item.get("blueprint") or ""),
                    "variable_name": str(item.get("variable_name") or item.get("name") or ""),
                    "replicated": bool(item.get("replicated", True)),
                    "notify": bool(item.get("notify", False)),
                })
                if item.get("condition"):
                    await _record(f"replication_condition[{index}]", "set_replication_condition", {
                        "blueprint_path": str(item.get("blueprint_path") or item.get("blueprint") or ""),
                        "variable_name": str(item.get("variable_name") or item.get("name") or ""),
                        "condition": str(item.get("condition")),
                    })

        for index, item in enumerate(plan.get("rpc_functions", []) or []):
            if isinstance(item, dict):
                await _record(f"rpc_function[{index}]", "add_rpc_function", {
                    "blueprint_path": str(item.get("blueprint_path") or item.get("blueprint") or ""),
                    "function_name": str(item.get("function_name") or item.get("name") or ""),
                    "rpc_type": str(item.get("rpc_type") or item.get("type") or "server"),
                    "reliable": bool(item.get("reliable", True)),
                })

        for index, item in enumerate(plan.get("relevancy", []) or []):
            if isinstance(item, dict):
                await _record(f"relevancy[{index}]", "set_net_relevancy", {
                    "blueprint_path": str(item.get("blueprint_path") or item.get("blueprint") or ""),
                    "always_relevant": bool(item.get("always_relevant", False)),
                    "only_relevant_to_owner": bool(item.get("only_relevant_to_owner", False)),
                })

        for index, item in enumerate(plan.get("net_priority", []) or []):
            if isinstance(item, dict):
                await _record(f"net_priority[{index}]", "set_net_priority", {
                    "actor_name": str(item.get("actor_name") or item.get("actor") or ""),
                    "net_priority": float(item.get("net_priority", 1.0) or 1.0),
                    "net_update_frequency": float(item.get("net_update_frequency", 100.0) or 100.0),
                })

        for index, blueprint_path in enumerate(plan.get("audits", []) or []):
            params = {"blueprint_path": str(blueprint_path)} if blueprint_path else {}
            await _record(f"audit[{index}]", "audit_replication", params)

        if isinstance(plan.get("server_travel"), dict):
            travel = plan["server_travel"]
            await _record("server_travel", "server_travel", {"map_name": str(travel.get("map_path") or travel.get("map") or ""), "absolute": bool(travel.get("absolute", True))})

        if isinstance(plan.get("dedicated_server"), dict):
            server = plan["dedicated_server"]
            await _record("dedicated_server", "launch_dedicated_server", {
                "map_path": str(server.get("map_path") or ""),
                "port": int(server.get("port", 7777) or 7777),
                "extra_args": str(server.get("extra_args") or ""),
            })

        for flag, command in (("inspect_session", "configure_game_session"), ("inspect_online_subsystem", "configure_online_subsystem"), ("inspect_player_state", "configure_player_state")):
            if plan.get(flag):
                await _record(flag, command, {})

        return json.dumps({"success": all(step.get("success") for step in steps), "step_count": len(steps), "steps": steps}, indent=2, default=str)

    @server.tool()
    async def set_replicated(blueprint_path: str, variable_name: str, replicated: bool = True, notify: bool = False) -> str:
        """Set a Blueprint variable as replicated.
        Args:
            blueprint_path: Content path to the Blueprint
            variable_name: Variable name
            replicated: Whether to enable replication
            notify: Use RepNotify metadata (expects/uses OnRep_<VariableName>)
        """
        return await ue5.send_formatted("set_replicated", {"blueprint_path": blueprint_path, "variable_name": variable_name, "replicated": replicated, "notify": notify})

    @server.tool()
    async def set_replication_condition(blueprint_path: str, variable_name: str, condition: str = "none") -> str:
        """Set the replication condition for a Blueprint variable.
        Args:
            blueprint_path: Content path to the Blueprint
            variable_name: Variable name
            condition: Condition: none, initial_only, owner_only, skip_owner, sim_only, autonomous_only, custom
        """
        return await ue5.send_formatted("set_replication_condition", {"blueprint_path": blueprint_path, "variable_name": variable_name, "condition": condition})

    @server.tool()
    async def add_rpc_function(blueprint_path: str, function_name: str, rpc_type: str = "server", reliable: bool = True) -> str:
        """Add an RPC function to a Blueprint.
        Args:
            blueprint_path: Content path to the Blueprint
            function_name: Name of the function
            rpc_type: RPC type: server, client, multicast
            reliable: Whether the RPC is reliable
        """
        return await ue5.send_formatted("add_rpc_function", {"blueprint_path": blueprint_path, "function_name": function_name, "rpc_type": rpc_type, "reliable": reliable})

    @server.tool()
    async def audit_replication(blueprint_path: str = "") -> str:
        """Audit Blueprint replication/RPC state without modifying assets.

        If blueprint_path is omitted, audits the first selected Blueprint asset in
        the Content Browser. Reports Actor replication defaults, replicated
        variables, RPC functions, and common warnings such as replicated members
        on a non-replicating Actor.

        Args:
            blueprint_path: Optional Content path to the Blueprint.
        """
        params = {}
        if blueprint_path:
            params["blueprint_path"] = blueprint_path
        return await ue5.send_formatted("audit_replication", params)

    @server.tool()
    async def set_net_relevancy(blueprint_path: str, always_relevant: bool = False, only_relevant_to_owner: bool = False) -> str:
        """Set network relevancy on an actor Blueprint.
        Args:
            blueprint_path: Content path to the Blueprint
            always_relevant: Always relevant to all clients
            only_relevant_to_owner: Only relevant to owning client
        """
        return await ue5.send_formatted("set_net_relevancy", {"blueprint_path": blueprint_path, "always_relevant": always_relevant, "only_relevant_to_owner": only_relevant_to_owner})

    @server.tool()
    async def server_travel(map_path: str, absolute: bool = True) -> str:
        """Trigger a server travel to a new map.
        Args:
            map_path: Path to the map (e.g. /Game/Maps/MyMap)
            absolute: Absolute travel (true) or relative (false)
        """
        return await ue5.send_formatted("server_travel", {"map_name": map_path, "absolute": absolute})

    @server.tool()
    async def configure_game_session() -> str:
        """Inspect current game session settings.

        Note: persistent session configuration belongs in GameMode/GameSession classes
        or project config; this read-only tool reports the live editor/PIE state.
        """
        return await ue5.send_formatted("configure_game_session", {})

    @server.tool()
    async def configure_online_subsystem() -> str:
        """Inspect the configured Online Subsystem from project config.

        Note: changing Steam/EOS/NULL config is intentionally not done through this
        runtime tool because it requires DefaultEngine.ini/project-specific setup.
        """
        return await ue5.send_formatted("configure_online_subsystem", {})

    @server.tool()
    async def launch_dedicated_server(map_path: str = "", port: int = 7777, extra_args: str = "") -> str:
        """Launch a dedicated server instance.
        Args:
            map_path: Map to load (optional)
            port: Server port
            extra_args: Additional command line args (optional)
        """
        return await ue5.send_formatted("launch_dedicated_server", {"map_path": map_path, "port": port, "extra_args": extra_args})

    @server.tool()
    async def configure_player_state() -> str:
        """Inspect live PlayerState objects for current player controllers."""
        return await ue5.send_formatted("configure_player_state", {})

    @server.tool()
    async def set_net_priority(actor_name: str, net_priority: float = 1.0, net_update_frequency: float = 100.0) -> str:
        """Set network priority and update frequency on an actor.
        Args:
            actor_name: Name of the actor
            net_priority: Network priority multiplier
            net_update_frequency: Updates per second
        """
        return await ue5.send_formatted("set_net_priority", {"actor_name": actor_name, "net_priority": net_priority, "net_update_frequency": net_update_frequency})
