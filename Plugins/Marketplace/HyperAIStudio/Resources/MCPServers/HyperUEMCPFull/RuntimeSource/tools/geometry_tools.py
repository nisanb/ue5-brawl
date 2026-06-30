# Games by Hyper 2026.

"""GeometryScript tools for UE5 MCP — procedural mesh operations on static meshes."""

import json


def register_geometry_tools(server, ue5):

    @server.tool()
    async def get_mesh_info(asset_path: str) -> str:
        """Get detailed mesh information for a static mesh asset.

        Returns vertex count, triangle count, bounding box, volume, surface area,
        center of mass, whether mesh is closed, open border loops, and connected components.

        Args:
            asset_path: Full asset path to the StaticMesh (e.g. '/Game/Meshes/SM_Rock')
        """
        result = await ue5.send_command("edit_geometry", {
            "operation": "get_mesh_info",
            "asset_path": asset_path
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def simplify_mesh(
        asset_path: str,
        target_triangle_count: int = 1000
    ) -> str:
        """Simplify a static mesh to a target triangle count.

        Uses attribute-aware simplification that preserves UV seams and normals.
        Modifies the mesh asset in place.

        Args:
            asset_path: Full asset path to the StaticMesh
            target_triangle_count: Target number of triangles after simplification
        """
        result = await ue5.send_command("edit_geometry", {
            "operation": "simplify",
            "asset_path": asset_path,
            "target_triangle_count": target_triangle_count
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def mesh_boolean(
        asset_path: str,
        tool_asset_path: str,
        boolean_type: str = "union"
    ) -> str:
        """Apply a boolean operation between two static meshes.

        The result is stored in the target mesh (asset_path). The tool mesh is not modified.

        Args:
            asset_path: Full asset path to the target StaticMesh (receives the result)
            tool_asset_path: Full asset path to the tool StaticMesh
            boolean_type: Boolean operation — 'union', 'intersect', or 'subtract'
        """
        result = await ue5.send_command("edit_geometry", {
            "operation": "boolean",
            "asset_path": asset_path,
            "tool_asset_path": tool_asset_path,
            "boolean_type": boolean_type
        })
        return json.dumps(result, indent=2)

    @server.tool()
    async def repair_mesh(
        asset_path: str,
        weld: bool = True,
        fill_holes: bool = True,
        resolve_t_junctions: bool = True
    ) -> str:
        """Repair a static mesh by welding edges, filling holes, and resolving T-junctions.

        Modifies the mesh asset in place with the selected repair operations.

        Args:
            asset_path: Full asset path to the StaticMesh
            weld: Weld open boundary edges together
            fill_holes: Fill open boundary loops (holes in geometry)
            resolve_t_junctions: Resolve T-junctions by adding vertices and welding
        """
        result = await ue5.send_command("edit_geometry", {
            "operation": "repair",
            "asset_path": asset_path,
            "weld": weld,
            "fill_holes": fill_holes,
            "resolve_t_junctions": resolve_t_junctions
        })
        return json.dumps(result, indent=2)
