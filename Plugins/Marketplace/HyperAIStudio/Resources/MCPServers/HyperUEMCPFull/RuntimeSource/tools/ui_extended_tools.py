# Games by Hyper 2026.

"""UI Extended tools for UE5 MCP - additional widget types and widget features."""

import json


def register_ui_extended_tools(server, ue5):

    async def _send_widget_cmd(command, params):
        """Send a widget command and return a formatted string response."""
        response = await ue5.send_command(command, params)
        if isinstance(response, dict):
            if response.get("success"):
                return response.get("message", json.dumps(response.get("result", response), indent=2))
            return f"Error: {response.get('error', 'Unknown error')}"
        return str(response)

    @server.tool()
    async def create_widget_animation(widget_path: str, animation_name: str) -> str:
        """Create a new animation track in a Widget Blueprint.
        Args:
            widget_path: Content path to the Widget Blueprint
            animation_name: Name for the animation
        """
        return await _send_widget_cmd("create_widget_animation", {"widget_blueprint_path": widget_path, "animation_name": animation_name})

    @server.tool()
    async def set_widget_binding(widget_path: str, widget_name: str, property_name: str, function_name: str) -> str:
        """Set a property binding on a widget (e.g. text, visibility, color).
        Args:
            widget_path: Content path to the Widget Blueprint
            widget_name: Name of the target widget
            property_name: Property to bind
            function_name: Function to bind to
        """
        return await _send_widget_cmd("set_widget_binding", {"widget_blueprint_path": widget_path, "widget_name": widget_name, "property_name": property_name, "function_name": function_name})

    @server.tool()
    async def set_widget_style(widget_path: str, widget_name: str, style_property: str, value: str) -> str:
        """Set a style property (font, color, size, etc.) on a widget.
        Args:
            widget_path: Content path to the Widget Blueprint
            widget_name: Name of the target widget
            style_property: Style property (e.g. 'Font', 'Color', 'Size', 'Padding')
            value: Value as string (e.g. '24' for size, '1,0,0,1' for color)
        """
        return await _send_widget_cmd("set_widget_style", {"widget_blueprint_path": widget_path, "widget_name": widget_name, "property": style_property, "value": value})

    @server.tool()
    async def add_progress_bar(widget_path: str, bar_name: str, percent: float = 0.5) -> str:
        """Add a Progress Bar widget.
        Args:
            widget_path: Content path to the Widget Blueprint
            bar_name: Name for the progress bar
            percent: Initial fill percentage (0.0 - 1.0)
        """
        return await _send_widget_cmd("add_progress_bar", {"widget_blueprint_path": widget_path, "name": bar_name, "percent": percent})

    @server.tool()
    async def add_slider(widget_path: str, slider_name: str, min_value: float = 0.0, max_value: float = 1.0) -> str:
        """Add a Slider widget.
        Args:
            widget_path: Content path to the Widget Blueprint
            slider_name: Name for the slider
            min_value: Minimum value
            max_value: Maximum value
        """
        return await _send_widget_cmd("add_slider", {"widget_blueprint_path": widget_path, "slider_name": slider_name, "min_value": min_value, "max_value": max_value})

    @server.tool()
    async def add_checkbox(widget_path: str, checkbox_name: str, is_checked: bool = False) -> str:
        """Add a CheckBox widget.
        Args:
            widget_path: Content path to the Widget Blueprint
            checkbox_name: Name for the checkbox
            is_checked: Initial checked state
        """
        return await _send_widget_cmd("add_checkbox", {"widget_blueprint_path": widget_path, "name": checkbox_name, "checked": is_checked})

    @server.tool()
    async def add_scroll_box(widget_path: str, scroll_box_name: str, orientation: str = "vertical") -> str:
        """Add a ScrollBox widget.
        Args:
            widget_path: Content path to the Widget Blueprint
            scroll_box_name: Name for the scroll box
            orientation: 'vertical' or 'horizontal'
        """
        return await _send_widget_cmd("add_scrollbox", {"widget_blueprint_path": widget_path, "name": scroll_box_name, "orientation": orientation})

    @server.tool()
    async def add_list_view(widget_path: str, list_view_name: str, entry_widget_class: str = "") -> str:
        """Add a ListView widget.
        Args:
            widget_path: Content path to the Widget Blueprint
            list_view_name: Name for the list view
            entry_widget_class: Content path to entry widget class (optional)
        """
        return await _send_widget_cmd("add_listview", {"widget_blueprint_path": widget_path, "name": list_view_name, "entry_widget_class": entry_widget_class})

    @server.tool()
    async def add_rich_text_block(widget_path: str, text_name: str, text: str = "", style_set_path: str = "") -> str:
        """Add a Rich Text Block widget.
        Args:
            widget_path: Content path to the Widget Blueprint
            text_name: Name for the rich text block
            text: Initial rich text content
            style_set_path: Content path to a data table for text styles (optional)
        """
        return await _send_widget_cmd("add_rich_text_block", {"widget_blueprint_path": widget_path, "name": text_name, "text": text, "style_set_path": style_set_path})

    @server.tool()
    async def add_throbber(widget_path: str, throbber_name: str, num_pieces: int = 6) -> str:
        """Add a Throbber (loading spinner) widget.
        Args:
            widget_path: Content path to the Widget Blueprint
            throbber_name: Name for the throbber
            num_pieces: Number of throbber pieces
        """
        return await _send_widget_cmd("add_throbber", {"widget_blueprint_path": widget_path, "name": throbber_name, "num_pieces": num_pieces})

    @server.tool()
    async def add_widget_switcher(widget_path: str, switcher_name: str, active_index: int = 0) -> str:
        """Add a Widget Switcher.
        Args:
            widget_path: Content path to the Widget Blueprint
            switcher_name: Name for the widget switcher
            active_index: Initially active child index
        """
        return await _send_widget_cmd("add_widget_switcher", {"widget_blueprint_path": widget_path, "name": switcher_name, "active_index": active_index})

    @server.tool()
    async def add_retainer_box(widget_path: str, retainer_name: str, phase_count: int = 0) -> str:
        """Add a Retainer Box (renders child to texture for performance).
        Args:
            widget_path: Content path to the Widget Blueprint
            retainer_name: Name for the retainer box
            phase_count: Render phase (0 = every frame)
        """
        return await _send_widget_cmd("add_retainer_box", {"widget_blueprint_path": widget_path, "name": retainer_name, "phase_count": phase_count})
