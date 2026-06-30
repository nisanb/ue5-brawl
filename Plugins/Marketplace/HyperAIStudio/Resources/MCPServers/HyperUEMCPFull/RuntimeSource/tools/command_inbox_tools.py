# Games by Hyper 2026.

"""File-based command inbox for external/local automation."""

import json
import os
import time


def register_command_inbox_tools(server, ue5):

    async def _inbox_dirs() -> tuple[str, str, str]:
        state = await ue5.send_command("get_editor_state", {})
        if not state.get("success"):
            raise RuntimeError(state.get("error", "Could not resolve editor state"))
        root = os.path.join(state["result"]["saved_dir"], "HyperAgent", "command_inbox")
        pending = os.path.join(root, "pending")
        processed = os.path.join(root, "processed")
        failed = os.path.join(root, "failed")
        for path in (pending, processed, failed):
            os.makedirs(path, exist_ok=True)
        return pending, processed, failed

    def _safe_filename(prefix: str = "command") -> str:
        return f"{prefix}_{int(time.time() * 1000)}.json"

    def _load_command_file(path: str) -> dict:
        with open(path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        if not isinstance(payload, dict) or not payload.get("command"):
            raise ValueError("Command file must be an object with a command")
        params = payload.get("params", {})
        if params is not None and not isinstance(params, dict):
            raise ValueError("Command params must be an object")
        payload["params"] = params or {}
        return payload

    @server.tool()
    async def write_command_inbox(command: str, params_json: str = "{}", note: str = "") -> str:
        """Write one command into Saved/HyperAgent/command_inbox/pending for later processing."""
        try:
            pending, _, _ = await _inbox_dirs()
            params = json.loads(params_json) if isinstance(params_json, str) else params_json
            if not isinstance(params, dict):
                return json.dumps({"success": False, "error": "params_json must decode to an object"}, indent=2)
            payload = {
                "command": command,
                "params": params,
                "note": note,
                "created_at": time.time(),
            }
            path = os.path.join(pending, _safe_filename(command))
            with open(path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
            return json.dumps({"success": True, "path": path, "payload": payload}, indent=2)
        except Exception as exc:
            return json.dumps({"success": False, "error": str(exc)}, indent=2)

    @server.tool()
    async def list_command_inbox(include_processed: bool = False) -> str:
        """List pending command inbox files and optionally processed/failed files."""
        try:
            pending, processed, failed = await _inbox_dirs()

            def collect(folder: str) -> list:
                return [
                    {"file": f, "path": os.path.join(folder, f), "modified": os.path.getmtime(os.path.join(folder, f))}
                    for f in sorted(os.listdir(folder))
                    if f.endswith(".json")
                ]

            payload = {"success": True, "pending": collect(pending)}
            if include_processed:
                payload["processed"] = collect(processed)
                payload["failed"] = collect(failed)
            return json.dumps(payload, indent=2)
        except Exception as exc:
            return json.dumps({"success": False, "error": str(exc)}, indent=2)

    @server.tool()
    async def process_command_inbox(limit: int = 25, stop_on_error: bool = False) -> str:
        """Execute pending command inbox files and move them to processed/failed."""
        try:
            pending, processed, failed = await _inbox_dirs()
            files = [f for f in sorted(os.listdir(pending)) if f.endswith(".json")][:max(1, min(limit, 200))]
            results = []
            for filename in files:
                source = os.path.join(pending, filename)
                try:
                    payload = _load_command_file(source)
                    response = await ue5.send_command(payload["command"], payload.get("params", {}))
                    ok = bool(response.get("success"))
                    target_dir = processed if ok else failed
                    result = {"file": filename, "success": ok, "command": payload["command"], "response": response}
                except Exception as exc:
                    ok = False
                    target_dir = failed
                    result = {"file": filename, "success": False, "error": str(exc)}

                target = os.path.join(target_dir, filename)
                os.replace(source, target)
                result["archived_to"] = target
                results.append(result)
                if stop_on_error and not ok:
                    break
            return json.dumps({"success": all(r.get("success") for r in results), "processed": len(results), "results": results}, indent=2)
        except Exception as exc:
            return json.dumps({"success": False, "error": str(exc)}, indent=2)

    @server.tool()
    async def clear_command_inbox_failed() -> str:
        """Delete failed command inbox files after review."""
        try:
            _, _, failed = await _inbox_dirs()
            deleted = []
            for filename in os.listdir(failed):
                if filename.endswith(".json"):
                    path = os.path.join(failed, filename)
                    os.remove(path)
                    deleted.append(path)
            return json.dumps({"success": True, "deleted": deleted}, indent=2)
        except Exception as exc:
            return json.dumps({"success": False, "error": str(exc)}, indent=2)
