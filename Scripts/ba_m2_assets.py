"""
BrawlArena M2 — GAS Asset Creation Script
==========================================
Run from the live editor via:
    py "C:/Users/sk8r/Documents/Unreal Projects/BrawlArena/Scripts/ba_m2_assets.py"
Or push via ba_remote_run.py.

Creates / updates:
  1. IA_Fire  (InputAction, Boolean trigger)
  2. IMC_Default — adds LMB + Gamepad_RightTrigger → IA_Fire
  3. WBP_HealthBar (Blueprint UserWidget, parent = UBAHealthBarWidget)
  4. BP_PyraCharacter CDO — sets FireAction, HealthBarWidgetClass
     (InitStatsEffectClass / EmberBoltAbilityClass already default to C++ classes)

After running this script, follow the MANUAL STEPS at the end of the log output
to wire the Progress Bar inside WBP_HealthBar.
"""

import unreal

eal  = unreal.EditorAssetLibrary
atls = unreal.AssetToolsHelpers.get_asset_tools()

INPUT_PKG  = "/Game/BrawlArena/Input"
UI_PKG     = "/Game/BrawlArena/UI"
PYRA_PKG   = "/Game/BrawlArena/Characters/Pyra"


def hdr(msg):
    unreal.log(f"\n{'='*60}\n  {msg}\n{'='*60}")


def ok(msg):
    unreal.log(f"  [OK] {msg}")


def warn(msg):
    unreal.log_warning(f"  [WARN] {msg}")


def ensure_dir(pkg):
    if not eal.does_directory_exist(pkg):
        eal.make_directory(pkg)


def make_asset(name, pkg, asset_class, factory):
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


# ── 1. IA_Fire ────────────────────────────────────────────────────────────────
hdr("1 / 4 — IA_Fire (InputAction, Boolean/Digital)")
ensure_dir(INPUT_PKG)

ia_fire = make_asset("IA_Fire", INPUT_PKG, unreal.InputAction, None)
if ia_fire:
    # Boolean (digital) trigger — not an axis, just pressed/released
    ia_fire.set_editor_property("value_type", unreal.InputActionValueType.BOOLEAN)
    eal.save_asset(ia_fire.get_path_name(), only_if_is_dirty=False)
    ok("IA_Fire value_type = BOOLEAN")

# ── 2. IMC_Default — add IA_Fire mappings ─────────────────────────────────────
hdr("2 / 4 — IMC_Default: add LMB + Gamepad_RightTrigger → IA_Fire")

imc_path = f"{INPUT_PKG}/IMC_Default"
imc = unreal.load_asset(imc_path) if eal.does_asset_exist(imc_path) else None

if imc is None:
    warn("IMC_Default not found — creating a fresh one (run ba_m1_setup.py first for WASD)")
    imc = make_asset("IMC_Default", INPUT_PKG,
                     unreal.InputMappingContext, None)

if imc and ia_fire:
    try:
        current_mappings = list(imc.get_editor_property("mappings"))

        def _key(key_name_str):
            k = unreal.Key()
            k.set_editor_property("key_name", key_name_str)
            return k

        # Check if IA_Fire mappings already present
        existing_actions = [
            m.get_editor_property("action")
            for m in current_mappings
            if m.get_editor_property("action") is not None
        ]
        fire_already_mapped = any(
            a.get_path_name() == ia_fire.get_path_name()
            for a in existing_actions
        )

        if not fire_already_mapped:
            # Left Mouse Button → IA_Fire (no modifiers)
            lmb_mapping = unreal.EnhancedActionKeyMapping()
            lmb_mapping.set_editor_property("action", ia_fire)
            lmb_mapping.set_editor_property("key", _key("LeftMouseButton"))
            current_mappings.append(lmb_mapping)
            ok("  Added: LeftMouseButton → IA_Fire")

            # Gamepad Right Trigger → IA_Fire (no modifiers)
            rt_mapping = unreal.EnhancedActionKeyMapping()
            rt_mapping.set_editor_property("action", ia_fire)
            rt_mapping.set_editor_property("key", _key("Gamepad_RightTrigger"))
            current_mappings.append(rt_mapping)
            ok("  Added: Gamepad_RightTrigger → IA_Fire")

            imc.set_editor_property("mappings", current_mappings)
            eal.save_asset(imc.get_path_name(), only_if_is_dirty=False)
            ok("IMC_Default saved")
        else:
            ok("IA_Fire mappings already present in IMC_Default — skipped")

    except Exception as exc:
        warn(f"Could not update IMC_Default programmatically: {exc}")
        warn("MANUAL: open IMC_Default, add:")
        warn("  LeftMouseButton → IA_Fire")
        warn("  Gamepad_RightTrigger → IA_Fire")

