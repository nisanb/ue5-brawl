# Games by Hyper 2026.

"""StateTree evaluators, MetaSound node search, and EQS query tools."""

from typing import Optional


def register_statetree_metasound_eqs_tools(server, ue5):

    @server.tool()
    async def edit_state_tree_evaluators(
        asset_path: str,
        operation: str = "get_info"
    ) -> str:
        """Get info about StateTree evaluators and states.

        Operations:
        - get_info / list: List states and evaluator counts

        Args:
            asset_path: Path to the StateTree asset
            operation: get_info or list
        """
        params = {"asset_path": asset_path, "operation": operation}
        return await ue5.send_formatted("edit_state_tree_evaluators", params)

    @server.tool()
    async def find_metasound_node(
        query: str,
        limit: int = 50
    ) -> str:
        """Search the MetaSound node registry for available node types.

        Args:
            query: Search string to match against class/display names
            limit: Maximum number of results to return (default 50)
        """
        params = {"query": query, "limit": limit}
        return await ue5.send_formatted("find_metasound_node", params)

    @server.tool()
    async def edit_eqs_query(
        asset_path: str,
        operation: str,
        generator_class: Optional[str] = None
    ) -> str:
        """Edit an Environment Query System (EQS) query asset.

        Operations:
        - get_info: List all options with generators and tests
        - add_option: Add a new option with a generator

        Args:
            asset_path: Path to the EQS Query asset
            operation: get_info or add_option
            generator_class: Generator class name (for add_option), e.g. EnvQueryGenerator_SimpleGrid
        """
        params = {"asset_path": asset_path, "operation": operation}
        if generator_class:
            params["generator_class"] = generator_class
        return await ue5.send_formatted("edit_eqs_query", params)
