# Games by Hyper 2026.

"""
Extended actor manipulation tools for UE5 MCP.
Handles duplication, renaming, visibility, mobility, tags, attachment, selection, components.
"""

import json
from mcp.server.fastmcp import FastMCP
from hyper_connection import HyperConnection
from tools.markdown_format import component_details_md


def register_actor_tools(server: FastMCP, ue5: HyperConnection):
    """Register all extended actor-related MCP tools."""

    @server.tool()
    async def duplicate_actor(
        actor_name: str,
        offset_x: float | None = None,
        offset_y: float | None = None,
        offset_z: float | None = None,
        new_label: str = "",
    ) -> str:
        """Duplicate an actor in the UE5 level.

        Args:
            actor_name: The name or label of the actor to duplicate.
            offset_x: X offset from original position.
            offset_y: Y offset from original position.
            offset_z: Z offset from original position.
            new_label: Optional label for the new actor.

        Returns:
            JSON with the duplicated actor's name, label, and class.
        """
        params = {"actor_name": actor_name}
        for key, val in [("offset_x", offset_x), ("offset_y", offset_y), ("offset_z", offset_z)]:
            if val is not None:
                params[key] = val
        if new_label:
            params["new_label"] = new_label

        response = await ue5.send_command("duplicate_actor", params)
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def rename_actor(actor_name: str, new_label: str) -> str:
        """Rename an actor's display label.

        Args:
            actor_name: The current name or label of the actor.
            new_label: The new display label.

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("rename_actor", {
            "actor_name": actor_name,
            "new_label": new_label,
        })
        if response.get("success"):
            return response.get("result", {}).get("message", "Renamed")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def set_actor_hidden(actor_name: str, hidden: bool) -> str:
        """Show or hide an actor in the game.

        Args:
            actor_name: The name or label of the actor.
            hidden: True to hide, False to show.

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("set_actor_hidden", {
            "actor_name": actor_name,
            "hidden": hidden,
        })
        if response.get("success"):
            return response.get("result", {}).get("message", "Done")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def set_actor_mobility(actor_name: str, mobility: str) -> str:
        """Set an actor's mobility (Static, Stationary, or Movable).

        Args:
            actor_name: The name or label of the actor.
            mobility: One of "Static", "Stationary", or "Movable".

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("set_actor_mobility", {
            "actor_name": actor_name,
            "mobility": mobility,
        })
        if response.get("success"):
            return response.get("result", {}).get("message", "Done")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def set_actor_tags(actor_name: str, tags: list[str]) -> str:
        """Set tags on an actor (replaces all existing tags).

        Args:
            actor_name: The name or label of the actor.
            tags: List of tag strings to set.

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("set_actor_tags", {
            "actor_name": actor_name,
            "tags": tags,
        })
        if response.get("success"):
            return response.get("result", {}).get("message", "Tags set")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def attach_actors(child_actor: str, parent_actor: str, socket_name: str = "") -> str:
        """Attach one actor to another (child to parent).

        Args:
            child_actor: The name or label of the child actor.
            parent_actor: The name or label of the parent actor.
            socket_name: Optional socket name on the parent.

        Returns:
            Confirmation message or error.
        """
        params = {
            "child_actor": child_actor, "parent_actor": parent_actor,
            "child_name": child_actor, "parent_name": parent_actor,
        }
        if socket_name:
            params["socket_name"] = socket_name

        response = await ue5.send_command("attach_actors", params)
        if response.get("success"):
            return response.get("result", {}).get("message", "Attached")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def detach_actor(actor_name: str) -> str:
        """Detach an actor from its parent.

        Args:
            actor_name: The name or label of the actor to detach.

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("detach_actor", {"actor_name": actor_name})
        if response.get("success"):
            return response.get("result", {}).get("message", "Detached")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def select_actors(actor_names: list[str], append: bool = False) -> str:
        """Select actors in the editor viewport.

        Args:
            actor_names: List of actor names/labels to select.
            append: If True, add to current selection. If False, replace selection.

        Returns:
            Confirmation message or error.
        """
        params = {"actor_names": actor_names}
        if append:
            params["append"] = True

        response = await ue5.send_command("select_actors", params)
        if response.get("success"):
            return response.get("result", {}).get("message", "Selected")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def add_component(
        actor_name: str,
        component_type: str,
        component_name: str = "",
    ) -> str:
        """Add a new component to an actor.

        Args:
            actor_name: The name or label of the actor.
            component_type: The component class (e.g. "StaticMeshComponent",
                           "PointLightComponent", "AudioComponent").
            component_name: Optional name for the new component.

        Returns:
            JSON with the new component's name and class.
        """
        params = {"actor_name": actor_name, "component_type": component_type}
        if component_name:
            params["component_name"] = component_name

        response = await ue5.send_command("add_component", params)
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def remove_component(actor_name: str, component_name: str) -> str:
        """Remove a component from an actor.

        Args:
            actor_name: The name or label of the actor.
            component_name: The name of the component to remove.

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("remove_component", {
            "actor_name": actor_name,
            "component_name": component_name,
        })
        if response.get("success"):
            return response.get("result", {}).get("message", "Removed")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def set_component_property(
        actor_name: str,
        component_name: str,
        property_name: str,
        property_value: str,
    ) -> str:
        """Set a property on a specific component.

        Args:
            actor_name: The name or label of the actor.
            component_name: The name of the component.
            property_name: The property name.
            property_value: The property value as a string.

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("set_component_property", {
            "actor_name": actor_name,
            "component_name": component_name,
            "property_name": property_name,
            "property_value": property_value,
        })
        if response.get("success"):
            return response.get("result", {}).get("message", "Property set")
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def get_component_details(actor_name: str, component_name: str, format: str = "text") -> str:
        """Get detailed info about a specific component on an actor.

        Args:
            actor_name: The name or label of the actor.
            component_name: The name of the component.
            format: "text" (compact, default), "md" (Markdown table), "json" (structured).

        Returns:
            Component details, transform, and editable properties.
        """
        params = {
            "actor_name": actor_name,
            "component_name": component_name,
        }
        if format == "text":
            params["format"] = "text"

        response = await ue5.send_command("get_component_details", params)
        if not response.get("success"):
            return f"Error: {response.get('error', 'Unknown error')}"
        if format == "text":
            return response.get("message", "")
        data = response.get("result", {})
        if format == "md":
            return component_details_md(data)
        return json.dumps(data, indent=2)
