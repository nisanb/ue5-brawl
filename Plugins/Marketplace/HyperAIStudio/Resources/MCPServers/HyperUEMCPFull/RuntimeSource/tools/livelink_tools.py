# Games by Hyper 2026.

"""LiveLink tools for UE5 MCP — real-time streaming data from external sources."""

import json


def register_livelink_tools(server, ue5):

    @server.tool()
    async def list_livelink_sources() -> str:
        """List all active LiveLink sources (motion capture, camera tracking, etc).

        Returns source GUIDs, types, and connection status.
        """
        result = await ue5.send_command("manage_livelink", {
            "operation": "list_sources"
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def list_livelink_subjects(
        include_disabled: bool = False,
        include_virtual: bool = False
    ) -> str:
        """List all LiveLink subjects (individual data streams).

        Args:
            include_disabled: Include disabled subjects in the list
            include_virtual: Include virtual subjects in the list
        """
        result = await ue5.send_command("manage_livelink", {
            "operation": "list_subjects",
            "include_disabled": include_disabled,
            "include_virtual": include_virtual
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def enable_livelink_subject(subject_name: str) -> str:
        """Enable a LiveLink subject to begin receiving data.

        Args:
            subject_name: Name of the LiveLink subject to enable
        """
        result = await ue5.send_command("manage_livelink", {
            "operation": "enable_subject",
            "subject_name": subject_name
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def disable_livelink_subject(subject_name: str) -> str:
        """Disable a LiveLink subject to stop receiving data.

        Args:
            subject_name: Name of the LiveLink subject to disable
        """
        result = await ue5.send_command("manage_livelink", {
            "operation": "disable_subject",
            "subject_name": subject_name
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def remove_livelink_source(source_id: str) -> str:
        """Remove a LiveLink source by its GUID.

        Args:
            source_id: GUID string of the LiveLink source to remove (from list_livelink_sources)
        """
        result = await ue5.send_command("manage_livelink", {
            "operation": "remove_source",
            "source_id": source_id
        })
        return json.dumps(result, indent=2)
