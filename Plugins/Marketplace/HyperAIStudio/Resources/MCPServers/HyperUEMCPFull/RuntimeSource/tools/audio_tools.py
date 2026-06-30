# Games by Hyper 2026.

"""Audio tools for HyperAgent."""

import json


def register_audio_tools(server, ue5):

    @server.tool()
    async def author_audio_plan(plan_json: str) -> str:
        """Apply an audio setup plan through one agent tool call.

        Use this for level audio setup instead of separate sound actor, sound
        settings, audio volume, and volume settings calls.

        Args:
            plan_json: JSON object with optional keys: sound_actors, sound_settings,
                       audio_volumes, volume_settings.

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

        for index, item in enumerate(plan.get("sound_actors", []) or []):
            if isinstance(item, dict):
                params = {
                    "x": float(item.get("x", 0.0) or 0.0),
                    "y": float(item.get("y", 0.0) or 0.0),
                    "z": float(item.get("z", 0.0) or 0.0),
                    "auto_activate": bool(item.get("auto_activate", True)),
                    "volume": float(item.get("volume", 1.0) or 1.0),
                    "pitch_multiplier": float(item.get("pitch_multiplier", 1.0) or 1.0),
                }
                for key in ("sound_asset", "label"):
                    if item.get(key):
                        params[key] = str(item.get(key))
                await _record(f"sound_actor[{index}]", "spawn_sound_actor", params)

        for index, item in enumerate(plan.get("sound_settings", []) or []):
            if isinstance(item, dict):
                params = {"actor_name": str(item.get("actor_name") or item.get("actor") or "")}
                for key in ("volume", "pitch_multiplier", "auto_activate", "is_ui_sound", "sound_asset", "attenuation_max_distance"):
                    if item.get(key) is not None and item.get(key) != "":
                        params[key] = item.get(key)
                await _record(f"sound_settings[{index}]", "set_sound_settings", params)

        for index, item in enumerate(plan.get("audio_volumes", []) or []):
            if isinstance(item, dict):
                params = {
                    "x": float(item.get("x", 0.0) or 0.0),
                    "y": float(item.get("y", 0.0) or 0.0),
                    "z": float(item.get("z", 0.0) or 0.0),
                    "priority": float(item.get("priority", 0.0) or 0.0),
                }
                if item.get("label"):
                    params["label"] = str(item.get("label"))
                await _record(f"audio_volume[{index}]", "spawn_audio_volume", params)

        for index, item in enumerate(plan.get("volume_settings", []) or []):
            if isinstance(item, dict):
                params = {"actor_name": str(item.get("actor_name") or item.get("actor") or "")}
                for key in ("priority", "enabled", "reverb_effect", "reverb_volume", "reverb_fade_time", "exterior_volume", "exterior_lpf", "interior_volume", "interior_lpf"):
                    if item.get(key) is not None and item.get(key) != "":
                        params[key] = item.get(key)
                await _record(f"volume_settings[{index}]", "set_audio_volume_settings", params)

        return json.dumps({"success": all(step.get("success") for step in steps), "step_count": len(steps), "steps": steps}, indent=2, default=str)

    @server.tool()
    async def spawn_sound_actor(
        x: float = 0, y: float = 0, z: float = 0,
        sound_asset: str = "",
        auto_activate: bool = True,
        volume: float = 1.0,
        pitch_multiplier: float = 1.0,
        label: str = ""
    ) -> str:
        """Spawn an AmbientSound actor in the level.

        Args:
            x: X position
            y: Y position
            z: Z position
            sound_asset: Content path to sound asset (e.g. /Game/Audio/MySfx)
            auto_activate: Play automatically when level starts
            volume: Volume multiplier
            pitch_multiplier: Pitch multiplier
            label: Actor label (optional)
        """
        params = {"x": x, "y": y, "z": z, "auto_activate": auto_activate,
                  "volume": volume, "pitch_multiplier": pitch_multiplier}
        if sound_asset:
            params["sound_asset"] = sound_asset
        if label:
            params["label"] = label
        return await ue5.send_formatted("spawn_sound_actor", params)

    @server.tool()
    async def set_sound_settings(
        actor_name: str,
        volume: float = -1,
        pitch_multiplier: float = -1,
        auto_activate: bool = True,
        is_ui_sound: bool = False,
        sound_asset: str = "",
        attenuation_max_distance: float = -1
    ) -> str:
        """Configure audio settings on an actor with an AudioComponent.

        Args:
            actor_name: Name of the actor
            volume: Volume multiplier (-1 to skip)
            pitch_multiplier: Pitch multiplier (-1 to skip)
            auto_activate: Auto-play on level start
            is_ui_sound: Mark as UI sound (ignores distance attenuation)
            sound_asset: Path to sound asset to assign
            attenuation_max_distance: Max hearing distance (-1 to skip)
        """
        params = {"actor_name": actor_name, "auto_activate": auto_activate,
                  "is_ui_sound": is_ui_sound}
        if volume >= 0:
            params["volume"] = volume
        if pitch_multiplier >= 0:
            params["pitch_multiplier"] = pitch_multiplier
        if sound_asset:
            params["sound_asset"] = sound_asset
        if attenuation_max_distance >= 0:
            params["attenuation_max_distance"] = attenuation_max_distance
        return await ue5.send_formatted("set_sound_settings", params)

    @server.tool()
    async def spawn_audio_volume(
        x: float = 0, y: float = 0, z: float = 0,
        priority: float = 0,
        label: str = ""
    ) -> str:
        """Spawn an AudioVolume for reverb and interior audio zones.

        Args:
            x: X position
            y: Y position
            z: Z position
            priority: Volume priority (higher overrides lower)
            label: Actor label (optional)
        """
        params = {"x": x, "y": y, "z": z, "priority": priority}
        if label:
            params["label"] = label
        return await ue5.send_formatted("spawn_audio_volume", params)

    @server.tool()
    async def set_audio_volume_settings(
        actor_name: str,
        priority: float = -1,
        enabled: bool = True,
        reverb_effect: str = "",
        reverb_volume: float = 1.0,
        reverb_fade_time: float = 0.2,
        exterior_volume: float = -1,
        exterior_lpf: float = -1,
        interior_volume: float = -1,
        interior_lpf: float = -1
    ) -> str:
        """Configure AudioVolume reverb and interior settings.

        Args:
            actor_name: Name of the AudioVolume actor
            priority: Volume priority (-1 to skip)
            enabled: Enable/disable the volume
            reverb_effect: Path to ReverbEffect asset
            reverb_volume: Reverb effect volume
            reverb_fade_time: Reverb fade transition time
            exterior_volume: Volume when listener is outside (-1 to skip)
            exterior_lpf: Low-pass filter when listener is outside (-1 to skip)
            interior_volume: Volume when listener is inside (-1 to skip)
            interior_lpf: Low-pass filter when listener is inside (-1 to skip)
        """
        params = {"actor_name": actor_name, "enabled": enabled}
        if priority >= 0:
            params["priority"] = priority
        if reverb_effect:
            params["reverb_effect"] = reverb_effect
            params["reverb_volume"] = reverb_volume
            params["reverb_fade_time"] = reverb_fade_time
        if exterior_volume >= 0:
            params["exterior_volume"] = exterior_volume
        if exterior_lpf >= 0:
            params["exterior_lpf"] = exterior_lpf
        if interior_volume >= 0:
            params["interior_volume"] = interior_volume
        if interior_lpf >= 0:
            params["interior_lpf"] = interior_lpf
        return await ue5.send_formatted("set_audio_volume_settings", params)
