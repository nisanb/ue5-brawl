# Games by Hyper 2026.

"""Animation keyframe tools for HyperAgent."""

import json
from typing import Optional


def register_anim_keyframe_tools(server, ue5):

    @server.tool()
    async def add_anim_keyframe(
        asset_path: str,
        bone_name: str,
        time: float = 0.0,
        position: Optional[str] = None,
        rotation: Optional[str] = None,
        scale: Optional[str] = None
    ) -> str:
        """Add a keyframe to an animation sequence on a specific bone track.

        Args:
            asset_path: Path to the AnimSequence asset
            bone_name: Name of the bone to set keyframe on
            time: Time in seconds for the keyframe
            position: JSON array [x, y, z] for position
            rotation: JSON array [x, y, z, w] for rotation quaternion
            scale: JSON array [x, y, z] for scale
        """
        params = {"asset_path": asset_path, "bone_name": bone_name, "time": time}
        if position:
            params["position"] = json.loads(position) if isinstance(position, str) else position
        if rotation:
            params["rotation"] = json.loads(rotation) if isinstance(rotation, str) else rotation
        if scale:
            params["scale"] = json.loads(scale) if isinstance(scale, str) else scale
        result = await ue5.send_command("add_anim_keyframe", params)
        return json.dumps(result, indent=2)
