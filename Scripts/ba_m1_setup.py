"""
BrawlArena M0/M1 Playable Setup
================================
Run this from the UE5 editor Output Log (Cmd bar) with:
    py "C:/Users/sk8r/Documents/Unreal Projects/BrawlArena/Scripts/ba_m1_setup.py"

Or paste into the Python REPL in the editor console.

What this script does:
  1. Imports Mage.glb from _AssetStaging -> SK_Mage in /Game/BrawlArena/Characters/Pyra/
  2. Creates IA_Move, IA_Look (Axis2D Enhanced Input Actions)
  3. Creates IMC_Default and adds WASD + Gamepad_Left2DAxis -> IA_Move mappings
  4. Creates BP_PyraCharacter (from ABACharacter) with mesh + input wired
  5. Creates BP_BAGameMode (from ABAGameMode) with DefaultPawnClass = BP_PyraCharacter
  6. Sets Arena_01 World Settings GameMode Override = BP_BAGameMode
  7. Saves all assets
"""

import unreal

# ── Paths ────────────────────────────────────────────────────────────────────
MAGE_GLB = (
    r"C:\Users\sk8r\Documents\Unreal Projects\BrawlArena"
    r"\_AssetStaging\KayKit-Character-Pack-Adventures-1.0-main"
    r"\addons\kaykit_character_pack_adventures\Characters\gltf\Mage.glb"
)
PYRA_PKG   = "/Game/BrawlArena/Characters/Pyra"
INPUT_PKG  = "/Game/BrawlArena/Input"
CORE_PKG   = "/Game/BrawlArena/Core"

eal  = unreal.EditorAssetLibrary
atls = unreal.AssetToolsHelpers.get_asset_tools()


def hdr(msg):
    unreal.log(f"\n{'='*60}\n  {msg}\n{'='*60}")


def ok(msg):
    unreal.log(f"  [OK] {msg}")


def warn(msg):
    unreal.log_warning(f"  [WARN] {msg}")


def ensure_dir(pkg_path):
    if not eal.does_directory_exist(pkg_path):
        eal.make_directory(pkg_path)


def make_asset(name, pkg, asset_class, factory):
    """Create asset if it doesn't exist; return it either way."""
    full = f"{pkg}/{name}"
    if eal.does_asset_exist(full):
        ok(f"Already exists, loading: {full}")
        return unreal.load_asset(full)
    asset = atls.create_asset(name, pkg, asset_class, factory)
    if asset:
        ok(f"Created: {full}")
    else:
        warn(f"Failed to create: {full}")
    return asset


# ── 1. Import Mage.glb ───────────────────────────────────────────────────────
hdr("1 / 6 — Import Mage.glb")
ensure_dir(PYRA_PKG)

task = unreal.AssetImportTask()
task.filename            = MAGE_GLB
task.destination_path    = PYRA_PKG
task.destination_name    = "SK_Mage"
task.replace_existing    = True
task.automated           = True
task.save                = True
atls.import_asset_tasks([task])

ok(f"Imported object paths: {task.imported_object_paths}")

# Locate the skeletal mesh among the imported objects
sk_mage = None
for p in (task.imported_object_paths or []):
    obj = unreal.load_asset(p)
    if isinstance(obj, unreal.SkeletalMesh):
        sk_mage = obj
        ok(f"Skeletal mesh identified: {p}")
        break

if sk_mage is None:
    # Fallback: scan the destination folder
    for p in eal.list_assets(PYRA_PKG, recursive=False, include_folder=False):
        obj = unreal.load_asset(p)
        if isinstance(obj, unreal.SkeletalMesh):
            sk_mage = obj
            ok(f"Skeletal mesh found via folder scan: {p}")
            break

if sk_mage is None:
    warn("Skeletal mesh not found — mesh assignment will be skipped; set manually in BP_PyraCharacter.")

# ── 2. Enhanced Input Assets ─────────────────────────────────────────────────
hdr("2 / 6 — Enhanced Input Assets (IA_Move, IA_Look, IMC_Default)")
ensure_dir(INPUT_PKG)

