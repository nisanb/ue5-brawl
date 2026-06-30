# Games by Hyper 2026.

"""Extended Control Rig tools - variable management and node operations."""

from typing import Optional


def register_controlrig_extended_tools(server, ue5):

    @server.tool()
    async def edit_control_rig_variables(
        asset_path: str,
        operation: str,
        variable_name: Optional[str] = None,
        variable_type: Optional[str] = None
    ) -> str:
        """Manage variables in a Control Rig blueprint.

        Operations:
        - list: List all variables in the Control Rig
        - add: Add a new variable
        - remove: Remove a variable

        Args:
            asset_path: Path to the Control Rig asset
            operation: list, add, or remove
            variable_name: Name of variable (for add/remove)
            variable_type: UE type string e.g. 'float', 'FVector', 'bool' (for add)
        """
        params = {"asset_path": asset_path, "operation": operation}
        if variable_name:
            params["variable_name"] = variable_name
        if variable_type:
            params["variable_type"] = variable_type
        return await ue5.send_formatted("edit_control_rig_variables", params)

    @server.tool()
    async def add_control_rig_node(
        asset_path: str,
        node_type: str,
        bone_name: Optional[str] = None,
        comment: Optional[str] = None,
        pos_x: float = 0,
        pos_y: float = 0
    ) -> str:
        """Add nodes to a Control Rig graph.

        Node types:
        - get_transform: Add a GetTransform node for a bone
        - set_transform: Add a SetTransform node for a bone
        - comment: Add a comment node
        - get_info: List all nodes in the graph

        Args:
            asset_path: Path to the Control Rig asset
            node_type: Type of node to add
            bone_name: Bone name (for get_transform/set_transform)
            comment: Comment text (for comment nodes)
            pos_x: X position in graph
            pos_y: Y position in graph
        """
        params = {"asset_path": asset_path, "node_type": node_type, "pos_x": pos_x, "pos_y": pos_y}
        if bone_name:
            params["bone_name"] = bone_name
        if comment:
            params["comment"] = comment
        return await ue5.send_formatted("add_control_rig_node", params)