# ── 3. WBP_HealthBar ─────────────────────────────────────────────────────────
hdr("3 / 4 — WBP_HealthBar (Blueprint UUserWidget child of UBAHealthBarWidget)")
ensure_dir(UI_PKG)

# Reflected class name: UBAHealthBarWidget → /Script/BrawlArena.BAHealthBarWidget
hb_widget_cls = unreal.load_class(None, "/Script/BrawlArena.BAHealthBarWidget")
if hb_widget_cls is None:
    warn("BAHealthBarWidget C++ class not found — is the module compiled and loaded?")
    warn("Relaunch the editor after a successful Build.bat and re-run this script.")
else:
    ok(f"BAHealthBarWidget class loaded: {hb_widget_cls.get_name()}")

    widget_fac = unreal.WidgetBlueprintFactory()
    widget_fac.set_editor_property("parent_class", hb_widget_cls)

    wbp_hb = make_asset("WBP_HealthBar", UI_PKG, unreal.WidgetBlueprint, widget_fac)

    if wbp_hb:
        try:
            unreal.BlueprintEditorLibrary.compile_blueprint(wbp_hb)
            ok("WBP_HealthBar compiled")
        except Exception as exc:
            warn(f"compile_blueprint failed: {exc}")
        eal.save_asset(wbp_hb.get_path_name(), only_if_is_dirty=False)
        ok("WBP_HealthBar saved")

# ── 4. BP_PyraCharacter CDO ───────────────────────────────────────────────────
hdr("4 / 4 — BP_PyraCharacter CDO: FireAction + HealthBarWidgetClass")

pyra_bp_path = f"{PYRA_PKG}/BP_PyraCharacter"
bp_pyra = unreal.load_asset(pyra_bp_path) if eal.does_asset_exist(pyra_bp_path) else None

if bp_pyra is None:
    warn("BP_PyraCharacter not found — run ba_m1_setup.py first")