ia_move = make_asset("IA_Move", INPUT_PKG, unreal.InputAction, unreal.InputActionFactory())
if ia_move:
    ia_move.set_editor_property("value_type", unreal.InputActionValueType.AXIS2D)
    eal.save_asset(ia_move.get_path_name(), only_if_is_dirty=False)
    ok("IA_Move value_type = AXIS2D")

ia_look = make_asset("IA_Look", INPUT_PKG, unreal.InputAction, unreal.InputActionFactory())
if ia_look:
    ia_look.set_editor_property("value_type", unreal.InputActionValueType.AXIS2D)
    eal.save_asset(ia_look.get_path_name(), only_if_is_dirty=False)
    ok("IA_Look value_type = AXIS2D")

imc = make_asset("IMC_Default", INPUT_PKG, unreal.InputMappingContext, unreal.InputMappingContextFactory())

# Add key mappings to IMC_Default -----------------------------------------
# WASD → IA_Move (Axis2D).
#   D key:  raw (1,0)  →  strafe right (X=+1)         — no modifier
#   A key:  raw (1,0)  →  Negate X  →  (-1,0)         — NegateAxisValues(X=true)
#   W key:  raw (1,0)  →  SwizzleYXZ  →  (0,1)        — SwizzleInputAxisValues(YXZ)
#   S key:  raw (1,0)  →  SwizzleYXZ + NegateY →(0,-1) — Swizzle then Negate(Y=true)
#   Gamepad_Left2DAxis: already (X,Y) — no modifier
# IA_Look left un-mapped (M2 adds aim-at-cursor)

if imc and ia_move:
    try:
        def _new_mod(mod_class):
            return unreal.new_object(mod_class, imc)

        def _add_key(action, key_str, mods=None):
            mapping = unreal.EnhancedActionKeyMapping()
            mapping.set_editor_property("action", action)
            mapping.set_editor_property("key", unreal.Key(key_str))
            if mods:
                mapping.set_editor_property("modifiers", mods)
            current = imc.get_editor_property("mappings")
            current.append(mapping)
            imc.set_editor_property("mappings", current)
            ok(f"  IMC mapping: {key_str} → {action.get_name()}")

        # Negate X modifier (for A key)
        neg_x = _new_mod(unreal.InputModifierNegate)
        neg_x.set_editor_property("b_x", True)
        neg_x.set_editor_property("b_y", False)
        neg_x.set_editor_property("b_z", False)

        # SwizzleYXZ modifier (for W key — turns X into Y)
        swiz_yxz = _new_mod(unreal.InputModifierSwizzleAxis)
        swiz_yxz.set_editor_property("order", unreal.InputAxisSwizzle.YXZ)

        # SwizzleYXZ + NegateY (for S key)
        swiz_s = _new_mod(unreal.InputModifierSwizzleAxis)
        swiz_s.set_editor_property("order", unreal.InputAxisSwizzle.YXZ)
        neg_y = _new_mod(unreal.InputModifierNegate)
        neg_y.set_editor_property("b_x", False)
        neg_y.set_editor_property("b_y", True)
        neg_y.set_editor_property("b_z", False)

        # Clear any pre-existing mappings
        imc.set_editor_property("mappings", [])

        _add_key(ia_move, "D")                           # right  (1,0)
        _add_key(ia_move, "A",      [neg_x])             # left  (-1,0)
        _add_key(ia_move, "W",      [swiz_yxz])          # fwd   (0,1)
        _add_key(ia_move, "S",      [swiz_s, neg_y])     # back  (0,-1)
        _add_key(ia_move, "Gamepad_Left2DAxis")          # gamepad 2D

        eal.save_asset(imc.get_path_name(), only_if_is_dirty=False)
        ok("IMC_Default saved with WASD + Gamepad mappings")

    except Exception as exc:
        warn(f"Could not set IMC mappings programmatically: {exc}")
        warn("Open IMC_Default manually and add WASD + Gamepad_Left2DAxis → IA_Move")
        warn("  W: SwizzleInputAxisValues(YXZ)")
        warn("  S: SwizzleInputAxisValues(YXZ) + NegateAxisValues(Y=true)")
        warn("  A: NegateAxisValues(X=true)")
        warn("  D: no modifier")
        warn("  Gamepad_Left2DAxis: no modifier")
        eal.save_asset(imc.get_path_name(), only_if_is_dirty=False)

