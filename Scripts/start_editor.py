"""
Start UE5.8 Editor with BrawlArena project.
"""

import subprocess
import sys
import time
import os

UE58_PATH = r"C:\Program Files\Epic Games\UE_5.8"
PROJECT_PATH = r"C:\Users\sk8r\Documents\Unreal Projects\BrawlArena"
EDITOR_EXE = os.path.join(UE58_PATH, "Engine", "Binaries", "Win64", "UnrealEditor.exe")
PROJECT_FILE = os.path.join(PROJECT_PATH, "BrawlArena.uproject")

def start_editor():
    """Start the UE5.8 editor with the BrawlArena project."""

    if not os.path.exists(EDITOR_EXE):
        print(f"ERROR: Editor not found at {EDITOR_EXE}")
        return False

    if not os.path.exists(PROJECT_FILE):
        print(f"ERROR: Project not found at {PROJECT_FILE}")
        return False

    print(f"Starting UE5.8 Editor...")
    print(f"  Editor: {EDITOR_EXE}")
    print(f"  Project: {PROJECT_FILE}")

    # Start editor in background
    subprocess.Popen(
        [EDITOR_EXE, PROJECT_FILE],
        cwd=PROJECT_PATH
    )

    print("Editor starting...")
    print("Please wait for the editor to fully load before running Python scripts.")
    print("This may take 2-5 minutes depending on your hardware.")

    return True

if __name__ == "__main__":
    start_editor()