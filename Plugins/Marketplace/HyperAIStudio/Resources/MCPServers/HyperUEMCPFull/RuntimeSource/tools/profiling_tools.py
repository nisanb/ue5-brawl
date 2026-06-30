# Games by Hyper 2026.

"""Runtime profiling and live coding tools for HyperAgent."""


def register_profiling_tools(server, ue5):

    @server.tool()
    async def profile_runtime(
        action: str,
        label: str = "",
        stat_name: str = "",
        channels: str = "",
        filename: str = ""
    ) -> str:
        """Profile runtime performance and capture stats from the running editor.

        Actions:
        - start_trace: Begin an Unreal Insights trace capture
        - stop_trace: Stop an active trace capture
        - bookmark: Insert a named bookmark in the trace timeline
        - stat: Toggle a stat group display (e.g. "FPS", "Unit", "GPU")
        - get_stats: Get current FPS, frame time, and memory usage

        Args:
            action: One of: start_trace, stop_trace, bookmark, stat, get_stats
            label: Label for bookmark
            stat_name: Stat name for the stat action (e.g. "FPS", "Unit")
            channels: Trace channels for start_trace (e.g. "cpu,frame,bookmark")
            filename: Optional trace filename for start_trace

        Returns:
            Profiling data or confirmation of the action.
        """
        params = {"operation": action}
        if label:
            params["label"] = label
        if stat_name:
            params["stat_name"] = stat_name
        if channels:
            params["channels"] = channels
        if filename:
            params["filename"] = filename

        return await ue5.send_formatted("profile_runtime", params)

    @server.tool()
    async def live_coding(action: str = "compile") -> str:
        """Trigger Live Coding compilation or check status.

        Uses UE5's Live Coding feature to hot-reload C++ changes without
        restarting the editor.

        Actions:
        - compile: Trigger a Live Coding compile (equivalent to Ctrl+Alt+F11)
        - status: Check if Live Coding is enabled and its current state

        Args:
            action: "compile" or "status"

        Returns:
            Compilation result or Live Coding status.
        """
        return await ue5.send_formatted("live_coding", {"action": action})
