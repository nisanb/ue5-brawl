# Games by Hyper 2026.

"""Extension Module tools for UE5 MCP - nDisplay, Paper2D, Interchange (reflection-based)."""


def register_extension_module_tools(server, ue5):

    @server.tool()
    async def configure_ndisplay(action: str = "list", actor_name: str = "", x: float = 0.0, y: float = 0.0, z: float = 0.0, label: str = "", eye_distance: float = 0.0, interpupillary_distance: float = 0.0) -> str:
        """Configure nDisplay multi-display/LED wall setup (requires nDisplay plugin).
        Args:
            action: Action: list (scan for nDisplay actors), spawn (create root actor), configure (set properties)
            actor_name: Actor name (required for configure action)
            x: Position X (spawn action)
            y: Position Y (spawn action)
            z: Position Z (spawn action)
            label: Actor label
            eye_distance: Eye distance for stereo rendering
            interpupillary_distance: Interpupillary distance
        """
        params = {"action": action}
        if actor_name: params["actor_name"] = actor_name
        if action == "spawn":
            params["x"] = x
            params["y"] = y
            params["z"] = z
        if label: params["label"] = label
        if eye_distance > 0: params["eye_distance"] = eye_distance
        if interpupillary_distance > 0: params["interpupillary_distance"] = interpupillary_distance
        return await ue5.send_formatted("configure_ndisplay", params)

    @server.tool()
    async def create_paper2d_actor(paper_type: str = "sprite", x: float = 0.0, y: float = 0.0, z: float = 0.0, sprite_path: str = "", scale: float = 1.0, label: str = "") -> str:
        """Spawn a Paper2D actor (sprite, flipbook, grouped, character).
        Args:
            paper_type: Type: sprite, flipbook, grouped, character
            x: Position X
            y: Position Y
            z: Position Z
            sprite_path: Content path to sprite or flipbook asset
            scale: Uniform scale
            label: Actor label
        """
        params = {"paper_type": paper_type, "x": x, "y": y, "z": z}
        if sprite_path: params["sprite_path"] = sprite_path
        if scale != 1.0: params["scale"] = scale
        if label: params["label"] = label
        return await ue5.send_formatted("create_paper2d_actor", params)

    @server.tool()
    async def configure_interchange(action: str = "list_pipelines", pipeline_path: str = "", import_materials: bool = True, import_textures: bool = True, import_animations: bool = True, import_meshes: bool = True, import_skeletal: bool = True) -> str:
        """Configure Interchange asset import pipelines (requires Interchange plugin).
        Args:
            action: Action: list_pipelines (show available pipelines), configure_pipeline (set import options)
            pipeline_path: Content path to pipeline asset (for configure_pipeline action)
            import_materials: Import materials
            import_textures: Import textures
            import_animations: Import animations
            import_meshes: Import static meshes
            import_skeletal: Import skeletal meshes
        """
        params = {"action": action}
        if pipeline_path: params["pipeline_path"] = pipeline_path
        if action == "configure_pipeline":
            params["import_materials"] = import_materials
            params["import_textures"] = import_textures
            params["import_animations"] = import_animations
            params["import_meshes"] = import_meshes
            params["import_skeletal"] = import_skeletal
        return await ue5.send_formatted("configure_interchange", params)
