# Games by Hyper 2026.

"""Runtime/editor state capture tools."""


def register_runtime_capture_tools(server, ue5):

    @server.tool()
    async def get_editor_state() -> str:
        """Capture current editor/project state, including project paths and active world."""
        return await ue5.send_formatted("get_editor_state", {})

    @server.tool()
    async def capture_pie_state() -> str:
        """Capture a lightweight snapshot of PIE/runtime world state."""
        return await ue5.send_formatted("capture_pie_state", {})
