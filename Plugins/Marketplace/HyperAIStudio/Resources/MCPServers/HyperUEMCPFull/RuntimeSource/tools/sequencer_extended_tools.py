# Games by Hyper 2026.

"""Sequencer Extended tools for UE5 MCP - camera rigs, shakes, movie render, subsequences."""


def register_sequencer_extended_tools(server, ue5):

    @server.tool()
    async def create_camera_rig_rail(rail_name: str = "CameraRigRail", x: float = 0.0, y: float = 0.0, z: float = 0.0) -> str:
        """Create a Camera Rig Rail actor for cinematic camera movements.
        Args:
            rail_name: Name for the rail actor
            x: Position X
            y: Position Y
            z: Position Z
        """
        return await ue5.send_formatted("create_camera_rig_rail", {"rail_name": rail_name, "x": x, "y": y, "z": z})

    @server.tool()
    async def create_camera_shake(asset_path: str, shake_name: str, duration: float = 0.5, blend_in_time: float = 0.1, blend_out_time: float = 0.2, loc_amplitude: float = 0.0, loc_frequency: float = 0.0, rot_amplitude: float = 0.0, rot_frequency: float = 0.0) -> str:
        """Create a Camera Shake Blueprint with oscillation settings.
        Args:
            asset_path: Directory path (e.g. /Game/Cinematics)
            shake_name: Name for the shake BP
            duration: Duration in seconds (0 = infinite)
            blend_in_time: Blend in time
            blend_out_time: Blend out time
            loc_amplitude: Location oscillation amplitude (all axes)
            loc_frequency: Location oscillation frequency (all axes)
            rot_amplitude: Rotation oscillation amplitude (pitch/yaw/roll)
            rot_frequency: Rotation oscillation frequency (pitch/yaw/roll)
        """
        params = {"asset_path": asset_path, "asset_name": shake_name}
        if duration != 0.5: params["duration"] = duration
        if blend_in_time != 0.1: params["blend_in_time"] = blend_in_time
        if blend_out_time != 0.2: params["blend_out_time"] = blend_out_time
        if loc_amplitude > 0: params["loc_amplitude"] = loc_amplitude
        if loc_frequency > 0: params["loc_frequency"] = loc_frequency
        if rot_amplitude > 0: params["rot_amplitude"] = rot_amplitude
        if rot_frequency > 0: params["rot_frequency"] = rot_frequency
        return await ue5.send_formatted("create_camera_shake", params)

    @server.tool()
    async def configure_movie_render_queue(sequence_path: str = "", output_directory: str = "", output_format: str = "png", resolution_x: int = 1920, resolution_y: int = 1080) -> str:
        """Configure Movie Render Queue settings and check MRQ availability.
        Args:
            sequence_path: Content path to the Level Sequence to render
            output_directory: Output directory for rendered frames
            output_format: Format: png, exr, jpg, avi
            resolution_x: Resolution width
            resolution_y: Resolution height
        """
        params = {"output_format": output_format, "resolution_x": resolution_x, "resolution_y": resolution_y}
        if sequence_path: params["sequence_path"] = sequence_path
        if output_directory: params["output_directory"] = output_directory
        return await ue5.send_formatted("configure_movie_render_queue", params)

    @server.tool()
    async def add_subsequence(sequence_path: str, subsequence_path: str, start_frame: int = 0) -> str:
        """Add a subsequence (shot) track to a Level Sequence.
        Args:
            sequence_path: Content path to the parent Level Sequence
            subsequence_path: Content path to the child Level Sequence to embed
            start_frame: Start frame for the subsequence
        """
        # Guard against circular self-reference which crashes the editor
        if sequence_path.strip("/") == subsequence_path.strip("/"):
            return "Error: Cannot add a sequence as its own subsequence (circular reference would crash the editor)."
        return await ue5.send_formatted("add_subsequence", {"sequence_path": sequence_path, "subsequence_path": subsequence_path, "start_frame": start_frame})

    @server.tool()
    async def add_sequence_event(sequence_path: str, event_name: str = "NewEvent", frame: int = 0) -> str:
        """Add an event track to a Level Sequence. Creates the event track if it doesn't exist.
        Args:
            sequence_path: Content path to the Level Sequence
            event_name: Name of the event
            frame: Frame number for the event key
        """
        return await ue5.send_formatted("add_sequence_event", {"sequence_path": sequence_path, "event_name": event_name, "frame": frame})
