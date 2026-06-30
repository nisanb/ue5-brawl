import unreal

def main():
    print("=== Python Script Test ===")
    print(f"Engine version: {unreal.get_engine_version()}")
    print(f"Editor is running: {unreal.EditorLibrary.is_editor_run_mode()}")
    print("=== Test Complete ===")

if __name__ == "__main__":
    main()