# ── 3. BP_PyraCharacter ───────────────────────────────────────────────────────
hdr("3 / 6 — BP_PyraCharacter")
ensure_dir(PYRA_PKG)

ba_char_cls = unreal.load_class(None, "/Script/BrawlArena.ABACharacter")
if ba_char_cls is None:
    warn("ABACharacter class not found. Is the BrawlArena module compiled and loaded?")
else:
    ok(f"ABACharacter class loaded: {ba_char_cls.get_name()}")

    fac = unreal.BlueprintFactory()
    fac.set_editor_property("parent_class", ba_char_cls)
    bp_pyra = make_asset("BP_PyraCharacter", PYRA_PKG, unreal.Blueprint, fac)

    if bp_pyra:
        # Compile the Blueprint to generate its class before CDO access
        unreal.EditorBlueprintLibrary.compile_blueprint(bp_pyra)
        ok("BP_PyraCharacter compiled")

        pyra_cls = unreal.load_class(None, f"{PYRA_PKG}/BP_PyraCharacter.BP_PyraCharacter_C")
        if pyra_cls:
            cdo = unreal.get_default_object(pyra_cls)

            # Set skeletal mesh on the inherited Mesh component
            if sk_mage:
                try:
                    mesh_comp = cdo.get_editor_property("mesh")
                    if mesh_comp:
                        mesh_comp.set_editor_property("skeletal_mesh_asset", sk_mage)
                        ok(f"Set Mesh component -> SK_Mage")
                    else:
                        warn("Mesh component not found via get_editor_property('mesh'); set manually")
                except Exception as exc:
                    warn(f"Could not set mesh: {exc} — set manually in BP_PyraCharacter Details")

            # Wire Enhanced Input props (UPROPERTY on ABACharacter)
            try:
                if imc:
                    cdo.set_editor_property("default_mapping_context", imc)
                    ok("Set DefaultMappingContext = IMC_Default")
                if ia_move:
                    cdo.set_editor_property("move_action", ia_move)
                    ok("Set MoveAction = IA_Move")
                if ia_look:
                    cdo.set_editor_property("look_action", ia_look)
                    ok("Set LookAction = IA_Look")
            except Exception as exc:
                warn(f"Could not set input props on CDO: {exc}")
                warn("Open BP_PyraCharacter and set DefaultMappingContext/MoveAction/LookAction manually")

            # Recompile after property changes
            unreal.EditorBlueprintLibrary.compile_blueprint(bp_pyra)
            eal.save_asset(bp_pyra.get_path_name(), only_if_is_dirty=False)
            ok("BP_PyraCharacter saved")
        else:
            warn("Could not load BP_PyraCharacter_C — compile or set mesh manually")

# ── 4. BP_BAGameMode ─────────────────────────────────────────────────────────
hdr("4 / 6 — BP_BAGameMode")
ensure_dir(CORE_PKG)

ba_gm_cls = unreal.load_class(None, "/Script/BrawlArena.ABAGameMode")
if ba_gm_cls is None:
    warn("ABAGameMode class not found — is the BrawlArena module loaded?")
else:
    ok(f"ABAGameMode class loaded: {ba_gm_cls.get_name()}")

    fac2 = unreal.BlueprintFactory()
    fac2.set_editor_property("parent_class", ba_gm_cls)
    bp_gm = make_asset("BP_BAGameMode", CORE_PKG, unreal.Blueprint, fac2)

    if bp_gm:
        unreal.EditorBlueprintLibrary.compile_blueprint(bp_gm)
        ok("BP_BAGameMode compiled")

        gm_cls = unreal.load_class(None, f"{CORE_PKG}/BP_BAGameMode.BP_BAGameMode_C")
        if gm_cls:
            cdo_gm = unreal.get_default_object(gm_cls)
            pyra_cls = unreal.load_class(None, f"{PYRA_PKG}/BP_PyraCharacter.BP_PyraCharacter_C")
            if pyra_cls:
                try:
                    cdo_gm.set_editor_property("default_pawn_class", pyra_cls)
                    ok("Set DefaultPawnClass = BP_PyraCharacter_C on BP_BAGameMode CDO")
                except Exception as exc:
                    warn(f"Could not set DefaultPawnClass: {exc}")
                    warn("Open BP_BAGameMode Class Defaults and set Default Pawn Class manually")
            else:
                warn("BP_PyraCharacter_C not found — set DefaultPawnClass manually in BP_BAGameMode")

            unreal.EditorBlueprintLibrary.compile_blueprint(bp_gm)
            eal.save_asset(bp_gm.get_path_name(), only_if_is_dirty=False)
            ok("BP_BAGameMode saved")
        else:
            warn("Could not load BP_BAGameMode_C")

