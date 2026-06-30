# Games by Hyper 2026.

"""Physics & Collision tools for UE5 MCP."""

import json


def register_physics_tools(server, ue5):

    @server.tool()
    async def author_physics_plan(plan_json: str) -> str:
        """Apply a physics/collision setup plan through one agent tool call.

        Use this for physics setup instead of separate collision, simulation,
        material, mass, force, constraint spawn, and constraint settings calls.

        Args:
            plan_json: JSON object with optional keys: collision_presets,
                       simulate, physics_materials, mass, forces,
                       constraints, constraint_settings, collision_enabled.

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

        for index, item in enumerate(plan.get("collision_presets", []) or []):
            if isinstance(item, dict):
                await _record(f"collision_preset[{index}]", "set_collision_preset", {
                    "actor_name": str(item.get("actor_name") or item.get("actor") or ""),
                    "preset": str(item.get("preset") or "BlockAll"),
                })

        for index, item in enumerate(plan.get("collision_enabled", []) or []):
            if isinstance(item, dict):
                await _record(f"collision_enabled[{index}]", "set_collision_enabled", {
                    "actor_name": str(item.get("actor_name") or item.get("actor") or ""),
                    "type": str(item.get("type") or "QueryAndPhysics"),
                })

        for index, item in enumerate(plan.get("simulate", []) or []):
            if isinstance(item, dict):
                await _record(f"simulate[{index}]", "set_simulate_physics", {
                    "actor_name": str(item.get("actor_name") or item.get("actor") or ""),
                    "simulate": bool(item.get("simulate", True)),
                    "gravity": bool(item.get("gravity", True)),
                })

        for index, item in enumerate(plan.get("physics_materials", []) or []):
            if isinstance(item, dict):
                params = {"actor_name": str(item.get("actor_name") or item.get("actor") or "")}
                for key in ("asset_path", "friction", "static_friction", "restitution", "density"):
                    if item.get(key) is not None and item.get(key) != "":
                        params[key] = item.get(key)
                await _record(f"physics_material[{index}]", "set_physics_material", params)

        for index, item in enumerate(plan.get("mass", []) or []):
            if isinstance(item, dict):
                await _record(f"mass[{index}]", "set_mass_override", {
                    "actor_name": str(item.get("actor_name") or item.get("actor") or ""),
                    "mass": float(item.get("mass", 100.0) or 100.0),
                })

        for index, item in enumerate(plan.get("forces", []) or []):
            if isinstance(item, dict):
                await _record(f"force[{index}]", "apply_force", {
                    "actor_name": str(item.get("actor_name") or item.get("actor") or ""),
                    "x": float(item.get("x", 0.0) or 0.0),
                    "y": float(item.get("y", 0.0) or 0.0),
                    "z": float(item.get("z", 0.0) or 0.0),
                    "mode": str(item.get("mode") or "force"),
                })

        for index, item in enumerate(plan.get("constraints", []) or []):
            if isinstance(item, dict):
                params = {
                    "x": float(item.get("x", 0.0) or 0.0),
                    "y": float(item.get("y", 0.0) or 0.0),
                    "z": float(item.get("z", 0.0) or 0.0),
                }
                for key in ("actor1", "actor2", "label"):
                    if item.get(key):
                        params[key] = str(item.get(key))
                await _record(f"constraint[{index}]", "spawn_physics_constraint", params)

        for index, item in enumerate(plan.get("constraint_settings", []) or []):
            if isinstance(item, dict):
                params = {k: v for k, v in item.items() if v not in ("", None)}
                if "actor" in params and "actor_name" not in params:
                    params["actor_name"] = params.pop("actor")
                await _record(f"constraint_settings[{index}]", "set_constraint_settings", params)

        return json.dumps({"success": all(step.get("success") for step in steps), "step_count": len(steps), "steps": steps}, indent=2, default=str)

    @server.tool()
    async def set_collision_preset(actor_name: str, preset: str) -> str:
        """Set collision profile preset on an actor.

        Args:
            actor_name: Name of the actor
            preset: Profile name - NoCollision, BlockAll, OverlapAll, BlockAllDynamic, OverlapAllDynamic, Pawn, PhysicsActor, etc.
        """
        return await ue5.send_formatted("set_collision_preset", {
            "actor_name": actor_name, "preset": preset
        })

    @server.tool()
    async def set_simulate_physics(
        actor_name: str, simulate: bool = True, gravity: bool = True
    ) -> str:
        """Enable or disable physics simulation on an actor.

        Args:
            actor_name: Name of the actor
            simulate: True to enable physics, False to disable
            gravity: True to enable gravity (only when simulate=True)
        """
        return await ue5.send_formatted("set_simulate_physics", {
            "actor_name": actor_name, "simulate": simulate, "gravity": gravity
        })

    @server.tool()
    async def set_physics_material(
        actor_name: str,
        asset_path: str = "",
        friction: float = 0.7,
        static_friction: float = 0.0,
        restitution: float = 0.3,
        density: float = 1.0
    ) -> str:
        """Set or create a physics material on an actor.

        Args:
            actor_name: Name of the actor
            asset_path: Path to existing PhysicalMaterial asset (empty to create transient)
            friction: Dynamic friction (0-1)
            static_friction: Static friction (0-1, 0=use friction)
            restitution: Bounciness (0-1)
            density: Material density multiplier
        """
        params = {"actor_name": actor_name}
        if asset_path:
            params["asset_path"] = asset_path
        else:
            params["friction"] = friction
            params["static_friction"] = static_friction
            params["restitution"] = restitution
            params["density"] = density
        return await ue5.send_formatted("set_physics_material", params)

    @server.tool()
    async def apply_force(
        actor_name: str,
        x: float = 0, y: float = 0, z: float = 0,
        mode: str = "force"
    ) -> str:
        """Apply force, impulse, or torque to an actor (must have physics enabled).

        Args:
            actor_name: Name of the actor
            x: Force X component
            y: Force Y component
            z: Force Z component
            mode: force, impulse, velocity_change, or torque
        """
        return await ue5.send_formatted("apply_force", {
            "actor_name": actor_name, "x": x, "y": y, "z": z, "mode": mode
        })

    @server.tool()
    async def set_mass_override(actor_name: str, mass: float = 100.0) -> str:
        """Override the mass of an actor in kg.

        Args:
            actor_name: Name of the actor
            mass: Mass in kilograms
        """
        return await ue5.send_formatted("set_mass_override", {
            "actor_name": actor_name, "mass": mass
        })

    @server.tool()
    async def set_collision_enabled(actor_name: str, type: str = "QueryAndPhysics") -> str:
        """Set collision enabled type on an actor.

        Args:
            actor_name: Name of the actor
            type: NoCollision, QueryOnly, PhysicsOnly, QueryAndPhysics, QueryAndProbe, ProbeOnly
        """
        return await ue5.send_formatted("set_collision_enabled", {
            "actor_name": actor_name, "type": type
        })

    @server.tool()
    async def spawn_physics_constraint(
        x: float = 0, y: float = 0, z: float = 0,
        actor1: str = "", actor2: str = "",
        label: str = ""
    ) -> str:
        """Spawn a PhysicsConstraint actor to connect two actors.

        Args:
            x: X position
            y: Y position
            z: Z position
            actor1: Name of first constrained actor
            actor2: Name of second constrained actor
            label: Actor label (optional)
        """
        params = {"x": x, "y": y, "z": z}
        if actor1:
            params["actor1"] = actor1
        if actor2:
            params["actor2"] = actor2
        if label:
            params["label"] = label
        return await ue5.send_formatted("spawn_physics_constraint", params)

    @server.tool()
    async def set_constraint_settings(
        actor_name: str,
        disable_collision: bool = False,
        linear_x: str = "", linear_x_limit: float = 100,
        linear_y: str = "", linear_y_limit: float = 100,
        linear_z: str = "", linear_z_limit: float = 100,
        angular_swing1: str = "", swing1_limit: float = 45,
        angular_swing2: str = "", swing2_limit: float = 45,
        angular_twist: str = "", twist_limit: float = 45
    ) -> str:
        """Configure physics constraint limits.

        Args:
            actor_name: Name of the constraint actor
            disable_collision: Disable collision between constrained actors
            linear_x: X axis - Free, Limited, or Locked (empty to skip)
            linear_x_limit: X limit distance
            linear_y: Y axis - Free, Limited, or Locked (empty to skip)
            linear_y_limit: Y limit distance
            linear_z: Z axis - Free, Limited, or Locked (empty to skip)
            linear_z_limit: Z limit distance
            angular_swing1: Swing1 - Free, Limited, or Locked (empty to skip)
            swing1_limit: Swing1 limit in degrees
            angular_swing2: Swing2 - Free, Limited, or Locked (empty to skip)
            swing2_limit: Swing2 limit in degrees
            angular_twist: Twist - Free, Limited, or Locked (empty to skip)
            twist_limit: Twist limit in degrees
        """
        params = {"actor_name": actor_name, "disable_collision": disable_collision}
        if linear_x:
            params["linear_x"] = linear_x
            params["linear_x_limit"] = linear_x_limit
        if linear_y:
            params["linear_y"] = linear_y
            params["linear_y_limit"] = linear_y_limit
        if linear_z:
            params["linear_z"] = linear_z
            params["linear_z_limit"] = linear_z_limit
        if angular_swing1:
            params["angular_swing1"] = angular_swing1
            params["swing1_limit"] = swing1_limit
        if angular_swing2:
            params["angular_swing2"] = angular_swing2
            params["swing2_limit"] = swing2_limit
        if angular_twist:
            params["angular_twist"] = angular_twist
            params["twist_limit"] = twist_limit
        return await ue5.send_formatted("set_constraint_settings", params)
