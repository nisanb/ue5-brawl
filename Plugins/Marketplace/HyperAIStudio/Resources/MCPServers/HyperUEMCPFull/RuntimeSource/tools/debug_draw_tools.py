# Games by Hyper 2026.

"""In-viewport debug drawing tools."""


def register_debug_draw_tools(server, ue5):

    @server.tool()
    async def draw_debug_line(
        start_x: float, start_y: float, start_z: float,
        end_x: float, end_y: float, end_z: float,
        color: str = "green",
        duration: float = 10.0,
        thickness: float = 2.0,
        persistent: bool = True,
    ) -> str:
        """Draw a debug line in the editor/PIE world."""
        return await ue5.send_formatted("debug_draw", locals() | {"shape": "line"})

    @server.tool()
    async def draw_debug_arrow(
        start_x: float, start_y: float, start_z: float,
        end_x: float, end_y: float, end_z: float,
        color: str = "yellow",
        duration: float = 10.0,
        thickness: float = 2.0,
        persistent: bool = True,
    ) -> str:
        """Draw a debug arrow in the editor/PIE world."""
        return await ue5.send_formatted("debug_draw", locals() | {"shape": "arrow"})

    @server.tool()
    async def draw_debug_sphere(
        center_x: float, center_y: float, center_z: float,
        radius: float = 100.0,
        color: str = "cyan",
        duration: float = 10.0,
        thickness: float = 2.0,
        persistent: bool = True,
    ) -> str:
        """Draw a debug sphere in the editor/PIE world."""
        return await ue5.send_formatted("debug_draw", locals() | {"shape": "sphere"})

    @server.tool()
    async def draw_debug_box(
        center_x: float, center_y: float, center_z: float,
        extent_x: float = 50.0, extent_y: float = 50.0, extent_z: float = 50.0,
        color: str = "magenta",
        duration: float = 10.0,
        thickness: float = 2.0,
        persistent: bool = True,
    ) -> str:
        """Draw a debug box in the editor/PIE world."""
        return await ue5.send_formatted("debug_draw", locals() | {"shape": "box"})

    @server.tool()
    async def draw_debug_text(
        text: str,
        location_x: float, location_y: float, location_z: float,
        color: str = "white",
        duration: float = 10.0,
        persistent: bool = True,
    ) -> str:
        """Draw debug text in the editor/PIE world."""
        return await ue5.send_formatted("debug_draw", locals() | {"shape": "text"})

    @server.tool()
    async def clear_debug_draw() -> str:
        """Clear persistent debug draw lines/shapes."""
        return await ue5.send_formatted("clear_debug_draw", {})
