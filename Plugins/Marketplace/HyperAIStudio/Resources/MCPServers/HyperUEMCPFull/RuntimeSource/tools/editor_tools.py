# Games by Hyper 2026.

"""
Editor control tools for UE5 MCP.
Handles viewport camera, screenshots, console commands, level info.
"""

import json
import io
from mcp.server.fastmcp import FastMCP, Image
from hyper_connection import HyperConnection

# Max image bytes to send via MCP (768KB keeps us well under chunk limits)
_MAX_IMAGE_BYTES = 768 * 1024


def register_editor_tools(server: FastMCP, ue5: HyperConnection):
    """Register all editor-related MCP tools."""

    @server.tool()
    async def get_viewport_camera() -> str:
        """Get the current editor viewport camera position and rotation.
        
        Returns:
            JSON with camera location (x,y,z) and rotation (pitch,yaw,roll).
        """
        response = await ue5.send_command("get_viewport_camera")
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def set_viewport_camera(
        location_x: float | None = None,
        location_y: float | None = None,
        location_z: float | None = None,
        rotation_pitch: float | None = None,
        rotation_yaw: float | None = None,
        rotation_roll: float | None = None,
    ) -> str:
        """Set the editor viewport camera position and/or rotation.
        
        Only provided values are changed; omitted values keep their current values.
        
        Args:
            location_x: Camera X position.
            location_y: Camera Y position.
            location_z: Camera Z position.
            rotation_pitch: Camera pitch in degrees.
            rotation_yaw: Camera yaw in degrees.
            rotation_roll: Camera roll in degrees.
        
        Returns:
            Confirmation message or error.
        """
        params = {}
        for key, val in [
            ("location_x", location_x), ("location_y", location_y), ("location_z", location_z),
            ("rotation_pitch", rotation_pitch), ("rotation_yaw", rotation_yaw), ("rotation_roll", rotation_roll),
        ]:
            if val is not None:
                params[key] = val

        response = await ue5.send_command("set_viewport_camera", params)
        if response.get("success"):
            return "Viewport camera updated"
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def focus_actor(actor_name: str) -> str:
        """Focus the editor viewport camera on a specific actor.
        
        Args:
            actor_name: The name or label of the actor to focus on.
        
        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("focus_actor", {"actor_name": actor_name})
        if response.get("success"):
            return f"Focused on actor: {actor_name}"
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def take_screenshot(filename: str = "", include_base64: bool = True) -> list:
        """Take a screenshot of the current editor viewport.
        
        Args:
            filename: Optional filename for the screenshot. Saved to project's Saved/Screenshots/.
                     Defaults to 'mcp_screenshot.png'.
            include_base64: If True (default), includes the screenshot image data so you can
                           visually analyze the viewport contents.
        
        Returns:
            Screenshot metadata (filepath, width, height) and optionally the actual image.
        """
        params = {}
        if filename:
            params["filename"] = filename
        params["include_base64"] = include_base64

        response = await ue5.send_command("take_screenshot", params)
        if not response.get("success"):
            return f"Error: {response.get('error', 'Unknown error')}"

        result = response.get("result", {})
        metadata = {
            "filepath": result.get("filepath", ""),
            "width": result.get("width", 0),
            "height": result.get("height", 0),
        }
        parts = [json.dumps(metadata, indent=2)]

        base64_png = result.get("base64_png")
        if base64_png:
            import base64
            raw_data = base64.b64decode(base64_png)
            if len(raw_data) > _MAX_IMAGE_BYTES:
                try:
                    from PIL import Image as PILImage
                    img = PILImage.open(io.BytesIO(raw_data))
                    # Scale down to fit within size budget
                    scale = (_MAX_IMAGE_BYTES / len(raw_data)) ** 0.5
                    new_size = (max(1, int(img.width * scale)), max(1, int(img.height * scale)))
                    img = img.resize(new_size, PILImage.LANCZOS)
                    buf = io.BytesIO()
                    img.save(buf, format="PNG", optimize=True)
                    raw_data = buf.getvalue()
                    metadata["note"] = f"Image resized to {new_size[0]}x{new_size[1]} to fit MCP limits"
                    parts[0] = json.dumps(metadata, indent=2)
                except ImportError:
                    # No PIL available — return just metadata without image
                    metadata["note"] = "Image too large for MCP transport and Pillow not installed for resizing"
                    return json.dumps(metadata, indent=2)
            parts.append(Image(data=raw_data, format="png"))

        return parts

    @server.tool()
    async def take_editor_screenshot(asset_path: str = "", filename: str = "", include_base64: bool = True) -> list:
        """Take a screenshot of an editor window (Widget Blueprint designer, Material editor, BP editor, etc).
        
        If asset_path is provided, that asset's editor will be opened first and its window captured.
        Otherwise captures the currently focused editor window.
        
        Args:
            asset_path: Optional asset path (e.g. /Game/UI/WBP_MainMenu) to open and capture.
            filename: Optional filename. Saved to project's Saved/Screenshots/.
            include_base64: If True (default), includes image data so you can analyze it visually.
        
        Returns:
            Screenshot metadata and optionally the actual image of the editor window.
        """
        params = {}
        if asset_path:
            params["asset_path"] = asset_path
        if filename:
            params["filename"] = filename
        params["include_base64"] = include_base64

        response = await ue5.send_command("take_editor_screenshot", params)
        if not response.get("success"):
            return f"Error: {response.get('error', 'Unknown error')}"

        result = response.get("result", {})
        metadata = {
            "filepath": result.get("filepath", ""),
            "width": result.get("width", 0),
            "height": result.get("height", 0),
        }
        parts = [json.dumps(metadata, indent=2)]

        base64_png = result.get("base64_png")
        if base64_png:
            import base64
            raw_data = base64.b64decode(base64_png)
            if len(raw_data) > _MAX_IMAGE_BYTES:
                try:
                    from PIL import Image as PILImage
                    img = PILImage.open(io.BytesIO(raw_data))
                    scale = (_MAX_IMAGE_BYTES / len(raw_data)) ** 0.5
                    new_size = (max(1, int(img.width * scale)), max(1, int(img.height * scale)))
                    img = img.resize(new_size, PILImage.LANCZOS)
                    buf = io.BytesIO()
                    img.save(buf, format="PNG", optimize=True)
                    raw_data = buf.getvalue()
                    metadata["note"] = f"Image resized to {new_size[0]}x{new_size[1]} to fit MCP limits"
                    parts[0] = json.dumps(metadata, indent=2)
                except ImportError:
                    metadata["note"] = "Image too large for MCP transport and Pillow not installed for resizing"
                    return json.dumps(metadata, indent=2)
            parts.append(Image(data=raw_data, format="png"))

        return parts

    @server.tool()
    async def execute_console_command(command: str) -> str:
        """Execute a console command in the UE5 editor.
        
        Use this for any UE5 console command (e.g. "stat fps", "showflag.Collision 1").
        
        Args:
            command: The console command to execute.
        
        Returns:
            Confirmation message or error.
        """
        response = await ue5.send_command("execute_console_command", {"command": command})
        if response.get("success"):
            return f"Executed: {command}"
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def get_level_info() -> str:
        """Get information about the current level and project.
        
        Returns:
            JSON with level name, path, actor count, project name, and engine version.
        """
        response = await ue5.send_command("get_level_info")
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def list_editor_subsystems() -> str:
        """List available Unreal editor subsystems.

        Use this when you need to discover editor-side services before using
        reflection/config tools or debugging environment-specific behavior.

        Returns:
            JSON with subsystem class names, module paths, and superclass names.
        """
        response = await ue5.send_command("list_editor_subsystems")
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def list_world_subsystems() -> str:
        """List available Unreal world subsystems.

        Use this to understand runtime/world services available in the current
        project before making gameplay, AI, world partition, or networking changes.

        Returns:
            JSON with subsystem class names, module paths, and superclass names.
        """
        response = await ue5.send_command("list_world_subsystems")
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"

    @server.tool()
    async def get_attention_context() -> str:
        """Get the editor's current attention context.

        Use this before acting when the user says "this asset", "the selected actor",
        or otherwise omits a path. Returns selected Content Browser assets, selected
        level actors, selected folders, and a best-effort primary target.

        Returns:
            JSON with primary target and selected assets/actors/folders.
        """
        response = await ue5.send_command("get_attention_context")
        if response.get("success"):
            return json.dumps(response.get("result", {}), indent=2)
        return f"Error: {response.get('error', 'Unknown error')}"
