# Games by Hyper 2026.

"""Niagara VFX tools for HyperAgent."""

import json


def register_niagara_tools(server, ue5):

    @server.tool()
    async def author_niagara_plan(plan_json: str) -> str:
        """Apply a Niagara setup plan through one agent tool call.

        Use this for VFX setup instead of separate system, emitter, spawn,
        parameter, sim-target, and inspection calls.

        Args:
            plan_json: JSON object with optional keys: systems, emitters, spawn,
                       parameters, sim_targets, inspect, data_channels.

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

        for index, item in enumerate(plan.get("systems", []) or []):
            if isinstance(item, dict):
                await _record(f"system[{index}]", "create_niagara_system", {
                    "asset_path": str(item.get("asset_path") or item.get("path") or "/Game/FX"),
                    "asset_name": str(item.get("system_name") or item.get("asset_name") or item.get("name") or "NS_New"),
                })

        for index, item in enumerate(plan.get("emitters", []) or []):
            if isinstance(item, dict):
                await _record(f"emitter[{index}]", "create_niagara_emitter", {
                    "asset_path": str(item.get("asset_path") or item.get("path") or "/Game/FX"),
                    "asset_name": str(item.get("emitter_name") or item.get("asset_name") or item.get("name") or "NE_New"),
                })

        for index, item in enumerate(plan.get("spawn", []) or []):
            if isinstance(item, dict):
                await _record(f"spawn[{index}]", "spawn_niagara_actor", {
                    "system_path": str(item.get("system_path") or item.get("system") or ""),
                    "x": float(item.get("x", 0.0) or 0.0),
                    "y": float(item.get("y", 0.0) or 0.0),
                    "z": float(item.get("z", 0.0) or 0.0),
                    "auto_activate": bool(item.get("auto_activate", True)),
                })

        for index, item in enumerate(plan.get("parameters", []) or []):
            if isinstance(item, dict):
                await _record(f"parameter[{index}]", "set_niagara_parameter", {
                    "actor_name": str(item.get("actor_name") or item.get("actor") or ""),
                    "parameter_name": str(item.get("parameter_name") or item.get("name") or ""),
                    "value": float(item.get("value", 0.0) or 0.0),
                })

        for index, item in enumerate(plan.get("sim_targets", []) or []):
            if isinstance(item, dict):
                await _record(f"sim_target[{index}]", "set_niagara_sim_target", {
                    "system_path": str(item.get("system_path") or item.get("system") or ""),
                    "sim_target": str(item.get("sim_target") or item.get("target") or "cpu"),
                })

        for key, command in (("inspect", "configure_niagara_module"), ("data_channels", "setup_niagara_data_channel")):
            for index, target in enumerate(plan.get(key, []) or []):
                await _record(f"{key}[{index}]", command, {"system_path": str(target)})

        return json.dumps({"success": all(step.get("success") for step in steps), "step_count": len(steps), "steps": steps}, indent=2, default=str)

    @server.tool()
    async def create_niagara_system(asset_path: str, system_name: str) -> str:
        """Create a Niagara particle system asset.
        Args:
            asset_path: Directory path (e.g. /Game/FX)
            system_name: Name for the system
        """
        return await ue5.send_formatted("create_niagara_system", {"asset_path": asset_path, "asset_name": system_name})

    @server.tool()
    async def create_niagara_emitter(asset_path: str, emitter_name: str) -> str:
        """Create a standalone Niagara emitter asset.
        Args:
            asset_path: Directory path
            emitter_name: Name for the emitter
        """
        return await ue5.send_formatted("create_niagara_emitter", {"asset_path": asset_path, "asset_name": emitter_name})

    @server.tool()
    async def configure_niagara_module(system_path: str) -> str:
        """Inspect a Niagara system asset.

        Note: module stack editing is currently handled inside the Niagara editor;
        this tool reports safe system metadata only.

        Args:
            system_path: Content path to the Niagara system or emitter
        """
        return await ue5.send_formatted("configure_niagara_module", {"system_path": system_path})

    @server.tool()
    async def set_niagara_parameter(actor_name: str, parameter_name: str, value: float = 0.0) -> str:
        """Set a float parameter on a Niagara component actor.

        Args:
            actor_name: Actor name containing a NiagaraComponent
            parameter_name: Parameter name
            value: Float value
        """
        return await ue5.send_formatted("set_niagara_parameter", {"actor_name": actor_name, "parameter_name": parameter_name, "value": value})

    @server.tool()
    async def spawn_niagara_actor(system_path: str, x: float = 0.0, y: float = 0.0, z: float = 0.0, auto_activate: bool = True) -> str:
        """Spawn a NiagaraActor in the level from a system asset.
        Args:
            system_path: Content path to the Niagara System
            x: Position X
            y: Position Y
            z: Position Z
            auto_activate: Auto-activate on play
        """
        return await ue5.send_formatted("spawn_niagara_actor", {"system_path": system_path, "x": x, "y": y, "z": z, "auto_activate": auto_activate})

    @server.tool()
    async def setup_niagara_data_channel(system_path: str) -> str:
        """Inspect Niagara Data Channel readiness for a system.

        Note: creating Data Channel assets is currently done through Content Browser.

        Args:
            system_path: Content path to the Niagara system
        """
        return await ue5.send_formatted("setup_niagara_data_channel", {"system_path": system_path})

    @server.tool()
    async def set_niagara_sim_target(system_path: str, sim_target: str = "cpu") -> str:
        """Report requested Niagara sim target guidance for a system.

        Args:
            system_path: Content path to the Niagara system
            sim_target: 'cpu' or 'gpu'
        """
        return await ue5.send_formatted("set_niagara_sim_target", {"system_path": system_path, "sim_target": sim_target})

    @server.tool()
    async def set_niagara_curves(actor_name: str, parameter_name: str) -> str:
        """Inspect Niagara component context for a curve-like parameter.

        Note: authoring curve keys is not exposed by the current C++ handler.

        Args:
            actor_name: Actor name containing a NiagaraComponent
            parameter_name: Parameter to apply curve to
        """
        return await ue5.send_formatted("set_niagara_curves", {"actor_name": actor_name, "parameter_name": parameter_name})
