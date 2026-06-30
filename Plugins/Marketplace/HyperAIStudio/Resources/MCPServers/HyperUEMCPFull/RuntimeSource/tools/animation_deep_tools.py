# Games by Hyper 2026.

"""Deep animation and skeleton editing tools for HyperAgent."""


def register_animation_deep_tools(server, ue5):

    @server.tool()
    async def edit_anim_sequence(
        asset_path: str,
        action: str,
        rate_scale: float = 0.0,
        looping: bool = False,
        notify_name: str = "",
        notify_class: str = "",
        time: float = 0.0
    ) -> str:
        """Edit animation sequence properties, notifies, and metadata.

        Actions:
        - get_info: Get sequence length, frame count, rate scale, notifies, curves
        - set_rate_scale: Change playback rate (rate_scale param)
        - set_looping: Enable/disable looping
        - add_notify: Add an anim notify at a specific time
        - remove_notify: Remove a notify by name

        Args:
            asset_path: Path to the AnimSequence asset (e.g. "/Game/Animations/Run")
            action: One of: get_info, set_rate_scale, set_looping, add_notify, remove_notify
            rate_scale: Playback rate multiplier (for set_rate_scale)
            looping: Loop flag (for set_looping)
            notify_name: Name of the notify (for add/remove)
            notify_class: Class of AnimNotify to add (for add_notify)
            time: Time in seconds to place the notify (for add_notify)

        Returns:
            Sequence info or confirmation of the edit.
        """
        params = {"asset_path": asset_path, "action": action}
        if rate_scale != 0.0:
            params["rate_scale"] = rate_scale
        if looping:
            params["looping"] = looping
        if notify_name:
            params["notify_name"] = notify_name
        if notify_class:
            params["notify_class"] = notify_class
        if time != 0.0:
            params["time"] = time

        return await ue5.send_formatted("edit_anim_sequence", params)

    @server.tool()
    async def edit_skeleton(
        asset_path: str,
        action: str,
        socket_name: str = "",
        bone_name: str = "",
        location: str = "",
        rotation: str = "",
        scale: str = "",
        source_bone: str = "",
        target_bone: str = ""
    ) -> str:
        """Edit skeleton assets - bones, sockets, and virtual bones.

        Actions:
        - get_bones: List all bones in the skeleton hierarchy
        - get_sockets: List all sockets with their parent bones and transforms
        - add_socket: Add a new socket to a bone
        - remove_socket: Remove a socket by name
        - add_virtual_bone: Add a virtual bone between source and target bones
        - get_virtual_bones: List all virtual bones

        Args:
            asset_path: Path to the Skeleton asset (e.g. "/Game/Characters/Mannequin/Skeleton")
            action: One of the actions listed above
            socket_name: Socket name (for add/remove socket)
            bone_name: Parent bone (for add_socket)
            location: Location as "X,Y,Z" string (for add_socket)
            rotation: Rotation as "Pitch,Yaw,Roll" string (for add_socket)
            scale: Scale as "X,Y,Z" string (for add_socket)
            source_bone: Source bone for virtual bone
            target_bone: Target bone for virtual bone

        Returns:
            Skeleton data or confirmation of the edit.
        """
        params = {"asset_path": asset_path, "action": action}
        if socket_name:
            params["socket_name"] = socket_name
        if bone_name:
            params["bone_name"] = bone_name
        if location:
            params["location"] = location
        if rotation:
            params["rotation"] = rotation
        if scale:
            params["scale"] = scale
        if source_bone:
            params["source_bone"] = source_bone
        if target_bone:
            params["target_bone"] = target_bone

        return await ue5.send_formatted("edit_skeleton", params)