else:
    pyra_cls = unreal.load_class(None, f"{PYRA_PKG}/BP_PyraCharacter.BP_PyraCharacter_C")

    if pyra_cls is None:
        unreal.BlueprintEditorLibrary.compile_blueprint(bp_pyra)
        pyra_cls = unreal.load_class(None, f"{PYRA_PKG}/BP_PyraCharacter.BP_PyraCharacter_C")

    if pyra_cls:
        cdo = unreal.get_default_object(pyra_cls)

        # Set IA_Fire
        if ia_fire:
            try:
                cdo.set_editor_property("fire_action", ia_fire)
                ok("Set FireAction = IA_Fire on BP_PyraCharacter CDO")
            except Exception as exc:
                warn(f"Could not set fire_action: {exc}")
                warn("MANUAL: open BP_PyraCharacter > Class Defaults > BA|Input > FireAction = IA_Fire")

        # Set HealthBarWidgetClass
        wbp_path = f"{UI_PKG}/WBP_HealthBar"
        wbp_cls = unreal.load_class(None, f"{wbp_path}.WBP_HealthBar_C")
        if wbp_cls is None and eal.does_asset_exist(wbp_path):
            # Try loading the asset directly and get its class
            wbp_asset = unreal.load_asset(wbp_path)
            if wbp_asset:
                wbp_cls = unreal.load_class(None, f"{wbp_path}.WBP_HealthBar_C")

        if wbp_cls:
            try:
                cdo.set_editor_property("health_bar_widget_class", wbp_cls)
                ok("Set HealthBarWidgetClass = WBP_HealthBar_C on BP_PyraCharacter CDO")
            except Exception as exc:
                warn(f"Could not set health_bar_widget_class: {exc}")
                warn("MANUAL: open BP_PyraCharacter > Class Defaults > BA|UI > HealthBarWidgetClass = WBP_HealthBar")
        else:
            warn("WBP_HealthBar_C class not found — set HealthBarWidgetClass manually")
            warn("MANUAL: open BP_PyraCharacter > Class Defaults > BA|UI > HealthBarWidgetClass = WBP_HealthBar")

        # Recompile and save
        unreal.BlueprintEditorLibrary.compile_blueprint(bp_pyra)
        eal.save_asset(bp_pyra.get_path_name(), only_if_is_dirty=False)
        ok("BP_PyraCharacter compiled and saved")
    else:
        warn("Could not load BP_PyraCharacter_C — compile the Blueprint manually first")

# ── Final save ────────────────────────────────────────────────────────────────
hdr("Final save")
try:
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    ok("save_dirty_packages completed")
except Exception as exc:
    warn(f"save_dirty_packages: {exc}")

hdr("COMPLETE")
unreal.log("""
Assets created / updated:
  /Game/BrawlArena/Input/IA_Fire                   (Boolean InputAction)
  /Game/BrawlArena/Input/IMC_Default               (+LMB + RightTrigger → IA_Fire)
  /Game/BrawlArena/UI/WBP_HealthBar                (Blueprint UserWidget)
  /Game/BrawlArena/Characters/Pyra/BP_PyraCharacter (FireAction + HealthBarWidgetClass wired)

══════════════════════════════════════════════════════════
REQUIRED MANUAL STEPS — Complete before PIE testing
══════════════════════════════════════════════════════════

[A] Set up WBP_HealthBar widget layout (takes ~2 min):
    1. Double-click /Game/BrawlArena/UI/WBP_HealthBar to open it in the Widget Editor
    2. In the Designer panel, drag a "Progress Bar" widget onto the canvas
    3. In the Details panel for the Progress Bar:
         - Anchor: top-left, Position (0,0), Size X=120, Size Y=12
         - Fill Color and Opacity: R=1, G=0, B=0, A=1  (red)
         - "Percent" property: click the yellow "Bind" button, select "GetHealthPercent"
    4. Select the ROOT canvas panel (or the Progress Bar itself) and bind its Visibility:
         - Click "Bind" on IsVisible/Visibility
         - Select "IsOwnerDead" — set logic: return Visible when false, Hidden when true
         (Or tick "Is Variable" on the ProgressBar and do this in the Event Graph)
    5. Compile + Save WBP_HealthBar

[B] Verify BP_PyraCharacter Class Defaults:
    - BA|Input > FireAction      = IA_Fire
    - BA|GAS   > InitStatsEffectClass  = (should auto-default to UGE_InitStats C++ class)
    - BA|GAS   > EmberBoltAbilityClass = (should auto-default to UGA_EmberBolt C++ class)
    - BA|UI    > HealthBarWidgetClass  = WBP_HealthBar
    If any are blank, assign them manually and recompile.

[C] PIE test (Play As Listen Server, 2 clients):
    - Both characters should show a red health bar above their heads
    - Left-click fires an EmberBolt projectile (orange sphere, travels straight)
    - Hit the other player → their health bar shrinks by 20 %
    - 5 hits → health bar empties → character ragdolls / freezes
    - After 3 s the dead player respawns at PlayerStart with full health bar
    - Output Log should be clean (no errors / warnings)
""")
