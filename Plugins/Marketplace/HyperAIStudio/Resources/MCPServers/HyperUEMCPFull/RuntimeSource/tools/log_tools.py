# Games by Hyper 2026.

"""
Log reading tools for UE5 MCP.
Reads UE5 editor log output for debugging and monitoring.
"""

import json
from mcp.server.fastmcp import FastMCP
from hyper_connection import HyperConnection


def register_log_tools(server: FastMCP, ue5: HyperConnection):
    """Register log-related MCP tools."""

    @server.tool()
    async def get_log(
        line_count: int = 50,
        category: str = "",
        filter: str = "",
    ) -> str:
        """Read recent lines from the UE5 editor log.

        Reads the project log file and returns the most recent lines,
        optionally filtered by log category or text.

        Args:
            line_count: Number of recent lines to return (default: 50, max: 500).
            category: Filter by log category (e.g. "Error", "Warning", "LogBlueprint", "LogPlayerController").
            filter: Filter by text content — only lines containing this string are returned.

        Returns:
            JSON with log lines, total line count, and log file path.
        """
        params = {"line_count": line_count}
        if category:
            params["category"] = category
        if filter:
            params["filter"] = filter

        response = await ue5.send_command("get_log", params)
        if response.get("success"):
            result = response.get("result", {})
            return json.dumps(result, indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"
