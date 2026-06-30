# Games by Hyper 2026.

"""Spatial scene query tools for actors, bounds, traces, and overlaps."""


def register_scene_query_tools(server, ue5):

    @server.tool()
    async def raycast_scene(
        start_x: float, start_y: float, start_z: float,
        end_x: float, end_y: float, end_z: float,
    ) -> str:
        """Run a visibility raycast in the editor/PIE world."""
        return await ue5.send_formatted("raycast_scene", locals())

    @server.tool()
    async def overlap_scene(
        center_x: float, center_y: float, center_z: float,
        shape: str = "sphere",
        radius: float = 100.0,
        extent_x: float = 100.0,
        extent_y: float = 100.0,
        extent_z: float = 100.0,
    ) -> str:
        """Find actors/components overlapping a sphere or box."""
        return await ue5.send_formatted("overlap_scene", locals())

    @server.tool()
    async def get_actors_in_radius(
        center_x: float, center_y: float, center_z: float,
        radius: float = 1000.0,
    ) -> str:
        """List actors within a radius around a world-space point."""
        return await ue5.send_formatted("get_actors_in_radius", locals())

    @server.tool()
    async def get_scene_bounds() -> str:
        """Get aggregate bounds of actors in the current editor/PIE world."""
        return await ue5.send_formatted("get_scene_bounds", {})

    @server.tool()
    async def get_component_tree(actor_name: str) -> str:
        """Get components and attach-parent information for an actor."""
        return await ue5.send_formatted("get_component_tree", {"actor_name": actor_name})
