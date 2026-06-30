# Games by Hyper 2026.

"""Optional local HTTP bridge for non-MCP automation clients.

This module deliberately reuses the existing HyperConnection -> UE TCP path.
It is opt-in, localhost-only, and protected with a per-launch bearer token.
"""

from __future__ import annotations

import asyncio
import json
import os
import secrets
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from hyper_connection import HyperConnection


MAX_BODY_BYTES = 2 * 1024 * 1024
RESULT_SLOTS = 100
PIPELINE_STAGES = [
    "sync",
    "compile",
    "validate",
    "cook",
    "test",
    "package",
    "archive",
    "post_actions",
]


def _pipeline_config_path() -> Path:
    return _runtime_root() / "pipeline_config.json"


def _load_pipeline_config() -> dict:
    path = _pipeline_config_path()
    if not path.is_file():
        return {
            "source": "not_configured",
            "path": str(path),
            "stages": {},
        }
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {
            "source": "invalid",
            "path": str(path),
            "error": str(exc),
            "stages": {},
        }
    stages = payload.get("stages", {})
    if not isinstance(stages, dict):
        stages = {}
    return {
        "source": "pipeline_config.json",
        "path": str(path),
        "stages": stages,
    }


def _substitute_placeholders(value, body: dict):
    if isinstance(value, str):
        result = value
        for key, replacement in body.items():
            if isinstance(replacement, (str, int, float, bool)):
                result = result.replace(f"{{{{{key}}}}}", str(replacement))
        return result
    if isinstance(value, list):
        return [_substitute_placeholders(item, body) for item in value]
    if isinstance(value, dict):
        return {key: _substitute_placeholders(item, body) for key, item in value.items()}
    return value


def _configured_pipeline_commands(stage: str, body: dict, pipeline_config: dict) -> list[dict]:
    stages = pipeline_config.get("stages", {})
    commands = stages.get(stage) if isinstance(stages, dict) else None
    if not isinstance(commands, list):
        return []
    context = {
        "path": "/Game",
        "files": "",
        "platform": "Win64",
        "test_name": "",
        "test_filter": "",
        **body,
    }
    return _substitute_placeholders(commands, context)


def _default_pipeline_commands(stage: str, body: dict) -> list[dict]:
    files = body.get("files", "")
    test_name = body.get("test_name", "")
    test_filter = body.get("test_filter", "")
    content_path = body.get("path", "/Game")
    stage_commands = {
        "sync": [
            {"command": "source_control_operation", "params": {"operation": "sync", "files": files}},
        ],
        "compile": [
            {"command": "live_coding", "params": {"operation": "compile"}},
        ],
        "validate": [
            {"command": "validate_asset_references", "params": {"path": content_path}},
            {"command": "execute_console_command", "params": {"command": "MAP CHECK"}},
        ],
        "test": [
            {"command": "run_automation_test", "params": {"test_name": test_name, "test_filter": test_filter}},
        ] if test_name or test_filter else [],
        # Cook/package/archive are project-specific in UE. Keep named stage
        # endpoints available, but require callers to provide concrete commands
        # unless/until a project opts into a standard UAT/cook command shape.
        "cook": [],
        "package": [],
        "archive": [],
        "post_actions": [],
    }
    return list(stage_commands.get(stage, []))


def _pipeline_help(pipeline_config: dict) -> dict:
    configured_stages = [
        stage
        for stage, commands in pipeline_config.get("stages", {}).items()
        if stage in PIPELINE_STAGES and isinstance(commands, list) and commands
    ]
    return {
        "stages": PIPELINE_STAGES,
        "configured_stages": configured_stages,
        "config": {
            "source": pipeline_config.get("source"),
            "path": pipeline_config.get("path"),
            "error": pipeline_config.get("error"),
            "example_path": str(_runtime_root() / "pipeline_config.example.json"),
        },
        "endpoints": [
            "GET /pipeline",
            "GET /pipeline/config",
            "POST /pipeline/run",
            *[f"POST /pipeline/{stage}" for stage in PIPELINE_STAGES],
        ],
        "body": {
            "commands": [
                {"command": "ue_command_name", "params": {"key": "value"}},
            ],
            "commands_by_stage": {
                "compile": [
                    {"command": "live_coding", "params": {"operation": "compile"}},
                ],
            },
            "dry_run": False,
            "stop_on_error": True,
        },
        "notes": [
            "sync, compile, and validate have built-in default commands.",
            "test has a built-in command when test_name or test_filter is provided.",
            "cook, package, archive, and post_actions are exposed as named stages but require project-specific commands unless configured by the caller.",
            "All stages use the same HyperAgent UE TCP command path as MCP tools.",
        ],
    }


