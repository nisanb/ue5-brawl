# Games by Hyper 2026.

"""AI system tools for HyperAgent."""

import json


def register_ai_tools(server, ue5):

    @server.tool()
    async def author_ai_plan(plan_json: str) -> str:
        """Apply an AI setup plan through one agent tool call.

        Use this for AI setup instead of separate blackboard, behavior tree,
        task/service/decorator, EQS, navmesh, perception, and move commands.

        Args:
            plan_json: JSON object with optional keys: blackboards, behavior_trees,
                       tasks, decorators, services, eqs_queries, navmesh,
                       perception, move_to, smart_objects, mass_ai, crowd_manager.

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

        def _asset_params(item, name_key, default_name):
            return {
                "asset_path": str(item.get("asset_path") or item.get("path") or "/Game/AI"),
                name_key: str(item.get(name_key) or item.get("asset_name") or item.get("name") or default_name),
            }

        for index, item in enumerate(plan.get("blackboards", []) or []):
            if isinstance(item, dict):
                params = _asset_params(item, "asset_name", "BB_New")
                keys = item.get("keys")
                if isinstance(keys, list):
                    params["keys"] = keys
                elif keys:
                    key_list = []
                    for key_spec in str(keys).split(","):
                        parts = key_spec.strip().split(":")
                        if parts and parts[0]:
                            key_list.append({"name": parts[0], "type": parts[1] if len(parts) > 1 else "bool"})
                    params["keys"] = key_list
                await _record(f"blackboard[{index}]", "create_blackboard", params)

        for index, item in enumerate(plan.get("behavior_trees", []) or []):
            if isinstance(item, dict):
                await _record(f"behavior_tree[{index}]", "create_behavior_tree", _asset_params(item, "asset_name", "BT_New"))

        for key, command, name_key, default_name in (
            ("tasks", "create_bt_task", "task_name", "BTT_New"),
            ("decorators", "create_bt_decorator", "decorator_name", "BTD_New"),
            ("services", "create_bt_service", "service_name", "BTS_New"),
            ("eqs_queries", "create_eqs_query", "query_name", "EQS_New"),
            ("smart_objects", "create_smart_object", "asset_name", "SO_New"),
        ):
            for index, item in enumerate(plan.get(key, []) or []):
                if isinstance(item, dict):
                    await _record(f"{key}[{index}]", command, _asset_params(item, name_key, default_name))

        navmesh = plan.get("navmesh")
        if isinstance(navmesh, dict):
            await _record("navmesh", "configure_navmesh", {
                "agent_radius": float(navmesh.get("agent_radius", 35.0) or 35.0),
                "agent_height": float(navmesh.get("agent_height", 144.0) or 144.0),
                "cell_size": float(navmesh.get("cell_size", 19.0) or 19.0),
            })

        for index, item in enumerate(plan.get("perception", []) or []):
            if isinstance(item, dict):
                await _record(f"perception[{index}]", "setup_ai_perception", {
                    "actor_name": str(item.get("actor_name") or item.get("actor") or ""),
                    "sight": bool(item.get("sight", True)),
                    "hearing": bool(item.get("hearing", False)),
                    "sight_radius": float(item.get("sight_radius", 3000.0) or 3000.0),
                    "hearing_range": float(item.get("hearing_range", 1500.0) or 1500.0),
                })

        for index, item in enumerate(plan.get("move_to", []) or []):
            if isinstance(item, dict):
                await _record(f"move_to[{index}]", "configure_ai_move_to", {
                    "actor_name": str(item.get("actor_name") or item.get("actor") or ""),
                    "x": float(item.get("x", 0.0) or 0.0),
                    "y": float(item.get("y", 0.0) or 0.0),
                    "z": float(item.get("z", 0.0) or 0.0),
                    "acceptance_radius": float(item.get("acceptance_radius", 50.0) or 50.0),
                })

        mass_ai = plan.get("mass_ai")
        if isinstance(mass_ai, dict):
            params = {k: v for k, v in mass_ai.items() if k in {"actor_name", "spawn_count", "spawn_rate", "entity_config"} and v not in ("", None)}
            await _record("mass_ai", "configure_mass_ai", params)

        crowd = plan.get("crowd_manager")
        if isinstance(crowd, dict):
            params = {k: v for k, v in crowd.items() if k in {"max_agents", "max_agent_radius", "max_avoidance_agents", "max_avoidance_walls", "nav_mesh_check_interval", "separation_dir_clamp"} and v not in ("", None)}
            await _record("crowd_manager", "configure_crowd_manager", params)

        return json.dumps({"success": all(step.get("success") for step in steps), "step_count": len(steps), "steps": steps}, indent=2, default=str)

    @server.tool()
    async def create_behavior_tree(asset_path: str, asset_name: str) -> str:
        """Create a Behavior Tree asset.
        Args:
            asset_path: Directory path (e.g. /Game/AI)
            asset_name: Name of the behavior tree
        """
        return await ue5.send_formatted("create_behavior_tree", {"asset_path": asset_path, "asset_name": asset_name})

    @server.tool()
    async def create_blackboard(asset_path: str, asset_name: str, keys: str = "") -> str:
        """Create a Blackboard Data asset with optional keys. Key format: 'name:type,name:type'.
        Args:
            asset_path: Directory path
            asset_name: Name of the blackboard
            keys: Comma-separated 'name:type' pairs (types: bool, int, float, string, vector, rotator, object, class, enum, name)
        """
        params = {"asset_path": asset_path, "asset_name": asset_name}
        if keys:
            key_list = []
            for k in keys.split(","):
                parts = k.strip().split(":")
                key_list.append({"name": parts[0], "type": parts[1] if len(parts) > 1 else "bool"})
            params["keys"] = key_list
        return await ue5.send_formatted("create_blackboard", params)

    @server.tool()
    async def create_bt_task(asset_path: str, task_name: str) -> str:
        """Create a Blueprint-based Behavior Tree Task.
        Args:
            asset_path: Directory path
            task_name: Name of the BT task
        """
        return await ue5.send_formatted("create_bt_task", {"asset_path": asset_path, "task_name": task_name})

    @server.tool()
    async def create_bt_decorator(asset_path: str, decorator_name: str) -> str:
        """Create a Blueprint-based Behavior Tree Decorator.
        Args:
            asset_path: Directory path
            decorator_name: Name of the BT decorator
        """
        return await ue5.send_formatted("create_bt_decorator", {"asset_path": asset_path, "decorator_name": decorator_name})

    @server.tool()
    async def create_bt_service(asset_path: str, service_name: str) -> str:
        """Create a Blueprint-based Behavior Tree Service.
        Args:
            asset_path: Directory path
            service_name: Name of the BT service
        """
        return await ue5.send_formatted("create_bt_service", {"asset_path": asset_path, "service_name": service_name})

    @server.tool()
    async def create_eqs_query(asset_path: str, query_name: str) -> str:
        """Create an Environment Query System (EQS) query asset.
        Args:
            asset_path: Directory path
            query_name: Name of the EQS query
        """
        return await ue5.send_formatted("create_eqs_query", {"asset_path": asset_path, "query_name": query_name})

    @server.tool()
    async def configure_navmesh(agent_radius: float = 35.0, agent_height: float = 144.0, cell_size: float = 19.0) -> str:
        """Configure NavMesh settings (agent radius, height, cell size).
        Args:
            agent_radius: Navigation agent radius
            agent_height: Navigation agent height
            cell_size: NavMesh cell size
        """
        return await ue5.send_formatted("configure_navmesh", {"agent_radius": agent_radius, "agent_height": agent_height, "cell_size": cell_size})

    @server.tool()
    async def setup_ai_perception(actor_name: str, sight: bool = True, hearing: bool = False, sight_radius: float = 3000.0, hearing_range: float = 1500.0) -> str:
        """Add and configure AI Perception component on an actor.
        Args:
            actor_name: Name of the actor
            sight: Enable sight sense
            hearing: Enable hearing sense
            sight_radius: Sight range
            hearing_range: Hearing range
        """
        return await ue5.send_formatted("setup_ai_perception", {"actor_name": actor_name, "sight": sight, "hearing": hearing, "sight_radius": sight_radius, "hearing_range": hearing_range})

    @server.tool()
    async def configure_ai_move_to(actor_name: str, x: float = 0, y: float = 0, z: float = 0, acceptance_radius: float = 50.0) -> str:
        """Command an AI-controlled pawn to move to a location (requires PIE).
        Args:
            actor_name: Name of the AI pawn
            x: Target X
            y: Target Y
            z: Target Z
            acceptance_radius: How close to get before stopping
        """
        return await ue5.send_formatted("configure_ai_move_to", {"actor_name": actor_name, "x": x, "y": y, "z": z, "acceptance_radius": acceptance_radius})

    @server.tool()
    async def create_smart_object(asset_path: str, asset_name: str) -> str:
        """Create a Smart Object Definition asset (requires SmartObjects plugin).
        Args:
            asset_path: Directory path
            asset_name: Name of the smart object
        """
        return await ue5.send_formatted("create_smart_object", {"asset_path": asset_path, "asset_name": asset_name})

    @server.tool()
    async def configure_mass_ai(actor_name: str = "", spawn_count: int = 0, spawn_rate: float = 0.0, entity_config: str = "") -> str:
        """Configure Mass AI entities or scan the level for Mass-related actors.
        Args:
            actor_name: Specific Mass actor to configure (empty = scan all)
            spawn_count: Number of entities to spawn
            spawn_rate: Spawn rate
            entity_config: Path to entity config asset
        """
        params = {}
        if actor_name: params["actor_name"] = actor_name
        if spawn_count > 0: params["spawn_count"] = spawn_count
        if spawn_rate > 0: params["spawn_rate"] = spawn_rate
        if entity_config: params["entity_config"] = entity_config
        return await ue5.send_formatted("configure_mass_ai", params)

    @server.tool()
    async def configure_crowd_manager(max_agents: int = 0, max_agent_radius: float = 0.0, max_avoidance_agents: int = 0, max_avoidance_walls: int = 0, nav_mesh_check_interval: float = 0.0, separation_dir_clamp: float = 0.0) -> str:
        """Configure the AI Crowd Manager for crowd avoidance.
        Args:
            max_agents: Maximum number of crowd agents
            max_agent_radius: Maximum agent radius for crowd simulation
            max_avoidance_agents: Max agents considered for avoidance per agent
            max_avoidance_walls: Max walls considered for avoidance per agent
            nav_mesh_check_interval: Interval for nav mesh validity checks
            separation_dir_clamp: Clamping for separation direction
        """
        params = {}
        if max_agents > 0: params["max_agents"] = max_agents
        if max_agent_radius > 0: params["max_agent_radius"] = max_agent_radius
        if max_avoidance_agents > 0: params["max_avoidance_agents"] = max_avoidance_agents
        if max_avoidance_walls > 0: params["max_avoidance_walls"] = max_avoidance_walls
        if nav_mesh_check_interval > 0: params["nav_mesh_check_interval"] = nav_mesh_check_interval
        if separation_dir_clamp > 0: params["separation_dir_clamp"] = separation_dir_clamp
        return await ue5.send_formatted("configure_crowd_manager", params)
