# Games by Hyper 2026.

"""Editor preference and INI helper tools."""

import configparser
import json
import os


def register_editor_prefs_tools(server, ue5):

    async def _project_config_dir() -> str:
        state = await ue5.send_command("get_editor_state", {})
        if not state.get("success"):
            raise RuntimeError(state.get("error", "Could not resolve editor state"))
        return os.path.join(os.path.dirname(state["result"]["content_dir"].rstrip("/\\")), "Config")

    async def _ini_path(file_name: str) -> str:
        cfg = await _project_config_dir()
        safe = file_name if file_name.endswith(".ini") else f"{file_name}.ini"
        return os.path.join(cfg, safe)

    @server.tool()
    async def list_ini_sections(file_name: str = "DefaultEngine.ini") -> str:
        """List sections in a project INI file."""
        path = await _ini_path(file_name)
        parser = configparser.ConfigParser(strict=False)
        parser.optionxform = str
        parser.read(path, encoding="utf-8")
        return json.dumps({"file": path, "sections": parser.sections()}, indent=2)

    @server.tool()
    async def get_ini_value(file_name: str, section: str, key: str) -> str:
        """Read a value from a project INI file."""
        path = await _ini_path(file_name)
        parser = configparser.ConfigParser(strict=False)
        parser.optionxform = str
        parser.read(path, encoding="utf-8")
        value = parser.get(section, key, fallback=None)
        return json.dumps({"file": path, "section": section, "key": key, "value": value}, indent=2)

    @server.tool()
    async def set_ini_value(file_name: str, section: str, key: str, value: str) -> str:
        """Set a value in a project INI file."""
        path = await _ini_path(file_name)
        parser = configparser.ConfigParser(strict=False)
        parser.optionxform = str
        parser.read(path, encoding="utf-8")
        if not parser.has_section(section):
            parser.add_section(section)
        parser.set(section, key, value)
        with open(path, "w", encoding="utf-8") as f:
            parser.write(f)
        return json.dumps({"success": True, "file": path, "section": section, "key": key, "value": value}, indent=2)

    @server.tool()
    async def get_viewport_setting(name: str) -> str:
        """Read an editor viewport-related CVar by name."""
        return await ue5.send_formatted("get_cvar", {"name": name})

    @server.tool()
    async def set_viewport_setting(name: str, value: str) -> str:
        """Set an editor viewport-related CVar by name."""
        return await ue5.send_formatted("set_cvar", {"name": name, "value": value})

    @server.tool()
    async def get_editor_preference(config_file: str, section: str, key: str) -> str:
        """Alias for reading editor/project preference values from INI."""
        return await get_ini_value(config_file, section, key)

    @server.tool()
    async def set_editor_preference(config_file: str, section: str, key: str, value: str) -> str:
        """Alias for writing editor/project preference values to INI."""
        return await set_ini_value(config_file, section, key, value)