def _runtime_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _local_app_data() -> Path:
    override = os.environ.get("HYPERAGENT_HOME")
    if override:
        return Path(override)
    root = os.environ.get("LOCALAPPDATA")
    if root:
        return Path(root)
    return Path.home() / "AppData" / "Local"


def _instance_root() -> Path:
    root = _local_app_data() / "HyperAgent" / "Instances"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _read_json(path: Path, fallback):
    try:
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return fallback
    return fallback


def _is_port_open(host: str, port: int, timeout: float = 0.25) -> bool:
    if not port:
        return False
    import socket

    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _list_editor_instances() -> list[dict]:
    now = time.time()
    instances: list[dict] = []
    for path in sorted(_instance_root().glob("*.json")):
        payload = _read_json(path, None)
        if not isinstance(payload, dict):
            continue
        heartbeat = float(payload.get("last_heartbeat_unix") or 0)
        age = max(0, int(now - heartbeat)) if heartbeat else None
        tcp_host = payload.get("tcp_host") or "127.0.0.1"
        tcp_port = int(payload.get("tcp_port") or 0)
        payload["sidecar_path"] = str(path)
        payload["heartbeat_age_seconds"] = age
        payload["stale"] = age is None or age > 12 or not payload.get("running", False)
        payload["tcp_reachable"] = _is_port_open(tcp_host, tcp_port)
        instances.append(payload)
    return instances


def _load_manifest() -> dict:
    candidates = [
        _runtime_root() / "tool_manifest.json",
        Path(getattr(sys, "_MEIPASS", "")) / "tool_manifest.json" if getattr(sys, "_MEIPASS", "") else None,
        Path(__file__).resolve().parent / "tool_manifest.json",
    ]
    for candidate in candidates:
        if not candidate or not candidate.is_file():
            continue
        try:
            return json.loads(candidate.read_text(encoding="utf-8"))
        except Exception:
            continue
    return {
        "source": "missing_static_manifest",
        "tool_count": 0,
        "module_count": 0,
        "modules": [],
        "tools": [],
    }


class HTTPBridgeState:
    def __init__(self, host: str, port: int, ue_host: str, ue_port: int):
        self.host = host
        self.port = port
        self.ue_host = ue_host
        self.ue_port = ue_port
        self.token = secrets.token_urlsafe(32)
        self.started_at = time.time()
        self.root = _runtime_root() / "bridge"
        self.results_dir = self.root / "results"
        self.counter = 0
        self.lock = threading.Lock()
        self.manifest = _load_manifest()
        self.pipeline_config = _load_pipeline_config()
        self.remote_enabled = False
        self.root.mkdir(parents=True, exist_ok=True)
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.write_sidecars()

    def status_payload(self) -> dict:
        return {
            "name": "HyperAgent HTTP Bridge",
            "version": "0.9",
            "host": self.host,
            "port": self.port,
            "base_url": f"http://{self.host}:{self.port}",
            "remote_enabled": self.remote_enabled,
            "security": {
                "localhost_only": not self.remote_enabled,
                "auth": "per-launch bearer token",
                "note": "Remote/LAN mode is opt-in and should only be used on trusted networks or behind a secure tunnel.",
            },
            "auth": {
                "type": "bearer",
                "header": "Authorization",
                "token": self.token,
            },
            "ue_tcp": {
                "host": self.ue_host,
                "port": self.ue_port,
            },
            "tool_count": int(self.manifest.get("tool_count", 0)),
            "module_count": int(self.manifest.get("module_count", 0)),
            "started_at": self.started_at,
            "pipeline": {
                "config_source": self.pipeline_config.get("source"),
                "config_path": self.pipeline_config.get("path"),
                "configured_stages": [
                    stage
                    for stage, commands in self.pipeline_config.get("stages", {}).items()
                    if stage in PIPELINE_STAGES and isinstance(commands, list) and commands
                ],
            },
            "endpoints": [
                "GET /health",
                "GET /status",
                "GET /instances",
                "GET /logs/latest",
                "GET /capabilities",
                "GET /describe_all",
                "GET /pipeline",
                "GET /pipeline/config",
                "POST /command",
                "POST /batch",
                "POST /pipeline/run",
                *[f"POST /pipeline/{stage}" for stage in PIPELINE_STAGES],
                "GET /results/latest",
                "GET /results/result-000.json",
            ],
        }

    def write_sidecars(self) -> None:
        status = self.status_payload()
        (self.root / "bridge-status.json").write_text(json.dumps(status, indent=2), encoding="utf-8")
        (self.root / "index.json").write_text(json.dumps({
            "bridge_status": str(self.root / "bridge-status.json"),
            "results_dir": str(self.results_dir),
            "latest_result": str(self.results_dir / "latest.json"),
            "capabilities": {
                "tool_count": status["tool_count"],
                "module_count": status["module_count"],
            },
            "pipeline": status["pipeline"],
        }, indent=2), encoding="utf-8")

    def store_result(self, payload: dict) -> dict:
        with self.lock:
            slot = self.counter % RESULT_SLOTS
            self.counter += 1
        result = {
            "id": self.counter,
            "slot": slot,
            "timestamp": time.time(),
            **payload,
        }
        target = self.results_dir / f"result-{slot:03d}.json"
        latest = self.results_dir / "latest.json"
        text = json.dumps(result, indent=2, default=str)
        target.write_text(text, encoding="utf-8")
        latest.write_text(text, encoding="utf-8")
        return result


