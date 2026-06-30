# Games by Hyper 2026.

"""Project knowledge scanning and context tools for HyperAgent."""


def register_knowledge_tools(server, ue5):

    @server.tool()
    async def scan_project(path: str = "/Game", deep_scan: bool = True) -> str:
        """Scan the project to build a knowledge base of all assets, blueprints, and level contents.

        This creates a structured index of the project that enriches AI context.
        The knowledge base persists across sessions (saved to Saved/HyperAgentKnowledge.json).

        Args:
            path: Content path to scan (default "/Game" for entire project)
            deep_scan: If true, loads blueprints to extract functions, variables, and components (slower but richer)

        Returns:
            JSON with full project knowledge including asset counts, blueprint summaries,
            level actor inventory, and data table listings.
        """
        params = {"path": path, "deep_scan": deep_scan}
        return await ue5.send_formatted("scan_project", params)

    @server.tool()
    async def get_project_knowledge() -> str:
        """Get the current project knowledge base.

        Returns the previously scanned project knowledge without re-scanning.
        If no scan has been performed, returns an error suggesting to run scan_project first.

        Returns:
            JSON with project knowledge including:
            - asset_counts: Breakdown of assets by type (Blueprint, Material, DataTable, etc.)
            - blueprints: Detailed info per blueprint (functions, variables, components, parent class)
            - current_level: Actor inventory for the currently loaded level
            - data_tables: List of data tables with row struct info
            - context_summary: Concise text summary suitable for AI context
        """
        return await ue5.send_formatted("get_project_knowledge", {})

    @server.tool()
    async def clear_project_knowledge() -> str:
        """Clear the project knowledge base and delete saved data.

        Use this to force a fresh scan on next request.

        Returns:
            Confirmation that knowledge base was cleared.
        """
        return await ue5.send_formatted("clear_project_knowledge", {})

    @server.tool()
    async def search_project_knowledge(query: str, max_results: int = 50) -> str:
        """Search the project knowledge base for specific assets, blueprints, structs, enums, or tags.

        Use this to find details about specific items without retrieving the entire knowledge base.
        Searches across blueprint names/functions/variables/components, struct names/fields,
        enum names/values, and gameplay tags.

        Args:
            query: Search term to match against all knowledge entries (case-insensitive)
            max_results: Maximum number of results to return (default 50)

        Returns:
            JSON with matching blueprints, structs, enums, and gameplay tags.
        """
        params = {"query": query, "max_results": max_results}
        return await ue5.send_formatted("search_project_knowledge", params)
