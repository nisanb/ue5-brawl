"""Wait for editor remote execution to be ready, then run a test script."""
import subprocess
import sys
import time

def wait_for_editor(timeout=120):
    """Wait for editor to be ready for remote execution."""
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            # Try to connect to the editor
            result = subprocess.run(
                [sys.executable, "Scripts/ba_remote_run.py", "--test"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                print("Editor is ready!")
                return True
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        time.sleep(5)
    return False

if __name__ == "__main__":
    print("Waiting for editor...")
    if wait_for_editor():
        print("Running test...")
        sys.exit(0)
    else:
        print("Timeout waiting for editor")
        sys.exit(1)
