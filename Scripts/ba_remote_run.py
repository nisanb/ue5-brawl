"""
Remote-exec driver: pushes a python file into the RUNNING UE editor via
UE's Python Remote Execution protocol (no MCP needed).

Usage:
    C:\\Python310\\python.exe ba_remote_run.py <script_to_run.py>

Requires: editor running with bRemoteExecution=True (Config/DefaultEngine.ini).
"""
import sys, time, os

ENGINE_RE_DIR = r"C:\Program Files\Epic Games\UE_5.8\Engine\Plugins\Experimental\PythonScriptPlugin\Content\Python"
sys.path.append(ENGINE_RE_DIR)
import remote_execution as re  # noqa: E402

target = sys.argv[1] if len(sys.argv) > 1 else None
if not target or not os.path.isfile(target):
    print(f"FATAL: script to run not found: {target}")
    sys.exit(2)

r = re.RemoteExecution()
r.start()
print("Broadcast started; discovering editor node...")

deadline = time.time() + 30
node = None
while time.time() < deadline:
    nodes = r.remote_nodes
    if nodes:
        node = nodes[0]
        break
    time.sleep(0.5)

if not node:
    print("FATAL: no UE remote-exec node discovered. Is the editor running with bRemoteExecution=True?")
    r.stop()
    sys.exit(3)

node_id = node["node_id"]
print(f"Found node {node_id}; opening command connection...")
r.open_command_connection(node_id)

try:
    print(f"Running file: {target}")
    result = r.run_command(target, unattended=True,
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
