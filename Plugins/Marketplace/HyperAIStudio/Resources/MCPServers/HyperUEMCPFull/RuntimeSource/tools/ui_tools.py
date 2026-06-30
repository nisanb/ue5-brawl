# Games by Hyper 2026.

"""
UI / Widget Blueprint tools for UE5 MCP.
Handles creating Widget Blueprints and adding/configuring UI widgets.
"""

import json
from mcp.server.fastmcp import FastMCP
from hyper_connection import HyperConnection


def register_ui_tools(server: FastMCP, ue5: HyperConnection):
    """Register all UI-related MCP tools."""

    @server.tool()
    async def author_widget_plan(
        blueprint_path: str,
        plan_json: str,
        create_name: str = "",
        create_path: str = "/Game/UI",
        return_tree: bool = True,
    ) -> str:
        """Apply a Widget Blueprint authoring plan through one agent tool call.

        Use this for full screens/menus instead of many separate add_widget_child and
        set_widget_property calls. The plan can create the Widget Blueprint, add children,
        set properties, and remove widgets.

        Args:
            blueprint_path: Existing or expected Widget Blueprint path.
            plan_json: JSON object with optional keys: widgets, properties, remove.
                       widgets items accept widget_type/type, widget_name/name, parent_name/parent,
                       slot/layout fields, text, font_size, and properties.
            create_name: Optional Widget Blueprint name to create before applying the plan.
            create_path: Content folder for create_name.
            return_tree: Include get_widget_tree output at the end.

        Returns:
            JSON summary with per-step results and final widget tree when requested.
        """
        try:
            plan = json.loads(plan_json) if isinstance(plan_json, str) else plan_json
        except Exception as exc:
            return f"Error: Invalid JSON for plan_json: {exc}"
        if not isinstance(plan, dict):
            return "Error: plan_json must be a JSON object"

        steps: list[dict] = []
        effective_path = blueprint_path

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

        create_spec = plan.get("create") if isinstance(plan.get("create"), dict) else {}
        name_to_create = create_name or create_spec.get("name") or create_spec.get("widget_name") or ""
        if name_to_create:
            response = await _record("create_widget_blueprint", "create_widget_blueprint", {
                "name": str(name_to_create),
                "path": str(create_spec.get("path") or create_path),
            })
            if response.get("success"):
                result = response.get("result", {}) if isinstance(response.get("result"), dict) else {}
                effective_path = result.get("path") or f"{create_spec.get('path') or create_path}/{name_to_create}"
            else:
                return json.dumps({"success": False, "blueprint_path": effective_path, "steps": steps}, indent=2, default=str)

        for index, widget in enumerate(plan.get("widgets", []) or []):
            if not isinstance(widget, dict):
                continue
            widget_type = widget.get("widget_type") or widget.get("type")
            widget_name = widget.get("widget_name") or widget.get("name")
            if not widget_type or not widget_name:
                return f"Error: widgets[{index}] missing widget_type/type or widget_name/name"
            params = {
                "widget_path": effective_path,
                "blueprint_path": effective_path,
                "widget_type": str(widget_type),
                "widget_name": str(widget_name),
            }
            aliases = {
                "parent": "parent_name",
                "x": "position_x",
                "y": "position_y",
                "w": "size_x",
                "h": "size_y",
                "width": "size_x",
                "height": "size_y",
            }
            passthrough = {
                "parent_name", "position_x", "position_y", "size_x", "size_y",
                "anchor_min_x", "anchor_min_y", "anchor_max_x", "anchor_max_y",
                "alignment_x", "alignment_y", "auto_size", "text", "font_size",
            }
            for key, value in widget.items():
                target_key = aliases.get(key, key)
                if target_key in passthrough and value is not None and value != "":
                    params[target_key] = value
            response = await _record(f"widget[{index}].add", "add_widget_child", params)
            if not response.get("success") and widget.get("required", True):
                return json.dumps({"success": False, "blueprint_path": effective_path, "steps": steps}, indent=2, default=str)
            property_values = widget.get("properties") if isinstance(widget.get("properties"), dict) else {}
            for prop_name, prop_value in property_values.items():
                await _record(f"widget[{index}].property.{prop_name}", "set_widget_property", {
                    "widget_path": effective_path,
                    "blueprint_path": effective_path,
                    "widget_name": str(widget_name),
                    "property_name": str(prop_name),
                    "property_value": str(prop_value),
                })

        for index, item in enumerate(plan.get("properties", []) or []):
            if not isinstance(item, dict):
                continue
            widget_name = item.get("widget_name") or item.get("name")
            props = item.get("properties") if isinstance(item.get("properties"), dict) else {}
            if not widget_name:
                continue
            for prop_name, prop_value in props.items():
                await _record(f"properties[{index}].{prop_name}", "set_widget_property", {
                    "widget_path": effective_path,
                    "blueprint_path": effective_path,
                    "widget_name": str(widget_name),
                    "property_name": str(prop_name),
                    "property_value": str(prop_value),
                })

        for index, widget_name in enumerate(plan.get("remove", []) or []):
            await _record(f"remove[{index}]", "remove_widget", {
                "widget_path": effective_path,
                "blueprint_path": effective_path,
                "widget_name": str(widget_name),
            })

        tree = None
        if return_tree:
            tree = await ue5.send_command("get_widget_tree", {
                "widget_path": effective_path,
                "blueprint_path": effective_path,
            })

        return json.dumps({
            "success": all(step.get("success") for step in steps) and (not tree or bool(tree.get("success"))),
            "blueprint_path": effective_path,
            "step_count": len(steps),
            "steps": steps,
            "tree": tree,
        }, indent=2, default=str)

    @server.tool()
    async def create_widget_blueprint(name: str, path: str = "/Game/UI") -> str:
        """Create a new Widget Blueprint asset in UE5.

        Creates a UserWidget blueprint with a root CanvasPanel.
        Use add_widget_child to populate it with buttons, text, images, etc.

        Args:
            name: Name for the widget blueprint (e.g. "WBP_MainMenu").
            path: Content path to create it in (default: "/Game/UI").

        Returns:
            JSON with the created blueprint name, path, and root widget name.
        """
        response = await ue5.send_command("create_widget_blueprint", {
            "name": name,
            "path": path,
        })
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def add_widget_child(
        blueprint_path: str,
        widget_type: str,
        widget_name: str,
        parent_name: str = "",
        position_x: float | None = None,
        position_y: float | None = None,
        size_x: float | None = None,
        size_y: float | None = None,
        anchor_min_x: float | None = None,
        anchor_min_y: float | None = None,
        anchor_max_x: float | None = None,
        anchor_max_y: float | None = None,
        alignment_x: float | None = None,
        alignment_y: float | None = None,
        auto_size: bool = False,
        text: str = "",
        font_size: int | None = None,
    ) -> str:
        """Add a child widget to a Widget Blueprint in UE5.

        Args:
            blueprint_path: Path to the Widget Blueprint (e.g. "/Game/UI/WBP_MainMenu").
            widget_type: Type of widget. Options: "CanvasPanel", "VerticalBox", "HorizontalBox",
                        "Overlay", "SizeBox", "Button", "TextBlock", "Image", "Border", "Spacer".
            widget_name: Unique name for this widget instance.
            parent_name: Name of the parent widget. Defaults to root CanvasPanel.
            position_x: X position in parent (for CanvasPanel children).
            position_y: Y position in parent (for CanvasPanel children).
            size_x: Width (for CanvasPanel children).
            size_y: Height (for CanvasPanel children).
            anchor_min_x: Minimum anchor X (0-1).
            anchor_min_y: Minimum anchor Y (0-1).
            anchor_max_x: Maximum anchor X (0-1).
            anchor_max_y: Maximum anchor Y (0-1).
            alignment_x: Alignment X (0-1, 0.5 = centered).
            alignment_y: Alignment Y (0-1, 0.5 = centered).
            auto_size: Whether to auto-size to content.
            text: Initial text (for TextBlock widgets).
            font_size: Font size (for TextBlock widgets).

        Returns:
            JSON with the added widget name, type, and parent.
        """
        params = {
            "widget_path": blueprint_path,
            "blueprint_path": blueprint_path,
            "widget_type": widget_type,
            "widget_name": widget_name,
        }
        if parent_name:
            params["parent_name"] = parent_name
        if position_x is not None:
            params["position_x"] = position_x
        if position_y is not None:
            params["position_y"] = position_y
        if size_x is not None:
            params["size_x"] = size_x
        if size_y is not None:
            params["size_y"] = size_y
        if anchor_min_x is not None:
            params["anchor_min_x"] = anchor_min_x
        if anchor_min_y is not None:
            params["anchor_min_y"] = anchor_min_y
        if anchor_max_x is not None:
            params["anchor_max_x"] = anchor_max_x
        if anchor_max_y is not None:
            params["anchor_max_y"] = anchor_max_y
        if alignment_x is not None:
            params["alignment_x"] = alignment_x
        if alignment_y is not None:
            params["alignment_y"] = alignment_y
        if auto_size:
            params["auto_size"] = True
        if text:
            params["text"] = text
        if font_size is not None:
            params["font_size"] = font_size

        response = await ue5.send_command("add_widget_child", params)
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def set_widget_property(
        blueprint_path: str,
        widget_name: str,
        text: str | None = None,
        font_size: int | None = None,
        color_r: float | None = None,
        color_g: float | None = None,
        color_b: float | None = None,
        color_a: float | None = None,
        justification: str | None = None,
        visibility: str | None = None,
        background_color_r: float | None = None,
        background_color_g: float | None = None,
        background_color_b: float | None = None,
        background_color_a: float | None = None,
        position_x: float | None = None,
        position_y: float | None = None,
        size_x: float | None = None,
        size_y: float | None = None,
        anchor_min_x: float | None = None,
        anchor_min_y: float | None = None,
        anchor_max_x: float | None = None,
        anchor_max_y: float | None = None,
        alignment_x: float | None = None,
        alignment_y: float | None = None,
        width_override: float | None = None,
        height_override: float | None = None,
        brush_color_r: float | None = None,
        brush_color_g: float | None = None,
        brush_color_b: float | None = None,
        brush_color_a: float | None = None,
    ) -> str:
        """Set properties on a widget in a Widget Blueprint.

        Args:
            blueprint_path: Path to the Widget Blueprint.
            widget_name: Name of the widget to modify.
            text: Text content (TextBlock).
            font_size: Font size (TextBlock).
            color_r: Red color component 0-1 (TextBlock/Image).
            color_g: Green color component 0-1 (TextBlock/Image).
            color_b: Blue color component 0-1 (TextBlock/Image).
            color_a: Alpha component 0-1 (TextBlock/Image).
            justification: Text justification: "Left", "Center", "Right" (TextBlock).
            visibility: Widget visibility: "Visible", "Collapsed", "Hidden", "HitTestInvisible", "SelfHitTestInvisible".
            background_color_r: Button background red 0-1.
            background_color_g: Button background green 0-1.
            background_color_b: Button background blue 0-1.
            background_color_a: Button background alpha 0-1.
            position_x: Canvas slot X position.
            position_y: Canvas slot Y position.
            size_x: Canvas slot width.
            size_y: Canvas slot height.
            anchor_min_x: Minimum anchor X (0-1).
            anchor_min_y: Minimum anchor Y (0-1).
            anchor_max_x: Maximum anchor X (0-1).
            anchor_max_y: Maximum anchor Y (0-1).
            alignment_x: Alignment X (0-1).
            alignment_y: Alignment Y (0-1).
            width_override: SizeBox width override.
            height_override: SizeBox height override.
            brush_color_r: Image brush tint red 0-1.
            brush_color_g: Image brush tint green 0-1.
            brush_color_b: Image brush tint blue 0-1.
            brush_color_a: Image brush tint alpha 0-1.

        Returns:
            Confirmation message or error.
        """
        # The C++ command expects one property at a time via property_name/property_value.
        # Iterate over all provided properties and send each as a separate command call.
        property_map = [
            ("text", text), ("font_size", font_size),
            ("color_r", color_r), ("color_g", color_g), ("color_b", color_b), ("color_a", color_a),
            ("justification", justification), ("visibility", visibility),
            ("background_color_r", background_color_r), ("background_color_g", background_color_g),
            ("background_color_b", background_color_b), ("background_color_a", background_color_a),
            ("position_x", position_x), ("position_y", position_y),
            ("size_x", size_x), ("size_y", size_y),
            ("anchor_min_x", anchor_min_x), ("anchor_min_y", anchor_min_y),
            ("anchor_max_x", anchor_max_x), ("anchor_max_y", anchor_max_y),
            ("alignment_x", alignment_x), ("alignment_y", alignment_y),
            ("width_override", width_override), ("height_override", height_override),
            ("brush_color_r", brush_color_r), ("brush_color_g", brush_color_g),
            ("brush_color_b", brush_color_b), ("brush_color_a", brush_color_a),
        ]

        results = []
        errors = []
        for key, val in property_map:
            if val is not None:
                params = {
                    "widget_path": blueprint_path,
                    "blueprint_path": blueprint_path,
                    "widget_name": widget_name,
                    "property_name": key,
                    "property_value": str(val),
                }
                response = await ue5.send_command("set_widget_property", params)
                if response.get("success"):
                    results.append(key)
                else:
                    errors.append(f"{key}: {response.get('error', 'Unknown error')}")

        if not results and not errors:
            return "No properties specified to update"
        parts = []
        if results:
            parts.append(f"Updated: {', '.join(results)}")
        if errors:
            parts.append(f"Errors: {'; '.join(errors)}")
        return " | ".join(parts)

    @server.tool()
    async def get_widget_tree(blueprint_path: str) -> str:
        """Get the widget hierarchy of a Widget Blueprint.

        Args:
            blueprint_path: Path to the Widget Blueprint (e.g. "/Game/UI/WBP_MainMenu").

        Returns:
            JSON with all widgets, their types, parents, positions, and properties.
        """
        response = await ue5.send_command("get_widget_tree", {
            "widget_path": blueprint_path,
            "blueprint_path": blueprint_path,
        })
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def remove_widget(blueprint_path: str, widget_name: str) -> str:
        """Remove a widget from a Widget Blueprint.

        Args:
            blueprint_path: Path to the Widget Blueprint.
            widget_name: Name of the widget to remove.

        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("remove_widget", {
            "widget_path": blueprint_path,
            "blueprint_path": blueprint_path,
            "widget_name": widget_name,
        })
        if response.get("success"):
            return response.get("result", {}).get("message", "Widget removed")
        return f"Error: {response.get('error', 'Unknown error')}"
