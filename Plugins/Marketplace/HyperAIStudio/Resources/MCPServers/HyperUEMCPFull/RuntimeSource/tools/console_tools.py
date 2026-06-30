# Games by Hyper 2026.

"""Console command and CVar discovery tools."""


def register_console_tools(server, ue5):

    @server.tool()
    async def list_cvars(prefix: str = "", limit: int = 100) -> str:
        """List Unreal console variables by optional prefix."""
        return await ue5.send_formatted("list_cvars", {"prefix": prefix, "limit": limit})

    @server.tool()
    async def get_cvar(name: str) -> str:
        """Read one Unreal console variable."""
        return await ue5.send_formatted("get_cvar", {"name": name})

    @server.tool()
    async def set_cvar(name: str, value: str) -> str:
        """Set one Unreal console variable."""
        return await ue5.send_formatted("set_cvar", {"name": name, "value": value})

    @server.tool()
    async def list_registered_commands(prefix: str = "", limit: int = 100) -> str:
        """List Unreal console commands by optional prefix."""
        return await ue5.send_formatted("list_console_commands", {"prefix": prefix, "limit": limit})
