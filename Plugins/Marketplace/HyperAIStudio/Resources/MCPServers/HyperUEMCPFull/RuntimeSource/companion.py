# Games by Hyper 2026.

"""Standalone HyperAgent host.

This is the foundation for the pro workflow where the HyperAgent UI runs
outside Unreal, owns conversation state, and treats Unreal as a reconnectable
tool target. It serves the real WebUI and exposes a localhost bridge API that
can discover running editor instances via sidecar heartbeats.
"""

from __future__ import annotations

import json
import os
import queue
import shutil
import socket
import subprocess
import sys
import threading
import time
import uuid
import webbrowser
from collections import deque
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlparse
from urllib.request import Request, urlopen

from http_bridge import start_http_bridge


def _verbose_logging() -> bool:
    return os.environ.get("HYPERAGENT_STANDALONE_VERBOSE", "").strip().lower() in ("1", "true", "yes", "on")


def _runtime_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _module_root() -> Path:
    return Path(__file__).resolve().parent


def _repo_root() -> Path:
    return _runtime_root().parent


def _local_app_data() -> Path:
    override = os.environ.get("HYPERAGENT_HOME")
    if override:
        return Path(override)
    root = os.environ.get("LOCALAPPDATA")
    if root:
        return Path(root)
    return Path.home() / "AppData" / "Local"


def _state_root() -> Path:
    root = _local_app_data() / "HyperAgent" / "Standalone"
    root.mkdir(parents=True, exist_ok=True)
    return root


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


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")


def _write_cmd_script(name: str, lines: list[str]) -> Path:
    path = _state_root() / "runtime" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    content = "@echo off\r\n" + "\r\n".join(lines) + "\r\n"
    path.write_text(content, encoding="utf-8")
    return path


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_port_open(host: str, port: int, timeout: float = 0.25) -> bool:
    if not port:
        return False
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _http_json(url: str, token: str | None = None, timeout: float = 2.0) -> dict:
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = Request(url, headers=headers)
    try:
        with urlopen(req, timeout=timeout) as response:
            return {"success": True, "status_code": response.status, "payload": json.loads(response.read().decode("utf-8", errors="replace"))}
    except HTTPError as exc:
        return {"success": False, "status_code": exc.code, "error": exc.read().decode("utf-8", errors="replace")}
    except (URLError, OSError, TimeoutError) as exc:
        return {"success": False, "error": str(exc)}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


