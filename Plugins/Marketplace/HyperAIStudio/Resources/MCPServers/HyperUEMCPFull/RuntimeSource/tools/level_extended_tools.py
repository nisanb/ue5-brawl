# Games by Hyper 2026.

"""Level Design Extended tools for UE5 MCP - landscape, foliage, streaming, water."""


def register_level_extended_tools(server, ue5):

    @server.tool()
    async def create_landscape(num_components_x: int = 8, num_components_y: int = 8, section_size: int = 63) -> str:
        """Inspect landscape creation requirements and existing landscapes.

        Note: full landscape creation requires Landscape mode/heightmap setup; this
        command returns safe creation guidance rather than silently making a partial landscape.

        Args:
            num_components_x: Number of components in X
            num_components_y: Number of components in Y
            section_size: Quads per section (7, 15, 31, 63, 127, 255)
        """
        return await ue5.send_formatted("create_landscape", {"num_components_x": num_components_x, "num_components_y": num_components_y, "section_size": section_size})

    @server.tool()
    async def sculpt_landscape(landscape_name: str = "") -> str:
        """Inspect a landscape before sculpting.

        Note: direct brush sculpting is not exposed by this handler; it reports the
        landscape target so agents do not pretend a brush edit occurred.

        Args:
            landscape_name: Optional landscape actor name filter
        """
        return await ue5.send_formatted("sculpt_landscape", {"landscape_name": landscape_name})

    @server.tool()
    async def paint_landscape(landscape_name: str = "", material_path: str = "") -> str:
        """Inspect or assign the material on a landscape.

        Note: weight/layer painting is not exposed by this handler; material_path can
        be used to set the LandscapeMaterial safely.

        Args:
            landscape_name: Optional landscape actor name filter
            material_path: Optional material to assign as LandscapeMaterial
        """
        return await ue5.send_formatted("paint_landscape", {"landscape_name": landscape_name, "material_path": material_path})

    @server.tool()
    async def place_foliage(foliage_type_path: str, x: float = 0.0, y: float = 0.0, z: float = 0.0, actor_name: str = "") -> str:
        """Inspect foliage type availability for a mesh at a world location.

        Note: direct scatter placement is not exposed by this handler yet.

        Args:
            foliage_type_path: Content path to the static mesh or foliage type
            x: Center X
            y: Center Y
            z: Center Z
            actor_name: Optional actor/owner context
        """
        return await ue5.send_formatted("place_foliage", {"foliage_type_path": foliage_type_path, "x": x, "y": y, "z": z, "actor_name": actor_name})

    @server.tool()
    async def remove_foliage(foliage_type_path: str = "") -> str:
        """List foliage types and instance counts in the current level.

        Args:
            foliage_type_path: Optional mesh/type name filter
        """
        return await ue5.send_formatted("remove_foliage", {"foliage_type_path": foliage_type_path})

    @server.tool()
    async def set_foliage_settings(foliage_type_path: str, density: float = -1.0, align_to_normal: bool = True, random_yaw: bool = True, min_scale: float = -1.0, max_scale: float = -1.0) -> str:
        """Set foliage painting settings (density, alignment, scale range).
        Args:
            foliage_type_path: Content path to the foliage type
            density: Instance density (-1 = keep current)
            align_to_normal: Align instances to surface normal
            random_yaw: Randomize yaw rotation
            min_scale: Minimum scale (-1 = keep)
            max_scale: Maximum scale (-1 = keep)
        """
        return await ue5.send_formatted("set_foliage_settings", {"foliage_type_path": foliage_type_path, "density": density, "align_to_normal": align_to_normal, "random_yaw": random_yaw, "min_scale": min_scale, "max_scale": max_scale})

    @server.tool()
    async def configure_level_streaming(sub_level: str, streaming_method: str = "blueprint") -> str:
        """Inspect level streaming status for the current world.

        Args are accepted as filters/request context; this handler reports status
        and does not force load/visibility state.

        Args:
            sub_level: Name or path of the sub-level
            streaming_method: 'blueprint' or 'always_loaded'
        """
        return await ue5.send_formatted("configure_level_streaming", {"sub_level": sub_level, "streaming_method": streaming_method})

    @server.tool()
    async def configure_world_partition() -> str:
        """Inspect World Partition status for the current level.

        Note: converting/configuring World Partition is a project-level operation and
        is intentionally not performed by this read-only status tool.
        """
        return await ue5.send_formatted("configure_world_partition", {})

    @server.tool()
    async def manage_data_layers() -> str:
        """List Data Layer actors/status for the current editor world."""
        return await ue5.send_formatted("manage_data_layers", {})

    @server.tool()
    async def create_bsp_brush(brush_type: str = "box", operation: str = "additive", x: float = 0.0, y: float = 0.0, z: float = 0.0, extent_x: float = 200.0, extent_y: float = 200.0, extent_z: float = 200.0) -> str:
        """Create a BSP Brush (additive or subtractive geometry).
        Args:
            brush_type: Shape type: box, cylinder, cone, sphere, staircase
            operation: 'additive' or 'subtractive'
            x: Position X
            y: Position Y
            z: Position Z
            extent_x: Half-extent X
            extent_y: Half-extent Y
            extent_z: Half-extent Z
        """
        return await ue5.send_formatted("create_bsp_brush", {"brush_type": brush_type, "operation": operation, "x": x, "y": y, "z": z, "extent_x": extent_x, "extent_y": extent_y, "extent_z": extent_z})

    @server.tool()
    async def create_water_body(water_type: str = "lake", x: float = 0.0, y: float = 0.0, z: float = 0.0, wave_height: float = 0.0, water_depth: float = 0.0, scale: float = 1.0, label: str = "") -> str:
        """Spawn a Water Body actor with configurable water properties.
        Args:
            water_type: Type: lake, river, ocean, custom
            x: Position X
            y: Position Y
            z: Position Z
            wave_height: Maximum wave height offset
            water_depth: Target wave mask depth
            scale: Uniform scale
            label: Actor label
        """
        params = {"water_type": water_type, "x": x, "y": y, "z": z}
        if wave_height > 0: params["wave_height"] = wave_height
        if water_depth > 0: params["water_depth"] = water_depth
        if scale != 1.0: params["scale"] = scale
        if label: params["label"] = label
        return await ue5.send_formatted("create_water_body", params)
