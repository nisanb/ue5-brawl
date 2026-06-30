# Games by Hyper 2026.

"""Sequencer tools for HyperAgent."""

import json


def register_sequencer_tools(server, ue5):

    @server.tool()
    async def author_sequence_plan(plan_json: str) -> str:
        """Apply a Sequencer authoring plan through one agent tool call.

        Use this for cinematic setup instead of separate sequence, open, binding,
        keyframe, and settings calls.

        Args:
            plan_json: JSON object with optional keys: create, open, settings,
                       actors, transform_keys.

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
        sequence_path = str(plan.get("sequence_path") or "")

        async def _record(step: str, command: str, params: dict):
            response = await ue5.send_command(command, params)
            entry = {"step": step, "command": command, "success": bool(response.get("success"))}
            if response.get("success"):
                entry["result"] = response.get("result", response.get("message", "OK"))
            else:
                entry["error"] = response.get("error", "Unknown error")
            steps.append(entry)
            return response

        create = plan.get("create") if isinstance(plan.get("create"), dict) else {}
        if create:
            asset_path = str(create.get("asset_path") or create.get("path") or "/Game/Cinematics")
            asset_name = str(create.get("asset_name") or create.get("name") or "NewLevelSequence")
            response = await _record("create", "create_level_sequence", {"asset_path": asset_path, "asset_name": asset_name})
            sequence_path = f"{asset_path}/{asset_name}"
            if response.get("success") and isinstance(response.get("result"), dict):
                sequence_path = response["result"].get("path", sequence_path)

        open_path = plan.get("open") or sequence_path
        if open_path:
            await _record("open", "open_level_sequence", {"asset_path": str(open_path)})
            sequence_path = str(open_path)

        settings = plan.get("settings") if isinstance(plan.get("settings"), dict) else {}
        if settings:
            params = {"sequence_path": sequence_path}
            for key in ("display_rate", "playback_start", "playback_end", "work_range_start", "work_range_end"):
                if settings.get(key) is not None:
                    params[key] = int(settings.get(key))
            await _record("settings", "set_sequence_settings", params)

        for index, actor_name in enumerate(plan.get("actors", []) or []):
            actor = actor_name.get("actor_name") if isinstance(actor_name, dict) else actor_name
            if actor:
                await _record(f"actor[{index}]", "add_actor_to_sequence", {"sequence_path": sequence_path, "actor_name": str(actor)})

        for index, key in enumerate(plan.get("transform_keys", []) or []):
            if isinstance(key, dict):
                params = {
                    "sequence_path": str(key.get("sequence_path") or sequence_path),
                    "actor_name": str(key.get("actor_name") or key.get("actor") or ""),
                    "frame": int(key.get("frame", 0) or 0),
                    "x": float(key.get("x", 0.0) or 0.0),
                    "y": float(key.get("y", 0.0) or 0.0),
                    "z": float(key.get("z", 0.0) or 0.0),
                    "rot_x": float(key.get("rot_x", 0.0) or 0.0),
                    "rot_y": float(key.get("rot_y", 0.0) or 0.0),
                    "rot_z": float(key.get("rot_z", 0.0) or 0.0),
                    "scale_x": float(key.get("scale_x", 1.0) or 1.0),
                    "scale_y": float(key.get("scale_y", 1.0) or 1.0),
                    "scale_z": float(key.get("scale_z", 1.0) or 1.0),
                }
                await _record(f"transform_key[{index}]", "add_transform_key", params)

        return json.dumps({"success": all(step.get("success") for step in steps), "sequence_path": sequence_path, "step_count": len(steps), "steps": steps}, indent=2, default=str)

    @server.tool()
    async def create_level_sequence(
        asset_path: str = "/Game/Cinematics",
        asset_name: str = "NewLevelSequence"
    ) -> str:
        """Create a new Level Sequence asset.

        Args:
            asset_path: Directory to create the sequence in
            asset_name: Name for the new sequence
        """
        return await ue5.send_formatted("create_level_sequence", {
            "asset_path": asset_path, "asset_name": asset_name
        })

    @server.tool()
    async def open_level_sequence(
        asset_path: str
    ) -> str:
        """Open a Level Sequence in the Sequencer editor.

        Args:
            asset_path: Content path to the level sequence
        """
        return await ue5.send_formatted("open_level_sequence", {
            "asset_path": asset_path
        })

    @server.tool()
    async def add_actor_to_sequence(
        sequence_path: str,
        actor_name: str
    ) -> str:
        """Bind an actor to a Level Sequence as a possessable.

        Args:
            sequence_path: Content path to the level sequence
            actor_name: Name/label of the actor to bind
        """
        return await ue5.send_formatted("add_actor_to_sequence", {
            "sequence_path": sequence_path, "actor_name": actor_name
        })

    @server.tool()
    async def add_transform_key(
        sequence_path: str,
        actor_name: str,
        frame: int,
        x: float = 0, y: float = 0, z: float = 0,
        rot_x: float = 0, rot_y: float = 0, rot_z: float = 0,
        scale_x: float = 1, scale_y: float = 1, scale_z: float = 1
    ) -> str:
        """Add a transform keyframe for an actor in a Level Sequence.

        Args:
            sequence_path: Content path to the level sequence
            actor_name: Name of the actor (must already be bound to the sequence)
            frame: Frame number to place the key at
            x: Location X
            y: Location Y
            z: Location Z
            rot_x: Rotation X (degrees)
            rot_y: Rotation Y (degrees)
            rot_z: Rotation Z (degrees)
            scale_x: Scale X
            scale_y: Scale Y
            scale_z: Scale Z
        """
        return await ue5.send_formatted("add_transform_key", {
            "sequence_path": sequence_path, "actor_name": actor_name,
            "frame": frame, "x": x, "y": y, "z": z,
            "rot_x": rot_x, "rot_y": rot_y, "rot_z": rot_z,
            "scale_x": scale_x, "scale_y": scale_y, "scale_z": scale_z
        })

    @server.tool()
    async def set_sequence_settings(
        sequence_path: str,
        display_rate: int = -1,
        playback_start: int = -1,
        playback_end: int = -1,
        work_range_start: int = -1,
        work_range_end: int = -1
    ) -> str:
        """Configure Level Sequence playback and display settings.

        Args:
            sequence_path: Content path to the level sequence
            display_rate: Display frame rate / FPS (-1 to skip)
            playback_start: Playback range start frame (-1 to skip)
            playback_end: Playback range end frame (-1 to skip)
            work_range_start: View/work range start frame (-1 to skip)
            work_range_end: View/work range end frame (-1 to skip)
        """
        params = {"sequence_path": sequence_path}
        if display_rate >= 0:
            params["display_rate"] = display_rate
        if playback_start >= 0 and playback_end >= 0:
            params["playback_start"] = playback_start
            params["playback_end"] = playback_end
        if work_range_start >= 0 and work_range_end >= 0:
            params["work_range_start"] = work_range_start
            params["work_range_end"] = work_range_end
        return await ue5.send_formatted("set_sequence_settings", params)
