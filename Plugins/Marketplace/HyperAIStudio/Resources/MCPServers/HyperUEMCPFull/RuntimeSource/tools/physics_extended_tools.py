# Games by Hyper 2026.

"""Physics Extended tools for UE5 MCP - Chaos destruction, collision, physics volumes."""


def register_physics_extended_tools(server, ue5):

    @server.tool()
    async def setup_chaos_destruction(actor_name: str, enable_damage: bool = True, damage_threshold: float = 500.0, enable_clustering: bool = False, cluster_group_index: int = 0, max_cluster_level: int = 3) -> str:
        """Set up Chaos Destruction on a GeometryCollection or StaticMesh actor.
        Args:
            actor_name: Name of the actor
            enable_damage: Enable damage/fracture notifications
            damage_threshold: Minimum damage for fracture (GeometryCollection only)
            enable_clustering: Enable cluster grouping (GeometryCollection only)
            cluster_group_index: Cluster group index (GeometryCollection only)
            max_cluster_level: Maximum cluster level (GeometryCollection only)
        """
        return await ue5.send_formatted("setup_chaos_destruction", {"actor_name": actor_name, "enable_damage": enable_damage, "damage_threshold": damage_threshold, "enable_clustering": enable_clustering, "cluster_group_index": cluster_group_index, "max_cluster_level": max_cluster_level})

    @server.tool()
    async def add_collision_shape(actor_name: str, shape_type: str = "box", extent_x: float = 50.0, extent_y: float = 50.0, extent_z: float = 50.0, radius: float = 50.0, half_height: float = 88.0, collision_profile: str = "BlockAll", offset_x: float = 0.0, offset_y: float = 0.0, offset_z: float = 0.0, generate_overlap_events: bool = False) -> str:
        """Add a collision shape component to an actor.
        Args:
            actor_name: Name of the actor
            shape_type: Shape type: box, sphere, capsule
            extent_x: Box half-extent X
            extent_y: Box half-extent Y
            extent_z: Box half-extent Z
            radius: Sphere/capsule radius
            half_height: Capsule half-height
            collision_profile: Collision profile name (BlockAll, OverlapAll, Pawn, etc.)
            offset_x: Offset X from root
            offset_y: Offset Y from root
            offset_z: Offset Z from root
            generate_overlap_events: Enable overlap events
        """
        return await ue5.send_formatted("add_collision_shape", {"actor_name": actor_name, "shape_type": shape_type, "extent_x": extent_x, "extent_y": extent_y, "extent_z": extent_z, "radius": radius, "half_height": half_height, "collision_profile": collision_profile, "offset_x": offset_x, "offset_y": offset_y, "offset_z": offset_z, "generate_overlap_events": generate_overlap_events})

    @server.tool()
    async def spawn_physics_volume(volume_type: str = "physics", x: float = 0.0, y: float = 0.0, z: float = 0.0, terminal_velocity: float = 4000.0, priority: int = 0, fluid_friction: float = 0.0, scale: float = 1.0, label: str = "", damage_per_sec: float = 10.0, pain_interval: float = 1.0) -> str:
        """Spawn a physics/pain/kill/trigger/blocking volume.
        Args:
            volume_type: Type: physics, pain, kill/killz, trigger, blocking
            x: Position X
            y: Position Y
            z: Position Z
            terminal_velocity: Terminal velocity inside volume (physics/pain)
            priority: Volume priority (higher overrides lower)
            fluid_friction: Fluid friction coefficient
            scale: Uniform scale
            label: Actor label
            damage_per_sec: Damage per second (pain volumes only)
            pain_interval: Damage interval in seconds (pain volumes only)
        """
        params = {"volume_type": volume_type, "x": x, "y": y, "z": z}
        if terminal_velocity != 4000.0: params["terminal_velocity"] = terminal_velocity
        if priority != 0: params["priority"] = priority
        if fluid_friction != 0.0: params["fluid_friction"] = fluid_friction
        if scale != 1.0: params["scale"] = scale
        if label: params["label"] = label
        if volume_type == "pain":
            params["damage_per_sec"] = damage_per_sec
            params["pain_interval"] = pain_interval
        return await ue5.send_formatted("spawn_physics_volume", params)
