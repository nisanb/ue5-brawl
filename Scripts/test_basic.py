"""Basic test to verify editor is responsive."""
import unreal

print("=== Editor Python Test ===")
print("unreal module:", unreal)
print("Editor name:", unreal.EditorLevelLibrary.get_editor_world().get_name())
print("Test complete!")
