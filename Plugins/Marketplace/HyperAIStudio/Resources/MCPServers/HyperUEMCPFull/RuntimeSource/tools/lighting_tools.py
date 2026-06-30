# Games by Hyper 2026.

"""Lighting & Atmosphere tools for UE5 MCP."""

import json


def register_lighting_tools(server, ue5):

    @server.tool()
    async def author_lighting_plan(plan_json: str) -> str:
        """Apply a lighting/atmosphere setup plan through one agent tool call.

        Use this for lighting setup instead of separate sky, fog, reflection,
        light color, atmosphere, skylight, and build calls.

        Args:
            plan_json: JSON object with optional keys: sky_atmospheres, sky_lights,
                       rect_lights, fog, reflection_captures, light_colors,
                       fog_settings, sky_light_settings, atmosphere_settings, build.

        Returns:
            JSON summary with per-step command results.
        """
        try:
            plan = json.loads(plan_json) if isinstance(plan_json, str) else plan_json
        except Exception as exc:
            return f"Error: Invalid JSON for plan_json: {exc}"
        if not isinstance(plan, dict):
            return "Error: plan_json must be a JSON object"

        steps = []

        async def _record(step: str, command: str, params: dict):
            response = await ue5.send_command(command, params)
            entry = {"step": step, "command": command, "success": bool(response.get("success"))}
            if response.get("success"):
                entry["result"] = response.get("result", response.get("message", "OK"))
            else:
                entry["error"] = response.get("error", "Unknown error")
            steps.append(entry)
            return response

        def _copy(item, keys, defaults=None):
            defaults = defaults or {}
            params = {}
            for key in keys:
                if item.get(key) is not None:
                    params[key] = item.get(key)
                elif key in defaults:
                    params[key] = defaults[key]
            return params

        for key, command, defaults in (
            ("sky_atmospheres", "spawn_sky_atmosphere", {"x": 0.0, "y": 0.0, "z": 0.0, "label": "SkyAtmosphere"}),
            ("sky_lights", "spawn_sky_light", {"x": 0.0, "y": 0.0, "z": 500.0, "intensity": 1.0}),
            ("rect_lights", "spawn_rect_light", {"x": 0.0, "y": 0.0, "z": 200.0, "pitch": -90.0, "yaw": 0.0, "roll": 0.0, "intensity": 5000.0, "source_width": 64.0, "source_height": 64.0, "color_r": 1.0, "color_g": 1.0, "color_b": 1.0}),
            ("fog", "spawn_exponential_height_fog", {"x": 0.0, "y": 0.0, "z": 0.0, "density": 0.02, "height_falloff": 0.2, "max_opacity": 1.0, "start_distance": 0.0, "color_r": 0.45, "color_g": 0.55, "color_b": 0.65}),
            ("reflection_captures", "spawn_reflection_capture", {"x": 0.0, "y": 0.0, "z": 200.0, "influence_radius": 400.0}),
        ):
            for index, item in enumerate(plan.get(key, []) or []):
                if isinstance(item, dict):
                    await _record(f"{key}[{index}]", command, _copy(item, defaults.keys(), defaults))

        for key, command, allowed in (
            ("light_colors", "set_light_color", ("actor_name", "r", "g", "b", "intensity", "temperature")),
            ("fog_settings", "set_fog_settings", ("actor_name", "density", "height_falloff", "max_opacity", "start_distance", "volumetric", "color_r", "color_g", "color_b")),
            ("sky_light_settings", "set_sky_light_settings", ("actor_name", "intensity", "real_time_capture", "lower_hemisphere_is_solid_color", "color_r", "color_g", "color_b")),
            ("atmosphere_settings", "set_atmosphere_settings", ("actor_name", "rayleigh_scattering_scale", "mie_scattering_scale", "mie_absorption_scale", "atmosphere_height", "ground_radius", "multi_scattering")),
        ):
            for index, item in enumerate(plan.get(key, []) or []):
                if isinstance(item, dict):
                    params = {k: v for k, v in item.items() if k in allowed and v not in ("", None)}
                    if "actor" in item and "actor_name" not in params:
                        params["actor_name"] = str(item["actor"])
                    await _record(f"{key}[{index}]", command, params)

        if plan.get("build"):
            quality = plan["build"].get("quality", "Preview") if isinstance(plan["build"], dict) else str(plan["build"])
            await _record("build", "build_lighting", {"quality": quality})

        return json.dumps({"success": all(step.get("success") for step in steps), "step_count": len(steps), "steps": steps}, indent=2, default=str)

    @server.tool()
    async def build_lighting(quality: str = "Preview") -> str:
        """Trigger a lightmass lighting build.

        Args:
            quality: Build quality - Preview, Medium, High, or Production
        """
        return await ue5.send_formatted("build_lighting", {"quality": quality})

    @server.tool()
    async def spawn_sky_atmosphere(
        x: float = 0, y: float = 0, z: float = 0,
        label: str = "SkyAtmosphere"
    ) -> str:
        """Spawn a SkyAtmosphere actor.

        Args:
            x: X position
            y: Y position
            z: Z position
            label: Actor label
        """
        return await ue5.send_formatted("spawn_sky_atmosphere", {
            "x": x, "y": y, "z": z, "label": label
        })

    @server.tool()
    async def spawn_sky_light(
        x: float = 0, y: float = 0, z: float = 500,
        intensity: float = 1.0,
        label: str = ""
    ) -> str:
        """Spawn a SkyLight actor.

        Args:
            x: X position
            y: Y position
            z: Z position
            intensity: Light intensity
            label: Actor label (optional)
        """
        params = {"x": x, "y": y, "z": z, "intensity": intensity}
        if label:
            params["label"] = label
        return await ue5.send_formatted("spawn_sky_light", params)

    @server.tool()
    async def spawn_rect_light(
        x: float = 0, y: float = 0, z: float = 200,
        pitch: float = -90, yaw: float = 0, roll: float = 0,
        intensity: float = 5000,
        source_width: float = 64, source_height: float = 64,
        color_r: float = 1, color_g: float = 1, color_b: float = 1,
        label: str = ""
    ) -> str:
        """Spawn a RectLight actor.

        Args:
            x: X position
            y: Y position
            z: Z position
            pitch: Rotation pitch
            yaw: Rotation yaw
            roll: Rotation roll
            intensity: Light intensity
            source_width: Width of the light source
            source_height: Height of the light source
            color_r: Red (0-1)
            color_g: Green (0-1)
            color_b: Blue (0-1)
            label: Actor label (optional)
        """
        params = {
            "x": x, "y": y, "z": z,
            "pitch": pitch, "yaw": yaw, "roll": roll,
            "intensity": intensity,
            "source_width": source_width, "source_height": source_height,
            "color_r": color_r, "color_g": color_g, "color_b": color_b,
        }
        if label:
            params["label"] = label
        return await ue5.send_formatted("spawn_rect_light", params)

    @server.tool()
    async def spawn_exponential_height_fog(
        x: float = 0, y: float = 0, z: float = 0,
        density: float = 0.02, height_falloff: float = 0.2,
        max_opacity: float = 1.0, start_distance: float = 0,
        color_r: float = 0.45, color_g: float = 0.55, color_b: float = 0.65,
        label: str = ""
    ) -> str:
        """Spawn an ExponentialHeightFog actor.

        Args:
            x: X position
            y: Y position
            z: Z position
            density: Fog density
            height_falloff: Height falloff rate
            max_opacity: Maximum fog opacity (0-1)
            start_distance: Distance from camera where fog starts
            color_r: Inscattering color red (0-1)
            color_g: Inscattering color green (0-1)
            color_b: Inscattering color blue (0-1)
            label: Actor label (optional)
        """
        params = {
            "x": x, "y": y, "z": z,
            "density": density, "height_falloff": height_falloff,
            "max_opacity": max_opacity, "start_distance": start_distance,
            "color_r": color_r, "color_g": color_g, "color_b": color_b,
        }
        if label:
            params["label"] = label
        return await ue5.send_formatted("spawn_exponential_height_fog", params)

    @server.tool()
    async def spawn_reflection_capture(
        x: float = 0, y: float = 0, z: float = 200,
        influence_radius: float = 400,
        label: str = ""
    ) -> str:
        """Spawn a SphereReflectionCapture actor.

        Args:
            x: X position
            y: Y position
            z: Z position
            influence_radius: Radius of influence
            label: Actor label (optional)
        """
        params = {"x": x, "y": y, "z": z, "influence_radius": influence_radius}
        if label:
            params["label"] = label
        return await ue5.send_formatted("spawn_reflection_capture", params)

    @server.tool()
    async def set_light_color(
        actor_name: str,
        r: float = 1, g: float = 1, b: float = 1,
        intensity: float = -1,
        temperature: float = -1
    ) -> str:
        """Set color, intensity, and temperature on any light actor.

        Args:
            actor_name: Name of the light actor
            r: Red component (0-1)
            g: Green component (0-1)
            b: Blue component (0-1)
            intensity: Light intensity (-1 to skip)
            temperature: Color temperature in Kelvin (-1 to skip)
        """
        params = {"actor_name": actor_name, "r": r, "g": g, "b": b}
        if intensity >= 0:
            params["intensity"] = intensity
        if temperature >= 0:
            params["temperature"] = temperature
        return await ue5.send_formatted("set_light_color", params)

    @server.tool()
    async def set_fog_settings(
        actor_name: str,
        density: float = -1, height_falloff: float = -1,
        max_opacity: float = -1, start_distance: float = -1,
        volumetric: bool = False,
        color_r: float = -1, color_g: float = -1, color_b: float = -1
    ) -> str:
        """Configure ExponentialHeightFog settings.

        Args:
            actor_name: Name of the fog actor
            density: Fog density (-1 to skip)
            height_falloff: Height falloff (-1 to skip)
            max_opacity: Max opacity (-1 to skip)
            start_distance: Start distance (-1 to skip)
            volumetric: Enable volumetric fog
            color_r: Inscattering color R (-1 to skip)
            color_g: Inscattering color G (-1 to skip)
            color_b: Inscattering color B (-1 to skip)
        """
        params = {"actor_name": actor_name}
        if density >= 0:
            params["density"] = density
        if height_falloff >= 0:
            params["height_falloff"] = height_falloff
        if max_opacity >= 0:
            params["max_opacity"] = max_opacity
        if start_distance >= 0:
            params["start_distance"] = start_distance
        if volumetric:
            params["volumetric"] = True
        if color_r >= 0 and color_g >= 0 and color_b >= 0:
            params["color_r"] = color_r
            params["color_g"] = color_g
            params["color_b"] = color_b
        return await ue5.send_formatted("set_fog_settings", params)

    @server.tool()
    async def set_sky_light_settings(
        actor_name: str,
        intensity: float = -1,
        real_time_capture: bool = False,
        lower_hemisphere_is_solid_color: bool = True,
        color_r: float = -1, color_g: float = -1, color_b: float = -1
    ) -> str:
        """Configure SkyLight settings.

        Args:
            actor_name: Name of the sky light actor
            intensity: Light intensity (-1 to skip)
            real_time_capture: Enable real-time capture
            lower_hemisphere_is_solid_color: Lower hemisphere solid color
            color_r: Light color R (-1 to skip)
            color_g: Light color G (-1 to skip)
            color_b: Light color B (-1 to skip)
        """
        params = {"actor_name": actor_name}
        if intensity >= 0:
            params["intensity"] = intensity
        params["real_time_capture"] = real_time_capture
        params["lower_hemisphere_is_solid_color"] = lower_hemisphere_is_solid_color
        if color_r >= 0 and color_g >= 0 and color_b >= 0:
            params["color_r"] = color_r
            params["color_g"] = color_g
            params["color_b"] = color_b
        return await ue5.send_formatted("set_sky_light_settings", params)

    @server.tool()
    async def set_atmosphere_settings(
        actor_name: str,
        rayleigh_scattering_scale: float = -1,
        mie_scattering_scale: float = -1,
        mie_absorption_scale: float = -1,
        atmosphere_height: float = -1,
        ground_radius: float = -1,
        multi_scattering: float = -1
    ) -> str:
        """Configure SkyAtmosphere settings.

        Args:
            actor_name: Name of the sky atmosphere actor
            rayleigh_scattering_scale: Rayleigh scattering scale (-1 to skip)
            mie_scattering_scale: Mie scattering scale (-1 to skip)
            mie_absorption_scale: Mie absorption scale (-1 to skip)
            atmosphere_height: Atmosphere height in km (-1 to skip)
            ground_radius: Ground/planet radius in km (-1 to skip)
            multi_scattering: Multi-scattering factor 0-1 (-1 to skip)
        """
        params = {"actor_name": actor_name}
        if rayleigh_scattering_scale >= 0:
            params["rayleigh_scattering_scale"] = rayleigh_scattering_scale
        if mie_scattering_scale >= 0:
            params["mie_scattering_scale"] = mie_scattering_scale
        if mie_absorption_scale >= 0:
            params["mie_absorption_scale"] = mie_absorption_scale
        if atmosphere_height >= 0:
            params["atmosphere_height"] = atmosphere_height
        if ground_radius >= 0:
            params["ground_radius"] = ground_radius
        if multi_scattering >= 0:
            params["multi_scattering"] = multi_scattering
        return await ue5.send_formatted("set_atmosphere_settings", params)
