# Games by Hyper 2026.

"""Animation curve, blend space, montage section, and sync marker tools for UE5 MCP."""


def register_animation_editing_tools(server, ue5):

    @server.tool()
    async def edit_anim_curves(
        asset_path: str,
        operation: str,
        curve_name: str = "",
        bone_name: str = "",
        keys: list[dict] = [],
        start_frame: int = 0,
        end_frame: int = -1
    ) -> str:
        """Edit animation curves on AnimSequence assets.

        Operations:
        - list_curves: List all float curves and bone tracks
        - add_curve: Add a new float curve
        - remove_curve: Remove a float curve by name
        - set_curve_keys: Set keyframes on a curve (keys: [{time, value}, ...])
        - get_bone_track: Get bone transform data for a range of frames

        Args:
            asset_path: Path to AnimSequence asset
            operation: Operation to perform
            curve_name: Name of the curve (for add/remove/set_keys)
            bone_name: Bone name (for get_bone_track)
            keys: Array of {time, value} keyframes (for set_curve_keys)
            start_frame: Start frame for bone track data
            end_frame: End frame (-1 for all frames)
        """
        params = {"asset_path": asset_path, "operation": operation}
        if curve_name: params["curve_name"] = curve_name
        if bone_name: params["bone_name"] = bone_name
        if keys: params["keys"] = keys
        if start_frame > 0: params["start_frame"] = start_frame
        if end_frame >= 0: params["end_frame"] = end_frame
        return await ue5.send_formatted("edit_anim_curves", params)

    @server.tool()
    async def edit_blend_space(
        asset_path: str,
        operation: str,
        is_1d: bool = False,
        skeleton: str = "",
        animation: str = "",
        x: float = 0.0,
        y: float = 0.0,
        sample_index: int = -1,
        axis_index: int = 0,
        axis_x_name: str = "",
        axis_x_min: float = 0.0,
        axis_x_max: float = 0.0,
        axis_y_name: str = "",
        axis_y_min: float = 0.0,
        axis_y_max: float = 0.0,
        name: str = "",
        min_val: float = 0.0,
        max_val: float = 0.0,
        grid_num: int = 0
    ) -> str:
        """Create and edit BlendSpace assets.

        Operations:
        - create: Create new BlendSpace (set is_1d=true for 1D)
        - add_sample: Add animation sample at coordinates
        - remove_sample: Remove sample by index
        - set_axis: Configure axis parameters
        - get_info: Get blend space info including samples and axes

        Args:
            asset_path: Path to BlendSpace asset
            operation: Operation to perform
            is_1d: Create as 1D BlendSpace
            skeleton: Skeleton asset path (for create)
            animation: Animation path (for add_sample)
            x: X coordinate for sample
            y: Y coordinate for sample
            sample_index: Sample index (for remove)
            axis_index: Axis index (0=X, 1=Y) for set_axis
            axis_x_name: X axis name (for create)
            axis_x_min: X axis min (for create)
            axis_x_max: X axis max (for create)
            axis_y_name: Y axis name (for create)
            axis_y_min: Y axis min (for create)
            axis_y_max: Y axis max (for create)
            name: Axis name (for set_axis)
            min_val: Axis min (for set_axis)
            max_val: Axis max (for set_axis)
            grid_num: Grid divisions (for set_axis)
        """
        params = {"asset_path": asset_path, "operation": operation}
        if operation == "create":
            if is_1d: params["is_1d"] = is_1d
            if skeleton: params["skeleton"] = skeleton
            if axis_x_name: params["axis_x_name"] = axis_x_name
            if axis_x_max != 0.0: params["axis_x_min"] = axis_x_min; params["axis_x_max"] = axis_x_max
            if axis_y_name: params["axis_y_name"] = axis_y_name
            if axis_y_max != 0.0: params["axis_y_min"] = axis_y_min; params["axis_y_max"] = axis_y_max
        if operation == "add_sample":
            params["animation"] = animation
            params["x"] = x
            params["y"] = y
        if operation == "remove_sample" and sample_index >= 0:
            params["sample_index"] = sample_index
        if operation == "set_axis":
            params["axis_index"] = axis_index
            if name: params["name"] = name
            if min_val != 0.0: params["min"] = min_val
            if max_val != 0.0: params["max"] = max_val
            if grid_num > 0: params["grid_num"] = grid_num
        return await ue5.send_formatted("edit_blend_space", params)

    @server.tool()
    async def edit_anim_montage_sections(
        asset_path: str,
        operation: str,
        section_name: str = "",
        start_time: float = 0.0,
        next_section: str = ""
    ) -> str:
        """Edit AnimMontage sections - add, remove, and link sections.

        Operations:
        - add_section: Add a new section at a time
        - remove_section: Remove a section by name
        - set_next_section: Link a section to the next section
        - get_info: Get all sections, slots, and play length

        Args:
            asset_path: Path to AnimMontage asset
            operation: Operation to perform
            section_name: Section name
            start_time: Start time for new section
            next_section: Next section name (for linking)
        """
        params = {"asset_path": asset_path, "operation": operation}
        if section_name: params["section_name"] = section_name
        if start_time > 0.0: params["start_time"] = start_time
        if next_section: params["next_section"] = next_section
        return await ue5.send_formatted("edit_anim_montage_sections", params)

    @server.tool()
    async def edit_sync_markers(
        asset_path: str,
        operation: str,
        marker_name: str = "",
        time: float = -1.0
    ) -> str:
        """Edit sync markers on AnimSequence assets.

        Operations:
        - add: Add a sync marker at a time
        - remove: Remove a sync marker by name (optionally at specific time)
        - list: List all sync markers

        Args:
            asset_path: Path to AnimSequence asset
            operation: Operation to perform (add, remove, list)
            marker_name: Name of the sync marker
            time: Time position for the marker
        """
        params = {"asset_path": asset_path, "operation": operation}
        if marker_name: params["marker_name"] = marker_name
        if time >= 0.0: params["time"] = time
        return await ue5.send_formatted("edit_sync_markers", params)
