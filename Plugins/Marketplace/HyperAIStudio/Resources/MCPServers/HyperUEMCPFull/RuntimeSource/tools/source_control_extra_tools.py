# Games by Hyper 2026.

"""Named source-control convenience tools."""


def register_source_control_extra_tools(server, ue5):

    async def _sc(operation: str, files: str = "") -> str:
        return await ue5.send_formatted("source_control_operation", {"operation": operation, "files": files})

    @server.tool()
    async def source_control_status(files: str = "") -> str:
        """Get source-control status."""
        return await _sc("status", files)

    @server.tool()
    async def checkout_file(files: str) -> str:
        """Check out one or more files through Unreal source control."""
        return await _sc("checkout", files)

    @server.tool()
    async def checkin_files(files: str = "") -> str:
        """Check in files through Unreal source control."""
        return await _sc("checkin", files)

    @server.tool()
    async def revert_files(files: str) -> str:
        """Revert one or more files through Unreal source control."""
        return await _sc("revert", files)

    @server.tool()
    async def sync_source_control(files: str = "") -> str:
        """Sync/update source-controlled files."""
        return await _sc("sync", files)

    @server.tool()
    async def diff_source_control_file(files: str) -> str:
        """Diff one or more files through Unreal source control."""
        return await _sc("diff", files)