def _http_post_json(url: str, payload: dict | None = None, token: str | None = None, timeout: float = 10.0) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload or {}).encode("utf-8")
    req = Request(url, data=data, headers=headers, method="POST")
    try:
        with urlopen(req, timeout=timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
            return {"success": True, "status_code": response.status, "payload": json.loads(raw) if raw.strip() else {}}
    except HTTPError as exc:
        return {"success": False, "status_code": exc.code, "error": exc.read().decode("utf-8", errors="replace")}
    except (URLError, OSError, TimeoutError) as exc:
        return {"success": False, "error": str(exc)}
    except Exception as exc:
        return {"success": False, "error": str(exc)}


def _find_executable(names: list[str], extra_paths: list[Path] | None = None) -> str:
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    for path in extra_paths or []:
        try:
            if path.is_file():
                return str(path)
        except OSError:
            continue
    return ""


def _local_agent_specs() -> list[dict]:
    user_profile = Path(os.environ.get("USERPROFILE", str(Path.home())))
    app_data = Path(os.environ.get("APPDATA", user_profile / "AppData" / "Roaming"))
    local_app_data = Path(os.environ.get("LOCALAPPDATA", user_profile / "AppData" / "Local"))

    specs = [
        {
            "id": "copilot",
            "name": "GitHub Copilot",
            "description": "GitHub Copilot CLI via ACP. Uses HyperAgent MCP tools for Unreal editor actions.",
            "protocol": "acp",
            "commands": ["github-copilot", "github-copilot.exe", "copilot", "copilot.cmd"],
            "extra_paths": [
                app_data / "npm" / "copilot.cmd",
                app_data / "npm" / "github-copilot.cmd",
                local_app_data / "Programs" / "GitHub Copilot" / "github-copilot.exe",
            ],
        },
        {
            "id": "claude_code",
            "name": "Claude Code",
            "description": "Anthropic Claude Code via the Claude Agent ACP adapter.",
            "protocol": "acp",
            "commands": ["claude", "claude.exe", "claude.cmd"],
            "extra_paths": [
                app_data / "npm" / "claude.cmd",
                local_app_data / "Programs" / "Claude" / "claude.exe",
                user_profile / ".local" / "bin" / "claude.exe",
            ],
            "adapter_commands": ["claude-agent-acp", "claude-agent-acp.cmd", "claude-code-acp", "claude-code-acp.cmd"],
            "adapter_extra_paths": [
                app_data / "npm" / "claude-agent-acp.cmd",
                app_data / "npm" / "claude-code-acp.cmd",
            ],
            "npx_commands": ["npx", "npx.cmd"],
            "npx_extra_paths": [app_data / "npm" / "npx.cmd"],
        },
        {
            "id": "gemini",
            "name": "Gemini CLI",
            "description": "Google Gemini CLI via ACP.",
            "protocol": "acp",
            "commands": ["gemini", "gemini.cmd"],
            "extra_paths": [app_data / "npm" / "gemini.cmd"],
        },
        {
            "id": "codex",
            "name": "OpenAI Codex",
            "description": "OpenAI Codex via the public Codex ACP adapter.",
            "protocol": "acp",
            "commands": ["codex-acp", "codex-acp.cmd"],
            "extra_paths": [app_data / "npm" / "codex-acp.cmd"],
            "cli_commands": ["codex", "codex.cmd"],
            "cli_extra_paths": [app_data / "npm" / "codex.cmd"],
            "npx_commands": ["npx", "npx.cmd"],
            "npx_extra_paths": [app_data / "npm" / "npx.cmd"],
        },
    ]

    for spec in specs:
        if spec["id"] == "codex":
            acp_path = _find_executable(spec["commands"], spec["extra_paths"])
            cli_path = _find_executable(spec["cli_commands"], spec["cli_extra_paths"])
            npx_path = _find_executable(spec["npx_commands"], spec["npx_extra_paths"])
            spec["executablePath"] = acp_path or cli_path
            spec["connectExecutablePath"] = acp_path
            spec["npxPath"] = npx_path
            spec["connectable"] = bool(acp_path or (cli_path and npx_path))
            if cli_path and not acp_path and not npx_path:
                spec["unavailableReason"] = (
                    "Codex CLI is installed, but Node.js/npx is missing so HyperAgent cannot "
                    "launch the Codex ACP adapter."
                )
        elif spec["id"] == "claude_code":
            cli_path = _find_executable(spec["commands"], spec["extra_paths"])
            adapter_path = _find_executable(spec["adapter_commands"], spec["adapter_extra_paths"])
            npx_path = _find_executable(spec["npx_commands"], spec["npx_extra_paths"])
            spec["executablePath"] = cli_path
            spec["connectExecutablePath"] = adapter_path
            spec["npxPath"] = npx_path
            spec["connectable"] = bool(cli_path and (adapter_path or npx_path))
            if cli_path and not spec["connectable"]:
                spec["unavailableReason"] = (
                    "Claude Code is installed, but Node.js/npx or claude-agent-acp is missing so "
                    "HyperAgent cannot launch the Claude Agent ACP adapter."
                )
        else:
            spec["executablePath"] = _find_executable(spec["commands"], spec["extra_paths"])
            spec["connectable"] = True
    return specs


def _mcp_server_command() -> tuple[str, list[str]]:
    if getattr(sys, "frozen", False):
        return str(Path(sys.executable).resolve()), []
    return sys.executable, [str(_module_root() / "server.py")]


def _agent_launch(agent_id: str, working_directory: str) -> tuple[str, list[str], str]:
    specs = {spec["id"]: spec for spec in _local_agent_specs()}
    spec = specs.get(agent_id)
    if not spec or not spec.get("executablePath"):
        raise RuntimeError(f"{agent_id} is not installed or not on PATH.")

    exe = str(spec["executablePath"])
    mcp_command, mcp_args = _mcp_server_command()

    if agent_id == "copilot":
        config = {
            "mcpServers": {
                "ue5": {
                    "command": mcp_command,
                    "args": mcp_args,
                    "env": {},
                }
            }
        }
        config_path = _state_root() / "runtime" / "hyperagent-mcp.json"
        _write_json(config_path, config)
        # Standalone injects MCP tools during session/new. Passing an extra MCP
        # config at process launch makes Copilot validate unrelated/global MCP
        # entries too early, which can leave the UI connected to tools but with
        # no usable chat agent.
        command_line = subprocess.list2cmdline([exe, "--acp", "--add-dir", working_directory])
        args = ["/d", "/s", "/c", command_line]
        return "cmd.exe", args, working_directory

    if agent_id == "claude_code":
        adapter_exe = spec.get("connectExecutablePath")
        npx_path = spec.get("npxPath")
        cache_dir = _state_root() / "runtime" / "npm-cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        claude_path = str(exe)
        script_lines: list[str] = []
        if claude_path.lower().endswith((".exe", ".cmd", ".bat")):
            script_lines.append(f'set "CLAUDE_CODE_EXECUTABLE={claude_path}"')
        script_lines.append(f'set "npm_config_cache={cache_dir}"')
        if adapter_exe:
            script_lines.append(subprocess.list2cmdline([str(adapter_exe)]))
        elif npx_path:
            script_lines.append(subprocess.list2cmdline([str(npx_path), "--yes", "@agentclientprotocol/claude-agent-acp@latest"]))
        else:
            raise RuntimeError(spec.get("unavailableReason") or "Claude Agent ACP adapter is not available.")
        script_path = _write_cmd_script("launch-claude-agent-acp.cmd", script_lines)
        return "cmd.exe", ["/d", "/c", str(script_path)], working_directory

    if agent_id == "gemini":
        return "cmd.exe", ["/c", "gemini", "--acp", "--model", "auto"], working_directory

    if agent_id == "codex":
        acp_exe = spec.get("connectExecutablePath")
        npx_path = spec.get("npxPath")
        script_lines: list[str] = []
        if acp_exe:
            script_lines.append(subprocess.list2cmdline([str(acp_exe)]))
        elif npx_path:
            cache_dir = _state_root() / "runtime" / "npm-cache"
            cache_dir.mkdir(parents=True, exist_ok=True)
            script_lines.append(f'set "npm_config_cache={cache_dir}"')
            script_lines.append(subprocess.list2cmdline([str(npx_path), "--yes", "@zed-industries/codex-acp@latest"]))
        else:
            raise RuntimeError(spec.get("unavailableReason") or "Codex ACP adapter is not available.")
        script_path = _write_cmd_script("launch-codex-acp.cmd", script_lines)
        return "cmd.exe", ["/d", "/c", str(script_path)], working_directory

    raise RuntimeError(f"Unsupported standalone ACP agent: {agent_id}")


class StandaloneACPClient:
    def __init__(self):
        self.process: subprocess.Popen | None = None
        self.reader: threading.Thread | None = None
        self.stderr_reader: threading.Thread | None = None
        self.lock = threading.Lock()
        self.next_id = 1
        self.pending: dict[int, dict] = {}
        self.state = "Disconnected"
        self.agent_id = ""
        self.session_id = ""
        self.available_models: list[dict] = []
        self.current_model_id = ""
        self.available_modes: list[dict] = [{"id": "agent", "name": "Agent"}]
        self.current_mode_id = "agent"
        self.config_option_ids: set[str] = set()
        self.config_option_values: dict[str, set[str]] = {}
        self.reasoning_config_id = ""
        self.current_effort_id = ""
        self.output_chunks: "queue.Queue[dict]" = queue.Queue()
        self.working_directory = ""
        self.stderr_lines = deque(maxlen=40)
        self.stdout_lines = deque(maxlen=40)
        self.last_launch_command = ""

    def is_connected(self) -> bool:
        self.refresh_process_state()
        return self.process is not None and self.process.poll() is None and self.state in ("Ready", "InSession", "Prompting")

    def refresh_process_state(self) -> str:
        if self.process and self.process.poll() is not None and self.state not in ("Disconnected", "Error"):
            self.state = "Error"
        return self.state

    def _send(self, payload: dict) -> None:
        if not self.process or not self.process.stdin:
            raise RuntimeError("ACP process is not running.")
        line = json.dumps(payload, separators=(",", ":")) + "\n"
        self.process.stdin.write(line)
        self.process.stdin.flush()

    def _request(self, method: str, params: dict | None = None, timeout: float = 30.0) -> dict:
        with self.lock:
            request_id = self.next_id
            self.next_id += 1
            event = threading.Event()
            self.pending[request_id] = {"event": event, "response": None, "method": method}
        self._send({"jsonrpc": "2.0", "id": request_id, "method": method, "params": params or {}})
        deadline = time.time() + timeout
        while not event.wait(0.1):
            if self.process and self.process.poll() is not None:
                with self.lock:
                    self.pending.pop(request_id, None)
                raise RuntimeError(self._format_process_error(f"ACP process exited before {method} completed."))
            if time.time() >= deadline:
                with self.lock:
                    self.pending.pop(request_id, None)
                raise TimeoutError(self._format_process_error(f"Timed out waiting for ACP {method}."))
        response = self.pending.pop(request_id, {}).get("response")
        if not isinstance(response, dict):
            raise RuntimeError(f"Invalid ACP response for {method}.")
        if "error" in response:
            error = response.get("error") or {}
            raise RuntimeError(error.get("message") or str(error))
        return response.get("result") or {}

    def _notification(self, method: str, params: dict | None = None) -> None:
        self._send({"jsonrpc": "2.0", "method": method, "params": params or {}})

    def _collect_config_values(self, values: list) -> set[str]:
        collected: set[str] = set()
        for item in values:
            if not isinstance(item, dict):
                continue
            value = item.get("value")
            if isinstance(value, str) and value:
                collected.add(value)
            nested = item.get("options")
            if isinstance(nested, list):
                collected.update(self._collect_config_values(nested))
        return collected

    def _parse_config_options(self, result: dict) -> None:
        options = result.get("configOptions")
        if not isinstance(options, list):
            return
        self.config_option_ids.clear()
        self.config_option_values.clear()
        self.reasoning_config_id = ""
        for option in options:
            if not isinstance(option, dict):
                continue
            option_id = str(option.get("id") or "").lower()
            if not option_id:
                continue
            self.config_option_ids.add(option_id)
            values = option.get("options")
            if isinstance(values, list):
                self.config_option_values[option_id] = self._collect_config_values(values)
            current_value = option.get("currentValue")
            if isinstance(current_value, str):
                if option_id == "model":
                    self.current_model_id = current_value
                elif option_id == "mode":
                    self.current_mode_id = current_value
                elif option_id == "effort":
                    self.current_effort_id = current_value
            probe = " ".join(
                str(option.get(key) or "").lower()
                for key in ("id", "name", "category")
            )
            if not self.reasoning_config_id and (
                option_id == "effort"
                or "reasoning" in probe
                or "thinking" in probe
                or "thought" in probe
            ):
                self.reasoning_config_id = option_id

    def _map_effort(self, effort: str) -> str:
        if not self.reasoning_config_id:
            return ""
        allowed = self.config_option_values.get(self.reasoning_config_id) or set()

        def is_allowed(value: str) -> bool:
            return bool(value) and (not allowed or value in allowed)

        requested = (effort or "low").strip().lower()
        if requested == "off":
            return "default" if is_allowed("default") else ""
        if requested == "max":
            for candidate in ("max", "xhigh", "high", "default"):
                if is_allowed(candidate):
                    return candidate
            return ""
        if is_allowed(requested):
            return requested
        return "default" if is_allowed("default") else ""

    def _set_config_option(self, session_id: str, config_id: str, value: str) -> None:
        if not session_id or not config_id or not value:
            return
        result = self._request(
            "session/set_config_option",
            {"sessionId": session_id, "configId": config_id, "value": value},
            timeout=15.0,
        )
        self._parse_config_options(result)

    def _reader_loop(self) -> None:
        if not self.process or not self.process.stdout:
            return
        for raw in self.process.stdout:
            try:
                message = json.loads(raw)
            except Exception:
                text = raw.strip()
                if text:
                    self.stdout_lines.append(text)
                continue
            if "id" in message and ("result" in message or "error" in message):
                with self.lock:
                    pending = self.pending.get(int(message["id"]))
                    if pending:
                        pending["response"] = message
                        pending["event"].set()
                continue
            method = str(message.get("method") or "")
            params = message.get("params") if isinstance(message.get("params"), dict) else {}
            if "id" in message and method:
                self._handle_server_request(message["id"], method, params)
            elif method:
                self._handle_notification(method, params)

    def _handle_server_request(self, request_id, method: str, params: dict) -> None:
        if method == "roots/list":
            path = self.working_directory.replace("\\", "/")
            if path and not path.startswith("/"):
                path = "/" + path
            result = {"roots": [{"uri": f"file://{path}", "name": Path(self.working_directory).name}]} if path else {"roots": []}
        elif "permission" in method.lower() or isinstance(params.get("options"), list):
            options = params.get("options") or []
            option_id = "allow_once"
            for option in options:
                if isinstance(option, dict) and option.get("optionId") in ("allow_once", "allow_always"):
                    option_id = option["optionId"]
                    break
            result = {"outcome": {"optionId": option_id, "outcome": "selected"}}
        else:
            result = {}
        self._send({"jsonrpc": "2.0", "id": request_id, "result": result})

    def _handle_notification(self, method: str, params: dict) -> None:
        if method not in ("session/update", "notifications/message", "$/progress"):
            return
        update = params.get("update") if isinstance(params.get("update"), dict) else params
        text = ""
        content = update.get("content")
        if isinstance(content, str):
            text = content
        elif isinstance(content, dict):
            text = str(content.get("text") or content.get("value") or "")
        elif isinstance(content, list):
            text = "".join(str(item.get("text") or item.get("value") or "") if isinstance(item, dict) else str(item) for item in content)
        elif isinstance(update.get("text"), str):
            text = update["text"]
        elif isinstance(update.get("delta"), str):
            text = update["delta"]
        elif isinstance(update.get("message"), str):
            text = update["message"]
        if text:
            self.output_chunks.put({"type": "text", "text": text})

    def _stderr_loop(self) -> None:
        if not self.process or not self.process.stderr:
            return
        for raw in self.process.stderr:
            text = raw.strip()
            if text:
                self.stderr_lines.append(text)

    def _format_process_error(self, message: str) -> str:
        parts = [message]
        return_code = self.process.poll() if self.process else None
        if return_code is not None:
            parts.append(f"Exit code: {return_code}")
        if self.stderr_lines:
            parts.append("ACP stderr:\n" + "\n".join(list(self.stderr_lines)[-8:]))
        if self.stdout_lines:
            parts.append("ACP stdout:\n" + "\n".join(list(self.stdout_lines)[-8:]))
        if self.last_launch_command and _verbose_logging():
            parts.append(f"Command: {self.last_launch_command}")
        return "\n\n".join(parts)

    def connect(self, agent_id: str, working_directory: str) -> dict:
        self.disconnect()
        executable, args, cwd = _agent_launch(agent_id, working_directory)
        self.stderr_lines.clear()
        self.stdout_lines.clear()
        self.last_launch_command = subprocess.list2cmdline([executable, *args])
        self.working_directory = cwd
        self.agent_id = agent_id
        self.state = "Connecting"
        self.process = subprocess.Popen(
            [executable, *args],
            cwd=cwd or None,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        self.reader = threading.Thread(target=self._reader_loop, name="HyperAgentStandaloneACP", daemon=True)
        self.reader.start()
        self.stderr_reader = threading.Thread(target=self._stderr_loop, name="HyperAgentStandaloneACPStderr", daemon=True)
        self.stderr_reader.start()

        init = {
            "protocolVersion": 1,
            "clientInfo": {"name": "HyperAgent Standalone", "version": "0.9"},
            "capabilities": {
                "fs": {"readTextFile": True, "writeTextFile": True},
                "terminal": False,
                "auth": {"terminal": True},
            },
        }
        try:
            self._request("initialize", init, timeout=45.0)
            self.state = "Ready"
            return {"success": True, "agentId": agent_id}
        except Exception:
            self.state = "Error"
            raise

    def disconnect(self) -> None:
        if self.process and self.process.poll() is None:
            try:
                self.process.terminate()
            except Exception:
                pass
        self.process = None
        self.reader = None
        self.stderr_reader = None
        self.session_id = ""
        self.state = "Disconnected"
        self.available_models = []
        self.current_model_id = ""
        self.current_mode_id = "agent"
        self.config_option_ids.clear()
        self.config_option_values.clear()
        self.reasoning_config_id = ""
        self.current_effort_id = ""

    def ensure_session(self) -> str:
        if self.state == "InSession" and self.session_id:
            return self.session_id
        if self.state != "Ready":
            raise RuntimeError("ACP agent is not ready.")
        mcp_command, mcp_args = _mcp_server_command()
        params = {
            "cwd": self.working_directory,
            "mcpServers": [{"name": "hyper", "command": mcp_command, "args": mcp_args, "env": []}],
            "instructions": (
                "You are HyperAgent Standalone. Use the provided HyperAgent MCP tools for Unreal Engine editor actions. "
                "For unfamiliar domains, use recommend_toolsets/list_toolsets/describe_toolset to choose the focused workflow before editing. "
                "For project-specific questions, use answer_project_question. For debugging, use diagnose_unreal_issue or diagnose_blueprint before retrying fixes. "
                "For whole-domain edits, use author_*_plan tools: author_blueprint_plan, author_scene_plan, author_widget_plan, author_material_plan, author_lighting_plan, author_animation_plan, author_sequence_plan, author_input_plan, author_ai_plan, author_pcg_plan, author_niagara_plan, author_audio_plan, author_physics_plan, author_networking_plan, and author_data_plan. For multi-function Blueprint creation, use build_blueprint_graph_batch to defer intermediate compiles and compile once at the end."
            ),
        }
        result = self._request("session/new", params, timeout=45.0)
        self.session_id = str(result.get("sessionId") or uuid.uuid4().hex)
        models = result.get("models") if isinstance(result.get("models"), dict) else {}
        self.current_model_id = str(models.get("currentModelId") or "")
        self.available_models = [
            {"id": item.get("modelId") or item.get("id"), "name": item.get("name") or item.get("modelId") or item.get("id"), "tier": item.get("tier", ""), "costMultiplier": item.get("costMultiplier", 1)}
            for item in models.get("availableModels", [])
            if isinstance(item, dict)
        ]
        modes = result.get("modes") if isinstance(result.get("modes"), dict) else {}
        self.current_mode_id = str(modes.get("currentModeId") or self.current_mode_id or "agent")
        self.available_modes = [
            {"id": item.get("id") or item.get("modeId"), "name": item.get("name") or item.get("id") or item.get("modeId")}
            for item in modes.get("availableModes", [])
            if isinstance(item, dict)
        ] or self.available_modes
        self._parse_config_options(result)
        self.state = "InSession"
        return self.session_id

    def prompt(self, text: str, effort: str = "low", timeout: float = 300.0) -> str:
        session_id = self.ensure_session()
        self.state = "Prompting"
        while not self.output_chunks.empty():
            try:
                self.output_chunks.get_nowait()
            except queue.Empty:
                break
        effort_value = self._map_effort(effort)
        if effort_value and effort_value != self.current_effort_id:
            try:
                self._set_config_option(session_id, self.reasoning_config_id, effort_value)
                self.current_effort_id = effort_value
            except Exception as exc:
                if "method not found" in str(exc).lower() or "unknown method" in str(exc).lower():
                    self.reasoning_config_id = ""
                elif _verbose_logging():
                    self.stderr_lines.append(f"session/set_config_option failed: {exc}")
        params = {
            "sessionId": session_id,
            "prompt": [{"type": "text", "text": text}],
            "options": {"stream": True},
        }
        try:
            result = self._request("session/prompt", params, timeout=timeout)
            final_text = str(result.get("text") or "")
            chunks: list[str] = []
            while not self.output_chunks.empty():
                item = self.output_chunks.get_nowait()
                if item.get("type") == "text":
                    chunks.append(item.get("text", ""))
            self.state = "InSession"
            return final_text or "".join(chunks).strip() or "Prompt completed."
        except Exception:
            self.state = "InSession"
            raise


def _webui_root_candidates() -> list[Path]:
    candidates = [
        _repo_root() / "Resources" / "WebUI",
        _repo_root() / "Source" / "WebUI" / "build",
        _runtime_root() / "WebUI",
        _runtime_root() / "Resources" / "WebUI",
        _runtime_root().parent / "Resources" / "WebUI",
        _module_root() / "WebUI",
        _module_root() / "Resources" / "WebUI",
        _module_root().parent / "Resources" / "WebUI",
    ]
    unique: list[Path] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = str(candidate)
        if key not in seen:
            unique.append(candidate)
            seen.add(key)
    return unique


def _find_webui_root() -> Path | None:
    for candidate in _webui_root_candidates():
        if (candidate / "index.html").is_file():
            return candidate
    return None


def _webui_missing_error() -> dict:
    return {
        "success": False,
        "error": "WebUI build not found. The packaged plugin should include Resources/WebUI or MCPServer/WebUI.",
        "checked_paths": [str(path) for path in _webui_root_candidates()],
    }


def _content_type(path: Path) -> str:
    suffix = path.suffix.lower()
    return {
        ".html": "text/html; charset=utf-8",
        ".js": "application/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".svg": "image/svg+xml",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".ico": "image/x-icon",
        ".woff": "font/woff",
        ".woff2": "font/woff2",
    }.get(suffix, "application/octet-stream")


def _load_sessions() -> dict:
    return _read_json(_state_root() / "sessions.json", {"sessions": [], "messages": {}})


def _save_sessions(payload: dict) -> None:
    _write_json(_state_root() / "sessions.json", payload)


def _session_info(session: dict, messages: list[dict]) -> dict:
    return {
        "sessionId": session["sessionId"],
        "title": session.get("title") or "New Chat",
        "createdAt": session.get("createdAt") or _now_iso(),
        "messageCount": len(messages),
        "isStreaming": False,
    }


def _display_text_for_prompt(text: str) -> str:
    """Keep internal automation payloads readable when the standalone UI reloads."""
    if "RAW_SELECTION_JSON" in text or text.lstrip().startswith("AI Auto Comment"):
        return "AI Auto Comment\n\nCommenting the selected Blueprint nodes using the right-click selection context."
    if len(text) > 6000 and ("nodeGuid" in text or "node_id" in text or "/Game/" in text):
        return "Large Unreal context payload\n\nInternal tool context hidden for readability."
    return text


def _normalize_path_text(path: str) -> str:
    return path.strip().strip('"').strip("'")


def _project_info_from_uproject(uproject_path: str) -> dict | None:
    clean = _normalize_path_text(uproject_path)
    if not clean:
        return None
    path = Path(clean)
    if path.suffix.lower() != ".uproject":
        return None
    payload = _read_json(path, {}) if path.is_file() else {}
    return {
        "project_name": path.stem,
        "project_dir": str(path.parent),
        "uproject_path": str(path),
        "exists": path.is_file(),
        "engine_association": payload.get("EngineAssociation", "") if isinstance(payload, dict) else "",
        "source": "history",
    }


def _engine_root_to_editor(root: Path) -> Path:
    return root / "Engine" / "Binaries" / "Win64" / "UnrealEditor.exe"


def _unreal_editor_candidates(engine_path: str = "") -> list[Path]:
    candidates: list[Path] = []
    explicit = _normalize_path_text(engine_path)
    if explicit:
        path = Path(explicit)
        candidates.extend([
            path,
            path / "UnrealEditor.exe",
            _engine_root_to_editor(path),
        ])

    for env_name in ("UNREAL_EDITOR_EXE", "UNREAL_ENGINE_ROOT", "UE_ROOT", "UE_5_7", "UE_5.7"):
        value = os.environ.get(env_name)
        if value:
            path = Path(_normalize_path_text(value))
            candidates.extend([
                path,
                path / "UnrealEditor.exe",
                _engine_root_to_editor(path),
            ])

    for root in (
        Path(r"C:\Program Files\Epic Games"),
        Path(r"D:\Epic Games"),
        Path(r"E:\Epic Games"),
    ):
        if root.is_dir():
            for engine_dir in sorted(root.glob("UE_*"), reverse=True):
                candidates.append(_engine_root_to_editor(engine_dir))

    unique: list[Path] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = str(candidate)
        if key not in seen:
            unique.append(candidate)
            seen.add(key)
    return unique


def _find_unreal_editor(engine_path: str = "") -> Path | None:
    for candidate in _unreal_editor_candidates(engine_path):
        if candidate.is_file():
            return candidate
    return None


class StandaloneState:
    def __init__(self, host: str, port: int, bridge_port: int, ue_host: str, ue_port: int):
        self.host = host
        self.port = port
        self.bridge_port = bridge_port
        self.ue_host = ue_host
        self.ue_port = ue_port
        self.acp = StandaloneACPClient()
        self.started_at = time.time()
        self.state_path = _state_root() / "state.json"
        self.persist()

    def persist(self) -> None:
        state = self.load_state()
        if self.acp.is_connected():
            state["selected_agent_id"] = self.acp.agent_id
        state.update({
            "schema": "hyperagent.standalone_host.v1",
            "host": self.host,
            "port": self.port,
            "base_url": f"http://{self.host}:{self.port}",
            "http_bridge_port": self.bridge_port,
            "started_at": self.started_at,
            "updated_at": _now_iso(),
            "active_agent_id": self.acp.agent_id if self.acp.is_connected() else "",
            "agent_state": self.acp.refresh_process_state(),
        })
        _write_json(self.state_path, state)

    def load_state(self) -> dict:
        return _read_json(self.state_path, {})

    def selected_agent_id(self) -> str:
        state = self.load_state()
        return str(state.get("selected_agent_id") or state.get("active_agent_id") or "")

    def remember_agent_id(self, agent_id: str) -> None:
        agent_id = str(agent_id or "").strip()
        if not agent_id:
            return
        state = self.load_state()
        state["selected_agent_id"] = agent_id
        state["selected_agent_at"] = _now_iso()
        _write_json(self.state_path, state)

    def selected_instance_id(self) -> str:
        return str(self.load_state().get("selected_instance_id") or "")

    def remote_config(self) -> dict:
        state = self.load_state()
        return {
            "url": str(state.get("remote_url") or ""),
            "has_token": bool(state.get("remote_token")),
            "token": str(state.get("remote_token") or ""),
            "updated_at": state.get("remote_updated_at", ""),
        }

    def save_remote_config(self, url: str, token: str) -> dict:
        url = url.strip().rstrip("/")
        if url and not (url.startswith("http://") or url.startswith("https://")):
            return {"success": False, "error": "Remote URL must start with http:// or https://"}
        state = self.load_state()
        state["remote_url"] = url
        state["remote_token"] = token.strip()
        state["remote_updated_at"] = _now_iso()
        _write_json(self.state_path, state)
        return {"success": True, "remote": self.remote_config()}

    def _project_history(self) -> list[str]:
        state = self.load_state()
        history = state.get("project_history", [])
        return [str(item) for item in history if isinstance(item, str)]

    def remember_project(self, uproject_path: str) -> None:
        project = _project_info_from_uproject(uproject_path)
        if not project:
            return
        path = project["uproject_path"]
        state = self.load_state()
        history = [item for item in self._project_history() if item != path]
        history.insert(0, path)
        state["project_history"] = history[:20]
        state["last_project_path"] = path
        state["project_history_updated_at"] = _now_iso()
        _write_json(self.state_path, state)

    def list_projects(self) -> list[dict]:
        projects: dict[str, dict] = {}
        for item in self._project_history():
            project = _project_info_from_uproject(item)
            if project:
                projects[project["uproject_path"]] = project

        for instance in self.list_instances():
            uproject_path = instance.get("uproject_path")
            project = _project_info_from_uproject(str(uproject_path or ""))
            if not project:
                continue
            existing = projects.get(project["uproject_path"], project)
            existing.update({
                "project_name": instance.get("project_name") or project["project_name"],
                "source": instance.get("source", "instance"),
                "instance_id": instance.get("instance_id", ""),
                "running": bool(instance.get("tcp_reachable") and not instance.get("stale")),
                "stale": bool(instance.get("stale")),
                "heartbeat_age_seconds": instance.get("heartbeat_age_seconds"),
            })
            projects[project["uproject_path"]] = existing

        return sorted(projects.values(), key=lambda item: (not bool(item.get("running")), item.get("project_name", "")))

    def launch_project(self, uproject_path: str, engine_path: str = "") -> dict:
        project = _project_info_from_uproject(uproject_path)
        if not project:
            return {"success": False, "error": "Enter a valid .uproject path."}
        if not project["exists"]:
            return {"success": False, "error": f"Project file not found: {project['uproject_path']}"}

        editor = _find_unreal_editor(engine_path)
        if not editor:
            checked = [str(path) for path in _unreal_editor_candidates(engine_path)]
            return {
                "success": False,
                "error": "Could not find UnrealEditor.exe. Enter the UE install folder or UnrealEditor.exe path.",
                "checked_paths": checked,
            }

        try:
            subprocess.Popen([str(editor), project["uproject_path"]], cwd=str(editor.parent), close_fds=True)
        except Exception as exc:
            return {"success": False, "error": f"Failed to launch Unreal Editor: {exc}"}

        self.remember_project(project["uproject_path"])
        return {
            "success": True,
            "message": "Launching Unreal Editor. It will appear in Active Unreal projects after HyperAgent starts in the editor.",
            "project": project,
            "editor_path": str(editor),
        }

    def select_instance(self, instance_id: str) -> dict:
        instances = self.list_instances()
        match = next((item for item in instances if item.get("instance_id") == instance_id), None)
        if not match:
            return {"success": False, "error": f"Editor instance not found: {instance_id}"}
        state = self.load_state()
        state["selected_instance_id"] = instance_id
        state["selected_at"] = _now_iso()
        state["active_agent_id"] = self.acp.agent_id if self.acp.is_connected() else ""
        state["agent_state"] = self.acp.refresh_process_state()
        _write_json(self.state_path, state)
        return {"success": True, "instance": match}

    def list_instances(self) -> list[dict]:
        now = time.time()
        items: list[dict] = []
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
            webui_port = int(payload.get("webui_port") or 0)
            payload["webui_reachable"] = _is_port_open("127.0.0.1", webui_port) if webui_port else False
            payload["source"] = "local"
            items.append(payload)
        remote = self.remote_config()
        if remote["url"] and remote["token"]:
            response = _http_json(f"{remote['url']}/instances", token=remote["token"])
            if response.get("success") and isinstance(response.get("payload"), dict):
                for item in response["payload"].get("instances", []):
                    if not isinstance(item, dict):
                        continue
                    item["source"] = "remote"
                    item["remote_url"] = remote["url"]
                    item["instance_id"] = f"remote:{remote['url']}:{item.get('instance_id', '')}"
                    items.append(item)
        return self._dedupe_instances(items)

    def _dedupe_instances(self, items: list[dict]) -> list[dict]:
        def instance_key(item: dict) -> str:
            source = str(item.get("source") or "local")
            path = str(item.get("uproject_path") or item.get("project_dir") or "").lower()
            if path:
                return f"{source}:{path}"
            return f"{source}:{item.get('instance_id', '')}"

        def rank(item: dict) -> tuple[int, int, int, str]:
            ready = bool(item.get("tcp_reachable") and not item.get("stale"))
            reachable = bool(item.get("tcp_reachable"))
            age = item.get("heartbeat_age_seconds")
            age_value = int(age) if isinstance(age, int) else 999999
            return (
                0 if ready else 1,
                0 if reachable else 1,
                age_value,
                str(item.get("project_name") or ""),
            )

        deduped: dict[str, dict] = {}
        for item in items:
            key = instance_key(item)
            existing = deduped.get(key)
            if existing is None or rank(item) < rank(existing):
                deduped[key] = item
        return sorted(deduped.values(), key=rank)

    def selected_instance(self) -> dict | None:
        selected = self.selected_instance_id()
        instances = self.list_instances()
        if selected:
            match = next((item for item in instances if item.get("instance_id") == selected), None)
            if match:
                return match
        return next((item for item in instances if item.get("tcp_reachable") and not item.get("stale")), None)

    def status(self) -> dict:
        self.persist()
        selected = self.selected_instance()
        selected_id = selected.get("instance_id", "") if selected else self.selected_instance_id()
        return {
            "success": True,
            "mode": "standalone",
            "name": "HyperAgent Standalone",
            "version": "0.9",
            "started_at": self.started_at,
            "uptime_seconds": int(time.time() - self.started_at),
            "state_dir": str(_state_root()),
            "instance_dir": str(_instance_root()),
            "selected_instance_id": selected_id,
            "selected_instance": selected,
            "instances": self.list_instances(),
            "remote": self.remote_config(),
            "active_agent_id": self.acp.agent_id if self.acp.is_connected() else "",
            "agent_state": self.acp.state,
        }


def _default_setup_status(state: StandaloneState) -> dict:
    selected = state.selected_instance()
    editor_ready = bool(selected and selected.get("tcp_reachable") and not selected.get("stale"))
    agent_state = state.acp.refresh_process_state()
    agent_ready = state.acp.is_connected()
    selected_agent_id = state.acp.agent_id if agent_ready else state.selected_agent_id()
    return {
        "hasLicense": False,
        "hasLicenseKey": False,
        "licenseTier": "",
        "agentConnected": agent_ready,
        "chatAgentConnected": agent_ready,
        "mcpBackendConnected": editor_ready,
        "runtimeConnected": editor_ready,
        "agentState": agent_state,
        "activeAgentId": selected_agent_id,
        "directMCPMode": False,
        "serverFound": editor_ready,
        "serverPath": selected.get("plugin_dir", "") if selected else "",
        "hasKnowledge": False,
        "assetCount": 0,
        "stepsComplete": (2 if editor_ready and agent_ready else 1 if editor_ready else 0),
        "totalSteps": 2,
        "isFullySetup": editor_ready and agent_ready,
    }


def _standalone_editor_ready(state: StandaloneState) -> bool:
    selected = state.selected_instance()
    return bool(selected and selected.get("tcp_reachable") and not selected.get("stale"))


def _standalone_agent_registry(state: StandaloneState) -> list[dict]:
    editor_ready = _standalone_editor_ready(state)
    selected = state.selected_instance() or {}
    project_name = selected.get("project_name") or "selected Unreal project"
    agents = [{
        "id": "mcp_server",
        "name": "HyperAgent MCP Server",
        "description": f"External UI controlling {project_name}. Tools route to the selected Unreal editor target.",
        "protocol": "mcp",
        "installed": True,
        "executablePath": selected.get("plugin_dir", "") if selected else str(_runtime_root()),
        "active": False,
        "connected": editor_ready,
        "version": "0.9",
        "connectedVia": "standalone",
    }]
    for spec in _local_agent_specs():
        installed = bool(spec.get("executablePath"))
        agent_id = spec["id"]
        agents.append({
            "id": agent_id,
            "name": spec["name"],
            "description": spec["description"],
            "protocol": spec["protocol"],
            "installed": installed,
            "executablePath": spec.get("executablePath", ""),
            "active": state.acp.agent_id == agent_id and state.acp.is_connected(),
            "connected": state.acp.agent_id == agent_id and state.acp.is_connected(),
            "version": "",
            "connectedVia": "standalone",
            "standaloneSupported": bool(spec.get("standaloneSupported", True)),
            "connectable": bool(spec.get("connectable", True)),
            "unavailableReason": spec.get("unavailableReason", ""),
        })
    if state.acp.is_connected() and state.acp.agent_id not in {agent["id"] for agent in agents}:
        agents.append({
            "id": state.acp.agent_id,
            "name": state.acp.agent_id,
            "description": "Standalone ACP agent",
            "protocol": "standalone",
            "installed": True,
            "executablePath": "",
            "active": True,
            "connected": True,
            "version": "",
            "connectedVia": "standalone",
        })
    return agents


def _standalone_default_workflows() -> list[dict]:
    return [
        {
            "category": "Project",
            "title": "Health Check",
            "description": "Inspect editor state, current level, selected assets, and HyperAgent readiness.",
            "complexity": "Quick",
            "prompt": "Run a read-only HyperAgent project health check. Check editor state, current level, selected assets, active project, MCP/tool readiness, and summarize anything that needs attention. Do not modify assets.",
            "promptIntent": "workflow",
        },
        {
            "category": "Blueprints",
            "title": "Audit Selected Blueprint",
            "description": "Review the selected Blueprint for compile errors, broken references, risky graph patterns, and missing comments.",
            "complexity": "Medium",
            "prompt": "Audit the currently selected Blueprint. Check compile state, graph structure, broken or unresolved references, validation warnings, risky node patterns, and opportunities for clearer comments. Do not modify assets unless I explicitly ask.",
            "promptIntent": "workflow",
        },
        {
            "category": "Content",
            "title": "Fix Redirectors and References",
            "description": "Find redirectors and suspicious references, then propose a safe cleanup plan.",
            "complexity": "Medium",
            "prompt": "Inspect the project for redirectors, missing references, and suspicious asset dependencies. Start read-only, summarize findings, and ask before making destructive or broad cleanup changes.",
            "promptIntent": "workflow",
        },
        {
            "category": "Build",
            "title": "Compile And Validate Plan",
            "description": "Prepare a safe compile/validation checklist for the selected project or asset area.",
            "complexity": "Advanced",
            "prompt": "Prepare a compile and validation plan for this Unreal project. Check available compile/build tools, identify the safest validation path, and summarize commands or editor actions before running anything expensive.",
            "promptIntent": "workflow",
        },
    ]


EDITOR_PROXY_METHODS = {
    "activatelicense",
    "cancelprompt",
    "checkagentauth",
    "clearalltoolpermissions",
    "cleardefaultpermissioncategories",
    "cleartoolpermission",
    "connectagent",
    "connecttoagent",
    "copytoclipboard",
    "createsession",
    "deletesession",
    "disconnectagent",
    "exportknowledge",
    "getactiveagentid",
    "getagentregistry",
    "getagentstate",
    "getavailablemodels",
    "getavailablemodes",
    "getcontentbrowserselection",
    "getcontextsummary",
    "getcurrentmode",
    "getcurrentmodel",
    "getintegrationsstatus",
    "getknowledgesources",
    "getknowledgestatus",
    "getlicenseinfo",
    "getpendingcontext",
    "getpermissionsettings",
    "getprerequisites",
    "getprojectinfo",
    "getrules",
    "getsessions",
    "getsessionmessages",
    "getsettings",
    "getsetupstatus",
    "getworkflows",
    "importknowledgedocument",
    "importknowledgesnapshot",
    "importknowledgewebsite",
    "installagent",
    "installprerequisite",
    "loginagent",
    "openpath",
    "refreshlicense",
    "removecustomagent",
    "removeknowledgesource",
    "renamesession",
    "respondtopermission",
    "savecustomagent",
    "scanproject",
    "scanprojectwithoptions",
    "searchknowledge",
    "searchprojectassets",
    "sendprompt",
    "setactivesession",
    "setallowalltoolsthissession",
    "setdefaultpermissioncategory",
    "setmode",
    "setmodel",
    "setpendingcontext",
    "setrules",
    "uninstallagent",
    "updatesettings",
}

STANDALONE_OWNED_BRIDGE_METHODS = {
    # The external UI must own conversation and ACP state so editor restarts do not
    # make chats appear/disappear or leave the composer reading stale editor state.
    "cancelprompt",
    "checkagentauth",
    "connectagent",
    "connecttoagent",
    "createsession",
    "deletesession",
    "disconnectagent",
    "getactiveagentid",
    "getagentregistry",
    "getagentstate",
    "getavailablemodels",
    "getavailablemodes",
    "getcurrentmode",
    "getcurrentmodel",
    "getsessions",
    "getsessionmessages",
    "getsettings",
    "getsetupstatus",
    "renamesession",
    "sendprompt",
    "setactivesession",
    "setmode",
    "setmodel",
    "updatesettings",
}


def _selected_editor_bridge_url(state: StandaloneState) -> str:
    selected = state.selected_instance() or {}
    if selected.get("source") != "local":
        return ""
    if selected.get("stale") or not selected.get("tcp_reachable"):
        return ""
    webui_port = int(selected.get("webui_port") or 0)
    if not webui_port or not selected.get("webui_reachable"):
        return ""
    return f"http://127.0.0.1:{webui_port}"


def _proxy_editor_bridge_method(state: StandaloneState, method: str, args: list) -> object | None:
    if method in STANDALONE_OWNED_BRIDGE_METHODS:
        return None
    if method not in EDITOR_PROXY_METHODS:
        return None
    base_url = _selected_editor_bridge_url(state)
    if not base_url:
        return None
    response = _http_post_json(f"{base_url}/api/bridge/{method}", {"args": args}, timeout=30.0)
    if response.get("success"):
        return response.get("payload")
    if _verbose_logging():
        print(f"[HyperAgent Standalone] Editor bridge proxy failed for {method}: {response.get('error')}", file=sys.stderr)
    return None


def _handle_bridge_method(state: StandaloneState, method: str, args: list) -> object:
    proxied = _proxy_editor_bridge_method(state, method, args)
    if proxied is not None:
        return proxied

    sessions_payload = _load_sessions()
    sessions = sessions_payload.setdefault("sessions", [])
    messages_by_id = sessions_payload.setdefault("messages", {})

    if method == "createsession":
        title = args[0] if args and args[0] else "New Chat"
        session_id = f"standalone-{uuid.uuid4().hex[:12]}"
        session = {"sessionId": session_id, "title": title, "createdAt": _now_iso()}
        sessions.insert(0, session)
        messages_by_id[session_id] = []
        _save_sessions(sessions_payload)
        started_agent_session = False
        if state.acp.is_connected():
            try:
                state.acp.ensure_session()
                started_agent_session = True
                state.persist()
            except Exception as exc:
                messages_by_id[session_id].append({
                    "role": "assistant",
                    "timestamp": _now_iso(),
                    "content": [{"type": "error", "text": f"Chat agent connected, but session startup failed: {exc}"}],
                })
                _save_sessions(sessions_payload)
                state.persist()
                return {"success": False, "sessionId": session_id, "error": str(exc), "startedAgentSession": False}
        return {"success": True, "sessionId": session_id, "startedAgentSession": started_agent_session}

    if method == "getsessions":
        return [_session_info(session, messages_by_id.get(session["sessionId"], [])) for session in sessions]

    if method == "getsessionmessages":
        session_id = args[0] if args else ""
        return messages_by_id.get(session_id, [])

    if method == "deletesession":
        session_id = args[0] if args else ""
        sessions_payload["sessions"] = [s for s in sessions if s.get("sessionId") != session_id]
        messages_by_id.pop(session_id, None)
        _save_sessions(sessions_payload)
        return {"success": True}

    if method == "renamesession":
        session_id, new_title = (args + ["", ""])[:2]
        for session in sessions:
            if session.get("sessionId") == session_id:
                session["title"] = new_title
        _save_sessions(sessions_payload)
        return {"success": True}

    if method == "setactivesession":
        session_id = args[0] if args else ""
        started_agent_session = False
        if state.acp.is_connected():
            try:
                state.acp.ensure_session()
                started_agent_session = True
                state.persist()
            except Exception as exc:
                state.persist()
                return {"success": False, "sessionId": session_id, "error": str(exc), "startedAgentSession": False}
        return {"success": True, "sessionId": session_id, "startedAgentSession": started_agent_session}

    if method == "sendprompt":
        session_id = args[0] if args else ""
        text = args[1] if len(args) > 1 else ""
        effort = args[2] if len(args) > 2 else "low"
        visible_text = _display_text_for_prompt(str(text))
        if session_id not in messages_by_id:
            messages_by_id[session_id] = []
        messages_by_id[session_id].append({
            "role": "user",
            "timestamp": _now_iso(),
            "content": [{"type": "text", "text": visible_text}],
        })
        if not state.acp.is_connected():
            messages_by_id[session_id].append({
                "role": "assistant",
                "timestamp": _now_iso(),
                "content": [{"type": "error", "text": "Select and connect a chat agent such as GitHub Copilot, Claude Code, OpenAI Codex, Gemini, or a custom ACP agent first."}],
            })
            _save_sessions(sessions_payload)
            return {"success": False, "error": "No standalone chat agent connected."}
        try:
            assistant_text = state.acp.prompt(text, str(effort or "low"))
            messages_by_id[session_id].append({
                "role": "assistant",
                "timestamp": _now_iso(),
                "content": [{"type": "text", "text": assistant_text}],
            })
        except Exception as exc:
            messages_by_id[session_id].append({
                "role": "assistant",
                "timestamp": _now_iso(),
                "content": [{"type": "error", "text": str(exc)}],
            })
            _save_sessions(sessions_payload)
            return {"success": False, "error": str(exc)}
        _save_sessions(sessions_payload)
        return {"success": True, "messageIndex": len(messages_by_id[session_id]) - 1}

    if method == "cancelprompt":
        return {"success": True}

    if method == "getagentstate":
        return {"state": state.acp.refresh_process_state(), "sessionId": state.acp.session_id}
    if method == "getavailablemodels":
        return state.acp.available_models or [{"id": "agent-managed", "name": "Agent managed", "tier": "local", "costMultiplier": 1}]
    if method == "getcurrentmodel":
        return {"modelId": state.acp.current_model_id or "agent-managed"}
    if method == "setmodel":
        return {"success": True}
    if method == "getavailablemodes":
        return state.acp.available_modes or [{"id": "agent", "name": "Agent"}]
    if method == "getcurrentmode":
        return {"modeId": state.acp.current_mode_id or "agent"}
    if method == "setmode":
        return {"success": True}
    if method == "getlicenseinfo":
        return {"isValid": False, "hasKey": False, "status": "missing", "message": "Select a running Unreal project to activate or refresh a license.", "tier": "", "subscriptionStatus": "", "displayKey": "", "validationInFlight": False}
    if method in ("activatelicense", "refreshlicense"):
        return {"success": False, "error": "Select a running Unreal project before activating or refreshing a license."}
    if method == "getprojectinfo":
        selected = state.selected_instance() or {}
        return {
            "projectName": selected.get("project_name", ""),
            "projectDir": selected.get("project_dir", ""),
            "engineVersion": selected.get("engine_version", ""),
        }
    if method == "getsetupstatus":
        return _default_setup_status(state)
    if method == "getsettings":
        return {
            "autoConnect": True,
            "reasoningLevel": "low",
            "followMode": False,
            "includePluginContent": False,
            "blueprintAssistEnabled": True,
            "autoCommentBlueprints": False,
            "autoFormatBlueprints": False,
            "debugLogging": False,
            "providers": [],
        }
    if method == "updatesettings":
        return {"success": True}
    if method == "getrules":
        return []
    if method == "setrules":
        return {"success": True}
    if method == "getworkflows":
        return _standalone_default_workflows()
    if method == "getagentregistry":
        return _standalone_agent_registry(state)
    if method == "getactiveagentid":
        return {"agentId": state.acp.agent_id if state.acp.is_connected() else state.selected_agent_id()}
    if method in ("connectagent", "connecttoagent"):
        if not _standalone_editor_ready(state):
            return {"success": False, "error": "Select a ready Unreal editor target first."}
        explicit_agent_id = ""
        if method == "connecttoagent" and args:
            explicit_agent_id = str(args[0] or "")
        specs = _local_agent_specs()
        installed = [spec for spec in specs if spec.get("executablePath")]
        supported_by_id = {
            str(spec["id"]): bool(spec.get("standaloneSupported", True)) and bool(spec.get("connectable", True))
            for spec in specs
        }
        candidate_agent_ids: list[str] = []
        if explicit_agent_id:
            candidate_agent_ids.append(explicit_agent_id)
        elif state.acp.agent_id and supported_by_id.get(state.acp.agent_id, True):
            candidate_agent_ids.append(state.acp.agent_id)
        elif state.selected_agent_id() and supported_by_id.get(state.selected_agent_id(), True):
            candidate_agent_ids.append(state.selected_agent_id())
        elif installed:
            candidate_agent_ids.extend(str(spec["id"]) for spec in installed if spec.get("standaloneSupported", True))
        if not candidate_agent_ids:
            candidate_agent_ids.append("copilot")
        selected = state.selected_instance() or {}
        working_dir = selected.get("project_dir") or os.getcwd()
        errors: list[str] = []
        tried: list[str] = []
        for agent_id in candidate_agent_ids:
            tried.append(agent_id)
            try:
                result = state.acp.connect(agent_id, str(working_dir))
                state.remember_agent_id(agent_id)
                state.persist()
                if errors:
                    result["attemptedAgentIds"] = tried
                return result
            except Exception as exc:
                errors.append(f"{agent_id}: {exc}")
                if explicit_agent_id:
                    break
        detail = "\n\n".join(errors) if errors else "No installed standalone ACP agent could be started."
        return {
            "success": False,
            "error": detail,
            "attemptedAgentIds": tried,
        }
    if method == "disconnectagent":
        state.acp.disconnect()
        state.persist()
        return {"success": True}
    if method in ("installagent", "uninstallagent", "loginagent", "savecustomagent", "removecustomagent"):
        return {"success": True}
    if method == "checkagentauth":
        return {"authenticated": state.acp.is_connected(), "message": "Standalone ACP agent connected" if state.acp.is_connected() else "Connect a standalone ACP chat agent first."}
    if method == "getprerequisites":
        return []
    if method == "installprerequisite":
        return {"success": False, "error": "Prerequisite installation is available from the in-editor setup flow for now."}
    if method == "getpermissionsettings":
        return {"allowAllToolsThisSession": False, "permissions": [], "defaultPermissions": []}
    if method in ("setallowalltoolsthissession", "cleartoolpermission", "clearalltoolpermissions", "setdefaultpermissioncategory", "cleardefaultpermissioncategories", "respondtopermission"):
        return {"success": True}
    if method == "getknowledgestatus":
        return {"hasKnowledge": False, "assetCount": 0, "externalSourceCount": 0, "detectedPrefixCount": 0, "lastScanTime": "", "scanDurationMs": 0, "scanRoots": [], "importInProgress": False, "importStatus": "", "importRootUrl": "", "websitePagesImported": 0, "websitePagesDiscovered": 0}
    if method == "getknowledgesources":
        return {"success": True, "sources": []}
    if method == "getcontextsummary":
        return {"summary": ""}
    if method == "getpendingcontext":
        return {"hasPending": False}
    if method in ("scanproject", "scanprojectwithoptions", "exportknowledge", "searchknowledge", "importknowledgesnapshot", "importknowledgedocument", "importknowledgewebsite", "removeknowledgesource"):
        return {"success": False, "error": "Select a running Unreal editor to use project knowledge from standalone mode."}
    if method in ("getcontentbrowserselection", "searchprojectassets"):
        return {"success": True, "assets": []}
    if method == "getintegrationsstatus":
        return {"blueprintAssistDetected": False, "blueprintAssistEnabled": True, "autopilotAvailable": False, "autopilotStatus": "Standalone host"}
    if method in ("openpath", "copytoclipboard"):
        return {"success": True}

    return {"success": False, "error": f"Standalone bridge method is not implemented yet: {method}"}


def start_companion(
    host: str,
    port: int,
    bridge_port: int,
    ue_host: str,
    ue_port: int,
    *,
    open_browser: bool = True,
    start_bridge: bool = True,
    block: bool = True,
):
    if host not in ("127.0.0.1", "localhost"):
        raise ValueError("HyperAgent Standalone is localhost-only; use 127.0.0.1")

    if start_bridge and not _is_port_open("127.0.0.1", bridge_port):
        try:
            start_http_bridge("127.0.0.1", bridge_port, ue_host, ue_port, block=False)
        except OSError as exc:
            print(f"[HyperAgent Standalone] HTTP bridge could not start: {exc}", file=sys.stderr, flush=True)

    webui_root = _find_webui_root()
    state = StandaloneState(host="127.0.0.1", port=port, bridge_port=bridge_port, ue_host=ue_host, ue_port=ue_port)

    class Handler(BaseHTTPRequestHandler):
        server_version = "HyperAgentStandalone/0.9"

        def log_message(self, fmt, *args):
            if _verbose_logging():
                print(f"[HyperAgent Standalone] {self.address_string()} {fmt % args}", file=sys.stderr, flush=True)

        def _send_json(self, code: int, payload) -> None:
            body = json.dumps(payload, indent=2, default=str).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "http://127.0.0.1")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.end_headers()
            self.wfile.write(body)

        def _read_body(self) -> dict:
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0:
                return {}
            raw = self.rfile.read(length).decode("utf-8", errors="replace")
            return json.loads(raw) if raw.strip() else {}

        def _serve_file(self, path: Path) -> None:
            data = path.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", _content_type(path))
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_OPTIONS(self):
            self._send_json(200, {"success": True})

        def do_GET(self):
            parsed = urlparse(self.path)
            route = parsed.path
            if route == "/api/health":
                self._send_json(200, {"success": True, "mode": "standalone", "status": "ok"})
                return
            if route == "/api/status":
                self._send_json(200, state.status())
                return
            if route == "/api/instances":
                selected = state.selected_instance()
                selected_id = selected.get("instance_id", "") if selected else state.selected_instance_id()
                self._send_json(200, {"success": True, "instances": state.list_instances(), "selected_instance_id": selected_id})
                return
            if route == "/api/projects":
                self._send_json(200, {"success": True, "projects": state.list_projects()})
                return
            if route == "/api/remote-config":
                self._send_json(200, {"success": True, "remote": state.remote_config()})
                return
            if route == "/api/selected-instance":
                self._send_json(200, {"success": True, "instance": state.selected_instance(), "selected_instance_id": state.selected_instance_id()})
                return

            if webui_root is None:
                self._send_json(500, _webui_missing_error())
                return

            relative = unquote(route.lstrip("/")) or "index.html"
            candidate = (webui_root / relative).resolve()
            root = webui_root.resolve()
            if not str(candidate).startswith(str(root)):
                self._send_json(403, {"success": False, "error": "Forbidden"})
                return
            if not candidate.is_file():
                candidate = root / "index.html"
            self._serve_file(candidate)

        def do_POST(self):
            parsed = urlparse(self.path)
            route = parsed.path
            try:
                body = self._read_body()
                if route == "/api/select-instance":
                    self._send_json(200, state.select_instance(str(body.get("instance_id") or "")))
                    return
                if route == "/api/remote-config":
                    self._send_json(200, state.save_remote_config(str(body.get("url") or ""), str(body.get("token") or "")))
                    return
                if route == "/api/launch-project":
                    self._send_json(200, state.launch_project(str(body.get("uproject_path") or ""), str(body.get("engine_path") or "")))
                    return
                if route.startswith("/api/bridge/"):
                    method = route.rsplit("/", 1)[-1].lower()
                    args = body.get("args", [])
                    if not isinstance(args, list):
                        args = []
                    self._send_json(200, _handle_bridge_method(state, method, args))
                    return
                self._send_json(404, {"success": False, "error": f"Unknown endpoint: {route}"})
            except Exception as exc:
                self._send_json(500, {"success": False, "error": str(exc)})

    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}"
    print(
        f"[HyperAgent Standalone] Listening on {url} (WebUI: {webui_root or 'missing'}, bridge: http://127.0.0.1:{bridge_port})",
        file=sys.stderr,
        flush=True,
    )
    if open_browser:
        threading.Timer(0.35, lambda: webbrowser.open(url)).start()

    if block:
        try:
            httpd.serve_forever()
        finally:
            httpd.server_close()
        return None

    thread = threading.Thread(target=httpd.serve_forever, name="HyperAgentStandalone", daemon=True)
    thread.start()
    return httpd, state, thread
