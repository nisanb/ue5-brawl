#!/usr/bin/env python3
# Games by Hyper 2026.
"""Dependency-light stdio MCP server for Hyper UE MCP Full.

The compiled runtime remains the preferred production path. This fallback keeps
the bundled MCP independently smoke-testable from source and can dispatch tools
directly to the local Hyper UE editor bridge when it is running.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

from hyper_connection import HyperConnection


MAX_TEXT_CHARS = 20_000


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


def text_result(text: str, is_error: bool = False) -> dict[str, Any]:
    if len(text) > MAX_TEXT_CHARS:
        text = text[:MAX_TEXT_CHARS] + f"\n\n... [truncated at {MAX_TEXT_CHARS} chars]"
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def mcp_tool_from_manifest(tool: dict[str, Any]) -> dict[str, Any]:
    description = tool.get("summary") or tool.get("docstring") or f"Hyper UE tool `{tool.get('name', '')}`."
    input_schema = tool.get("input_schema") or {"type": "object", "properties": {}, "additionalProperties": True}
    if isinstance(input_schema, dict):
        input_schema.setdefault("type", "object")
    return {
        "name": str(tool.get("name", "")),
        "description": str(description),
        "inputSchema": input_schema,
    }


def manifest_tools(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    return [mcp_tool_from_manifest(tool) for tool in manifest.get("tools", []) if tool.get("name")]


async def dispatch_tool(config: dict[str, Any], name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    connection = HyperConnection(
        host=str(config.get("ue5_host", "127.0.0.1")),
        port=int(config.get("ue5_port", 55557)),
    )
    try:
        response = await connection.send_command(name, arguments)
    finally:
        await connection.close()

    if response.get("success"):
        result = response.get("result", response)
        if isinstance(result, str):
            return text_result(result)
        return text_result(json.dumps(result, indent=2, ensure_ascii=False))

    error = response.get("error") or "Unknown Hyper UE bridge error"
    return text_result(f"Error: {error}", True)


def handle_request(manifest: dict[str, Any], config: dict[str, Any], request: dict[str, Any]) -> dict[str, Any] | None:
    method = request.get("method")
    request_id = request.get("id")

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        protocol_version = request.get("params", {}).get("protocolVersion", "2025-11-25")
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "protocolVersion": protocol_version,
                "capabilities": {"tools": {}},
                "serverInfo": {
                    "name": str(config.get("server_name", "hyper-ue-mcp-full")),
                    "version": str(config.get("server_version", "0.1.0")),
                },
            },
        }

    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {"tools": manifest_tools(manifest)},
        }

    if method == "tools/call":
        params = request.get("params", {})
        name = str(params.get("name", ""))
        arguments = params.get("arguments", {}) or {}
        tool_names = {str(tool.get("name", "")) for tool in manifest.get("tools", [])}
        if name not in tool_names:
            result = text_result(f"Unknown Hyper UE tool: {name}", True)
        else:
            try:
                result = asyncio.run(dispatch_tool(config, name, arguments))
            except Exception as exc:
                result = text_result(str(exc), True)
        return {"jsonrpc": "2.0", "id": request_id, "result": result}

    if request_id is None:
        return None
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": f"Unknown method: {method}"}}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--config", required=True)
    args = parser.parse_args()

    manifest = load_json(Path(args.manifest))
    config = load_json(Path(args.config))
    while True:
        request = read_message()
        if request is None:
            return 0
        response = handle_request(manifest, config, request)
        if response is not None:
            write_message(response)


if __name__ == "__main__":
    raise SystemExit(main())
