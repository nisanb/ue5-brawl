# Games by Hyper 2026.

"""Python execution convenience aliases."""


def register_python_extra_tools(server, ue5):

    @server.tool()
    async def execute_script(code: str) -> str:
        """Execute Python code inside Unreal Editor."""
        return await ue5.send_formatted("execute_python", {"code": code})

    @server.tool()
    async def execute_file(file: str) -> str:
        """Execute a Python file inside Unreal Editor."""
        return await ue5.send_formatted("execute_python", {"file": file})

    @server.tool()
    async def execute_with_args(file: str, args_json: str = "{}") -> str:
        """Execute a Python file with arguments exposed as hyperagent_args_json."""
        code = f"""
import runpy
hyperagent_args_json = {args_json!r}
runpy.run_path({file!r}, init_globals={{'hyperagent_args_json': hyperagent_args_json}})
"""
        return await ue5.send_formatted("execute_python", {"code": code})

    @server.tool()
    async def is_python_available() -> str:
        """Check whether Unreal Python execution is available."""
        return await ue5.send_formatted("execute_python", {"code": "{'python_available': True}"})
