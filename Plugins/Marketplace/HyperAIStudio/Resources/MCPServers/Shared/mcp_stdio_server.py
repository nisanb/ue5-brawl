#!/usr/bin/env python3
# Games by Hyper 2026.
"""Minimal packaged MCP stdio server for HyperAIStudio optional profiles."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


def read_message() -> dict[str, Any] | None:
    headers: dict[str, str] = {}
    while True:
        line = sys.stdin.buffer.readline()
        if line == b"":
            return None
        if line in (b"\r\n", b"\n"):
            break
        text = line.decode("utf-8", errors="replace").strip()
        if ":" in text:
            key, value = text.split(":", 1)
            headers[key.lower()] = value.strip()

    length = int(headers.get("content-length", "0"))
    if length <= 0:
        return None
    payload = sys.stdin.buffer.read(length)
    return json.loads(payload.decode("utf-8"))


def write_message(message: dict[str, Any]) -> None:
    payload = json.dumps(message, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    sys.stdout.buffer.write(f"Content-Length: {len(payload)}\r\n\r\n".encode("ascii"))
    sys.stdout.buffer.write(payload)
    sys.stdout.buffer.flush()


def text_result(text: str) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": text}], "isError": False}


def load_manifest(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def tool_definitions(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    prefix = manifest.get("tool_prefix", "hyper")
    kind = manifest.get("kind", "manifest")
    if kind == "hyper_ue":
        return [
            {
                "name": f"{prefix}_status",
                "description": "Check the live Epic Unreal MCP endpoint used by this project.",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            },
            {
                "name": f"{prefix}_tools_list",
                "description": "Return the raw tools/list result from the live Epic Unreal MCP endpoint.",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            },
            {
                "name": f"{prefix}_list_toolsets",
                "description": "List live Unreal MCP toolsets through tool-search mode.",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            },
            {
                "name": f"{prefix}_describe_toolset",
                "description": "Describe one live Unreal MCP toolset.",
                "inputSchema": {
                    "type": "object",
                    "properties": {"toolset_name": {"type": "string"}},
                    "required": ["toolset_name"],
                    "additionalProperties": False,
                },
            },
            {
                "name": f"{prefix}_call_tool",
                "description": "Call one live Unreal MCP tool through the Epic tool-search dispatcher.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "toolset_name": {"type": "string"},
                        "tool_name": {"type": "string"},
                        "arguments": {"type": "object"},
                    },
                    "required": ["toolset_name", "tool_name"],
                    "additionalProperties": False,
                },
            },
        ]
    if kind == "hyper_knowledge":
        return [
            {
                "name": f"{prefix}_status",
                "description": "Return the project root and searchable knowledge sources.",
                "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
            },
            {
                "name": f"{prefix}_search",
                "description": "Search HyperAIStudio docs, plan files, generated instructions, and context packs.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "max_results": {"type": "integer", "minimum": 1, "maximum": 20},
                    },
                    "required": ["query"],
                    "additionalProperties": False,
                },
            },
            {
                "name": f"{prefix}_read",
                "description": "Read a safe project-relative knowledge file.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "path": {"type": "string"},
                        "max_chars": {"type": "integer", "minimum": 200, "maximum": 20000},
                    },
                    "required": ["path"],
                    "additionalProperties": False,
                },
            },
        ]
    return [
        {
            "name": f"{prefix}_status",
            "description": "Return the packaged MCP profile status and routing notes.",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        },
        {
            "name": f"{prefix}_manifest",
            "description": "Return the packaged MCP manifest, counts, categories, and intended use.",
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        },
        {
            "name": f"{prefix}_search",
            "description": "Search the packaged manifest categories and notes.",
            "inputSchema": {
                "type": "object",
                "properties": {"query": {"type": "string", "description": "Search text."}},
                "additionalProperties": False,
            },
        },
    ]


def search_manifest(manifest: dict[str, Any], query: str) -> str:
    query_lower = query.lower().strip()
    haystack: list[str] = []
    for key in ("name", "description", "intended_use", "notes"):
        value = manifest.get(key)
        if isinstance(value, str):
            haystack.append(value)
    for category in manifest.get("categories", []):
        if isinstance(category, dict):
            haystack.append(" ".join(str(value) for value in category.values()))
    matches = [line for line in haystack if query_lower in line.lower()] if query_lower else haystack
    if not matches:
        return f"No packaged manifest matches for: {query}"
    return "\n".join(matches[:20])


def parse_http_payload(text: str) -> Any:
    stripped = text.strip()
    if stripped.startswith("{") or stripped.startswith("["):
        return json.loads(stripped)
    data_lines = []
    for line in stripped.splitlines():
        if line.startswith("data:"):
            data_lines.append(line[5:].strip())
    if data_lines:
        return json.loads("\n".join(data_lines))
    return json.loads(stripped)


def project_root() -> Path:
    env_root = os.environ.get("HYPERAI_PROJECT_ROOT") or os.environ.get("HYPERAISTUDIO_PROJECT_ROOT")
    if env_root:
        return Path(env_root).resolve()
    return Path.cwd().resolve()


def unreal_endpoint(root: Path) -> str:
    status_path = root / ".hyperai" / "hyperai-status.json"
    if status_path.exists():
        try:
            status = json.loads(status_path.read_text(encoding="utf-8"))
            endpoint = status.get("endpoint")
            if isinstance(endpoint, str) and endpoint:
                return endpoint
        except Exception:
            pass
    return os.environ.get("HYPERAI_UNREAL_MCP_ENDPOINT", "http://127.0.0.1:8000/mcp")


def http_json(endpoint: str, body: dict[str, Any], headers: dict[str, str] | None = None) -> tuple[dict[str, Any], dict[str, str]]:
    payload = json.dumps(body, separators=(",", ":")).encode("utf-8")
    request = urllib.request.Request(endpoint, data=payload, method="POST")
    request.add_header("Content-Type", "application/json")
    request.add_header("Accept", "application/json, text/event-stream")
    for key, value in (headers or {}).items():
        request.add_header(key, value)
    with urllib.request.urlopen(request, timeout=20) as response:
        text = response.read().decode("utf-8", errors="replace")
        response_headers = {key.lower(): value for key, value in response.headers.items()}
        return parse_http_payload(text), response_headers


class UnrealMcpSession:
    def __init__(self, endpoint: str):
        self.endpoint = endpoint
        self.session_id = ""
        self.protocol_version = "2025-11-25"

    def __enter__(self) -> "UnrealMcpSession":
        result, headers = http_json(
            self.endpoint,
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": self.protocol_version,
                    "capabilities": {},
                    "clientInfo": {"name": "Hyper UE MCP", "version": "0.1.0"},
                },
            },
        )
        self.session_id = headers.get("mcp-session-id", "")
        self.protocol_version = result.get("result", {}).get("protocolVersion", self.protocol_version)
        if not self.session_id:
            raise RuntimeError("Unreal MCP initialize did not return Mcp-Session-Id.")
        http_json(self.endpoint, {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}, self.headers)
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if not self.session_id:
            return
        request = urllib.request.Request(self.endpoint, method="DELETE")
        request.add_header("Mcp-Session-Id", self.session_id)
        try:
            urllib.request.urlopen(request, timeout=5).read()
        except Exception:
            pass

    @property
    def headers(self) -> dict[str, str]:
        return {"Mcp-Session-Id": self.session_id, "Mcp-Protocol-Version": self.protocol_version}

    def request(self, request_id: int, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        body = {"jsonrpc": "2.0", "id": request_id, "method": method}
        if params is not None:
            body["params"] = params
        result, _headers = http_json(self.endpoint, body, self.headers)
        return result


def call_unreal_tool(arguments: dict[str, Any], dispatcher_name: str) -> dict[str, Any]:
    root = project_root()
    endpoint = unreal_endpoint(root)
    with UnrealMcpSession(endpoint) as session:
        if dispatcher_name == "tools/list":
            return session.request(2, "tools/list")
        if dispatcher_name == "list_toolsets":
            return session.request(2, "tools/call", {"name": "list_toolsets", "arguments": {}})
        if dispatcher_name == "describe_toolset":
            return session.request(2, "tools/call", {"name": "describe_toolset", "arguments": {"toolset_name": str(arguments.get("toolset_name", ""))}})
        if dispatcher_name == "call_tool":
            return session.request(
                2,
                "tools/call",
                {
                    "name": "call_tool",
                    "arguments": {
                        "toolset_name": str(arguments.get("toolset_name", "")),
                        "tool_name": str(arguments.get("tool_name", "")),
                        "arguments": arguments.get("arguments") or {},
                    },
                },
            )
    raise RuntimeError(f"Unknown Unreal MCP dispatcher: {dispatcher_name}")


def knowledge_roots(root: Path) -> list[Path]:
    candidates = [
        root / "AGENTS.md",
        root / "CLAUDE.md",
        root / ".hyperai",
        root / "Plan",
        root / "Docs",
        root / "Plugins" / "HyperAIStudio" / "Docs",
    ]
    return [path for path in candidates if path.exists()]


def safe_resolve(root: Path, relative_path: str) -> Path:
    candidate = (root / relative_path).resolve()
    allowed = [root.resolve()] + [path.resolve() for path in knowledge_roots(root) if path.is_dir()]
    if not any(candidate == allowed_root or allowed_root in candidate.parents for allowed_root in allowed):
        raise ValueError("Path is outside the safe HyperAIStudio knowledge roots.")
    return candidate


def iter_knowledge_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for source in knowledge_roots(root):
        if source.is_file():
            files.append(source)
        else:
            for child in source.rglob("*"):
                if child.is_file() and child.suffix.lower() in {".md", ".txt", ".json", ".html", ".toml"}:
                    files.append(child)
    return files


def search_knowledge(query: str, max_results: int) -> str:
    root = project_root()
    query_lower = query.lower()
    results: list[str] = []
    for path in iter_knowledge_files(root):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        index = text.lower().find(query_lower)
        if index < 0:
            continue
        start = max(0, index - 180)
        end = min(len(text), index + len(query) + 420)
        snippet = " ".join(text[start:end].split())
        results.append(f"{path.relative_to(root)}\n{snippet}")
        if len(results) >= max_results:
            break
    if not results:
        return f"No HyperAIStudio knowledge matches for: {query}"
    return "\n\n---\n\n".join(results)


def read_knowledge(path_value: str, max_chars: int) -> str:
    root = project_root()
    path = safe_resolve(root, path_value)
    if not path.exists() or not path.is_file():
        raise FileNotFoundError(f"Knowledge file not found: {path_value}")
    text = path.read_text(encoding="utf-8", errors="replace")
    return text[:max_chars]


def handle_request(manifest: dict[str, Any], request: dict[str, Any]) -> dict[str, Any] | None:
    method = request.get("method")
    request_id = request.get("id")
    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "protocolVersion": request.get("params", {}).get("protocolVersion", "2025-11-25"),
                "capabilities": {"tools": {}},
                "serverInfo": {"name": manifest.get("name", "HyperAIStudio MCP"), "version": manifest.get("version", "0.1.0")},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": tool_definitions(manifest)}}
    if method == "tools/call":
        params = request.get("params", {})
        name = params.get("name", "")
        arguments = params.get("arguments", {}) or {}
        prefix = manifest.get("tool_prefix", "hyper")
        kind = manifest.get("kind", "manifest")
        try:
            if kind == "hyper_ue":
                root = project_root()
                endpoint = unreal_endpoint(root)
                if name == f"{prefix}_status":
                    live = call_unreal_tool({}, "tools/list")
                    result = text_result(json.dumps({"project_root": str(root), "endpoint": endpoint, "tools_list": live}, indent=2, ensure_ascii=False))
                elif name == f"{prefix}_tools_list":
                    result = text_result(json.dumps(call_unreal_tool(arguments, "tools/list"), indent=2, ensure_ascii=False))
                elif name == f"{prefix}_list_toolsets":
                    result = text_result(json.dumps(call_unreal_tool(arguments, "list_toolsets"), indent=2, ensure_ascii=False))
                elif name == f"{prefix}_describe_toolset":
                    result = text_result(json.dumps(call_unreal_tool(arguments, "describe_toolset"), indent=2, ensure_ascii=False))
                elif name == f"{prefix}_call_tool":
                    result = text_result(json.dumps(call_unreal_tool(arguments, "call_tool"), indent=2, ensure_ascii=False))
                else:
                    result = {"content": [{"type": "text", "text": f"Unknown tool: {name}"}], "isError": True}
                return {"jsonrpc": "2.0", "id": request_id, "result": result}
            if kind == "hyper_knowledge":
                root = project_root()
                if name == f"{prefix}_status":
                    result = text_result(json.dumps({"project_root": str(root), "sources": [str(path.relative_to(root)) if path.is_relative_to(root) else str(path) for path in knowledge_roots(root)]}, indent=2, ensure_ascii=False))
                elif name == f"{prefix}_search":
                    result = text_result(search_knowledge(str(arguments.get("query", "")), int(arguments.get("max_results", 8))))
                elif name == f"{prefix}_read":
                    result = text_result(read_knowledge(str(arguments.get("path", "")), int(arguments.get("max_chars", 8000))))
                else:
                    result = {"content": [{"type": "text", "text": f"Unknown tool: {name}"}], "isError": True}
                return {"jsonrpc": "2.0", "id": request_id, "result": result}
        except (urllib.error.URLError, TimeoutError, OSError, RuntimeError, ValueError, FileNotFoundError, json.JSONDecodeError) as exc:
            result = {"content": [{"type": "text", "text": str(exc)}], "isError": True}
            return {"jsonrpc": "2.0", "id": request_id, "result": result}

        if name == f"{prefix}_status":
            result = text_result(
                f"{manifest.get('name')} is running from the packaged HyperAIStudio Resources/MCPServers folder.\n"
                f"Use Epic unreal-mcp for live Unreal Editor actions.\n"
                f"Profile priority: {manifest.get('priority')}."
            )
        elif name == f"{prefix}_manifest":
            result = text_result(json.dumps(manifest, indent=2, ensure_ascii=False))
        elif name == f"{prefix}_search":
            result = text_result(search_manifest(manifest, str(arguments.get("query", ""))))
        else:
            result = {"content": [{"type": "text", "text": f"Unknown tool: {name}"}], "isError": True}
        return {"jsonrpc": "2.0", "id": request_id, "result": result}
    if request_id is None:
        return None
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": f"Unknown method: {method}"}}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    args = parser.parse_args()
    manifest = load_manifest(Path(args.manifest))
    while True:
        request = read_message()
        if request is None:
            return 0
        response = handle_request(manifest, request)
        if response is not None:
            write_message(response)


if __name__ == "__main__":
    raise SystemExit(main())
