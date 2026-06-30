"""
BrawlArena M1 playable setup (v2) — corrected for UE5.8 Python API.
Assumes the modular Mage is already imported under /Game/BrawlArena/Characters/Pyra/Mage/.
Run via remote-exec (ba_remote_run.py) into the live editor.
"""
import unreal

at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
bpl = unreal.BlueprintEditorLibrary

PYRA = "/Game/BrawlArena/Characters/Pyra"
INPUT = "/Game/BrawlArena/Input"
CORE = "/Game/BrawlArena/Core"
MESHES = f"{PYRA}/Mage/SkeletalMeshes"


def ok(m): unreal.log(f"  [OK] {m}")
def warn(m): unreal.log_warning(f"  [WARN] {m}")
def hdr(m): unreal.log(f"\n===== {m} =====")


def ensure(p):
    if not eal.does_directory_exist(p):
        eal.make_directory(p)


def make(name, pkg, cls, factory=None):
    full = f"{pkg}/{name}"
    if eal.does_asset_exist(full):
        return unreal.load_asset(full)
    a = at.create_asset(name, pkg, cls, factory)
    ok(f"created {full}" if a else f"FAILED {full}")
    return a


# ── 1. Enhanced Input ────────────────────────────────────────────────────────
hdr("1 Enhanced Input")
ensure(INPUT)
ia_move = make("IA_Move", INPUT, unreal.InputAction)
ia_move.set_editor_property("value_type", unreal.InputActionValueType.AXIS2D)
ia_look = make("IA_Look", INPUT, unreal.InputAction)
ia_look.set_editor_property("value_type", unreal.InputActionValueType.AXIS2D)
eal.save_asset(ia_move.get_path_name(), False)
eal.save_asset(ia_look.get_path_name(), False)
ok("IA_Move / IA_Look (Axis2D)")

imc = make("IMC_Default", INPUT, unreal.InputMappingContext)
try:
    def mod(c): return unreal.new_object(c, imc)
    neg_x = mod(unreal.InputModifierNegate); neg_x.set_editor_property("x", True); neg_x.set_editor_property("y", False); neg_x.set_editor_property("z", False)
    swiz = mod(unreal.InputModifierSwizzleAxis); swiz.set_editor_property("order", unreal.InputAxisSwizzle.YXZ)
    swiz2 = mod(unreal.InputModifierSwizzleAxis); swiz2.set_editor_property("order", unreal.InputAxisSwizzle.YXZ)
    neg_y = mod(unreal.InputModifierNegate); neg_y.set_editor_property("x", False); neg_y.set_editor_property("y", True); neg_y.set_editor_property("z", False)

    def mkkey(name):
        k = unreal.Key(); k.set_editor_property("key_name", name); return k

    def km(key, mods=None):
        m = unreal.EnhancedActionKeyMapping()
        m.set_editor_property("action", ia_move)
        m.set_editor_property("key", mkkey(key))
        if mods: m.set_editor_property("modifiers", mods)
        return m
    imc.set_editor_property("mappings", [
        km("D"), km("A", [neg_x]), km("W", [swiz]), km("S", [swiz2, neg_y]), km("Gamepad_Left2DAxis"),
    ])
    eal.save_asset(imc.get_path_name(), False)
    ok("IMC_Default mapped WASD + gamepad")
except Exception as e:
    warn(f"IMC mapping failed: {e}")

# ── 2. BP_PyraCharacter ──────────────────────────────────────────────────────
hdr("2 BP_PyraCharacter")
ensure(PYRA)
char_cls = unreal.load_class(None, "/Script/BrawlArena.BACharacter")
fac = unreal.BlueprintFactory(); fac.set_editor_property("parent_class", char_cls)
if eal.does_asset_exist(f"{PYRA}/BP_PyraCharacter"):
    eal.delete_asset(f"{PYRA}/BP_PyraCharacter")
bp = at.create_asset("BP_PyraCharacter", PYRA, unreal.Blueprint, fac)
bpl.compile_blueprint(bp)
gen = unreal.load_class(None, f"{PYRA}/BP_PyraCharacter.BP_PyraCharacter_C")
cdo = unreal.get_default_object(gen)

body = unreal.load_asset(f"{MESHES}/Mage_Body.Mage_Body")
idle = unreal.load_asset(f"{MESHES}/SK_MageIdle.SK_MageIdle")
parts = [unreal.load_asset(f"{MESHES}/{n}.{n}") for n in
         ["Mage_Head", "Mage_ArmLeft", "Mage_ArmRight", "Mage_LegLeft", "Mage_LegRight"]]

mesh = cdo.get_editor_property("mesh")
mesh.set_editor_property("skeletal_mesh_asset", body)
rot = unreal.Rotator(); rot.yaw = -90.0
mesh.set_editor_property("relative_location", unreal.Vector(0, 0, -88))
mesh.set_editor_property("relative_rotation", rot)
mesh.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
try:
    sap = unreal.SingleAnimationPlayData()
    sap.set_editor_property("anim_to_play", idle)
    sap.set_editor_property("saved_looping", True)
    sap.set_editor_property("saved_playing", True)
    mesh.set_editor_property("animation_data", sap)
    ok("mesh: Mage_Body + single-node SK_MageIdle (looping)")
except Exception as e:
    warn(f"animation_data failed ({e}); body assigned, will be T-pose")

cdo.set_editor_property("additional_mesh_parts", parts)
ok(f"additional_mesh_parts = {[p.get_name() for p in parts if p]}")
cdo.set_editor_property("default_mapping_context", imc)
cdo.set_editor_property("move_action", ia_move)
cdo.set_editor_property("look_action", ia_look)
ok("input props wired")
bpl.compile_blueprint(bp)
eal.save_asset(bp.get_path_name(), False)

# verify mesh stuck
chk = unreal.get_default_object(gen).get_editor_property("mesh").get_editor_property("skeletal_mesh_asset")
ok(f"verify mesh asset = {chk.get_name() if chk else None}")

# ── 3. BP_BAGameMode ─────────────────────────────────────────────────────────
hdr("3 BP_BAGameMode")
ensure(CORE)
gm_cls = unreal.load_class(None, "/Script/BrawlArena.BAGameMode")
fac2 = unreal.BlueprintFactory(); fac2.set_editor_property("parent_class", gm_cls)
if eal.does_asset_exist(f"{CORE}/BP_BAGameMode"):
    eal.delete_asset(f"{CORE}/BP_BAGameMode")
bpgm = at.create_asset("BP_BAGameMode", CORE, unreal.Blueprint, fac2)
bpl.compile_blueprint(bpgm)
gmgen = unreal.load_class(None, f"{CORE}/BP_BAGameMode.BP_BAGameMode_C")
unreal.get_default_object(gmgen).set_editor_property("default_pawn_class", gen)
bpl.compile_blueprint(bpgm)
eal.save_asset(bpgm.get_path_name(), False)
ok("BP_BAGameMode default_pawn_class = BP_PyraCharacter")

# ── 4. Arena_01 world settings ───────────────────────────────────────────────
hdr("4 Arena_01 GameMode override")
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/BrawlArena/Maps/Arena_01")
world = unreal.EditorLevelLibrary.get_editor_world()
ws = world.get_world_settings()
ws.set_editor_property("default_game_mode", gmgen)
ok(f"Arena_01 world settings default_game_mode = {gmgen.get_name()}")
les.save_current_level()

# ── 5. save ──────────────────────────────────────────────────────────────────
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
unreal.log("SETUP2 DONE")
