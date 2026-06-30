# Games by Hyper 2026.

"""QoL Extended tools for HyperAgent."""


def register_qol_extended_tools(server, ue5):

    @server.tool()
    async def search_assets(
        query: str,
        class_filter: str = "",
        path_filter: str = "/Game",
        max_results: int = 50
    ) -> str:
        """Search for assets by name with optional class and path filters.

        Args:
            query: Text to search for in asset names/paths
            class_filter: Optional class name filter (e.g. StaticMesh, Material)
            path_filter: Root path to search in (default /Game)
            max_results: Max results to return (default 50)
        """
        params = {"query": query, "path_filter": path_filter, "max_results": max_results}
        if class_filter:
            params["class_filter"] = class_filter
        return await ue5.send_formatted("search_assets", params)

    @server.tool()
    async def rename_asset(
        source_path: str,
        new_name: str
    ) -> str:
        """Rename an asset (creates a redirector at the old path).

        Args:
            source_path: Current content path of the asset
            new_name: New name for the asset
        """
        return await ue5.send_formatted("rename_asset", {
            "source_path": source_path, "new_name": new_name
        })

    @server.tool()
    async def duplicate_asset_copy(
        source_path: str,
        destination_path: str
    ) -> str:
        """Duplicate an asset to a new location.

        Args:
            source_path: Content path of asset to duplicate
            destination_path: Destination content path for the copy
        """
        return await ue5.send_formatted("duplicate_asset_copy", {
            "source_path": source_path, "destination_path": destination_path
        })

    @server.tool()
    async def get_selected_actors() -> str:
        """Get all currently selected actors in the editor viewport."""
        return await ue5.send_formatted("get_selected_actors", {})

    @server.tool()
    async def get_selected_content_browser_assets() -> str:
        """Get all assets currently selected in the Content Browser.

        Returns:
            JSON with array of selected assets, each with name, path, class,
            package, and parent_class (for blueprints).
        """
        return await ue5.send_formatted("get_selected_content_browser_assets", {})

    @server.tool()
    async def get_folder_contents(folder_path: str, recursive: bool = True) -> str:
        """List all assets inside a Content Browser folder.

        Args:
            folder_path: Content path to list (e.g., "/Game/Blueprints")
            recursive: Whether to include assets in subfolders (default: True)

        Returns:
            JSON with array of assets found, each with name, path, and class.
        """
        params = {"folder_path": folder_path, "recursive": recursive}
        return await ue5.send_formatted("get_folder_contents", params)

    @server.tool()
    async def get_actor_bounds(
        actor_name: str
    ) -> str:
        """Get the bounding box of an actor.

        Args:
            actor_name: Name/label of the actor
        """
        return await ue5.send_formatted("get_actor_bounds", {
            "actor_name": actor_name
        })
