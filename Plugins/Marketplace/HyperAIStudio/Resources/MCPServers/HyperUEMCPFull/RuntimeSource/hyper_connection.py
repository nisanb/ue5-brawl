# Games by Hyper 2026.

"""
TCP client that communicates with the HyperAgent plugin.

Protocol: newline-delimited JSON over TCP.
Request:  {"id": "uuid", "command": "...", "params": {...}}\n
Response: {"id": "uuid", "success": true/false, "result": {...}, "error": "..."}\n
"""

import asyncio
import json
import uuid


class HyperConnection:
    """Manages TCP connection to the HyperAgent editor plugin."""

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
            # Drain any initial greeting from the plugin to prevent
            # response desync (off-by-one in the response queue).
            await self._drain_initial_data()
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
        
        Args:
            command: The command name (e.g. "get_actors", "spawn_actor")
            params: Optional parameters dict
            
        Returns:
            Response dict with "success", "result"/"error" keys
        """
        async with self._lock:
            await self._ensure_connected()

            request_id = str(uuid.uuid4())
            request = {
                "id": request_id,
                "command": command,
                "params": params or {},
            }

            request_line = json.dumps(request) + "\n"

            try:
                self._writer.write(request_line.encode("utf-8"))
                await self._writer.drain()

                # Read responses, matching our request ID.
                # Discards any stale/out-of-order responses that may be
                # sitting in the TCP buffer (fixes response desync bug).
                for _attempt in range(10):
                    response = await self._read_json_response()
                    resp_id = response.get("id")
                    # Accept if IDs match, or if response has no ID field
                    if resp_id is None or resp_id == request_id:
                        return response
                    # Stale response — discard and read next

                # Exhausted retries; return last response we got
                return response

            except (ConnectionError, OSError, asyncio.TimeoutError) as e:
                self._disconnect()
                raise ConnectionError(f"Communication error with HyperAgent: {e}") from e

    async def _read_json_response(self) -> dict:
        """Accumulate lines until a complete JSON object is parsed."""
        accumulated = ""
        while True:
            line = await asyncio.wait_for(
                self._reader.readline(),
                timeout=30.0,
            )

            if not line:
                self._disconnect()
                raise ConnectionError("HyperAgent connection closed unexpectedly")

            accumulated += line.decode("utf-8")

            try:
                return json.loads(accumulated)
            except json.JSONDecodeError:
                continue

    async def _drain_initial_data(self):
        """Discard any greeting/initial data the plugin sends on connect."""
        try:
            while True:
                data = await asyncio.wait_for(self._reader.readline(), timeout=0.5)
                if not data:
                    break
        except asyncio.TimeoutError:
            pass  # No initial data — normal case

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
