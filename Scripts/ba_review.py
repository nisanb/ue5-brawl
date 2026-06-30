import unreal
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/BrawlArena/Maps/Arena_01")
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def wb(a):
    o, e = a.get_actor_bounds(False); return round(o.z - e.z), round(o.z + e.z)


cats = {}
for a in eas.get_all_level_actors():
    lbl = a.get_actor_label()
    cls = a.get_class().get_name()
    loc = a.get_actor_location()
    cat = None
    if cls == "PlayerStart":
        cat = "PlayerStart"
    else:
        for p in ("BA_Floor", "Floor_Collision", "Wall_", "Cover_", "Bush_", "Banner_", "Gameplay_"):
            if lbl.startswith(p):
                cat = p.rstrip("_"); break
    if not cat:
        continue
    bot, top = wb(a)
    cats.setdefault(cat, []).append((lbl, round(loc.x), round(loc.y), bot, top))

for cat in sorted(cats):
    items = cats[cat]
    unreal.log(f"REV === {cat} (n={len(items)}) ===")
    if cat == "Wall":
        zs = set(b for (_, _, _, b, _) in items)
        tops = set(t for (_, _, _, _, t) in items)
        unreal.log(f"REV   wall bottoms={sorted(zs)} tops={sorted(tops)}")
    else:
        for it in sorted(items, key=lambda x: (x[1], x[2])):
            unreal.log(f"REV   {it[0]}  x={it[1]} y={it[2]} bot={it[3]} top={it[4]}")
unreal.log("REV DONE")
