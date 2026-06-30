# Games by Hyper 2026.

"""C++ source visibility and build helper tools."""

import json
import os
import shutil
import time


def register_cpp_tools(server, ue5):

    async def _source_dir() -> str:
        state = await ue5.send_command("get_editor_state", {})
        if not state.get("success"):
            raise RuntimeError(state.get("error", "Could not resolve editor state"))
        project_dir = os.path.dirname(state["result"]["content_dir"].rstrip("/\\"))
        return os.path.join(project_dir, "Source")

    async def _resolve_source_path(path: str, allowed_extensions: set[str]) -> tuple[str, str]:
        root = os.path.abspath(await _source_dir())
        normalized = path.replace("\\", os.sep).replace("/", os.sep)
        full_path = normalized if os.path.isabs(normalized) else os.path.join(root, normalized)
        full_path = os.path.abspath(full_path)
        try:
            if os.path.commonpath([root, full_path]) != root:
                raise ValueError("Path must stay inside the project Source directory")
        except ValueError as exc:
            raise ValueError("Path must stay inside the project Source directory") from exc

        ext = os.path.splitext(full_path)[1].lower()
        if ext not in allowed_extensions:
            raise ValueError(f"Unsupported extension '{ext}'. Allowed: {sorted(allowed_extensions)}")
        return root, full_path

    def _backup_file(full_path: str) -> str:
        backup_path = f"{full_path}.bak.{int(time.time())}"
        shutil.copy2(full_path, backup_path)
        return backup_path

    @server.tool()
    async def list_source_files(extension: str = "") -> str:
        """List C++ source/header files in the project Source directory."""
        root = await _source_dir()
        exts = {".h", ".hpp", ".cpp", ".cc", ".cxx"}
        if extension:
            exts = {extension if extension.startswith(".") else f".{extension}"}
        files = []
        for dirpath, _, filenames in (os.walk(root) if os.path.isdir(root) else []):
            for filename in filenames:
                if os.path.splitext(filename)[1].lower() in exts:
                    files.append(os.path.relpath(os.path.join(dirpath, filename), root))
        return json.dumps({"source_dir": root, "count": len(files), "files": files[:3000]}, indent=2)

    @server.tool()
    async def read_source_file(path: str, start_line: int = 0, end_line: int = 0) -> str:
        """Read a C++ source/header file from the project."""
        root = await _source_dir()
        full_path = path if os.path.isabs(path) else os.path.join(root, path)
        return await ue5.send_formatted("read_file_content", {
            "file_path": full_path,
            "start_line": start_line,
            "end_line": end_line,
            "max_size": 200000,
        })

    @server.tool()
    async def write_source_file(
        path: str,
        content: str,
        allow_overwrite: bool = False,
        create_backup: bool = True
    ) -> str:
        """Write a .cpp/.cc/.cxx file under the project Source directory.

        Existing files are protected unless allow_overwrite is true. When
        overwriting, a timestamped .bak file is created by default.
        """
        try:
            root, full_path = await _resolve_source_path(path, {".cpp", ".cc", ".cxx"})
            existed = os.path.exists(full_path)
            if existed and not allow_overwrite:
                return json.dumps({
                    "success": False,
                    "error": "File exists. Pass allow_overwrite=true to replace it.",
                    "path": full_path,
                }, indent=2)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            backup_path = _backup_file(full_path) if existed and create_backup else ""
            with open(full_path, "w", encoding="utf-8", newline="\n") as f:
                f.write(content)
            return json.dumps({
                "success": True,
                "source_dir": root,
                "path": full_path,
                "relative_path": os.path.relpath(full_path, root),
                "created": not existed,
                "backup_path": backup_path,
            }, indent=2)
        except Exception as exc:
            return json.dumps({"success": False, "error": str(exc), "path": path}, indent=2)

    @server.tool()
    async def write_header_file(
        path: str,
        content: str,
        allow_overwrite: bool = False,
        create_backup: bool = True
    ) -> str:
        """Write a .h/.hpp header file under the project Source directory."""
        try:
            root, full_path = await _resolve_source_path(path, {".h", ".hpp"})
            existed = os.path.exists(full_path)
            if existed and not allow_overwrite:
                return json.dumps({
                    "success": False,
                    "error": "File exists. Pass allow_overwrite=true to replace it.",
                    "path": full_path,
                }, indent=2)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            backup_path = _backup_file(full_path) if existed and create_backup else ""
            with open(full_path, "w", encoding="utf-8", newline="\n") as f:
                f.write(content)
            return json.dumps({
                "success": True,
                "source_dir": root,
                "path": full_path,
                "relative_path": os.path.relpath(full_path, root),
                "created": not existed,
                "backup_path": backup_path,
            }, indent=2)
        except Exception as exc:
            return json.dumps({"success": False, "error": str(exc), "path": path}, indent=2)

    @server.tool()
    async def append_source_file(path: str, content: str, create_backup: bool = True) -> str:
        """Append text to a project C++ source/header file."""
        try:
            root, full_path = await _resolve_source_path(path, {".h", ".hpp", ".cpp", ".cc", ".cxx"})
            if not os.path.exists(full_path):
                return json.dumps({"success": False, "error": "File does not exist", "path": full_path}, indent=2)
            backup_path = _backup_file(full_path) if create_backup else ""
            with open(full_path, "a", encoding="utf-8", newline="\n") as f:
                f.write(content)
            return json.dumps({
                "success": True,
                "source_dir": root,
                "path": full_path,
                "relative_path": os.path.relpath(full_path, root),
                "backup_path": backup_path,
            }, indent=2)
        except Exception as exc:
            return json.dumps({"success": False, "error": str(exc), "path": path}, indent=2)

    @server.tool()
    async def replace_source_file_text(path: str, find_text: str, replace_text: str, create_backup: bool = True) -> str:
        """Replace exact text inside a project C++ source/header file."""
        try:
            root, full_path = await _resolve_source_path(path, {".h", ".hpp", ".cpp", ".cc", ".cxx"})
            if not os.path.exists(full_path):
                return json.dumps({"success": False, "error": "File does not exist", "path": full_path}, indent=2)
            with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                original = f.read()
            occurrences = original.count(find_text)
            if occurrences == 0:
                return json.dumps({"success": False, "error": "Text not found", "path": full_path}, indent=2)
            backup_path = _backup_file(full_path) if create_backup else ""
            updated = original.replace(find_text, replace_text)
            with open(full_path, "w", encoding="utf-8", newline="\n") as f:
                f.write(updated)
            return json.dumps({
                "success": True,
                "source_dir": root,
                "path": full_path,
                "relative_path": os.path.relpath(full_path, root),
                "occurrences": occurrences,
                "backup_path": backup_path,
            }, indent=2)
        except Exception as exc:
            return json.dumps({"success": False, "error": str(exc), "path": path}, indent=2)

    @server.tool()
    async def create_unreal_class_stub(module_name: str, class_name: str, parent_class: str = "UObject") -> str:
        """Create a minimal Unreal C++ class .h/.cpp pair under Source/<module_name>."""
        safe_module = "".join(ch for ch in module_name if ch.isalnum() or ch == "_")
        safe_class = "".join(ch for ch in class_name if ch.isalnum() or ch == "_")
        if not safe_module or not safe_class:
            return json.dumps({"success": False, "error": "module_name and class_name must be valid"}, indent=2)
        parent_includes = {
            "UObject": "UObject/Object.h",
            "AActor": "GameFramework/Actor.h",
            "UActorComponent": "Components/ActorComponent.h",
            "USceneComponent": "Components/SceneComponent.h",
            "UUserWidget": "Blueprint/UserWidget.h",
        }
        parent_include = parent_includes.get(parent_class, f"{parent_class}.h")

        header = f"""#pragma once

#include "CoreMinimal.h"
#include "{parent_include}"
#include "{safe_class}.generated.h"

UCLASS()
class {safe_module.upper()}_API {safe_class} : public {parent_class}
{{
    GENERATED_BODY()

public:
    {safe_class}();
}};
"""
        source = f"""#include "{safe_class}.h"

{safe_class}::{safe_class}()
{{
}}
"""
        header_result = json.loads(await write_header_file(f"{safe_module}/{safe_class}.h", header, False, True))
        if not header_result.get("success"):
            return json.dumps({"success": False, "header": header_result}, indent=2)
        source_result = json.loads(await write_source_file(f"{safe_module}/{safe_class}.cpp", source, False, True))
        return json.dumps({"success": bool(source_result.get("success")), "header": header_result, "source": source_result}, indent=2)

    @server.tool()
    async def get_live_coding_status() -> str:
        """Get Live Coding module status."""
        return await ue5.send_formatted("live_coding", {"operation": "status"})

    @server.tool()
    async def trigger_live_coding() -> str:
        """Trigger Live Coding compile."""
        return await ue5.send_formatted("live_coding", {"operation": "compile"})

    @server.tool()
    async def get_last_build_result() -> str:
        """Read likely Unreal build logs from Saved/Logs."""
        state = await ue5.send_command("get_editor_state", {})
        if not state.get("success"):
            return f"Error: {state.get('error', 'Could not resolve editor state')}"
        logs = os.path.join(state["result"]["saved_dir"], "Logs")
        candidates = [os.path.join(logs, f) for f in os.listdir(logs)] if os.path.isdir(logs) else []
        candidates = [p for p in candidates if p.lower().endswith(".log")]
        if not candidates:
            return json.dumps({"logs_dir": logs, "last_log": None}, indent=2)
        latest = max(candidates, key=os.path.getmtime)
        return await ue5.send_formatted("read_file_content", {"file_path": latest, "max_size": 120000})
