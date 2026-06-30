# Games by Hyper 2026.

"""Level Design tools for HyperAgent."""


def register_level_design_tools(server, ue5):

    @server.tool()
    async def spawn_volume(
        volume_type: str = "TriggerVolume",
        x: float = 0, y: float = 0, z: float = 0,
        extent_x: float = 200, extent_y: float = 200, extent_z: float = 200,
        label: str = ""
    ) -> str:
        """Spawn a volume actor (TriggerVolume, BlockingVolume, KillZVolume, AudioVolume, etc.).

        Args:
            volume_type: TriggerVolume, BlockingVolume, KillZVolume, AudioVolume, or any volume class name
            x: X position
            y: Y position
            z: Z position
            extent_x: X extent/size
            extent_y: Y extent/size
            extent_z: Z extent/size
            label: Actor label (optional)
        """
        params = {
            "volume_type": volume_type,
            "x": x, "y": y, "z": z,
            "extent_x": extent_x, "extent_y": extent_y, "extent_z": extent_z,
        }
        if label:
            params["label"] = label
        return await ue5.send_formatted("spawn_volume", params)

    @server.tool()
    async def create_spline(
        x: float = 0, y: float = 0, z: float = 0,
        points: list = None,
        closed: bool = False,
        label: str = "SplineActor"
    ) -> str:
        """Create a spline actor with optional initial points.

        Args:
            x: Actor X position
            y: Actor Y position
            z: Actor Z position
            points: List of point dicts [{"x":0,"y":0,"z":0}, ...] (optional)
            closed: Create a closed loop spline
            label: Actor label
        """
        params = {"x": x, "y": y, "z": z, "closed": closed, "label": label}
        if points:
            params["points"] = points
        return await ue5.send_formatted("create_spline", params)

    @server.tool()
    async def set_spline_points(
        actor_name: str,
        points: list = None,
        append: bool = False,
        closed: bool = False
    ) -> str:
        """Set or append points on a spline actor.

        Args:
            actor_name: Name of the spline actor
            points: List of point dicts [{"x":0,"y":0,"z":0}, ...]
            append: True to add points to existing, False to replace all
            closed: Set spline as closed loop
        """
        params = {"actor_name": actor_name, "append": append}
        if points:
            params["points"] = points
        if closed:
            params["closed"] = closed
        return await ue5.send_formatted("set_spline_points", params)
