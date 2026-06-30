# Games by Hyper 2026.

"""Material and rendering extended tools for HyperAgent."""


def register_material_extended_tools(server, ue5):

    @server.tool()
    async def inspect_material_graph(material_path: str, include_outputs: bool = True) -> str:
        """Inspect a material graph before editing it.
        Use this before connecting material expressions so you can see stable expression
        indices, node names/classes, output pin names, valid material inputs, and current
        material-input connections. Prefer source_output_name when available instead of
        guessing numeric output indices.
        Args:
            material_path: Content path to the material
            include_outputs: Include expression output pin metadata
        """
        return await ue5.send_formatted("inspect_material_graph", {
            "material_path": material_path,
            "include_outputs": include_outputs,
        })

    @server.tool()
    async def add_material_expression(material_path: str, expression_type: str, node_name: str = "", x: int = 0, y: int = 0) -> str:
        """Add a material expression node to a material graph.
        Args:
            material_path: Content path to the material
            expression_type: Expression class (e.g. 'TextureSample', 'Multiply', 'Lerp')
            node_name: Optional name for the node
            x: Node X position
            y: Node Y position
        """
        params = {"material_path": material_path, "expression_type": expression_type, "x": x, "y": y}
        if node_name: params["node_name"] = node_name
        return await ue5.send_formatted("add_material_expression", params)

    @server.tool()
    async def connect_material_expressions(material_path: str, source_index: int, source_output: int = 0, dest_input: str = "BaseColor", source_output_name: str = "") -> str:
        """Connect a material expression output to a material input.
        Prefer calling inspect_material_graph first, then pass the expression_index as
        source_index and the output name as source_output_name when the output is named.
        Numeric source_output remains supported for compatibility.
        Args:
            material_path: Content path to the material
            source_index: Expression index from inspect_material_graph/add_material_expression
            source_output: Numeric output pin index on the source expression
            dest_input: Destination input name (BaseColor, Normal, Metallic, etc.)
            source_output_name: Optional output pin name such as RGB, R, G, B, A
        """
        params = {
            "material_path": material_path,
            "source_index": source_index,
            "source_output": source_output,
            "dest_input": dest_input,
            "input_name": dest_input,
        }
        if source_output_name:
            params["source_output_name"] = source_output_name
        return await ue5.send_formatted("connect_material_expressions", params)

    @server.tool()
    async def set_material_blend_mode(material_path: str, blend_mode: str = "opaque") -> str:
        """Set material blend mode (opaque, masked, translucent, additive, modulate).
        Args:
            material_path: Content path to the material
            blend_mode: Blend mode string
        """
        return await ue5.send_formatted("set_material_blend_mode", {"material_path": material_path, "blend_mode": blend_mode})

    @server.tool()
    async def set_material_shading_model(material_path: str, shading_model: str = "default_lit") -> str:
        """Set material shading model (default_lit, unlit, subsurface, cloth, etc.).
        Args:
            material_path: Content path to the material
            shading_model: Shading model string
        """
        return await ue5.send_formatted("set_material_shading_model", {"material_path": material_path, "shading_model": shading_model})

    @server.tool()
    async def spawn_post_process_volume(x: float = 0, y: float = 0, z: float = 0, infinite_extent: bool = True) -> str:
        """Spawn a Post Process Volume.
        Args:
            x: X position
            y: Y position
            z: Z position
            infinite_extent: If True, affects entire level
        """
        return await ue5.send_formatted("spawn_post_process_volume", {"x": x, "y": y, "z": z, "infinite_extent": infinite_extent})

    @server.tool()
    async def set_post_process_settings(
        actor_name: str,
        bloom_intensity: float = -1,
        exposure_compensation: float = -100,
        color_saturation: float = -1,
        vignette_intensity: float = -1,
        ambient_occlusion_intensity: float = -1,
        motion_blur_amount: float = -1,
        grain_intensity: float = -1,
        chromatic_aberration: float = -1,
        white_balance_temp: float = -1,
        contrast: float = -1,
    ) -> str:
        """Configure post process settings on a PostProcessVolume.
        Args:
            actor_name: Name of the PostProcessVolume
            bloom_intensity: Bloom intensity (-1 to skip)
            exposure_compensation: Exposure compensation (-100 to skip)
            color_saturation: Color saturation (-1 to skip)
            vignette_intensity: Vignette intensity (-1 to skip)
            ambient_occlusion_intensity: AO intensity (-1 to skip)
            motion_blur_amount: Motion blur amount (-1 to skip)
            grain_intensity: Film grain intensity (-1 to skip)
            chromatic_aberration: Scene fringe/chromatic aberration (-1 to skip)
            white_balance_temp: White balance temperature (-1 to skip)
            contrast: Color contrast (-1 to skip)
        """
        params = {"actor_name": actor_name}
        if bloom_intensity >= 0: params["bloom_intensity"] = bloom_intensity
        if exposure_compensation > -100: params["exposure_compensation"] = exposure_compensation
        if exposure_compensation > -100:
            params["auto_exposure_min"] = exposure_compensation
            params["auto_exposure_max"] = exposure_compensation
        if color_saturation >= 0: params["color_saturation"] = color_saturation
        if color_saturation >= 0: params["saturation"] = color_saturation
        if vignette_intensity >= 0: params["vignette_intensity"] = vignette_intensity
        if ambient_occlusion_intensity >= 0: params["ambient_occlusion_intensity"] = ambient_occlusion_intensity
        if motion_blur_amount >= 0: params["motion_blur_amount"] = motion_blur_amount
        if grain_intensity >= 0: params["grain_intensity"] = grain_intensity
        if chromatic_aberration >= 0: params["chromatic_aberration"] = chromatic_aberration
        if white_balance_temp >= 0: params["white_balance_temp"] = white_balance_temp
        if contrast >= 0: params["contrast"] = contrast
        return await ue5.send_formatted("set_post_process_settings", params)

    @server.tool()
    async def spawn_scene_capture(x: float = 0, y: float = 0, z: float = 0, fov: float = 90, label: str = "") -> str:
        """Spawn a SceneCapture2D actor.

        Args:
            x: X position
            y: Y position
            z: Z position
            fov: Capture field of view
            label: Optional actor label
        """
        params = {"x": x, "y": y, "z": z, "fov": fov}
        if label:
            params["label"] = label
        return await ue5.send_formatted("spawn_scene_capture", params)

    @server.tool()
    async def spawn_decal(material_path: str = "", x: float = 0, y: float = 0, z: float = 0, size_x: float = 128, size_y: float = 128, size_z: float = 256) -> str:
        """Spawn a Decal actor.
        Args:
            material_path: Content path to decal material
            x: X position
            y: Y position
            z: Z position
            size_x: Decal size X
            size_y: Decal size Y
            size_z: Decal size Z
        """
        params = {"x": x, "y": y, "z": z, "size_x": size_x, "size_y": size_y, "size_z": size_z}
        if material_path: params["material_path"] = material_path
        return await ue5.send_formatted("spawn_decal", params)

    @server.tool()
    async def set_volumetric_cloud_settings(actor_name: str = "", layer_bottom_altitude: float = -1, layer_height: float = -1) -> str:
        """Configure volumetric cloud settings.
        Args:
            actor_name: Name of VolumetricCloud actor (empty = find first)
            layer_bottom_altitude: Bottom altitude in km (-1 to skip)
            layer_height: Layer height in km (-1 to skip)
        """
        params = {}
        if actor_name: params["actor_name"] = actor_name
        if layer_bottom_altitude >= 0: params["layer_bottom_altitude"] = layer_bottom_altitude
        if layer_height >= 0: params["layer_height"] = layer_height
        return await ue5.send_formatted("set_volumetric_cloud_settings", params)