# ── 5. Arena_01 World Settings ───────────────────────────────────────────────
hdr("5 / 6 — Arena_01 World Settings: GameMode Override")

# When run headless (-ExecutePythonScript), no level is open — load Arena_01 first.
ARENA_MAP = "/Game/BrawlArena/Maps/Arena_01"
try:
    cur = unreal.EditorLevelLibrary.get_editor_world()
    if cur is None or cur.get_name() != "Arena_01":
        if eal.does_asset_exist(ARENA_MAP):
            unreal.EditorLevelLibrary.load_level(ARENA_MAP)
            ok(f"Loaded level {ARENA_MAP}")
        else:
            warn(f"{ARENA_MAP} does not exist — cannot set World Settings")
except Exception as exc:
    warn(f"Could not load Arena_01 ({exc}); attempting World Settings on current world")

world = unreal.EditorLevelLibrary.get_editor_world()
if world:
    ok(f"Active level: {world.get_name()}")
    ws = world.get_world_settings()
    gm_cls_ref = unreal.load_class(None, f"{CORE_PKG}/BP_BAGameMode.BP_BAGameMode_C")
    if gm_cls_ref:
        try:
            ws.set_editor_property("default_game_mode", gm_cls_ref)
            ok("Set DefaultGameMode = BP_BAGameMode on World Settings")
            unreal.EditorLevelLibrary.save_all_dirty_levels()
            ok("Level saved")
        except Exception as exc:
            warn(f"Could not set game mode on world settings: {exc}")
            warn("Open Arena_01 World Settings (Window > World Settings) and set GameMode Override manually")
    else:
        warn("BP_BAGameMode_C not found — set World Settings GameMode Override manually")
else:
    warn("No active editor world found — open Arena_01.umap first and re-run steps 5-6 only")

# ── 6. Final save-all ───────────────────────────────────────────────────────
hdr("6 / 6 — Save all")
# Blanket save for any dirty assets not yet saved
try:
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    ok("save_dirty_packages completed")
except Exception as exc:
    warn(f"save_dirty_packages failed ({exc}); assets were saved per-step above")

hdr("COMPLETE")
unreal.log("""
Assets created (check Content Browser):
  /Game/BrawlArena/Characters/Pyra/SK_Mage          (skeletal mesh + skeleton)
  /Game/BrawlArena/Input/IA_Move                    (Axis2D)
  /Game/BrawlArena/Input/IA_Look                    (Axis2D)
  /Game/BrawlArena/Input/IMC_Default                (WASD + Gamepad mapped)
  /Game/BrawlArena/Characters/Pyra/BP_PyraCharacter (from ABACharacter)
  /Game/BrawlArena/Core/BP_BAGameMode               (from ABAGameMode)

Manual verification / fallback steps:
  [A] Open BP_PyraCharacter > Components > Mesh > Details > Skeletal Mesh = SK_Mage
  [B] Open BP_PyraCharacter > Class Defaults:
        DefaultMappingContext = IMC_Default
        MoveAction  = IA_Move
        LookAction  = IA_Look
  [C] Open BP_BAGameMode > Class Defaults > Default Pawn Class = BP_PyraCharacter
  [D] Open Arena_01 > World Settings > Game Mode Override = BP_BAGameMode
  [E] Ensure Arena_01 has at least one PlayerStart actor

NOTE on animations:
  KayKit Adventures .glb characters have NO locomotion animation sequences.
  The mage will spawn as a T-pose.  Import Mixamo walk/idle FBXs retargeted to
  Skel_Mage to add motion (see Docs/AssetSourcingGuide.md for guidance).

PIE test:
  Play > Standalone / Listen Server with >= 2 clients.
  Verify: mage spawns at PlayerStart, WASD moves it, camera tracks.
""")