def start_http_bridge(host: str, port: int, ue_host: str, ue_port: int, *, block: bool = True, allow_remote: bool = False):
    bind_host = "127.0.0.1" if host == "localhost" else host
    if bind_host not in ("127.0.0.1", "0.0.0.0") and not allow_remote:
        raise ValueError("HTTP bridge is localhost-only unless allow_remote=True")
    if bind_host == "0.0.0.0" and not allow_remote:
        raise ValueError("Binding the HTTP bridge to LAN requires allow_remote=True")

    state = HTTPBridgeState(host=bind_host, port=port, ue_host=ue_host, ue_port=ue_port)
    state.remote_enabled = bool(bind_host != "127.0.0.1")
    state.write_sidecars()

    class Handler(BaseHTTPRequestHandler):
        server_version = "HyperAgentHTTPBridge/0.9"

        def log_message(self, fmt, *args):
            print(f"[HyperAgent HTTP] {self.address_string()} {fmt % args}", file=sys.stderr, flush=True)

        def _send_json(self, code: int, payload: dict):
            body = json.dumps(payload, indent=2, default=str).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "http://127.0.0.1")
            self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.end_headers()
            self.wfile.write(body)

        def _authorized(self) -> bool:
            header = self.headers.get("Authorization", "")
            return header == f"Bearer {state.token}"

        def _require_auth(self) -> bool:
            if self._authorized():
                return True
            self._send_json(401, {
                "success": False,
                "error": "Unauthorized. Read bridge/bridge-status.json for the per-launch bearer token.",
            })
            return False

        def _read_body(self) -> dict:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length > MAX_BODY_BYTES:
                raise ValueError(f"Request body too large; max {MAX_BODY_BYTES} bytes")
            raw = self.rfile.read(length) if length else b"{}"
            return json.loads(raw.decode("utf-8") or "{}")

        async def _send_ue_command(self, command: str, params: dict | None) -> dict:
            connection = HyperConnection(state.ue_host, state.ue_port)
            try:
                return await connection.send_command(command, params or {})
            finally:
                await connection.close()

        async def _run_stage_commands(self, commands: list[dict], stop_on_error: bool) -> list[dict]:
            results = []
            connection = HyperConnection(state.ue_host, state.ue_port)
            try:
                for index, item in enumerate(commands):
                    command = item.get("command") if isinstance(item, dict) else None
                    params = item.get("params", {}) if isinstance(item, dict) else {}
                    if not command or not isinstance(params, dict):
                        response = {
                            "success": False,
                            "error": f"Invalid command at index {index}; expected {{command: string, params: object}}",
                        }
                    else:
                        response = await connection.send_command(command, params)
                    ok = bool(response.get("success"))
                    results.append({
                        "index": index,
                        "command": command,
                        "params": params,
                        "success": ok,
                        "response": response,
                    })
                    if stop_on_error and not ok:
                        break
                return results
            finally:
                await connection.close()

        def _commands_for_stage(self, stage: str, body: dict, *, allow_direct_commands: bool) -> list[dict]:
            commands_by_stage = body.get("commands_by_stage", {})
            if isinstance(commands_by_stage, dict) and isinstance(commands_by_stage.get(stage), list):
                return commands_by_stage[stage]
            commands = body.get("commands")
            if allow_direct_commands and isinstance(commands, list):
                return commands
            configured_commands = _configured_pipeline_commands(stage, body, state.pipeline_config)
            if configured_commands:
                return configured_commands
            return _default_pipeline_commands(stage, body)

        def _stage_missing_payload(self, stage: str) -> dict:
            return {
                "success": False,
                "stage": stage,
                "skipped": True,
                "error": (
                    f"No default commands are configured for pipeline stage '{stage}'. "
                    "Pass {commands: [{command, params}]} or commands_by_stage to run project-specific work."
                ),
            }

        def do_OPTIONS(self):
            self._send_json(200, {"success": True})

        def do_GET(self):
            path = urlparse(self.path).path
            if path == "/health":
                self._send_json(200, {"success": True, "status": "ok", "tool_count": state.manifest.get("tool_count", 0)})
                return
            if not self._require_auth():
                return
            if path == "/status":
                self._send_json(200, {"success": True, "status": state.status_payload()})
            elif path == "/instances":
                self._send_json(200, {"success": True, "instances": _list_editor_instances()})
            elif path == "/logs/latest":
                instances = _list_editor_instances()
                live = next((item for item in instances if item.get("tcp_reachable") and not item.get("stale")), None)
                log_dir = Path(live.get("project_log_dir", "")) if live else None
                if not log_dir or not log_dir.is_dir():
                    self._send_json(404, {"success": False, "error": "No live editor log directory found"})
                    return
                logs = sorted(log_dir.glob("*.log"), key=lambda item: item.stat().st_mtime, reverse=True)
                if not logs:
                    self._send_json(404, {"success": False, "error": "No log files found"})
                    return
                text = logs[0].read_text(encoding="utf-8", errors="replace")
                self._send_json(200, {
                    "success": True,
                    "path": str(logs[0]),
                    "tail": text[-20000:],
                })
            elif path in ("/capabilities", "/describe_all"):
                self._send_json(200, {"success": True, "manifest": state.manifest})
            elif path == "/pipeline":
                self._send_json(200, {"success": True, "pipeline": _pipeline_help(state.pipeline_config)})
            elif path == "/pipeline/config":
                self._send_json(200, {"success": True, "pipeline_config": state.pipeline_config})
            elif path == "/results/latest":
                latest = state.results_dir / "latest.json"
                if latest.is_file():
                    self._send_json(200, json.loads(latest.read_text(encoding="utf-8")))
                else:
                    self._send_json(404, {"success": False, "error": "No results yet"})
            elif path.startswith("/results/"):
                name = path.rsplit("/", 1)[-1]
                if not name.startswith("result-") or not name.endswith(".json"):
                    self._send_json(400, {"success": False, "error": "Invalid result name"})
                    return
                target = state.results_dir / name
                if target.is_file():
                    self._send_json(200, json.loads(target.read_text(encoding="utf-8")))
                else:
                    self._send_json(404, {"success": False, "error": "Result not found"})
            else:
                self._send_json(404, {"success": False, "error": f"Unknown endpoint: {path}"})

        def do_POST(self):
            path = urlparse(self.path).path
            if not self._require_auth():
                return
            try:
                body = self._read_body()
                started = time.time()
                if path == "/command":
                    command = body.get("command")
                    params = body.get("params", {})
                    if not command or not isinstance(params, dict):
                        raise ValueError("POST /command requires {command: string, params: object}")
                    response = asyncio.run(self._send_ue_command(command, params))
                    result = state.store_result({
                        "success": bool(response.get("success")),
                        "kind": "command",
                        "command": command,
                        "params": params,
                        "duration_ms": int((time.time() - started) * 1000),
                        "response": response,
                    })
                    self._send_json(200 if result["success"] else 500, result)
                elif path == "/batch":
                    commands = body.get("commands")
                    if not isinstance(commands, list):
                        raise ValueError("POST /batch requires {commands: array}")
                    response = asyncio.run(self._send_ue_command("batch_commands", {"commands": commands}))
                    result = state.store_result({
                        "success": bool(response.get("success")),
                        "kind": "batch",
                        "command_count": len(commands),
                        "duration_ms": int((time.time() - started) * 1000),
                        "response": response,
                    })
                    self._send_json(200 if result["success"] else 500, result)
                elif path == "/pipeline/run":
                    stages = body.get("stages", PIPELINE_STAGES)
                    if not isinstance(stages, list):
                        raise ValueError("POST /pipeline/run requires stages to be an array when provided")
                    stop_on_error = bool(body.get("stop_on_error", True))
                    dry_run = bool(body.get("dry_run", False))
                    stage_results = []
                    overall_success = True
                    for stage in stages:
                        if stage not in PIPELINE_STAGES:
                            stage_result = {
                                "success": False,
                                "stage": stage,
                                "error": f"Unknown pipeline stage: {stage}",
                            }
                        else:
                            commands = self._commands_for_stage(stage, body, allow_direct_commands=False)
                            if not commands:
                                stage_result = self._stage_missing_payload(stage)
                            elif dry_run:
                                stage_result = {
                                    "success": True,
                                    "stage": stage,
                                    "dry_run": True,
                                    "command_count": len(commands),
                                    "commands": commands,
                                }
                            else:
                                command_results = asyncio.run(self._run_stage_commands(commands, stop_on_error))
                                stage_result = {
                                    "success": bool(command_results) and all(item["success"] for item in command_results),
                                    "stage": stage,
                                    "command_count": len(commands),
                                    "results": command_results,
                                }
                        stage_results.append(stage_result)
                        if not stage_result.get("success"):
                            overall_success = False
                            if stop_on_error:
                                break
                    result = state.store_result({
                        "success": overall_success,
                        "kind": "pipeline",
                        "stages": stages,
                        "dry_run": dry_run,
                        "duration_ms": int((time.time() - started) * 1000),
                        "results": stage_results,
                    })
                    self._send_json(200 if overall_success else 500, result)
                elif path.startswith("/pipeline/"):
                    stage = path.rsplit("/", 1)[-1]
                    if stage not in PIPELINE_STAGES:
                        self._send_json(404, {"success": False, "error": f"Unknown pipeline stage: {stage}"})
                        return
                    stop_on_error = bool(body.get("stop_on_error", True))
                    dry_run = bool(body.get("dry_run", False))
                    commands = self._commands_for_stage(stage, body, allow_direct_commands=True)
                    if not commands:
                        result = state.store_result({
                            "kind": "pipeline_stage",
                            "duration_ms": int((time.time() - started) * 1000),
                            **self._stage_missing_payload(stage),
                        })
                        self._send_json(501, result)
                        return
                    if dry_run:
                        result = state.store_result({
                            "success": True,
                            "kind": "pipeline_stage",
                            "stage": stage,
                            "dry_run": True,
                            "command_count": len(commands),
                            "duration_ms": int((time.time() - started) * 1000),
                            "commands": commands,
                        })
                        self._send_json(200, result)
                        return
                    command_results = asyncio.run(self._run_stage_commands(commands, stop_on_error))
                    success = bool(command_results) and all(item["success"] for item in command_results)
                    result = state.store_result({
                        "success": success,
                        "kind": "pipeline_stage",
                        "stage": stage,
                        "command_count": len(commands),
                        "duration_ms": int((time.time() - started) * 1000),
                        "results": command_results,
                    })
                    self._send_json(200 if success else 500, result)
                else:
                    self._send_json(404, {"success": False, "error": f"Unknown endpoint: {path}"})
            except Exception as exc:
                result = state.store_result({
                    "success": False,
                    "kind": "error",
                    "endpoint": path,
                    "error": str(exc),
                })
                self._send_json(400, result)

    httpd = ThreadingHTTPServer((bind_host, port), Handler)
    print(
        f"[HyperAgent] HTTP bridge listening on http://{bind_host}:{port} "
        f"(token: {state.root / 'bridge-status.json'})",
        file=sys.stderr,
        flush=True,
    )

    if block:
        try:
            httpd.serve_forever()
        finally:
            httpd.server_close()
        return None

    thread = threading.Thread(target=httpd.serve_forever, name="HyperAgentHTTPBridge", daemon=True)
    thread.start()
    return httpd, state, thread
