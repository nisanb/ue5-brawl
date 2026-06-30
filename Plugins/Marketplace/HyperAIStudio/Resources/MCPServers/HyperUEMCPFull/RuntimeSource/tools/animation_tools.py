# Games by Hyper 2026.

"""Animation tools for HyperAgent."""

import json


def register_animation_tools(server, ue5):

    @server.tool()
    async def author_animation_plan(plan_json: str) -> str:
        """Apply an animation/character authoring plan through one agent tool call.

        Use this for animation setup instead of separate create montage, blendspace,
        notify, root-motion, playback, IK, retarget, and ragdoll calls.

        Args:
            plan_json: JSON object with optional keys: anim_blueprints, montages,
                       blend_spaces, notifies, root_motion, play, ik, retargets,
                       ragdoll.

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

        for index, item in enumerate(plan.get("anim_blueprints", []) or []):
            if isinstance(item, dict):
                await _record(f"anim_blueprint[{index}]", "create_anim_blueprint", {
                    "asset_path": str(item.get("asset_path") or item.get("path") or "/Game/Animations"),
                    "asset_name": str(item.get("asset_name") or item.get("name") or "ABP_New"),
                    "skeleton_path": str(item.get("skeleton_path") or item.get("skeleton") or ""),
                })

        for index, item in enumerate(plan.get("montages", []) or []):
            if isinstance(item, dict):
                params = {
                    "asset_path": str(item.get("asset_path") or item.get("path") or "/Game/Animations"),
                    "asset_name": str(item.get("asset_name") or item.get("name") or "AM_New"),
                }
                if item.get("skeleton_path") or item.get("skeleton"):
                    params["skeleton_path"] = str(item.get("skeleton_path") or item.get("skeleton"))
                await _record(f"montage[{index}]", "create_anim_montage", params)

        for index, item in enumerate(plan.get("blend_spaces", []) or []):
            if isinstance(item, dict):
                await _record(f"blend_space[{index}]", "create_blend_space", {
                    "asset_path": str(item.get("asset_path") or item.get("path") or "/Game/Animations"),
                    "asset_name": str(item.get("asset_name") or item.get("name") or "BS_New"),
                    "skeleton_path": str(item.get("skeleton_path") or item.get("skeleton") or ""),
                    "is_1d": bool(item.get("is_1d", False)),
                })

        for index, item in enumerate(plan.get("notifies", []) or []):
            if isinstance(item, dict):
                await _record(f"notify[{index}]", "add_anim_notify", {
                    "animation_path": str(item.get("animation_path") or item.get("animation") or ""),
                    "notify_name": str(item.get("notify_name") or item.get("name") or "NewNotify"),
                    "time": float(item.get("time", 0.0) or 0.0),
                })

        for index, item in enumerate(plan.get("root_motion", []) or []):
            if isinstance(item, dict):
                await _record(f"root_motion[{index}]", "set_root_motion", {
                    "animation_path": str(item.get("animation_path") or item.get("animation") or ""),
                    "enable": bool(item.get("enable", True)),
                    "root_lock": str(item.get("root_lock") or "AnimFirstFrame"),
                })

        for index, item in enumerate(plan.get("play", []) or []):
            if isinstance(item, dict):
                await _record(f"play[{index}]", "play_animation", {
                    "actor_name": str(item.get("actor_name") or item.get("actor") or ""),
                    "animation_path": str(item.get("animation_path") or item.get("animation") or ""),
                    "loop": bool(item.get("loop", False)),
                    "play_rate": float(item.get("play_rate", 1.0) or 1.0),
                })

        for index, item in enumerate(plan.get("ik", []) or []):
            actor_name = item.get("actor_name") if isinstance(item, dict) else item
            if actor_name:
                await _record(f"ik[{index}]", "setup_ik", {"actor_name": str(actor_name)})

        for index, item in enumerate(plan.get("retargets", []) or []):
            if isinstance(item, dict):
                await _record(f"retarget[{index}]", "retarget_animation", {
                    "source_skeleton": str(item.get("source_skeleton") or item.get("source") or ""),
                    "target_skeleton": str(item.get("target_skeleton") or item.get("target") or ""),
                })

        for index, item in enumerate(plan.get("ragdoll", []) or []):
            if isinstance(item, dict):
                await _record(f"ragdoll[{index}]", "enable_ragdoll", {
                    "actor_name": str(item.get("actor_name") or item.get("actor") or ""),
                    "enable": bool(item.get("enable", True)),
                })

        return json.dumps({"success": all(step.get("success") for step in steps), "step_count": len(steps), "steps": steps}, indent=2, default=str)

    @server.tool()
    async def create_anim_blueprint(asset_path: str, asset_name: str, skeleton_path: str) -> str:
        """Create an Animation Blueprint asset.
        Args:
            asset_path: Directory path (e.g. /Game/Animations)
            asset_name: Name of the AnimBlueprint
            skeleton_path: Content path to the target Skeleton
        """
        return await ue5.send_formatted("create_anim_blueprint", {"asset_path": asset_path, "asset_name": asset_name, "skeleton_path": skeleton_path})

    @server.tool()
    async def add_anim_state(blueprint_path: str) -> str:
        """Get info about an AnimBlueprint's graphs, states, and nodes.
        Args:
            blueprint_path: Content path to the AnimBlueprint
        """
        return await ue5.send_formatted("add_anim_state", {"blueprint_path": blueprint_path})

    @server.tool()
    async def create_anim_montage(asset_path: str, asset_name: str, skeleton_path: str = "") -> str:
        """Create an Animation Montage asset.
        Args:
            asset_path: Directory path
            asset_name: Name of the montage
            skeleton_path: Content path to Skeleton (optional)
        """
        params = {"asset_path": asset_path, "asset_name": asset_name}
        if skeleton_path: params["skeleton_path"] = skeleton_path
        return await ue5.send_formatted("create_anim_montage", params)

    @server.tool()
    async def create_blend_space(asset_path: str, asset_name: str, skeleton_path: str, is_1d: bool = False) -> str:
        """Create a BlendSpace asset (1D or 2D).
        Args:
            asset_path: Directory path
            asset_name: Name of the blend space
            skeleton_path: Content path to Skeleton
            is_1d: If True, creates a 1D blend space
        """
        return await ue5.send_formatted("create_blend_space", {"asset_path": asset_path, "asset_name": asset_name, "skeleton_path": skeleton_path, "is_1d": is_1d})

    @server.tool()
    async def play_animation(actor_name: str, animation_path: str, loop: bool = False, play_rate: float = 1.0) -> str:
        """Play an animation on an actor's SkeletalMeshComponent.
        Args:
            actor_name: Name of the actor
            animation_path: Content path to the AnimSequence
            loop: Whether to loop
            play_rate: Playback rate
        """
        return await ue5.send_formatted("play_animation", {"actor_name": actor_name, "animation_path": animation_path, "loop": loop, "play_rate": play_rate})

    @server.tool()
    async def setup_ik(actor_name: str) -> str:
        """Get skeleton bone hierarchy for IK setup on an actor with a SkeletalMesh.
        Args:
            actor_name: Name of the actor
        """
        return await ue5.send_formatted("setup_ik", {"actor_name": actor_name})

    @server.tool()
    async def retarget_animation(source_skeleton: str, target_skeleton: str) -> str:
        """Analyze bone matching between two skeletons for retargeting.
        Args:
            source_skeleton: Content path to source Skeleton
            target_skeleton: Content path to target Skeleton
        """
        return await ue5.send_formatted("retarget_animation", {"source_skeleton": source_skeleton, "target_skeleton": target_skeleton})

    @server.tool()
    async def enable_ragdoll(actor_name: str, enable: bool = True) -> str:
        """Enable or disable ragdoll physics on an actor's SkeletalMesh.
        Args:
            actor_name: Name of the actor
            enable: True to enable ragdoll, False to disable
        """
        return await ue5.send_formatted("enable_ragdoll", {"actor_name": actor_name, "enable": enable})

    @server.tool()
    async def edit_physics_asset(physics_asset_path: str) -> str:
        """Get info about a Physics Asset (bodies, constraints).
        Args:
            physics_asset_path: Content path to the PhysicsAsset
        """
        return await ue5.send_formatted("edit_physics_asset", {"physics_asset_path": physics_asset_path})

    @server.tool()
    async def add_anim_notify(animation_path: str, notify_name: str = "NewNotify", time: float = 0.0) -> str:
        """Add an Animation Notify event to an animation.
        Args:
            animation_path: Content path to the AnimSequence
            notify_name: Name of the notify
            time: Time in seconds to place the notify
        """
        return await ue5.send_formatted("add_anim_notify", {"animation_path": animation_path, "notify_name": notify_name, "time": time})

    @server.tool()
    async def set_root_motion(animation_path: str, enable: bool = True, root_lock: str = "AnimFirstFrame") -> str:
        """Enable/disable root motion and configure root lock mode.
        Args:
            animation_path: Content path to the AnimSequence
            enable: Enable root motion
            root_lock: Root lock mode: AnimFirstFrame, RefPose, Zero
        """
        return await ue5.send_formatted("set_root_motion", {"animation_path": animation_path, "enable": enable, "root_lock": root_lock})
