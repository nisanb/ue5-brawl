# Games by Hyper 2026.

"""Character setup tools for HyperAgent."""


def register_character_tools(server, ue5):

    @server.tool()
    async def set_skeletal_mesh(
        actor_name: str,
        mesh_path: str
    ) -> str:
        """Assign a skeletal mesh to an actor's SkeletalMeshComponent.

        Args:
            actor_name: Name/label of the actor
            mesh_path: Content path to the skeletal mesh asset
        """
        return await ue5.send_formatted("set_skeletal_mesh", {
            "actor_name": actor_name, "mesh_path": mesh_path
        })

    @server.tool()
    async def set_animation_blueprint(
        actor_name: str,
        anim_blueprint_path: str
    ) -> str:
        """Assign an Animation Blueprint to an actor's SkeletalMeshComponent.

        Args:
            actor_name: Name/label of the actor
            anim_blueprint_path: Content path to the AnimBP asset
        """
        return await ue5.send_formatted("set_animation_blueprint", {
            "actor_name": actor_name, "anim_blueprint_path": anim_blueprint_path
        })

    @server.tool()
    async def configure_character_movement(
        actor_name: str,
        max_walk_speed: float = -1,
        max_acceleration: float = -1,
        jump_z_velocity: float = -1,
        gravity_scale: float = -1,
        air_control: float = -1,
        ground_friction: float = -1,
        braking_deceleration: float = -1,
        can_fly: bool = False,
        can_swim: bool = True,
        crouch_half_height: float = -1
    ) -> str:
        """Configure a Character's movement component properties.

        Args:
            actor_name: Name/label of the Character actor
            max_walk_speed: Maximum walk speed (-1 to skip)
            max_acceleration: Max acceleration (-1 to skip)
            jump_z_velocity: Jump impulse velocity (-1 to skip)
            gravity_scale: Gravity multiplier (-1 to skip)
            air_control: Air control amount 0-1 (-1 to skip)
            ground_friction: Ground friction coefficient (-1 to skip)
            braking_deceleration: Braking deceleration while walking (-1 to skip)
            can_fly: Enable flying movement mode
            can_swim: Enable swimming
            crouch_half_height: Crouched capsule half-height (-1 to skip)
        """
        params = {"actor_name": actor_name}
        if max_walk_speed >= 0:
            params["max_walk_speed"] = max_walk_speed
        if max_acceleration >= 0:
            params["max_acceleration"] = max_acceleration
        if jump_z_velocity >= 0:
            params["jump_z_velocity"] = jump_z_velocity
        if gravity_scale >= 0:
            params["gravity_scale"] = gravity_scale
        if air_control >= 0:
            params["air_control"] = air_control
        if ground_friction >= 0:
            params["ground_friction"] = ground_friction
        if braking_deceleration >= 0:
            params["braking_deceleration"] = braking_deceleration
        if can_fly:
            params["can_fly"] = True
        if not can_swim:
            params["can_swim"] = False
        if crouch_half_height >= 0:
            params["crouch_half_height"] = crouch_half_height
        return await ue5.send_formatted("configure_character_movement", params)

    @server.tool()
    async def spawn_character(
        x: float = 0, y: float = 0, z: float = 100,
        blueprint_path: str = "",
        mesh_path: str = "",
        label: str = ""
    ) -> str:
        """Spawn a Character actor in the level.

        Args:
            x: X position
            y: Y position
            z: Z position
            blueprint_path: Optional Character blueprint to spawn from
            mesh_path: Optional skeletal mesh to assign
            label: Actor label
        """
        params = {"x": x, "y": y, "z": z}
        if blueprint_path:
            params["blueprint_path"] = blueprint_path
        if mesh_path:
            params["mesh_path"] = mesh_path
        if label:
            params["label"] = label
        return await ue5.send_formatted("spawn_character", params)

    @server.tool()
    async def set_capsule_size(
        actor_name: str,
        radius: float = -1,
        half_height: float = -1
    ) -> str:
        """Set the capsule component size on an actor (typically a Character).

        Args:
            actor_name: Name/label of the actor
            radius: Capsule radius (-1 to keep current)
            half_height: Capsule half-height (-1 to keep current)
        """
        params = {"actor_name": actor_name}
        if radius >= 0:
            params["radius"] = radius
        if half_height >= 0:
            params["half_height"] = half_height
        return await ue5.send_formatted("set_capsule_size", params)
