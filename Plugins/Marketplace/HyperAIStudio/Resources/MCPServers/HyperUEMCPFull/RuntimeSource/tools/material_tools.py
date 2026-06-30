# Games by Hyper 2026.

"""
Material tools for UE5 MCP.
Handles material assignment, creation, instances, and parameter editing.
"""

import json
from mcp.server.fastmcp import FastMCP
from hyper_connection import HyperConnection


def register_material_tools(server: FastMCP, ue5: HyperConnection):
    """Register all material-related MCP tools."""

    @server.tool()
    async def author_material_plan(
        material_path: str,
        plan_json: str,
        inspect_after: bool = True,
    ) -> str:
        """Apply a material/material-instance authoring plan through one agent tool call.

        Use this for material setup instead of separate create, parameter, and assignment calls.
        The plan can create a material, create an instance, set scalar/vector/texture parameters,
        and assign the material to actors.

        Args:
            material_path: Existing or expected material/material-instance path.
            plan_json: JSON object with optional keys: create, create_instance, parameters, assign.
                       parameters items accept name/parameter_name, type/parameter_type, value,
                       r/g/b/a, texture_path.
            inspect_after: Include get_material_info after edits.

        Returns:
            JSON summary with per-step results and optional final material info.
        """
        try:
            plan = json.loads(plan_json) if isinstance(plan_json, str) else plan_json
        except Exception as exc:
            return f"Error: Invalid JSON for plan_json: {exc}"
        if not isinstance(plan, dict):
            return "Error: plan_json must be a JSON object"

        steps: list[dict] = []
        effective_path = material_path

        async def _record(step: str, command: str, params: dict):
            response = await ue5.send_command(command, params)
            entry = {"step": step, "command": command, "success": bool(response.get("success"))}
            if response.get("success"):
                entry["result"] = response.get("result", response.get("message", "OK"))
            else:
                entry["error"] = response.get("error", "Unknown error")
                if "result" in response:
                    entry["result"] = response.get("result")
            steps.append(entry)
            return response

        create = plan.get("create") if isinstance(plan.get("create"), dict) else {}
        if create:
            name = create.get("name") or create.get("material_name")
            if name:
                params = {"name": str(name), "path": str(create.get("path") or "/Game/Materials")}
                for key in ("color_r", "color_g", "color_b"):
                    if create.get(key) is not None:
                        params[key] = create.get(key)
                response = await _record("create_material", "create_material", params)
                if response.get("success"):
                    result = response.get("result", {}) if isinstance(response.get("result"), dict) else {}
                    effective_path = result.get("path") or f"{params['path']}/{name}"
                else:
                    return json.dumps({"success": False, "material_path": effective_path, "steps": steps}, indent=2, default=str)

        create_instance = plan.get("create_instance") if isinstance(plan.get("create_instance"), dict) else {}
        if create_instance:
            name = create_instance.get("name") or create_instance.get("instance_name")
            parent = create_instance.get("parent_material") or create_instance.get("parent") or effective_path
            if name and parent:
                params = {
                    "name": str(name),
                    "parent_material": str(parent),
                    "path": str(create_instance.get("path") or "/Game/Materials"),
                }
                response = await _record("create_material_instance", "create_material_instance", params)
                if response.get("success"):
                    result = response.get("result", {}) if isinstance(response.get("result"), dict) else {}
                    effective_path = result.get("path") or f"{params['path']}/{name}"
                else:
                    return json.dumps({"success": False, "material_path": effective_path, "steps": steps}, indent=2, default=str)

        for index, parameter in enumerate(plan.get("parameters", []) or []):
            if not isinstance(parameter, dict):
                continue
            name = parameter.get("parameter_name") or parameter.get("name")
            if not name:
                continue
            param_type = parameter.get("parameter_type") or parameter.get("type") or "Scalar"
            params = {
                "material_path": str(parameter.get("material_path") or effective_path),
                "parameter_name": str(name),
                "parameter_type": str(param_type),
            }
            for key in ("value", "r", "g", "b", "a", "texture_path"):
                if parameter.get(key) is not None and parameter.get(key) != "":
                    params[key] = parameter.get(key)
            response = await _record(f"parameter[{index}]", "set_material_parameter", params)
            if not response.get("success") and parameter.get("required", True):
                return json.dumps({"success": False, "material_path": effective_path, "steps": steps}, indent=2, default=str)

        for index, assignment in enumerate(plan.get("assign", []) or []):
            if not isinstance(assignment, dict):
                continue
            actor_name = assignment.get("actor_name") or assignment.get("actor")
            if not actor_name:
                continue
            await _record(f"assign[{index}]", "set_material", {
                "actor_name": str(actor_name),
                "material_path": str(assignment.get("material_path") or effective_path),
                "slot_index": int(assignment.get("slot_index", 0) or 0),
            })

        info = None
        if inspect_after:
            info = await ue5.send_command("get_material_info", {"material_path": effective_path})

        return json.dumps({
            "success": all(step.get("success") for step in steps) and (not info or bool(info.get("success"))),
            "material_path": effective_path,
            "step_count": len(steps),
            "steps": steps,
            "material_info": info,
        }, indent=2, default=str)

    @server.tool()
    async def set_material(
        actor_name: str,
        material_path: str,
        slot_index: int = 0,
    ) -> str:
        """Set a material on an actor's mesh component.

        Args:
            actor_name: The name or label of the actor.
            material_path: Content path to the material (e.g. "/Game/Materials/M_Red").
            slot_index: Material slot index (default 0).

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("set_material", {
            "actor_name": actor_name,
            "material_path": material_path,
            "slot_index": slot_index,
        })
        if response.get("success"):
            return response.get("result", {}).get("message", "Material set")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def create_material(
        name: str,
        path: str = "/Game/Materials",
        color_r: float | None = None,
        color_g: float | None = None,
        color_b: float | None = None,
    ) -> str:
        """Create a new material asset.

        Args:
            name: Name for the new material (e.g. "M_MyMaterial").
            path: Content path where to create it (default "/Game/Materials").
            color_r: Optional base color red (0-1).
            color_g: Optional base color green (0-1).
            color_b: Optional base color blue (0-1).

        Returns:
            JSON with the material name and path.
        """
        params = {"name": name, "path": path}
        if color_r is not None:
            params["color_r"] = color_r
        if color_g is not None:
            params["color_g"] = color_g
        if color_b is not None:
            params["color_b"] = color_b

        response = await ue5.send_command("create_material", params)
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def create_material_instance(
        name: str,
        parent_material: str,
        path: str = "/Game/Materials",
    ) -> str:
        """Create a material instance from a parent material.

        Args:
            name: Name for the new material instance (e.g. "MI_Red").
            parent_material: Content path to the parent material.
            path: Content path where to create it (default "/Game/Materials").

        Returns:
            JSON with the instance name, path, and parent.
        """
        response = await ue5.send_command("create_material_instance", {
            "name": name,
            "parent_material": parent_material,
            "path": path,
        })
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def set_material_parameter(
        material_path: str,
        parameter_name: str,
        parameter_type: str,
        value: float | None = None,
        r: float | None = None,
        g: float | None = None,
        b: float | None = None,
        a: float | None = None,
        texture_path: str = "",
    ) -> str:
        """Set a parameter on a material instance.

        Args:
            material_path: Content path to the material instance.
            parameter_name: Name of the parameter to set.
            parameter_type: Type of parameter: "Scalar", "Vector", or "Texture".
            value: Value for Scalar parameters.
            r: Red component for Vector parameters (0-1).
            g: Green component for Vector parameters (0-1).
            b: Blue component for Vector parameters (0-1).
            a: Alpha component for Vector parameters (0-1).
            texture_path: Content path for Texture parameters.

        Returns:
            Confirmation message or error.
        """
        params = {
            "material_path": material_path,
            "parameter_name": parameter_name,
            "parameter_type": parameter_type,
        }
        if value is not None:
            params["value"] = value
        for key, val in [("r", r), ("g", g), ("b", b), ("a", a)]:
            if val is not None:
                params[key] = val
        if texture_path:
            params["texture_path"] = texture_path

        response = await ue5.send_command("set_material_parameter", params)
        if response.get("success"):
            return response.get("result", {}).get("message", "Parameter set")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def get_material_info(material_path: str) -> str:
        """Get detailed information about a material including all parameters.

        Args:
            material_path: Content path to the material.

        Returns:
            JSON with material info, scalar/vector/texture parameters and their values.
        """
        response = await ue5.send_command("get_material_info", {
            "material_path": material_path,
        })
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"
