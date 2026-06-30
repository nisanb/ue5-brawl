import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/BrawlArena/Maps/Arena_01")
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
def log(m): unreal.log("RB " + m)

# 1. cartoon floor material
if not eal.does_directory_exist("/Game/BrawlArena/Materials"):
    eal.make_directory("/Game/BrawlArena/Materials")
mat_path = "/Game/BrawlArena/Materials/M_ArenaFloor"
mat = unreal.load_asset(mat_path) if eal.does_asset_exist(mat_path) else None
if not mat:
    try:
        mat = at.create_asset("M_ArenaFloor", "/Game/BrawlArena/Materials", unreal.Material, unreal.MaterialFactoryNew())
        col = unreal.MaterialEditingLibrary.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -350, 0)
        col.set_editor_property("constant", unreal.LinearColor(0.33, 0.52, 0.26, 1.0))
        unreal.MaterialEditingLibrary.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
        unreal.MaterialEditingLibrary.recompile_material(mat)
        eal.save_asset(mat_path, False)
        log(f"created material {mat_path}")
    except Exception as e:
        log(f"material failed ({e}); floor stays default")
        mat = None

# 2. delete the broken floor-tile grid (and the redundant collision cube)
dele = 0
for a in list(eas.get_all_level_actors()):
    if a.get_actor_label().startswith("FloorTile"):
        eas.destroy_actor(a); dele += 1
log(f"deleted {dele} floor tiles")

# 3. one clean flat floor, top surface at z=0
floor = None
for a in eas.get_all_level_actors():
    if a.get_actor_label() == "BA_Floor":
        floor = a; break
if not floor:
    floor = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, -25), unreal.Rotator(0, 0, 0))
    floor.set_actor_label("BA_Floor")
smc = floor.get_component_by_class(unreal.StaticMeshComponent)
smc.set_mobility(unreal.ComponentMobility.MOVABLE)
smc.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube"))
floor.set_actor_location(unreal.Vector(0, 0, -25), False, True)
floor.set_actor_scale3d(unreal.Vector(47.0, 47.0, 0.5))  # 4700x4700x50, top z=0
smc.set_collision_profile_name("BlockAll")
if mat:
    smc.set_material(0, mat)
log("placed BA_Floor (top z=0)")

# 4. re-assert every prop sits ON the floor (bottom -> z=0)
def wb(a):
    o, e = a.get_actor_bounds(False); return o.z - e.z, o.z + e.z
props = 0
for a in eas.get_all_level_actors():
    lbl = a.get_actor_label()
    if any(lbl.startswith(p) for p in ("Wall_", "Cover_", "Bush_", "Banner_", "Gameplay_")):
        bot, top = wb(a)
        loc = a.get_actor_location()
        a.set_actor_location(unreal.Vector(loc.x, loc.y, loc.z + (0.0 - bot)), False, True)
        props += 1
log(f"reseated {props} props on floor")

les.save_current_level()
log("REBUILD DONE")
