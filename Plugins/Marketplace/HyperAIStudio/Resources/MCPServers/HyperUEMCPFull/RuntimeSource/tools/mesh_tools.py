# Games by Hyper 2026.

"""Static Mesh extended tools for HyperAgent."""


def register_mesh_tools(server, ue5):

    @server.tool()
    async def set_static_mesh(
        actor_name: str,
        mesh_path: str
    ) -> str:
        """Assign a static mesh to an actor's StaticMeshComponent.

        Args:
            actor_name: Name/label of the actor
            mesh_path: Content path to the static mesh asset
        """
        return await ue5.send_formatted("set_static_mesh", {
            "actor_name": actor_name, "mesh_path": mesh_path
        })

    @server.tool()
    async def set_nanite_enabled(
        mesh_path: str,
        enabled: bool = True
    ) -> str:
        """Enable or disable Nanite on a static mesh asset.

        Args:
            mesh_path: Content path to the static mesh
            enabled: True to enable Nanite, False to disable
        """
        return await ue5.send_formatted("set_nanite_enabled", {
            "mesh_path": mesh_path, "enabled": enabled
        })

    @server.tool()
    async def get_static_mesh_info(
        mesh_path: str
    ) -> str:
        """Get detailed info about a static mesh (vertices, triangles, LODs, materials, Nanite, collision).

        Args:
            mesh_path: Content path to the static mesh
        """
        return await ue5.send_formatted("get_static_mesh_info", {
            "mesh_path": mesh_path
        })

    @server.tool()
    async def set_collision_complexity(
        mesh_path: str,
        complexity: str = "default"
    ) -> str:
        """Set the collision complexity on a static mesh.

        Args:
            mesh_path: Content path to the static mesh
            complexity: One of: default, simple_as_complex, complex_as_simple, simple_and_complex
        """
        return await ue5.send_formatted("set_collision_complexity", {
            "mesh_path": mesh_path, "complexity": complexity
        })

    @server.tool()
    async def set_lod_screen_sizes(
        mesh_path: str,
        screen_sizes: list[float] = []
    ) -> str:
        """Set LOD screen sizes on a static mesh.

        Args:
            mesh_path: Content path to the static mesh
            screen_sizes: List of screen size thresholds per LOD (e.g. [1.0, 0.5, 0.25])
        """
        return await ue5.send_formatted("set_lod_screen_sizes", {
            "mesh_path": mesh_path, "screen_sizes": screen_sizes
        })
