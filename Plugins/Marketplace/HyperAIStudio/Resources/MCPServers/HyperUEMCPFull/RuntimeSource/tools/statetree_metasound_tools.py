# Games by Hyper 2026.

"""State Tree and MetaSound editing tools for HyperAgent."""


def register_statetree_metasound_tools(server, ue5):

    @server.tool()
    async def edit_state_tree(
        asset_path: str,
        operation: str,
        state_name: str = "",
        parent_state: str = "",
        state_type: str = "",
        schema_class: str = "",
        trigger: str = "",
        transition_type: str = "",
        target_state: str = "",
        behavior: str = "",
        linked_asset_path: str = ""
    ) -> str:
        """Edit State Tree assets - create, inspect, validate, and wire states/transitions.

        Operations:
        - create: Create a new StateTree asset
        - get_info: Get StateTree info (schema, nodes, evaluators, tasks, extensions)
        - validate: Validate wiring — checks ready-to-run, schema, states, transitions
        - set_schema: Set the schema class (schema_class: e.g. StateTreeComponentSchema, StateTreeAIComponentSchema)
        - add_state: Add a state (state_name, parent_state (optional=root), state_type: state|group|linked|linked_asset|subtree)
        - remove_state: Remove a state by name (state_name)
        - add_transition: Add a transition (state_name, trigger: on_completed|on_succeeded|on_failed|on_tick|on_event,
                          transition_type: goto_state|succeeded|failed|next_state|next_selectable|none, target_state (for goto_state))
        - set_state_type: Change state type (state_name, state_type: state|group|linked|linked_asset|subtree)
        - set_selection_behavior: Set selection behavior (state_name, behavior: none|try_enter|try_children_in_order|
                                  try_children_random|try_children_utility|try_follow_transitions)
        - set_linked_state: Link state to another StateTree asset (state_name, linked_asset_path)

        Args:
            asset_path: Path to StateTree asset
            operation: Operation to perform
            state_name: State name (for add_state, remove_state, add_transition, set_state_type, set_selection_behavior, set_linked_state)
            parent_state: Parent state name for add_state (empty = root level)
            state_type: State type (state, group, linked, linked_asset, subtree)
            schema_class: Schema class name for set_schema
            trigger: Transition trigger for add_transition
            transition_type: Transition type for add_transition
            target_state: Target state for goto_state transitions
            behavior: Selection behavior string
            linked_asset_path: Path to linked StateTree asset
        """
        params = {"asset_path": asset_path, "operation": operation}
        if state_name: params["state_name"] = state_name
        if parent_state: params["parent_state"] = parent_state
        if state_type: params["state_type"] = state_type
        if schema_class: params["schema_class"] = schema_class
        if trigger: params["trigger"] = trigger
        if transition_type: params["transition_type"] = transition_type
        if target_state: params["target_state"] = target_state
        if behavior: params["behavior"] = behavior
        if linked_asset_path: params["linked_asset_path"] = linked_asset_path
        return await ue5.send_formatted("edit_state_tree", params)

    @server.tool()
    async def edit_metasound(
        asset_path: str,
        operation: str
    ) -> str:
        """Edit MetaSound source assets - create and inspect.

        Operations:
        - create: Create a new MetaSound source asset
        - get_info: Get MetaSound info (playable, duration, looping, etc.)

        Args:
            asset_path: Path to MetaSound asset
            operation: Operation to perform
        """
        params = {"asset_path": asset_path, "operation": operation}
        return await ue5.send_formatted("edit_metasound", params)
