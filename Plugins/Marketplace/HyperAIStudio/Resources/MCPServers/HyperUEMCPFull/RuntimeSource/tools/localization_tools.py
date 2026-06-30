# Games by Hyper 2026.

"""Localization helper tools."""

import json
import os


def register_localization_tools(server, ue5):

    async def _paths() -> dict:
        state = await ue5.send_command("get_editor_state", {})
        if not state.get("success"):
            raise RuntimeError(state.get("error", "Could not resolve editor state"))
        project_dir = os.path.dirname(state["result"]["content_dir"].rstrip("/\\"))
        return {
            "project_dir": project_dir,
            "content_dir": state["result"]["content_dir"],
            "localization_dir": os.path.join(state["result"]["content_dir"], "Localization"),
        }

    @server.tool()
    async def list_localization_targets() -> str:
        """List localization target folders under Content/Localization."""
        paths = await _paths()
        loc_dir = paths["localization_dir"]
        targets = sorted(os.listdir(loc_dir)) if os.path.isdir(loc_dir) else []
        return json.dumps({"localization_dir": loc_dir, "targets": targets}, indent=2)

    @server.tool()
    async def add_culture(target: str, culture: str) -> str:
        """Create a localization culture folder for a target."""
        paths = await _paths()
        folder = os.path.join(paths["localization_dir"], target, culture)
        os.makedirs(folder, exist_ok=True)
        return json.dumps({"success": True, "path": folder}, indent=2)

    @server.tool()
    async def find_missing_translations(target: str = "") -> str:
        """Find PO files with empty msgstr entries."""
        paths = await _paths()
        root = os.path.join(paths["localization_dir"], target) if target else paths["localization_dir"]
        missing = []
        for dirpath, _, filenames in (os.walk(root) if os.path.isdir(root) else []):
            for filename in filenames:
                if filename.endswith(".po"):
                    path = os.path.join(dirpath, filename)
                    text = open(path, "r", encoding="utf-8", errors="ignore").read()
                    if 'msgstr ""' in text:
                        missing.append(path)
        return json.dumps({"root": root, "files_with_empty_msgstr": missing}, indent=2)

    @server.tool()
    async def export_po_inventory(target: str = "") -> str:
        """List PO files for localization targets."""
        paths = await _paths()
        root = os.path.join(paths["localization_dir"], target) if target else paths["localization_dir"]
        files = []
        for dirpath, _, filenames in (os.walk(root) if os.path.isdir(root) else []):
            files.extend(os.path.join(dirpath, f) for f in filenames if f.endswith(".po"))
        return json.dumps({"root": root, "po_files": files}, indent=2)

    @server.tool()
    async def gather_text() -> str:
        """Run Unreal's text gather commandlet command if available."""
        return await ue5.send_formatted("execute_console_command", {"command": "GatherText"})
