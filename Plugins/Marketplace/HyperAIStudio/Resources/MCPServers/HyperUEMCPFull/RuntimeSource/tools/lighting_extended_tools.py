# Games by Hyper 2026.

"""Lighting Extended tools for UE5 MCP - IES, Lightmass, Lumen."""


def register_lighting_extended_tools(server, ue5):

    @server.tool()
    async def set_ies_profile(actor_name: str, ies_path: str) -> str:
        """Set an IES light profile on a light actor.
        Args:
            actor_name: Name of the light actor
            ies_path: Content path to the IES texture profile
        """
        return await ue5.send_formatted("set_ies_profile", {"actor_name": actor_name, "ies_path": ies_path})

    @server.tool()
    async def set_lightmass_settings(num_indirect_bounces: int = 3, indirect_lighting_quality: float = 1.0, indirect_lighting_smoothness: float = 1.0, environment_intensity: float = 1.0) -> str:
        """Set Lightmass Global Illumination settings on the current level's WorldSettings.
        Args:
            num_indirect_bounces: Number of indirect light bounces
            indirect_lighting_quality: Quality multiplier
            indirect_lighting_smoothness: Smoothness factor
            environment_intensity: Environment lighting intensity
        """
        return await ue5.send_formatted("set_lightmass_settings", {"num_indirect_bounces": num_indirect_bounces, "indirect_lighting_quality": indirect_lighting_quality, "indirect_lighting_smoothness": indirect_lighting_smoothness, "environment_intensity": environment_intensity})

    @server.tool()
    async def set_lumen_settings(enable_lumen_gi: bool = True, enable_lumen_reflections: bool = True, lumen_scene_detail: float = 1.0, final_gather_quality: float = 1.0) -> str:
        """Set Lumen GI and reflection settings on the PostProcessVolume or project settings.
        Args:
            enable_lumen_gi: Enable Lumen Global Illumination
            enable_lumen_reflections: Enable Lumen Reflections
            lumen_scene_detail: Scene detail level
            final_gather_quality: Final gather quality
        """
        return await ue5.send_formatted("set_lumen_settings", {"enable_lumen_gi": enable_lumen_gi, "enable_lumen_reflections": enable_lumen_reflections, "lumen_scene_detail": lumen_scene_detail, "final_gather_quality": final_gather_quality})
