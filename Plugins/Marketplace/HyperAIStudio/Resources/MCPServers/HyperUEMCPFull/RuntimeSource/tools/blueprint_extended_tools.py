# Games by Hyper 2026.

"""Blueprint extended tools for HyperAgent."""

import json


def register_blueprint_extended_tools(server, ue5):

    @server.tool()
    async def create_blueprint_variable(blueprint_path: str, variable_name: str, variable_type: str = "bool", instance_editable: bool = False, default_value: str = "") -> str:
        """Add a variable to a Blueprint.
        Types: bool, int, int64, float, double, string, text, name, byte, vector, rotator, transform, object.
        Containers: array:Type (e.g. array:float, array:vector), set:Type, map:Key:Value (e.g. map:string:int).
        Prefixes: enum:EnumName, struct:StructName, class:ClassName, softobject:ClassName, softclass:ClassName.
        Aliases: vector, rotator, transform, quat, linearcolor, color, gameplaytag, hitresult, key, guid, datetime, timespan, intpoint.
        Any UStruct/UClass/UEnum name also works (e.g. 'FVector', 'ACharacter', 'ECollisionChannel').
        Args:
            blueprint_path: Content path to the Blueprint
            variable_name: Name of the new variable
            variable_type: Variable type (see type syntax above)
            instance_editable: Whether editable per-instance
            default_value: Default value as string
        """
        params = {"blueprint_path": blueprint_path, "variable_name": variable_name, "variable_type": variable_type, "instance_editable": instance_editable}
        if default_value: params["default_value"] = default_value
        return await ue5.send_formatted("create_blueprint_variable", params)

    @server.tool()
    async def create_blueprint_function(blueprint_path: str, function_name: str, pure: bool = False, inputs: str = "", outputs: str = "", return_type: str = "") -> str:
        """Create a new function in a Blueprint with optional input/output parameters.
        Args:
            blueprint_path: Content path to the Blueprint
            function_name: Name of the new function
            pure: Whether the function is pure (no execution pin)
            inputs: JSON array of input parameters, e.g. '[{"name":"Damage","type":"float"},{"name":"Source","type":"class:Actor"}]'. Types: bool, int, float, double, string, text, name, byte, vector, rotator, transform, object. Containers: array:Type, set:Type, map:Key:Value. Prefixes: enum:Name, struct:Name, class:Name. Any UStruct/UClass/UEnum name also works.
            outputs: JSON array of extra output parameters, e.g. '[{"name":"bSuccess","type":"bool"}]'
            return_type: Single return type string (e.g. 'float', 'bool', 'array:vector'). For multiple outputs use the outputs parameter instead.
        """
        import json as _json
        params = {"blueprint_path": blueprint_path, "function_name": function_name, "pure": pure}
        if inputs:
            params["inputs"] = _json.loads(inputs)
        if outputs:
            params["outputs"] = _json.loads(outputs)
        if return_type:
            params["return_type"] = return_type
        return await ue5.send_formatted("create_blueprint_function", params)

    @server.tool()
    async def create_blueprint_macro(blueprint_path: str, macro_name: str) -> str:
        """Create a new macro in a Blueprint.
        Args:
            blueprint_path: Content path to the Blueprint
            macro_name: Name of the new macro
        """
        return await ue5.send_formatted("create_blueprint_macro", {"blueprint_path": blueprint_path, "macro_name": macro_name})

    @server.tool()
    async def create_event_dispatcher(blueprint_path: str, dispatcher_name: str) -> str:
        """Create an Event Dispatcher (multicast delegate) in a Blueprint.
        Args:
            blueprint_path: Content path to the Blueprint
            dispatcher_name: Name of the event dispatcher
        """
        return await ue5.send_formatted("create_event_dispatcher", {"blueprint_path": blueprint_path, "dispatcher_name": dispatcher_name})

    @server.tool()
    async def implement_blueprint_interface(blueprint_path: str, interface_path: str) -> str:
        """Add a Blueprint Interface implementation to a Blueprint.
        Args:
            blueprint_path: Content path to the Blueprint
            interface_path: Path or name of the interface class
        """
        return await ue5.send_formatted("implement_blueprint_interface", {"blueprint_path": blueprint_path, "interface_path": interface_path})

    @server.tool()
    async def edit_construction_script(blueprint_path: str) -> str:
        """Get info about a Blueprint's Construction Script and components.
        Args:
            blueprint_path: Content path to the Blueprint
        """
        return await ue5.send_formatted("edit_construction_script", {"blueprint_path": blueprint_path})

    @server.tool()
    async def add_blueprint_component(blueprint_path: str, component_class: str, component_name: str = "") -> str:
        """Add a component to a Blueprint (via Simple Construction Script).
        Args:
            blueprint_path: Content path to the Blueprint
            component_class: Component class name (e.g. 'StaticMeshComponent', 'PointLightComponent')
            component_name: Optional name for the component
        """
        params = {"blueprint_path": blueprint_path, "component_class": component_class}
        if component_name: params["component_name"] = component_name
        return await ue5.send_formatted("add_blueprint_component", params)

    @server.tool()
    async def create_blueprint_enum(asset_path: str, enum_name: str, values: str = "") -> str:
        """Create a User Defined Enum asset.
        Args:
            asset_path: Directory path (e.g. /Game/Enums)
            enum_name: Name of the enum
            values: Comma-separated enum values (e.g. 'Red,Green,Blue')
        """
        params = {"asset_path": asset_path, "enum_name": enum_name}
        if values: params["values"] = [v.strip() for v in values.split(",")]
        return await ue5.send_formatted("create_blueprint_enum", params)

    @server.tool()
    async def create_blueprint_struct(asset_path: str, struct_name: str, fields: str = "") -> str:
        """Create a User Defined Struct asset with named fields. Fields format: 'name:type,name:type'.
        Args:
            asset_path: Directory path
            struct_name: Name of the struct
            fields: Comma-separated 'name:type' pairs (e.g. 'Health:float,Name:string,Tags:array:gameplaytag'). Types: bool, int, float, double, string, text, name, byte, vector, rotator, transform, object. Containers: array:Type, set:Type, map:Key:Value. Prefixes: enum:Name, struct:Name, class:Name. Aliases: vector, rotator, linearcolor, gameplaytag, hitresult, etc.
        """
        params = {"asset_path": asset_path, "struct_name": struct_name}
        if fields:
            field_list = []
            for f in fields.split(","):
                parts = f.strip().split(":")
                field_list.append({"name": parts[0], "type": parts[1] if len(parts) > 1 else "bool"})
            params["fields"] = field_list
        return await ue5.send_formatted("create_blueprint_struct", params)

    @server.tool()
    async def create_local_variable(blueprint_path: str, function_name: str, variable_name: str, variable_type: str = "bool") -> str:
        """Add a local variable to a Blueprint function.
        Args:
            blueprint_path: Content path to the Blueprint
            function_name: Name of the function
            variable_name: Name of the local variable
            variable_type: Variable type. Types: bool, int, float, double, string, text, name, byte, vector, rotator, transform, object. Containers: array:Type, set:Type, map:Key:Value. Prefixes: enum:Name, struct:Name, class:Name.
        """
        return await ue5.send_formatted("create_local_variable", {"blueprint_path": blueprint_path, "function_name": function_name, "variable_name": variable_name, "variable_type": variable_type})

    @server.tool()
    async def reparent_blueprint(blueprint_path: str, new_parent_class: str) -> str:
        """Change the parent class of a Blueprint.
        Args:
            blueprint_path: Content path to the Blueprint
            new_parent_class: New parent class path or name
        """
        return await ue5.send_formatted("reparent_blueprint", {"blueprint_path": blueprint_path, "new_parent_class": new_parent_class})

    @server.tool()
    async def collapse_blueprint_nodes(blueprint_path: str, graph_name: str = "EventGraph") -> str:
        """Get detailed info about nodes in a Blueprint graph.
        Args:
            blueprint_path: Content path to the Blueprint
            graph_name: Name of the graph (default: EventGraph)
        """
        return await ue5.send_formatted("collapse_blueprint_nodes", {"blueprint_path": blueprint_path, "graph_name": graph_name})

    @server.tool()
    async def add_blueprint_comment(blueprint_path: str, comment: str, graph_name: str = "EventGraph", node_ids: list[str] = None, x: int = 0, y: int = 0, width: int = 400, height: int = 200, require_all_node_ids: bool = False) -> str:
        """Add a comment box to a Blueprint graph.
        Prefer passing node_ids to auto-fit the box around those nodes.
        Args:
            blueprint_path: Content path to the Blueprint
            comment: The comment label text to display on the box (required — pass your generated description here)
            graph_name: Graph name (default EventGraph)
            node_ids: List of node GUIDs to wrap — the box is auto-sized to surround them. Use this whenever you know the node IDs.
            x: X position (ignored when node_ids is provided)
            y: Y position (ignored when node_ids is provided)
            width: Comment box width (ignored when node_ids is provided)
            height: Comment box height (ignored when node_ids is provided)
            require_all_node_ids: When true, fail if any supplied node_id does not exist in the target graph. Use true for AI-generated comments.
        """
        params = {"blueprint_path": blueprint_path, "comment": comment, "graph_name": graph_name, "x": x, "y": y, "width": width, "height": height, "require_all_node_ids": require_all_node_ids}
        if node_ids:
            params["node_ids"] = node_ids
        return await ue5.send_formatted("add_blueprint_comment", params)

    @server.tool()
    async def inspect_blueprint_auto_comment(blueprint_path: str, graph_name: str = "EventGraph", node_ids: list[str] = None) -> str:
        """Inspect what HyperAgent would auto-comment without modifying the Blueprint.
        Use this to debug Smart Auto Comment selection/GUID issues. If node_ids is omitted,
        HyperAgent tries the currently selected nodes in the open Blueprint editor.
        Args:
            blueprint_path: Content path to the Blueprint
            graph_name: Graph name to inspect
            node_ids: Optional node GUIDs expected to be selected/wrapped
        """
        params = {"blueprint_path": blueprint_path, "graph_name": graph_name}
        if node_ids:
            params["node_ids"] = node_ids
        response = await ue5.send_command("inspect_blueprint_auto_comment", params)
        return json.dumps(response, ensure_ascii=False)

    @server.tool()
    async def diff_blueprints(blueprint_a: str, blueprint_b: str) -> str:
        """Compare two Blueprints and report differences in variables and functions.
        Args:
            blueprint_a: Content path to first Blueprint
            blueprint_b: Content path to second Blueprint
        """
        return await ue5.send_formatted("diff_blueprints", {"blueprint_a": blueprint_a, "blueprint_b": blueprint_b})

    @server.tool()
    async def copy_paste_blueprint_nodes(blueprint_path: str, source_graph: str, target_graph: str = "", offset_x: int = 200, offset_y: int = 200) -> str:
        """Copy all nodes from one graph to another (or duplicate within same graph).
        Args:
            blueprint_path: Content path to the Blueprint
            source_graph: Source graph name
            target_graph: Target graph name (empty = same as source)
            offset_x: X offset for pasted nodes
            offset_y: Y offset for pasted nodes
        """
        params = {"blueprint_path": blueprint_path, "source_graph": source_graph, "offset_x": offset_x, "offset_y": offset_y}
        if target_graph: params["target_graph"] = target_graph
        return await ue5.send_formatted("copy_paste_blueprint_nodes", params)

    @server.tool()
    async def add_blueprint_timeline(blueprint_path: str, timeline_name: str, length: float = 1.0, loop: bool = False, auto_play: bool = False) -> str:
        """Add a Timeline node to a Blueprint.
        Args:
            blueprint_path: Content path to the Blueprint
            timeline_name: Name of the timeline
            length: Timeline length in seconds
            loop: Whether to loop
            auto_play: Whether to auto-play
        """
        return await ue5.send_formatted("add_blueprint_timeline", {"blueprint_path": blueprint_path, "timeline_name": timeline_name, "length": length, "loop": loop, "auto_play": auto_play})
