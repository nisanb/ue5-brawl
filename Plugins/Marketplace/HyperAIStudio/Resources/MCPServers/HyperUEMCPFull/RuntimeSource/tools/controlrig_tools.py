# Games by Hyper 2026.

"""Control Rig editing tools for HyperAgent."""


def register_controlrig_tools(server, ue5):

    @server.tool()
    async def edit_control_rig(
        asset_path: str,
        operation: str,
        control_name: str = "",
        value_type: str = "transform",
        value: float = 0.0,
        x: float = 0.0,
        y: float = 0.0,
        z: float = 0.0,
        rx: float = 0.0,
        ry: float = 0.0,
        rz: float = 0.0,
        select: bool = True
    ) -> str:
        """Edit Control Rig assets - inspect and manipulate rig controls.

        Operations:
        - get_info: List all controls with positions
        - set_control_value: Set a control's value (float, vector, or transform)
        - get_control_value: Get a control's current global transform
        - select_control: Select/deselect a control
        - get_selection: Get currently selected controls

        Args:
            asset_path: Path to Control Rig asset
            operation: Operation to perform
            control_name: Name of the control to manipulate
            value_type: Type of value: "float", "vector", or "transform"
            value: Float value (for value_type="float")
            x: X position
            y: Y position
            z: Z position
            rx: Rotation pitch (for transform)
            ry: Rotation yaw (for transform)
            rz: Rotation roll (for transform)
            select: Select or deselect (for select_control)
        """
        params = {"asset_path": asset_path, "operation": operation}
        if control_name: params["control_name"] = control_name
        if operation == "set_control_value":
            params["value_type"] = value_type
            if value_type == "float":
                params["value"] = value
            else:
                params["x"] = x
                params["y"] = y
                params["z"] = z
                if value_type == "transform":
                    params["rx"] = rx
                    params["ry"] = ry
                    params["rz"] = rz
        if operation == "select_control": params["select"] = select
        return await ue5.send_formatted("edit_control_rig", params)
