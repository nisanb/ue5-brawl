# Games by Hyper 2026.

"""Blueprint graph layout tools for HyperAgent."""

import json


def register_graph_layout_tools(server, ue5):

    @server.tool()
    async def move_blueprint_nodes(
        blueprint_path: str,
        node_name: str = "",
        node_id: str = "",
        x: int = 0,
        y: int = 0,
        nodes: str = "",
        graph: str = ""
    ) -> str:
        """Move blueprint node(s) to absolute positions on the graph canvas.

        Can move a single node or multiple nodes in batch.

        Args:
            blueprint_path: Asset path of the blueprint (e.g. "/Game/BP_MyActor")
            node_name: Name of a single node to move
            node_id: GUID of a single node to move. Prefer this over node_name when available.
            x: X position for single node
            y: Y position for single node
            nodes: JSON array for batch moves, e.g. [{"node_id":"...","x":100,"y":200}, {"name":"NodeName","x":450,"y":200}]
            graph: Graph name (default: EventGraph)

        Returns:
            Confirmation of node positions updated.
        """
        params = {"blueprint_path": blueprint_path}
        if node_id:
            params["node_id"] = node_id
            params["x"] = x
            params["y"] = y
        if node_name:
            params["node_name"] = node_name
            params["x"] = x
            params["y"] = y
        if nodes:
            try:
                params["nodes"] = json.loads(nodes) if isinstance(nodes, str) else nodes
            except json.JSONDecodeError:
                return f"Error: Invalid JSON for nodes: {nodes}"
        if graph:
            params["graph"] = graph
            params["graph_name"] = graph

        return await ue5.send_formatted("move_blueprint_nodes", params)

    @server.tool()
    async def align_blueprint_nodes(
        blueprint_path: str,
        node_names: str,
        alignment: str = "horizontal",
        spacing: int = 0,
        graph: str = ""
    ) -> str:
        """Align selected blueprint nodes on the graph canvas.

        Args:
            blueprint_path: Asset path of the blueprint (e.g. "/Game/BP_MyActor")
            node_names: JSON array of node names or GUIDs to align, e.g. ["Node1", "A0B1..."].
            alignment: Alignment mode. One of: "horizontal", "vertical", "left", "right",
                       "top", "bottom"
            spacing: Optional uniform spacing between nodes (only for horizontal/vertical)
            graph: Graph name (default: EventGraph)

        Returns:
            Resulting positions of all aligned nodes.
        """
        try:
            parsed_names = json.loads(node_names) if isinstance(node_names, str) else node_names
        except json.JSONDecodeError:
            return f"Error: Invalid JSON for node_names: {node_names}"
        params = {
            "blueprint_path": blueprint_path,
            "node_names": parsed_names,
            "alignment": alignment
        }
        if spacing is not None and spacing != 0:
            params["spacing"] = spacing
        if graph:
            params["graph"] = graph
            params["graph_name"] = graph

        return await ue5.send_formatted("align_blueprint_nodes", params)

    @server.tool()
    async def split_blueprint_pin(
        blueprint_path: str,
        pin_name: str,
        node_name: str = "",
        node_id: str = "",
    ) -> str:
        """Split a struct pin on a blueprint node into its individual sub-pins.

        For example, splitting a Vector pin creates X, Y, Z sub-pins.

        Args:
            blueprint_path: Asset path of the blueprint (e.g. "/Game/BP_MyActor")
            node_name: Name of the node containing the pin
            pin_name: Name of the pin to split (e.g. "ReturnValue", "Target")
            node_id: Optional node GUID. Prefer this over node_name when available.

        Returns:
            List of sub-pins created by the split operation.
        """
        params = {
            "blueprint_path": blueprint_path,
            "node_name": node_name,
            "pin_name": pin_name
        }
        if node_id:
            params["node_id"] = node_id
        return await ue5.send_formatted("split_blueprint_pin", params)

    @server.tool()
    async def recombine_blueprint_pin(
        blueprint_path: str,
        pin_name: str,
        node_name: str = "",
        node_id: str = "",
    ) -> str:
        """Recombine a previously split pin back into a single struct pin.

        Reverses the effect of split_blueprint_pin.

        Args:
            blueprint_path: Asset path of the blueprint (e.g. "/Game/BP_MyActor")
            node_name: Name of the node containing the split pin
            pin_name: Name of the original pin that was split
            node_id: Optional node GUID. Prefer this over node_name when available.

        Returns:
            Confirmation that the pin was recombined.
        """
        params = {
            "blueprint_path": blueprint_path,
            "node_name": node_name,
            "pin_name": pin_name
        }
        if node_id:
            params["node_id"] = node_id
        return await ue5.send_formatted("recombine_blueprint_pin", params)
