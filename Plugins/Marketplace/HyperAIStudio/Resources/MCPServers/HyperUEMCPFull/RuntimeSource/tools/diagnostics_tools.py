# Games by Hyper 2026.

"""Project diagnostics tools — stats, compilation errors, validation, reference search."""

import json


def register_diagnostics_tools(server, ue5):

    @server.tool()
    async def get_project_stats() -> str:
        """Get comprehensive project statistics including asset counts, types, disk usage, and level info.

        Returns:
            JSON with total assets, blueprints, materials, textures, disk size,
            current level name, actor count, and full asset type breakdown.
        """
        return await ue5.send_formatted("get_project_stats", {})

    @server.tool()
    async def diagnose_unreal_issue(
        issue: str = "",
        blueprint_path: str = "",
        blueprint_name: str = "",
        graph_name: str = "",
        actor_name: str = "",
        include_logs: bool = True,
        log_lines: int = 160,
    ) -> str:
        """Gather a compact first-pass diagnosis bundle for an Unreal issue.

        Use this before making repeated fixes. It collects the relevant project knowledge,
        recent log errors/warnings, optional Blueprint compile/graph data, and optional
        runtime actor state in one call so the agent can reason from evidence.

        Args:
            issue: Short natural-language description of the problem.
            blueprint_path: Optional Blueprint content path to compile/inspect.
            blueprint_name: Optional Blueprint asset name for compilation diagnostics.
            graph_name: Optional graph/function name to inspect when blueprint_path is provided.
            actor_name: Optional runtime/editor actor name for property capture.
            include_logs: Whether to include recent editor log lines.
            log_lines: Number of recent log lines to request.

        Returns:
            JSON diagnosis context with evidence and recommended next tool focus.
        """
        bundle = {
            "issue": issue,
            "evidence": {},
            "recommended_next": [],
        }

        if issue:
            knowledge = await ue5.send_command("search_project_knowledge", {
                "query": issue,
                "max_results": 12,
            })
            bundle["evidence"]["project_knowledge"] = knowledge
            if not knowledge.get("success"):
                bundle["recommended_next"].append("Run scan_project if project knowledge is empty or stale.")

        if include_logs:
            log_response = await ue5.send_command("get_log", {
                "line_count": max(20, min(int(log_lines), 500)),
                "filter": "Error",
            })
            if log_response.get("success"):
                warning_response = await ue5.send_command("get_log", {
                    "line_count": max(20, min(int(log_lines), 500)),
                    "filter": "Warning",
                })
                bundle["evidence"]["recent_errors"] = log_response.get("result", log_response)
                bundle["evidence"]["recent_warnings"] = warning_response.get("result", warning_response)
            else:
                bundle["evidence"]["recent_log"] = log_response
            bundle["recommended_next"].append("Use get_log with a narrower filter if a specific subsystem appears in the log.")

        if blueprint_path:
            compile_response = await ue5.send_command("compile_blueprint", {
                "blueprint_path": blueprint_path,
                "save": False,
            })
            bundle["evidence"]["blueprint_compile"] = compile_response
            graph_params = {"blueprint_path": blueprint_path, "format": "text"}
            if graph_name:
                graph_params["graph_name"] = graph_name
            graph_response = await ue5.send_command("get_blueprint_graph", graph_params)
            bundle["evidence"]["blueprint_graph"] = graph_response.get("message", graph_response)
            bundle["recommended_next"].append("Use get_blueprint_graph(format='json', summary=False) only for the specific graph if pin details are still unclear.")
        elif blueprint_name:
            bundle["evidence"]["blueprint_compile"] = await ue5.send_command("get_compilation_errors", {
                "blueprint_name": blueprint_name,
            })

        if actor_name:
            bundle["evidence"]["actor_details"] = await ue5.send_command("get_actor_details", {
                "actor_name": actor_name,
            })

        if not bundle["recommended_next"]:
            bundle["recommended_next"].append("Start with search_project_knowledge for project-specific facts, then inspect the concrete asset.")

        return json.dumps(bundle, indent=2, default=str)

    @server.tool()
    async def answer_project_question(
        question: str,
        max_results: int = 12,
        include_stats: bool = False,
        include_logs: bool = False,
    ) -> str:
        """Gather evidence for answering a project-specific question.

        This is a low-latency Q&A entry point: it searches the existing project knowledge
        first and can add project stats or recent logs when the question is about state,
        errors, assets, Blueprints, systems, or current setup.

        Args:
            question: Natural-language project question.
            max_results: Maximum project knowledge matches to return.
            include_stats: Include broad project statistics.
            include_logs: Include recent log errors/warnings for state/debug questions.

        Returns:
            JSON evidence bundle the agent should use to answer the user.
        """
        bundle = {
            "question": question,
            "evidence": {},
            "answering_instructions": [
                "Answer from the evidence when it is sufficient.",
                "If project_knowledge reports missing/stale data, ask to run scan_project or inspect the specific asset.",
                "Do not invent Blueprint/function names that are not present in evidence.",
            ],
        }
        bundle["evidence"]["project_knowledge"] = await ue5.send_command("search_project_knowledge", {
            "query": question,
            "max_results": max(1, min(int(max_results), 50)),
        })
        if include_stats:
            bundle["evidence"]["project_stats"] = await ue5.send_command("get_project_stats", {})
        if include_logs:
            bundle["evidence"]["recent_errors"] = await ue5.send_command("get_log", {"line_count": 120, "filter": "Error"})
            bundle["evidence"]["recent_warnings"] = await ue5.send_command("get_log", {"line_count": 120, "filter": "Warning"})
        return json.dumps(bundle, indent=2, default=str)

    @server.tool()
    async def diagnose_blueprint(
        blueprint_path: str,
        graph_name: str = "",
        include_graph: bool = True,
        include_references: bool = False,
        save_after_compile: bool = False,
    ) -> str:
        """Compile and inspect one Blueprint for debugging.

        Use this as the first call when a Blueprint behaves incorrectly. It compiles the
        Blueprint, returns compiler messages, optionally includes a compact graph view,
        and can include asset reference data.

        Args:
            blueprint_path: Content path to the Blueprint.
            graph_name: Optional graph/function name to inspect.
            include_graph: Include compact graph text after compiling.
            include_references: Include asset referencers/dependencies.
            save_after_compile: Save after compile if the Blueprint compiles.

        Returns:
            JSON diagnosis bundle for the Blueprint.
        """
        bundle = {"blueprint_path": blueprint_path, "evidence": {}, "recommended_next": []}
        bundle["evidence"]["compile"] = await ue5.send_command("compile_blueprint", {
            "blueprint_path": blueprint_path,
            "save": save_after_compile,
        })
        if include_graph:
            params = {"blueprint_path": blueprint_path, "format": "text"}
            if graph_name:
                params["graph_name"] = graph_name
            graph = await ue5.send_command("get_blueprint_graph", params)
            bundle["evidence"]["graph"] = graph.get("message", graph)
        if include_references:
            bundle["evidence"]["references"] = await ue5.send_command("search_all_references", {
                "asset_path": blueprint_path,
            })
        bundle["recommended_next"].extend([
            "If compile errors mention missing pins or types, inspect the specific graph with get_blueprint_graph(format='json', summary=False).",
            "If runtime behavior differs from compile status, run capture_pie_state or capture_runtime_variables on the relevant actor.",
        ])
        return json.dumps(bundle, indent=2, default=str)

    @server.tool()
    async def get_compilation_errors(blueprint_name: str) -> str:
        """Compile a specific blueprint and report its compilation status.

        Args:
            blueprint_name: Name of the blueprint to compile (e.g. "BP_MyCharacter")

        Returns:
            JSON with blueprint name, path, compilation status (ok/error), and whether it has errors.
        """
        params = {"blueprint_name": blueprint_name}
        return await ue5.send_formatted("get_compilation_errors", params)

    @server.tool()
    async def validate_all_blueprints() -> str:
        """Compile all blueprints in the project and identify broken ones.

        WARNING: This loads and compiles every blueprint. May be slow on large projects.

        Returns:
            JSON with total checked, success count, broken count,
            and list of broken blueprints with names and paths.
        """
        return await ue5.send_formatted("validate_all_blueprints", {})

    @server.tool()
    async def search_all_references(asset_path: str = "", asset_name: str = "") -> str:
        """Find all assets that reference or are referenced by the given asset.

        Provide either asset_path (e.g. "/Game/Blueprints/BP_Player") or asset_name (e.g. "BP_Player").

        Args:
            asset_path: Full content path of the asset (e.g. "/Game/Blueprints/BP_Player")
            asset_name: Asset name to search for (used if asset_path is empty)

        Returns:
            JSON with referencers (what uses this asset) and dependencies (what this asset uses),
            filtered to /Game content only.
        """
        params = {}
        if asset_path:
            params["asset_path"] = asset_path
        if asset_name:
            params["asset_name"] = asset_name
        return await ue5.send_formatted("search_all_references", params)

    @server.tool()
    async def validate_pin_connection(
        blueprint_path: str,
        source_node_id: str,
        source_pin_name: str,
        target_node_id: str,
        target_pin_name: str
    ) -> str:
        """Pre-validate whether two blueprint pins can be connected, without actually connecting them.

        Checks pin direction compatibility, type compatibility, and whether auto-conversion
        is available. Use this BEFORE connect_blueprint_pins to catch errors early.

        Args:
            blueprint_path: Path to the blueprint (e.g. "/Game/Blueprints/BP_Player")
            source_node_id: GUID of the source node
            source_pin_name: Name of the source pin
            target_node_id: GUID of the target node
            target_pin_name: Name of the target pin

        Returns:
            JSON with can_connect (bool), direction_compatible, source/target types,
            needs_auto_conversion, and reason if incompatible.
        """
        params = {
            "blueprint_path": blueprint_path,
            "source_node_id": source_node_id,
            "source_pin_name": source_pin_name,
            "target_node_id": target_node_id,
            "target_pin_name": target_pin_name
        }
        return await ue5.send_formatted("validate_pin_connection", params)
