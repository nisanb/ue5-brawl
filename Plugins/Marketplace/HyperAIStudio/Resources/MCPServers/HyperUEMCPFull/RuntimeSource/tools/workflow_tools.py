# Games by Hyper 2026.

"""Reusable workflow execution helpers for HyperAgent."""

import json
import os
import time


def register_workflow_tools(server, ue5):

    async def _workflow_dir() -> str:
        state = await ue5.send_command("get_editor_state", {})
        if not state.get("success"):
            raise RuntimeError(state.get("error", "Could not resolve editor state"))
        root = os.path.join(state["result"]["saved_dir"], "HyperAgent", "workflows")
        os.makedirs(root, exist_ok=True)
        return root

    def _safe_name(name: str) -> str:
        safe = "".join(ch for ch in name if ch.isalnum() or ch in "_-")
        if not safe:
            raise ValueError("Workflow name must contain at least one safe character")
        return safe

    async def _workflow_path(name: str) -> str:
        return os.path.join(await _workflow_dir(), f"{_safe_name(name)}.json")

    def _parse_steps(steps_json: str) -> list:
        steps = json.loads(steps_json) if isinstance(steps_json, str) else steps_json
        if not isinstance(steps, list):
            raise ValueError("steps_json must be a JSON array")
        for index, step in enumerate(steps):
            if not isinstance(step, dict) or not step.get("command"):
                raise ValueError(f"Step {index} must be an object with a command")
            params = step.get("params", {})
            if params is not None and not isinstance(params, dict):
                raise ValueError(f"Step {index} params must be an object")
        return steps

    @server.tool()
    async def create_workflow(name: str, steps_json: str, description: str = "") -> str:
        """Create or replace a reusable workflow from a JSON array of editor commands."""
        try:
            steps = _parse_steps(steps_json)
            path = await _workflow_path(name)
            payload = {
                "name": _safe_name(name),
                "description": description,
                "created_at": time.time(),
                "updated_at": time.time(),
                "steps": steps,
            }
            with open(path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
            return json.dumps({"success": True, "path": path, "workflow": payload}, indent=2)
        except Exception as exc:
            return json.dumps({"success": False, "error": str(exc)}, indent=2)

    @server.tool()
    async def list_workflows() -> str:
        """List saved HyperAgent workflows."""
        try:
            root = await _workflow_dir()
            items = []
            for filename in sorted(os.listdir(root)):
                if not filename.endswith(".json"):
                    continue
                path = os.path.join(root, filename)
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        payload = json.load(f)
                    items.append({
                        "name": payload.get("name", os.path.splitext(filename)[0]),
                        "description": payload.get("description", ""),
                        "steps": len(payload.get("steps", [])),
                        "path": path,
                    })
                except Exception as exc:
                    items.append({"name": os.path.splitext(filename)[0], "path": path, "error": str(exc)})
            return json.dumps({"success": True, "count": len(items), "workflows": items}, indent=2)
        except Exception as exc:
            return json.dumps({"success": False, "error": str(exc)}, indent=2)

    @server.tool()
    async def get_workflow(name: str) -> str:
        """Read a saved HyperAgent workflow definition."""
        try:
            path = await _workflow_path(name)
            if not os.path.exists(path):
                return json.dumps({"success": False, "error": "Workflow not found", "path": path}, indent=2)
            with open(path, "r", encoding="utf-8") as f:
                return json.dumps({"success": True, "path": path, "workflow": json.load(f)}, indent=2)
        except Exception as exc:
            return json.dumps({"success": False, "error": str(exc)}, indent=2)

    @server.tool()
    async def validate_workflow(name: str) -> str:
        """Validate a saved workflow without executing it."""
        try:
            payload = json.loads(await get_workflow(name))
            if not payload.get("success"):
                return json.dumps(payload, indent=2)
            steps = payload["workflow"].get("steps", [])
            _parse_steps(steps)
            return json.dumps({"success": True, "name": name, "step_count": len(steps)}, indent=2)
        except Exception as exc:
            return json.dumps({"success": False, "error": str(exc), "name": name}, indent=2)

    @server.tool()
    async def run_workflow(name: str, stop_on_error: bool = True) -> str:
        """Run a saved workflow by sending each step to the editor."""
        try:
            path = await _workflow_path(name)
            if not os.path.exists(path):
                return json.dumps({"success": False, "error": "Workflow not found", "path": path}, indent=2)
            with open(path, "r", encoding="utf-8") as f:
                workflow = json.load(f)
            steps = _parse_steps(workflow.get("steps", []))
            results = []
            ok = True
            for index, step in enumerate(steps):
                command = step["command"]
                params = step.get("params", {}) or {}
                response = await ue5.send_command(command, params)
                step_ok = bool(response.get("success"))
                ok = ok and step_ok
                results.append({"index": index, "command": command, "success": step_ok, "response": response})
                if stop_on_error and not step_ok:
                    break

            log_dir = os.path.join(await _workflow_dir(), "runs")
            os.makedirs(log_dir, exist_ok=True)
            log_path = os.path.join(log_dir, f"{_safe_name(name)}_{int(time.time())}.json")
            with open(log_path, "w", encoding="utf-8") as f:
                json.dump({"workflow": workflow, "success": ok, "results": results}, f, indent=2, default=str)

            return json.dumps({"success": ok, "name": name, "steps_run": len(results), "log_path": log_path, "results": results}, indent=2)
        except Exception as exc:
            return json.dumps({"success": False, "error": str(exc), "name": name}, indent=2)

    @server.tool()
    async def delete_workflow(name: str) -> str:
        """Delete a saved workflow definition."""
        try:
            path = await _workflow_path(name)
            if not os.path.exists(path):
                return json.dumps({"success": False, "error": "Workflow not found", "path": path}, indent=2)
            os.remove(path)
            return json.dumps({"success": True, "deleted": path}, indent=2)
        except Exception as exc:
            return json.dumps({"success": False, "error": str(exc), "name": name}, indent=2)

    @server.tool()
    async def export_workflow_log(name: str = "") -> str:
        """List workflow run logs, optionally filtered by workflow name prefix."""
        try:
            run_dir = os.path.join(await _workflow_dir(), "runs")
            os.makedirs(run_dir, exist_ok=True)
            prefix = _safe_name(name) if name else ""
            logs = []
            for filename in sorted(os.listdir(run_dir), reverse=True):
                if not filename.endswith(".json") or (prefix and not filename.startswith(prefix)):
                    continue
                path = os.path.join(run_dir, filename)
                logs.append({"file": filename, "path": path, "modified": os.path.getmtime(path)})
            return json.dumps({"success": True, "count": len(logs), "logs": logs[:200]}, indent=2)
        except Exception as exc:
            return json.dumps({"success": False, "error": str(exc)}, indent=2)
