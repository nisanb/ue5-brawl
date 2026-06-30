# Games by Hyper 2026.

"""File system access tools for HyperAgent."""

import json


def register_file_system_tools(server, ue5):

    @server.tool()
    async def read_file_content(
        path: str,
        start_line: int = 0,
        end_line: int = 0,
        max_size: int = 0
    ) -> str:
        """Read a file from the project directory.

        Reads text files from the UE5 project folder (source, config, etc.).
        Large files can be read in chunks using start_line/end_line.

        Args:
            path: Path to the file. Can be project-relative (e.g. "Source/MyGame/MyActor.h")
                  or absolute.
            start_line: First line to read (1-based, 0 = from beginning)
            end_line: Last line to read (1-based, 0 = to end)
            max_size: Maximum bytes to read (0 = default limit, typically 1MB)

        Returns:
            File content as text with line numbers, total line count, and file size.
        """
        params = {"path": path}
        if start_line > 0:
            params["start_line"] = start_line
        if end_line > 0:
            params["end_line"] = end_line
        if max_size > 0:
            params["max_size"] = max_size

        result = await ue5.send_command("read_file_content", params)
        return json.dumps(result, indent=2)
