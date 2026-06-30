import unreal
import sys
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/BrawlArena/Maps/Arena_01")
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
# top-down map view
ues.set_level_viewport_camera_info(unreal.Vector(0, 0, 6500), unreal.Rotator(-90, 0, 0))
world = ues.get_editor_world()
unreal.SystemLibrary.execute_console_command(world, "HighResShot 1400x1400")
unreal.log("OVERVIEW topdown shot requested")
