# Games by Hyper 2026.

"""Audio Extended tools for UE5 MCP - SoundCue, MetaSound, SoundClass, dialogue."""

import json


def register_audio_extended_tools(server, ue5):

    @server.tool()
    async def create_sound_cue(asset_path: str, cue_name: str) -> str:
        """Create a Sound Cue asset.

        Args:
            asset_path: Directory path (e.g. /Game/Audio)
            cue_name: Name of the Sound Cue
        """
        return await ue5.send_formatted("create_sound_cue", {"asset_path": asset_path, "asset_name": cue_name})

    @server.tool()
    async def create_meta_sound(asset_path: str, meta_sound_name: str) -> str:
        """Create a MetaSound source asset.

        NOTE: Requires the MetaSound plugin to be enabled in the project.

        Args:
            asset_path: Directory path (e.g. /Game/Audio)
            meta_sound_name: Name of the MetaSound
        """
        # C++ command 'create_meta_sound' is not registered in the plugin.
        # Workaround: create via UE5 Python API using AssetTools + MetaSoundSourceFactory.
        safe_path = asset_path.replace("'", "")
        safe_name = meta_sound_name.replace("'", "")
        py_cmd = (
            f"py import unreal; "
            f"tools = unreal.AssetToolsHelpers.get_asset_tools(); "
            f"factory = unreal.MetaSoundSourceFactory(); "
            f"asset = tools.create_asset('{safe_name}', '{safe_path}', None, factory); "
            f"print('METASOUND_OK' if asset else 'METASOUND_FAIL')"
        )
        await ue5.send_command("execute_console_command", {"command": py_cmd})

        # Verify the asset was created
        full_path = f"{safe_path}/{safe_name}"
        verify = await ue5.send_command("get_asset_info", {"asset_path": full_path})
        if verify.get("success"):
            return f"MetaSound source '{safe_name}' created at {full_path}"
        return f"Error: Failed to create MetaSound '{safe_name}' at {safe_path}. Ensure the MetaSound plugin is enabled."

    @server.tool()
    async def set_sound_class(actor_name: str, sound_class_path: str) -> str:
        """Set the SoundClass on an audio component or sound asset.
        Args:
            actor_name: Name of the actor with audio component
            sound_class_path: Content path to the Sound Class
        """
        return await ue5.send_formatted("set_sound_class", {"actor_name": actor_name, "sound_class_path": sound_class_path})

    @server.tool()
    async def set_sound_concurrency(actor_name: str, concurrency_path: str) -> str:
        """Set a Sound Concurrency policy on an audio component.
        Args:
            actor_name: Name of the actor with audio component
            concurrency_path: Content path to the Sound Concurrency asset
        """
        return await ue5.send_formatted("set_sound_concurrency", {"actor_name": actor_name, "concurrency_path": concurrency_path})

    @server.tool()
    async def setup_dialogue(
        asset_path: str = "",
        asset_name: str = "",
        type: str = "voice",
        dialogue_wave_path: str = "",
    ) -> str:
        """Create a Dialogue Voice or Dialogue Wave asset.

        Older callers may still pass dialogue_wave_path; when that looks like
        /Game/Folder/Asset.Asset, HyperAgent treats it as a request to create
        that Dialogue Wave asset in /Game/Folder.

        Args:
            asset_path: Content folder path where the asset should be created
            asset_name: Asset name to create
            type: "voice" or "wave"
            dialogue_wave_path: Deprecated compatibility path for older callers
        """
        target_path = asset_path
        target_name = asset_name
        target_type = type

        if not target_path and dialogue_wave_path:
            compat_path = dialogue_wave_path.split(".", 1)[0]
            if type == "voice":
                target_type = "wave"
            if "/" in compat_path:
                target_path, target_name = compat_path.rsplit("/", 1)
            else:
                target_path = "/Game"
                target_name = compat_path

        params = {
            "asset_path": target_path,
            "asset_name": target_name or ("NewDialogueWave" if target_type == "wave" else "NewDialogueVoice"),
            "type": target_type or "voice",
            "dialogue_wave_path": dialogue_wave_path,
        }
        return await ue5.send_formatted("setup_dialogue", params)
