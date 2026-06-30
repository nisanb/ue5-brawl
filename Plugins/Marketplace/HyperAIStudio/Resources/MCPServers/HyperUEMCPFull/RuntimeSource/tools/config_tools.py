# Games by Hyper 2026.

"""Project & Config tools for UE5 MCP."""


def register_config_tools(server, ue5):

    @server.tool()
    async def get_config_setting(
        filename: str,
        section: str,
        key: str
    ) -> str:
        """Read a setting from a UE config .ini file.

        Args:
            filename: Config filename (e.g. GGameIni, GEngineIni, or full path)
            section: INI section (e.g. /Script/Engine.RendererSettings)
            key: Key name to read
        """
        return await ue5.send_formatted("get_config_setting", {
            "filename": filename, "section": section, "key": key
        })

    @server.tool()
    async def set_config_setting(
        filename: str,
        section: str,
        key: str,
        value: str
    ) -> str:
        """Write a setting to a UE config .ini file.

        Args:
            filename: Config filename (e.g. GGameIni, GEngineIni, DefaultGame.ini, or full absolute path)
            section: INI section (e.g. /Script/Engine.RendererSettings)
            key: Key name to write
            value: Value to set
        """
        resolved = filename
        # C++ security check requires full absolute path within project directory.
        # Resolve common config aliases and bare filenames to full paths.
        if not (":" in filename or filename.startswith("/")):
            # Discover project directory from log path
            log_resp = await ue5.send_command("get_log", {"lines": 1})
            project_dir = None
            if log_resp.get("success"):
                result = log_resp.get("result", {})
                log_path = result.get("log_path", "") if isinstance(result, dict) else ""
                idx = log_path.find("/Saved/Logs/")
                if idx > 0:
                    project_dir = log_path[:idx]
            if project_dir:
                config_aliases = {
                    "GGameIni": "DefaultGame.ini",
                    "GEngineIni": "DefaultEngine.ini",
                    "GEditorIni": "DefaultEditor.ini",
                    "GInputIni": "DefaultInput.ini",
                    "GEditorPerProjectIni": "DefaultEditorPerProjectUserSettings.ini",
                    "GScalabilityIni": "DefaultScalability.ini",
                    "GHardwareIni": "DefaultHardware.ini",
                    "GRuntimeOptionsIni": "DefaultRuntimeOptions.ini",
                }
                actual_name = config_aliases.get(filename, filename)
                # Ensure .ini extension
                if not actual_name.lower().endswith(".ini"):
                    actual_name += ".ini"
                resolved = f"{project_dir}/Config/{actual_name}"
        return await ue5.send_formatted("set_config_setting", {
            "filename": resolved, "section": section, "key": key, "value": value
        })

    @server.tool()
    async def editor_notification(
        message: str,
        type: str = "info",
        duration: float = 3.0
    ) -> str:
        """Show a notification toast in the UE editor.

        Args:
            message: Notification text
            type: Notification type - info, success, fail, or pending
            duration: How long to show (seconds)
        """
        return await ue5.send_formatted("editor_notification", {
            "message": message, "type": type, "duration": duration
        })

    @server.tool()
    async def manage_plugins(
        action: str,
        plugin_name: str = ""
    ) -> str:
        """List, enable, or disable plugins.

        Args:
            action: Action to perform - list, enable, or disable
            plugin_name: Name of plugin (required for enable/disable)
        """
        params = {"action": action}
        if plugin_name:
            params["plugin_name"] = plugin_name
        return await ue5.send_formatted("manage_plugins", params)

    @server.tool()
    async def validate_asset_references(
        asset_path: str
    ) -> str:
        """Check an asset for broken references and dependencies.

        Args:
            asset_path: Content path to the asset (e.g. /Game/Maps/MyLevel)
        """
        return await ue5.send_formatted("validate_asset_references", {
            "asset_path": asset_path
        })
