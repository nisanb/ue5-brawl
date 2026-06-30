"""
Remote-exec driver — variant that binds to 0.0.0.0 for multicast (fixes Windows
loopback multicast routing issues).

Usage:
    C:\\Python310\\python.exe ba_remote_run2.py <script_to_run.py>
"""
import sys, time, os, io

# Force UTF-8 output so we can print UE log text that contains non-ASCII chars
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

ENGINE_RE_DIR = (
    r"C:\Program Files\Epic Games\UE_5.8"
    r"\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python"
)
sys.path.insert(0, ENGINE_RE_DIR)
import remote_execution as re  # noqa: E402

target = sys.argv[1] if len(sys.argv) > 1 else None
if not target or not os.path.isfile(target):
    print(f"FATAL: script not found: {target}")
    sys.exit(2)

# Use 0.0.0.0 so multicast works on Windows (loopback 127.0.0.1 may not route it)
cfg = re.RemoteExecutionConfig()
cfg.multicast_bind_address = "0.0.0.0"

r = re.RemoteExecution(cfg)
r.start()
print("Broadcast started (bind=0.0.0.0); discovering editor node (60 s timeout)...")

deadline = time.time() + 60
node = None
while time.time() < deadline:
    nodes = r.remote_nodes
    if nodes:
        node = nodes[0]
        break
    time.sleep(0.5)

if not node:
    print("FATAL: no UE remote-exec node discovered.")
    print("Make sure the editor is running and bRemoteExecution=True in DefaultEngine.ini.")
    r.stop()
    sys.exit(3)

node_id = node["node_id"]
print(f"Found node {node_id}; opening command connection...")
r.open_command_connection(node_id)

try:
    print(f"Running: {target}")
    result = r.run_command(
        target, unattended=True,
        exec_mode=re.MODE_EXEC_FILE, raise_on_failure=False)
    print("==== SUCCESS:", result.get("success"))
    for entry in result.get("output", []) or []:
        print(f"[{entry.get('type')}] {entry.get('output')}")
    if result.get("result"):
        print("RESULT:", result.get("result"))
finally:
    r.close_command_connection()
    r.stop()
    print("==== remote-exec finished")
