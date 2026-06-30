# Games by Hyper 2026.

"""
TCP client that communicates with the UE5 MCP plugin.

Protocol: newline-delimited JSON over TCP.
Request:  {"id": "uuid", "command": "...", "params": {...}}\n
Response: {"id": "uuid", "success": true/false, "result": {...}, "error": "..."}\n
"""

import asyncio
import json
import uuid


class UE5Connection:
    """Manages TCP connection to the UE5 editor plugin."""

    def __init__(self, host: str = "127.0.0.1", port: int = 55557):
        self.host = host
        self.port = port
        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._lock = asyncio.Lock()

    async def _ensure_connected(self):
        """Establish connection if not already connected."""
        if self._writer is not None and not self._writer.is_closing():
            return

        try:
            self._reader, self._writer = await asyncio.wait_for(
                asyncio.open_connection(self.host, self.port, limit=16*1024*1024),
                timeout=5.0,
            )
        except (ConnectionRefusedError, OSError, asyncio.TimeoutError) as e:
            self._reader = None
            self._writer = None
            raise ConnectionError(
                f"Cannot connect to UE5 editor at {self.host}:{self.port}. "
                f"Make sure UE5 is running with the HyperAgent plugin enabled. Error: {e}"
            ) from e

    async def send_command(self, command: str, params: dict | None = None) -> dict:
        """
        Send a command to UE5 and return the response.
        Automatically retries once on connection failure (auto-reconnect).
        
        Args:
            command: The command name (e.g. "get_actors", "spawn_actor")
            params: Optional parameters dict
            
        Returns:
            Response dict with "success", "result"/"error" keys
        """
        last_error = None
        for attempt in range(2):
            async with self._lock:
                try:
                    await self._ensure_connected()
                except ConnectionError:
                    if attempt == 0:
                        last_error = "Connection failed"
                        continue
                    raise

                request = {
                    "id": str(uuid.uuid4()),
                    "command": command,
                    "params": params or {},
                }

                request_line = json.dumps(request) + "\n"

                try:
                    self._writer.write(request_line.encode("utf-8"))
                    await self._writer.drain()

                    # Read response - UE5 sends pretty-printed JSON with newlines,
                    # so we accumulate data until we have a complete JSON object.
                    accumulated = ""
                    while True:
                        line = await asyncio.wait_for(
                            self._reader.readline(),
                            timeout=30.0,
                        )

                        if not line:
                            self._disconnect()
                            raise ConnectionError("UE5 connection closed unexpectedly")

                        accumulated += line.decode("utf-8")

                        # Try to parse - if it works, we have the full response
                        try:
                            response = json.loads(accumulated)
                            return response
                        except json.JSONDecodeError:
                            # Incomplete JSON, keep reading
                            continue

                except (ConnectionError, OSError, asyncio.TimeoutError) as e:
                    self._disconnect()
                    if attempt == 0:
                        last_error = str(e)
                        continue  # Retry once
                    raise ConnectionError(f"Communication error with UE5: {e}") from e

        raise ConnectionError(f"Failed after retry: {last_error}")

    async def ping(self) -> bool:
        """Quick health check — returns True if UE5 editor is responsive."""
        try:
            resp = await self.send_command("ping")
            return resp.get("success", False)
        except (ConnectionError, Exception):
            return False

    def _disconnect(self):
        """Close the connection."""
        if self._writer:
            try:
                self._writer.close()
            except Exception:
                pass
        self._writer = None
        self._reader = None

    async def close(self):
        """Close the connection gracefully."""
        async with self._lock:
            self._disconnect()

    _MAX_FORMATTED_CHARS = 20_000  # Hard cap to prevent oversized MCP responses

    async def send_formatted(self, command: str, params: dict | None = None) -> str:
        """
        Send a command and return a user-friendly string response.
        
        On success: returns the message or JSON-formatted result.
        On failure: returns 'Error: ...' string.
        Output is capped at ~32 KB to avoid MCP chunk-size errors.
        """
        response = await self.send_command(command, params)
        if response.get("success"):
            msg = response.get("message")
            result = response.get("result")
            if msg and not result:
                out = msg
            elif result:
                out = json.dumps(result, indent=2) if isinstance(result, (dict, list)) else str(result)
            else:
                out = json.dumps(response, indent=2)
            if len(out) > self._MAX_FORMATTED_CHARS:
                return out[:self._MAX_FORMATTED_CHARS] + f"\n\n... [truncated — output was {len(out):,} chars, limit is {self._MAX_FORMATTED_CHARS:,}]"
            return out
        return f"Error: {response.get('error', 'Unknown error')}"
