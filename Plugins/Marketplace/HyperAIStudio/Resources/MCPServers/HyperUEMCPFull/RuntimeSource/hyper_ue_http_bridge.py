#!/usr/bin/env python3
# Games by Hyper 2026.
"""Command-line entry point for the bundled Hyper UE HTTP bridge."""

from __future__ import annotations

import argparse
import sys

sys.dont_write_bytecode = True

from http_bridge import start_http_bridge


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--ue-host", default="127.0.0.1")
    parser.add_argument("--ue-port", type=int, default=55557)
    parser.add_argument("--allow-remote", action="store_true")
    args = parser.parse_args()

    start_http_bridge(
        args.host,
        args.port,
        args.ue_host,
        args.ue_port,
        block=True,
        allow_remote=args.allow_remote,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
