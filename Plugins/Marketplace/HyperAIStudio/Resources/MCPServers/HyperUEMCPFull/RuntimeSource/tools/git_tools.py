# Games by Hyper 2026.

"""Git tools for project-level source control operations."""

import json
import subprocess


def register_git_tools(server, ue5):
    """Register git tools that run in the active Unreal project directory."""

    async def _project_dir() -> str:
        response = await ue5.send_command("get_editor_state", {})
        if response.get("success"):
            project_dir = response.get("result", {}).get("project_dir", "")
            if project_dir:
                return project_dir
        raise RuntimeError(response.get("error", "Could not resolve Unreal project directory"))

    async def _git(args: list[str], timeout: int = 30) -> str:
        cwd = await _project_dir()
        proc = subprocess.run(
            ["git", *args],
            cwd=cwd,
            text=True,
            capture_output=True,
            timeout=timeout,
            shell=False,
        )
        payload = {
            "cwd": cwd,
            "command": ["git", *args],
            "exit_code": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
            "success": proc.returncode == 0,
        }
        return json.dumps(payload, indent=2)

    @server.tool()
    async def git_status(short: bool = True) -> str:
        """Show git status for the active Unreal project."""
        return await _git(["status", "--short"] if short else ["status"])

    @server.tool()
    async def git_diff(path: str = "", staged: bool = False, max_context: int = 3) -> str:
        """Show git diff for the project or one path.

        Args:
            path: Optional project-relative path.
            staged: If true, diff staged changes.
            max_context: Number of context lines.
        """
        args = ["diff", f"--unified={max(0, min(max_context, 20))}"]
        if staged:
            args.append("--staged")
        if path:
            args.extend(["--", path])
        return await _git(args)

    @server.tool()
    async def git_log(count: int = 20) -> str:
        """Show recent git commits."""
        safe_count = max(1, min(count, 100))
        return await _git(["log", f"-{safe_count}", "--oneline", "--decorate"])

    @server.tool()
    async def git_branch() -> str:
        """List local branches and show the current branch."""
        return await _git(["branch", "--show-current"]) + "\n\n" + await _git(["branch", "--list"])

    @server.tool()
    async def git_stage(path: str) -> str:
        """Stage a file or directory for commit.

        Args:
            path: Project-relative path to stage.
        """
        return await _git(["add", "--", path])

    @server.tool()
    async def git_commit(message: str) -> str:
        """Create a git commit from currently staged changes."""
        if not message.strip():
            return "Error: message is required"
        return await _git(["commit", "-m", message.strip()], timeout=60)

    @server.tool()
    async def git_revert_file(path: str) -> str:
        """Revert one file to HEAD. Destructive; use only when explicitly requested."""
        return await _git(["checkout", "--", path])
