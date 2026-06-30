# Games by Hyper 2026.

"""Actor extended tools for HyperAgent."""


def register_actor_extended_tools(server, ue5):

    @server.tool()
    async def group_actors(actor_names: str, group_name: str = "NewGroup", action: str = "group") -> str:
        """Group or ungroup actors. action: 'group' or 'ungroup'.
        Args:
            actor_names: Comma-separated actor names
            group_name: Name for the group
            action: 'group' or 'ungroup'
        """
        names = [n.strip() for n in actor_names.split(",")]
        return await ue5.send_formatted("group_actors", {"actor_names": names, "group_name": group_name, "action": action})

    @server.tool()
    async def set_actor_layer(actor_name: str, layer_name: str) -> str:
        """Assign an actor to a specific editor layer.
        Args:
            actor_name: Name of the actor
            layer_name: Layer name to assign
        """
        return await ue5.send_formatted("set_actor_layer", {"actor_name": actor_name, "layer_name": layer_name})

    @server.tool()
    async def lock_unlock_actor(actor_name: str, lock: bool = True) -> str:
        """Lock or unlock an actor in the editor to prevent accidental edits.
        Args:
            actor_name: Name of the actor
            lock: True to lock, False to unlock
        """
        return await ue5.send_formatted("lock_unlock_actor", {"actor_name": actor_name, "lock": lock})
