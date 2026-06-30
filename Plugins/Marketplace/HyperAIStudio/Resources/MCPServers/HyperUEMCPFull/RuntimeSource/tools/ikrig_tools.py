# Games by Hyper 2026.

"""IK Rig, IK Retargeter, and Batch Retarget tools for UE5 MCP."""


def register_ikrig_tools(server, ue5):

    @server.tool()
    async def edit_ikrig(
        asset_path: str,
        operation: str,
        skeletal_mesh: str = "",
        solver_type: str = "",
        solver_index: int = -1,
        goal_name: str = "",
        bone_name: str = "",
        chain_name: str = "",
        start_bone: str = "",
        end_bone: str = "",
        root_bone: str = "",
        enabled: bool = True
    ) -> str:
        """Edit IK Rig assets - manage solvers, goals, retarget chains.

        Operations:
        - create: Create new IKRig (requires skeletal_mesh)
        - set_mesh: Set skeletal mesh on existing IKRig
        - add_solver: Add a solver (solver_type e.g. "LimbIK", "FullBodyIK")
        - remove_solver: Remove solver by index
        - add_goal: Add IK goal on a bone
        - remove_goal: Remove a goal by name
        - connect_goal_to_solver: Connect a goal to a solver
        - add_retarget_chain: Add a retarget chain (start_bone to end_bone)
        - remove_retarget_chain: Remove a retarget chain
        - set_retarget_root: Set the retarget root bone
        - set_solver_enabled: Enable/disable a solver
        - get_info: Get full IKRig info (mesh, solvers, goals, chains)

        Args:
            asset_path: Path to IKRig asset (e.g. "/Game/IK/MyRig")
            operation: Operation to perform
            skeletal_mesh: Path to skeletal mesh (for create/set_mesh)
            solver_type: Type name of solver to add
            solver_index: Index of solver for operations
            goal_name: Name of the IK goal
            bone_name: Bone to attach goal to
            chain_name: Retarget chain name
            start_bone: Chain start bone
            end_bone: Chain end bone
            root_bone: Retarget root bone name
            enabled: Enabled state for set_solver_enabled
        """
        params = {"asset_path": asset_path, "operation": operation}
        if skeletal_mesh: params["skeletal_mesh"] = skeletal_mesh
        if solver_type: params["solver_type"] = solver_type
        if solver_index >= 0: params["solver_index"] = solver_index
        if goal_name: params["goal_name"] = goal_name
        if bone_name: params["bone_name"] = bone_name
        if chain_name: params["chain_name"] = chain_name
        if start_bone: params["start_bone"] = start_bone
        if end_bone: params["end_bone"] = end_bone
        if root_bone: params["root_bone"] = root_bone
        if operation == "set_solver_enabled": params["enabled"] = enabled
        return await ue5.send_formatted("edit_ikrig", params)

    @server.tool()
    async def edit_ikretargeter(
        asset_path: str,
        operation: str,
        source_ikrig: str = "",
        target_ikrig: str = "",
        ikrig_path: str = "",
        op_type: str = "",
        op_index: int = -1,
        map_type: str = "fuzzy",
        force_remap: bool = False,
        source_chain: str = "",
        target_chain: str = ""
    ) -> str:
        """Edit IK Retargeter assets - configure source/target rigs, chain mapping.

        Operations:
        - create: Create new retargeter (optional source_ikrig, target_ikrig)
        - set_source_ikrig: Set source IK rig
        - set_target_ikrig: Set target IK rig
        - add_default_ops: Add default retarget operations
        - add_retarget_op: Add a specific retarget op by type
        - remove_retarget_op: Remove a retarget op by index
        - auto_map_chains: Auto-map chains (map_type: "fuzzy" or "exact")
        - set_chain_mapping: Map a source chain to target chain
        - get_info: Get retargeter info

        Args:
            asset_path: Path to IKRetargeter asset
            operation: Operation to perform
            source_ikrig: Source IKRig path (for create)
            target_ikrig: Target IKRig path (for create)
            ikrig_path: IKRig path for set_source/target
            op_type: Retarget op type name
            op_index: Op index to remove
            map_type: Auto-map type ("fuzzy" or "exact")
            force_remap: Force remap existing chains
            source_chain: Source chain name for mapping
            target_chain: Target chain name for mapping
        """
        params = {"asset_path": asset_path, "operation": operation}
        if source_ikrig: params["source_ikrig"] = source_ikrig
        if target_ikrig: params["target_ikrig"] = target_ikrig
        if ikrig_path: params["ikrig_path"] = ikrig_path
        if op_type: params["op_type"] = op_type
        if op_index >= 0: params["op_index"] = op_index
        if operation == "auto_map_chains":
            params["map_type"] = map_type
            params["force_remap"] = force_remap
        if source_chain: params["source_chain"] = source_chain
        if target_chain: params["target_chain"] = target_chain
        return await ue5.send_formatted("edit_ikretargeter", params)

    @server.tool()
    async def batch_retarget(
        retargeter_path: str,
        source_mesh: str,
        target_mesh: str,
        assets: list[str] = [],
        search: str = "",
        replace: str = "",
        prefix: str = "",
        suffix: str = "_Retarget",
        overwrite: bool = False
    ) -> str:
        """Batch retarget animations from one skeleton to another.

        Uses an IK Retargeter to duplicate and retarget a list of animation assets.

        Args:
            retargeter_path: Path to the IKRetargeter asset
            source_mesh: Path to source skeletal mesh
            target_mesh: Path to target skeletal mesh
            assets: List of asset paths to retarget
            search: Search string for name replacement
            replace: Replace string for name replacement
            prefix: Prefix for new asset names
            suffix: Suffix for new asset names (default: "_Retarget")
            overwrite: Whether to overwrite existing assets
        """
        params = {
            "retargeter_path": retargeter_path,
            "source_mesh": source_mesh,
            "target_mesh": target_mesh,
            "assets": assets,
            "search": search,
            "replace": replace,
            "prefix": prefix,
            "suffix": suffix,
            "overwrite": overwrite
        }
        return await ue5.send_formatted("batch_retarget", params)
