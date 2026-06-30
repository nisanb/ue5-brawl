import unreal
paths = {
    "tree": "/Game/BrawlArena/Maps/Kit/Nature/tree_single_A",
    "pillar": "/Game/BrawlArena/Maps/Kit/Dungeon/pillar",
    "coin": "/Game/BrawlArena/Maps/Kit/Dungeon/coin_stack_large",
    "banner_blue": "/Game/BrawlArena/Maps/Kit/Dungeon/banner_blue",
    "rock": "/Game/BrawlArena/Maps/Kit/Nature/rock_single_A",
}
for name, p in paths.items():
    m = unreal.load_asset(p)
    if not m:
        unreal.log(f"MB {name}: NOT FOUND at {p}"); continue
    b = m.get_bounds()
    ext = b.box_extent; org = b.origin
    unreal.log(f"MB {name}: ext=(x{ext.x:.2f}, y{ext.y:.2f}, z{ext.z:.2f}) origin=(x{org.x:.2f}, y{org.y:.2f}, z{org.z:.2f})")
unreal.log("MB DONE")
