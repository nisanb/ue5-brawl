# Games by Hyper 2026.

"""Project Extended tools for UE5 MCP - cooking, redirectors, source control, platform, automation."""


def register_project_extended_tools(server, ue5):

    @server.tool()
    async def cook_project(platform: str = "Windows", build_config: str = "Development") -> str:
        """Cook the project for a target platform.
        Args:
            platform: Target platform: Windows, Linux, Android, IOS, Mac
            build_config: Configuration: Development, Shipping, Debug
        """
        return await ue5.send_formatted("cook_project", {"platform": platform, "build_config": build_config})

    @server.tool()
    async def fix_redirectors(path: str = "/Game") -> str:
        """Fix up redirectors in a content directory.
        Args:
            path: Content path to fix redirectors in (default: entire /Game)
        """
        return await ue5.send_formatted("fix_redirectors", {"path": path})

    @server.tool()
    async def source_control_operation(operation: str = "status", files: str = "") -> str:
        """Perform source control operations (status, checkout, checkin, revert, add, sync).
        Args:
            operation: Operation: status, checkout, checkin, revert, add, sync, diff
            files: Comma-separated list of file paths (optional, empty = all)
        """
        return await ue5.send_formatted("source_control_operation", {"operation": operation, "files": files})

    @server.tool()
    async def set_platform_settings(platform: str, setting_name: str, value: str) -> str:
        """Set platform-specific project settings (e.g. Android package name, texture format).
        Args:
            platform: Platform: Windows, Android, IOS, Linux, Mac
            setting_name: Setting name
            value: Setting value
        """
        return await ue5.send_formatted("set_platform_settings", {"platform": platform, "setting_name": setting_name, "value": value})

    @server.tool()
    async def run_automation_test(test_name: str = "", test_filter: str = "") -> str:
        """Run an automation test or test suite.
        Args:
            test_name: Specific test name to run (optional)
            test_filter: Filter string to match test names (optional)
        """
        return await ue5.send_formatted("run_automation_test", {"test_name": test_name, "test_filter": test_filter})
