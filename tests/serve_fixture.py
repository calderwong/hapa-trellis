"""Invoke the real server entry point with a parent-reserved test socket."""
import os
import socket
import sys

from hapa_trellis_node.cli import run_listener

if __name__ == "__main__":
    if os.environ.get("TRELLIS_SMOKE_CHILD") != "1" or os.environ.get("HAPA_TRELLIS_ENGINE") != "stub":
        raise SystemExit("Requires a supervised stub smoke test")
    with socket.socket(fileno=int(sys.argv[1])) as listener:
        run_listener(listener)
