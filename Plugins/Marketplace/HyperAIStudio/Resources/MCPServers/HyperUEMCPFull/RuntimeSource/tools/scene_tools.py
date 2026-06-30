# Games by Hyper 2026.

"""
Scene manipulation tools for UE5 MCP.
Handles actors: listing, spawning, deleting, transforming, properties.
"""

import json
from mcp.server.fastmcp import FastMCP
from hyper_connection import HyperConnection
from tools.markdown_format import actors_md, actor_details_md


def register_scene_tools(server: FastMCP, ue5: HyperConnection):
    """Register all scene-related MCP tools."""

    @server.tool()
    async def author_scene_plan(plan_json: str, save_level: bool = False) -> str:
        """Apply a scene/level authoring plan through one agent tool call.

        Use this for multi-actor scene edits instead of many separate spawn/transform/property
        calls. The plan can spawn actors, update transforms/properties, assign materials,
        add components, attach actors, delete actors, select final actors, and optionally save.

        Args:
            plan_json: JSON object with optional keys: actors, updates, attachments, delete, select.
                       actors items accept type/actor_type, label/name, x/y/z, pitch/yaw/roll,
                       scale_x/y/z, properties, material_path, components.
            save_level: Whether to save the current level after the plan.

        Returns:
            JSON summary with per-step results and spawned actor aliases.
        """
        try:
            plan = json.loads(plan_json) if isinstance(plan_json, str) else plan_json
        except Exception as exc:
            return f"Error: Invalid JSON for plan_json: {exc}"
        if not isinstance(plan, dict):
            return "Error: plan_json must be a JSON object"

        steps: list[dict] = []
        aliases: dict[str, str] = {}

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

        def _actor_ref(value: str) -> str:
            return aliases.get(value, value)

        for index, actor in enumerate(plan.get("actors", []) or []):
            if not isinstance(actor, dict):
                continue
            actor_type = actor.get("actor_type") or actor.get("type") or actor.get("class")
            if not actor_type:
                return f"Error: actors[{index}] missing actor_type/type"
            transform = actor.get("transform") if isinstance(actor.get("transform"), dict) else {}
            params = {
                "actor_type": str(actor_type),
                "x": actor.get("x", transform.get("x", 0.0)),
                "y": actor.get("y", transform.get("y", 0.0)),
                "z": actor.get("z", transform.get("z", 0.0)),
                "pitch": actor.get("pitch", transform.get("pitch", 0.0)),
                "yaw": actor.get("yaw", transform.get("yaw", 0.0)),
                "roll": actor.get("roll", transform.get("roll", 0.0)),
                "scale_x": actor.get("scale_x", transform.get("scale_x", 1.0)),
                "scale_y": actor.get("scale_y", transform.get("scale_y", 1.0)),
                "scale_z": actor.get("scale_z", transform.get("scale_z", 1.0)),
            }
            label = actor.get("label") or actor.get("name")
            if label:
                params["label"] = str(label)
            response = await _record(f"actor[{index}].spawn", "spawn_actor", params)
            if not response.get("success"):
                if actor.get("required", True):
                    return json.dumps({"success": False, "steps": steps, "aliases": aliases}, indent=2, default=str)
                continue
            result = response.get("result", {}) if isinstance(response.get("result"), dict) else {}
            spawned_name = result.get("name") or result.get("actor_name") or result.get("label") or str(label or "")
            if label and spawned_name:
                aliases[str(label)] = spawned_name

            target_name = spawned_name or str(label or "")
            for prop_name, prop_value in (actor.get("properties") or {}).items():
                await _record(f"actor[{index}].property.{prop_name}", "set_actor_property", {
                    "actor_name": target_name,
                    "property_name": str(prop_name),
                    "property_value": str(prop_value),
                })
            if actor.get("material_path"):
                await _record(f"actor[{index}].material", "set_material", {
                    "actor_name": target_name,
                    "material_path": str(actor.get("material_path")),
                    "slot_index": int(actor.get("slot_index", 0) or 0),
                })
            for comp_index, component in enumerate(actor.get("components", []) or []):
                if not isinstance(component, dict):
                    continue
                component_type = component.get("component_type") or component.get("type") or component.get("class")
                if not component_type:
                    continue
                comp_params = {"actor_name": target_name, "component_type": str(component_type)}
                if component.get("component_name") or component.get("name"):
                    comp_params["component_name"] = str(component.get("component_name") or component.get("name"))
                await _record(f"actor[{index}].component[{comp_index}]", "add_component", comp_params)

        for index, update in enumerate(plan.get("updates", []) or []):
            if not isinstance(update, dict):
                continue
            actor_name = _actor_ref(str(update.get("actor_name") or update.get("name") or update.get("label") or ""))
            if not actor_name:
                continue
            transform_keys = ("x", "y", "z", "pitch", "yaw", "roll", "scale_x", "scale_y", "scale_z")
            transform_params = {"actor_name": actor_name}
            transform = update.get("transform") if isinstance(update.get("transform"), dict) else {}
            for key in transform_keys:
                if key in update:
                    transform_params[key] = update[key]
                elif key in transform:
                    transform_params[key] = transform[key]
            if len(transform_params) > 1:
                await _record(f"update[{index}].transform", "set_actor_transform", transform_params)
            for prop_name, prop_value in (update.get("properties") or {}).items():
                await _record(f"update[{index}].property.{prop_name}", "set_actor_property", {
                    "actor_name": actor_name,
                    "property_name": str(prop_name),
                    "property_value": str(prop_value),
                })

        for index, attach in enumerate(plan.get("attachments", []) or []):
            if not isinstance(attach, dict):
                continue
            child = _actor_ref(str(attach.get("child_actor") or attach.get("child") or ""))
            parent = _actor_ref(str(attach.get("parent_actor") or attach.get("parent") or ""))
            if child and parent:
                params = {"child_actor": child, "parent_actor": parent}
                if attach.get("socket_name"):
                    params["socket_name"] = str(attach.get("socket_name"))
                await _record(f"attachment[{index}]", "attach_actors", params)

        for index, actor_name in enumerate(plan.get("delete", []) or []):
            await _record(f"delete[{index}]", "delete_actor", {"actor_name": _actor_ref(str(actor_name))})

        selected = [_actor_ref(str(name)) for name in (plan.get("select", []) or [])]
        selected = [name for name in selected if name]
        if selected:
            await _record("select", "select_actors", {"actor_names": selected})
        if save_level:
            await _record("save_level", "save_current_level", {})

        return json.dumps({
            "success": all(step.get("success") for step in steps),
            "step_count": len(steps),
            "aliases": aliases,
            "steps": steps,
        }, indent=2, default=str)

    @server.tool()
    async def get_actors(class_filter: str = "", format: str = "text") -> str:
        """List all actors in the current UE5 level.
        
        Args:
            class_filter: Optional class name filter (e.g. "StaticMeshActor", "Light").
                          Only actors whose class contains this string will be returned.
            format: "text" (compact, default), "md" (Markdown table), "json" (structured).
        
        Returns:
            Actor listing in the requested format.
        """
        params = {}
        if class_filter:
            params["class_filter"] = class_filter
        if format == "text":
            params["format"] = "text"

        response = await ue5.send_command("get_actors", params)
        if not response.get("success"):
            return f"Error: {response.get('error', 'Unknown error')}"

        if format == "text":
            return response.get("message", "")
        data = response.get("result", {})
        if format == "md":
            return actors_md(data)
        return json.dumps(data, indent=2)

    @server.tool()
    async def get_actor_details(actor_name: str, format: str = "text") -> str:
        """Get detailed information about a specific actor in the UE5 level.
        
        Args:
            actor_name: The name or label of the actor to inspect.
            format: "text" (compact, default), "md" (Markdown), "json" (structured).
        
        Returns:
            Actor details in the requested format.
        """
        params = {"actor_name": actor_name}
        if format == "text":
            params["format"] = "text"

        response = await ue5.send_command("get_actor_details", params)
        if not response.get("success"):
            return f"Error: {response.get('error', 'Unknown error')}"

        if format == "text":
            return response.get("message", "")
        data = response.get("result", {})
        if format == "md":
            return actor_details_md(data)
        return json.dumps(data, indent=2)

    @server.tool()
    async def spawn_actor(
        actor_type: str,
        x: float = 0.0,
        y: float = 0.0,
        z: float = 0.0,
        pitch: float = 0.0,
        yaw: float = 0.0,
        roll: float = 0.0,
        scale_x: float = 1.0,
        scale_y: float = 1.0,
        scale_z: float = 1.0,
        label: str = "",
    ) -> str:
        """Spawn a new actor in the UE5 level.
        
        Args:
            actor_type: Type of actor to spawn. Built-in types: "Cube", "Sphere", "Cylinder",
                       "Cone", "Plane", "PointLight", "DirectionalLight", "SpotLight",
                       "StaticMeshActor". Or a full class path.
            x: X position in world space.
            y: Y position in world space.
            z: Z position in world space.
            pitch: Pitch rotation in degrees.
            yaw: Yaw rotation in degrees.
            roll: Roll rotation in degrees.
            scale_x: X scale factor.
            scale_y: Y scale factor.
            scale_z: Z scale factor.
            label: Optional display label for the actor.
        
        Returns:
            JSON with the spawned actor's name, label, and class.
        """
        params = {
            "actor_type": actor_type,
            "x": x, "y": y, "z": z,
            "pitch": pitch, "yaw": yaw, "roll": roll,
            "scale_x": scale_x, "scale_y": scale_y, "scale_z": scale_z,
        }
        if label:
            params["label"] = label

        response = await ue5.send_command("spawn_actor", params)
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def delete_actor(actor_name: str) -> str:
        """Delete an actor from the UE5 level.
        
        Args:
            actor_name: The name or label of the actor to delete.
        
        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("delete_actor", {"actor_name": actor_name})
        if response.get("success"):
            return response.get("result", {}).get("message", "Actor deleted")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def set_actor_transform(
        actor_name: str,
        x: float | None = None,
        y: float | None = None,
        z: float | None = None,
        pitch: float | None = None,
        yaw: float | None = None,
        roll: float | None = None,
        scale_x: float | None = None,
        scale_y: float | None = None,
        scale_z: float | None = None,
    ) -> str:
        """Move, rotate, or scale an actor in the UE5 level.
        
        Only the provided values are changed; omitted values keep their current values.
        
        Args:
            actor_name: The name or label of the actor to transform.
            x: New X position (or None to keep current).
            y: New Y position (or None to keep current).
            z: New Z position (or None to keep current).
            pitch: New pitch rotation in degrees (or None to keep current).
            yaw: New yaw rotation in degrees (or None to keep current).
            roll: New roll rotation in degrees (or None to keep current).
            scale_x: New X scale (or None to keep current).
            scale_y: New Y scale (or None to keep current).
            scale_z: New Z scale (or None to keep current).
        
        Returns:
            Confirmation message or error.
        """
        params = {"actor_name": actor_name}
        for key, val in [
            ("x", x), ("y", y), ("z", z),
            ("pitch", pitch), ("yaw", yaw), ("roll", roll),
            ("scale_x", scale_x), ("scale_y", scale_y), ("scale_z", scale_z),
        ]:
            if val is not None:
                params[key] = val

        response = await ue5.send_command("set_actor_transform", params)
        if response.get("success"):
            return response.get("result", {}).get("message", "Transform updated")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def set_actor_property(
        actor_name: str,
        property_name: str,
        property_value: str,
    ) -> str:
        """Set a property on an actor or its components using UE5's property system.
        
        Args:
            actor_name: The name or label of the actor.
            property_name: The property name (e.g. "Mobility", "bHidden").
            property_value: The property value as a string (UE will parse it).
        
        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("set_actor_property", {
            "actor_name": actor_name,
            "property_name": property_name,
            "property_value": property_value,
        })
        if response.get("success"):
            return response.get("result", {}).get("message", "Property set")
        return f"Error: {response.get('error', 'Unknown error')}"
