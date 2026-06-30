# Games by Hyper 2026.

"""Packaging and testing convenience tools."""

import json
import os


def register_packaging_testing_tools(server, ue5):

    @server.tool()
    async def list_platforms() -> str:
        """List commonly supported Unreal target platforms."""
        return json.dumps({"platforms": ["Windows", "Linux", "Mac", "Android", "IOS"], "default": "Windows"}, indent=2)

    @server.tool()
    async def validate_content() -> str:
        """Validate project assets using existing HyperAgent diagnostics."""
        return await ue5.send_formatted("validate_asset_references", {"path": "/Game"})

    @server.tool()
    async def get_package_size() -> str:
        """Summarize staged/cooked package sizes under Saved."""
        state = await ue5.send_command("get_editor_state", {})
        if not state.get("success"):
            return f"Error: {state.get('error', 'Could not resolve editor state')}"
        saved = state["result"]["saved_dir"]
        roots = [os.path.join(saved, "StagedBuilds"), os.path.join(saved, "Cooked")]
        rows = []
        for root in roots:
            total = 0
            for dirpath, _, filenames in (os.walk(root) if os.path.isdir(root) else []):
                for filename in filenames:
                    total += os.path.getsize(os.path.join(dirpath, filename))
            rows.append({"path": root, "exists": os.path.isdir(root), "bytes": total, "mb": round(total / 1024 / 1024, 2)})
        return json.dumps({"packages": rows}, indent=2)

    @server.tool()
    async def get_cook_status() -> str:
        """Read recent cook/package output inventory."""
        return await ue5.send_formatted("execute_console_command", {"command": "stat none"})

    @server.tool()
    async def run_map_check() -> str:
        """Run Unreal map check command."""
        return await ue5.send_formatted("execute_console_command", {"command": "MAP CHECK"})

    @server.tool()
    async def run_test(test_name: str = "") -> str:
        """Run one automation test."""
        return await ue5.send_formatted("run_automation_test", {"test_name": test_name})

    @server.tool()
    async def run_test_suite(test_filter: str = "") -> str:
        """Run automation tests by filter."""
        return await ue5.send_formatted("run_automation_test", {"test_filter": test_filter})

    @server.tool()
    async def get_test_results() -> str:
        """Read recent editor log output where automation results are written."""
        state = await ue5.send_command("get_editor_state", {})
        if not state.get("success"):
            return f"Error: {state.get('error', 'Could not resolve editor state')}"
        logs = os.path.join(state["result"]["saved_dir"], "Logs")
        files = [os.path.join(logs, f) for f in os.listdir(logs)] if os.path.isdir(logs) else []
        files = [p for p in files if p.lower().endswith(".log")]
        if not files:
            return json.dumps({"logs_dir": logs, "latest_log": None}, indent=2)
        return await ue5.send_formatted("read_file_content", {"file_path": max(files, key=os.path.getmtime), "max_size": 160000})
