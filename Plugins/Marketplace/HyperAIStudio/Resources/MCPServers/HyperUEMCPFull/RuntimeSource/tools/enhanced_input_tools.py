# Games by Hyper 2026.

"""Enhanced Input tools for HyperAgent."""

import json


def register_enhanced_input_tools(server, ue5):

    @server.tool()
    async def author_input_plan(plan_json: str) -> str:
        """Apply an Enhanced Input setup plan through one agent tool call.

        Use this for input setup instead of separate action, mapping context,
        mapping, trigger, and default-context calls.

        Args:
            plan_json: JSON object with optional keys: contexts, actions, mappings,
                       triggers, gamepad_mappings, default_context.

        Returns:
            JSON summary with per-step command results and created asset aliases.
        """
        try:
            plan = json.loads(plan_json) if isinstance(plan_json, str) else plan_json
        except Exception as exc:
            return f"Error: Invalid JSON for plan_json: {exc}"
        if not isinstance(plan, dict):
            return "Error: plan_json must be a JSON object"

        steps = []
        aliases = {}

        async def _record(step: str, command: str, params: dict):
            response = await ue5.send_command(command, params)
            entry = {"step": step, "command": command, "success": bool(response.get("success"))}
            if response.get("success"):
                entry["result"] = response.get("result", response.get("message", "OK"))
            else:
                entry["error"] = response.get("error", "Unknown error")
            steps.append(entry)
            return response

        def _ref(value):
            return aliases.get(str(value), str(value))

        for index, context in enumerate(plan.get("contexts", []) or []):
            if isinstance(context, dict):
                asset_path = str(context.get("asset_path") or context.get("path") or "/Game/Input")
                context_name = str(context.get("context_name") or context.get("name") or "IMC_Default")
                response = await _record(f"context[{index}]", "create_input_mapping_context", {"asset_path": asset_path, "context_name": context_name})
                aliases[context_name] = f"{asset_path}/{context_name}"
                aliases[f"/{context_name}"] = f"{asset_path}/{context_name}"
                if response.get("success") and isinstance(response.get("result"), dict):
                    aliases[context_name] = response["result"].get("path", aliases[context_name])

        for index, action in enumerate(plan.get("actions", []) or []):
            if isinstance(action, dict):
                asset_path = str(action.get("asset_path") or action.get("path") or "/Game/Input")
                action_name = str(action.get("action_name") or action.get("name") or "IA_Action")
                response = await _record(f"action[{index}]", "create_input_action", {
                    "asset_path": asset_path,
                    "action_name": action_name,
                    "value_type": str(action.get("value_type") or action.get("type") or "bool"),
                })
                aliases[action_name] = f"{asset_path}/{action_name}"
                if response.get("success") and isinstance(response.get("result"), dict):
                    aliases[action_name] = response["result"].get("path", aliases[action_name])

        for index, mapping in enumerate(plan.get("mappings", []) or []):
            if isinstance(mapping, dict):
                await _record(f"mapping[{index}]", "add_input_mapping", {
                    "mapping_context_path": _ref(mapping.get("mapping_context_path") or mapping.get("context") or ""),
                    "action_path": _ref(mapping.get("action_path") or mapping.get("action") or ""),
                    "key": str(mapping.get("key") or ""),
                })

        for index, trigger in enumerate(plan.get("triggers", []) or []):
            if isinstance(trigger, dict):
                await _record(f"trigger[{index}]", "set_input_triggers", {
                    "action_path": _ref(trigger.get("action_path") or trigger.get("action") or ""),
                    "trigger_type": str(trigger.get("trigger_type") or trigger.get("type") or "down"),
                })

        for index, mapping in enumerate(plan.get("gamepad_mappings", []) or []):
            if isinstance(mapping, dict):
                await _record(f"gamepad_mapping[{index}]", "configure_gamepad_input", {
                    "mapping_context_path": _ref(mapping.get("mapping_context_path") or mapping.get("context") or ""),
                    "action_path": _ref(mapping.get("action_path") or mapping.get("action") or ""),
                    "gamepad_key": str(mapping.get("gamepad_key") or mapping.get("key") or ""),
                })

        default_context = plan.get("default_context")
        if isinstance(default_context, dict):
            await _record("default_context", "set_default_mapping_context", {
                "mapping_context_path": _ref(default_context.get("mapping_context_path") or default_context.get("context") or ""),
                "priority": int(default_context.get("priority", 0) or 0),
            })
        elif default_context:
            await _record("default_context", "set_default_mapping_context", {"mapping_context_path": _ref(default_context), "priority": 0})

        return json.dumps({"success": all(step.get("success") for step in steps), "step_count": len(steps), "aliases": aliases, "steps": steps}, indent=2, default=str)

    @server.tool()
    async def create_input_action(asset_path: str, action_name: str, value_type: str = "bool") -> str:
        """Create an Enhanced Input Action asset.
        Args:
            asset_path: Directory path (e.g. /Game/Input)
            action_name: Name of the input action
            value_type: Value type: bool, axis1d, axis2d, axis3d
        """
        return await ue5.send_formatted("create_input_action", {"asset_path": asset_path, "action_name": action_name, "value_type": value_type})

    @server.tool()
    async def create_input_mapping_context(asset_path: str, context_name: str) -> str:
        """Create an Input Mapping Context asset.
        Args:
            asset_path: Directory path
            context_name: Name of the mapping context
        """
        return await ue5.send_formatted("create_input_mapping_context", {"asset_path": asset_path, "context_name": context_name})

    @server.tool()
    async def add_input_mapping(mapping_context_path: str, action_path: str, key: str) -> str:
        """Add a key mapping to an Input Mapping Context.
        Args:
            mapping_context_path: Content path to the IMC
            action_path: Content path to the Input Action
            key: Key name (e.g. 'W', 'SpaceBar', 'LeftMouseButton', 'Gamepad_FaceButton_Bottom')
        """
        return await ue5.send_formatted("add_input_mapping", {"mapping_context_path": mapping_context_path, "action_path": action_path, "key": key})

    @server.tool()
    async def set_input_triggers(action_path: str, trigger_type: str = "down") -> str:
        """Set trigger type on an Input Action (down, pressed, released, hold, tap).
        Args:
            action_path: Content path to the Input Action
            trigger_type: Trigger type
        """
        return await ue5.send_formatted("set_input_triggers", {"action_path": action_path, "trigger_type": trigger_type})

    @server.tool()
    async def set_default_mapping_context(mapping_context_path: str, priority: int = 0) -> str:
        """Set a mapping context as default on the player controller (requires PIE).
        Args:
            mapping_context_path: Content path to the IMC
            priority: Context priority (higher = more important)
        """
        return await ue5.send_formatted("set_default_mapping_context", {"mapping_context_path": mapping_context_path, "priority": priority})

    @server.tool()
    async def configure_gamepad_input(mapping_context_path: str, action_path: str, gamepad_key: str) -> str:
        """Add a gamepad key mapping to an Input Mapping Context.
        Args:
            mapping_context_path: Content path to the IMC
            action_path: Content path to the Input Action
            gamepad_key: Gamepad key (e.g. 'Gamepad_LeftX', 'Gamepad_RightTriggerAxis', 'Gamepad_FaceButton_Bottom')
        """
        return await ue5.send_formatted("configure_gamepad_input", {"mapping_context_path": mapping_context_path, "action_path": action_path, "gamepad_key": gamepad_key})
