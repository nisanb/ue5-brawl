# Games by Hyper 2026.

"""Python execution, node discovery, and exploration tools for UE5 MCP."""


def register_discovery_tools(server, ue5, config=None):

    disabled = set(config.get("disabled_tools", [])) if config else set()

    if "execute_python" not in disabled:
        @server.tool()
        async def execute_python(code: str = "", file: str = "") -> str:
            """Execute Python code or a Python file inside the Unreal Editor.

            Requires the Python Editor Script Plugin to be enabled in UE5.
            Uses the IPythonScriptPlugin API for full return value capture,
            log output collection, and exception/error reporting.

            Args:
                code: Python code string to execute directly (e.g. "unreal.log('Hello')")
                file: Path to a .py file to execute (absolute or project-relative)

            Returns:
                JSON with execution results including:
                - return_value: The Python expression result (if any)
                - output: Array of info-level log lines
                - warnings: Array of warning-level log lines
                - errors: Array of error-level log lines
                On failure, returns error message with details for debugging.
            """
            params = {}
            if code:
                params["code"] = code
            if file:
                params["file"] = file

            return await ue5.send_formatted("execute_python", params)

    @server.tool()
    async def find_node(query: str = "", category: str = "", graph_type: str = "all", limit: int = 50) -> str:
        """Search for available nodes across all UE5 graph types.

        Searches the Blueprint Action Database plus native class registries
        for material expressions, AnimGraph nodes, PCG settings, behavior tree
        nodes, EQS queries, and MetaSound nodes.

        Args:
            query: Search string to match against node names/categories
            category: Optional category filter (e.g. "Math", "Flow Control", "Utilities")
            graph_type: Filter by graph type. Options: all, blueprint, material,
                animation (or anim), behavior_tree (or bt), pcg, niagara, eqs, metasound.
                Default: all
            limit: Maximum results to return (default: 50)

        Returns:
            List of matching nodes with name, category, node_class, source, and
            available_graph_types for discoverability.
        """
        params = {"limit": limit}
        if query:
            params["query"] = query
        if category:
            params["category"] = category
        if graph_type and graph_type != "all":
            params["graph_type"] = graph_type

        return await ue5.send_formatted("find_node", params)

    @server.tool()
    async def explore(path: str, type: str = "", recursive: bool = False) -> str:
        """Explore filesystem directories or content browser asset paths.

        Can browse both the regular filesystem (Source/, Config/, etc.) and the
        Content Browser virtual paths (/Game, /Engine).

        Args:
            path: Path to explore. For assets use "/Game/MyFolder" or "/Engine".
                  For filesystem use project-relative or absolute paths.
            type: "assets" for content browser, "filesystem" for disk. Auto-detected from path.
            recursive: Whether to recurse into subdirectories

        Returns:
            List of items with name, path, type (file/directory/asset), and size for files.
        """
        params = {"path": path}
        if type:
            params["type"] = type
        if recursive:
            params["recursive"] = recursive

        return await ue5.send_formatted("explore", params)
