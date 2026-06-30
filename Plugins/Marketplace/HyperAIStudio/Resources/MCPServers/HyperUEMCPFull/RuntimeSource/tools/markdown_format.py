# Games by Hyper 2026.

"""
Markdown formatters for tool results.
Converts JSON result dicts to compact Markdown strings (~40-50% smaller than JSON).
"""


def _vec(arr, fmt=".1f"):
    if not arr or not isinstance(arr, list):
        return ""
    return ", ".join(f"{v:{fmt}}" for v in arr)


def _transform_line(t, prefix=""):
    if not t:
        return ""
    loc = t.get("loc", [])
    rot = t.get("rot", [])
    scl = t.get("scale", [])
    parts = []
    if loc:
        parts.append(f"loc({_vec(loc)})")
    if rot and any(v != 0.0 for v in rot):
        parts.append(f"rot({_vec(rot)})")
    if scl and any(v != 1.0 for v in scl):
        parts.append(f"scale({_vec(scl, '.2f')})")
    if not parts:
        return ""
    return f"{prefix}{' '.join(parts)}\n"


def actors_md(data: dict) -> str:
    actors = data.get("actors", [])
    if not actors:
        return "No actors found."
    lines = [f"## Actors ({len(actors)})\n",
             "| # | Label | Class | Location |",
             "|---|-------|-------|----------|"]
    for i, a in enumerate(actors, 1):
        loc = a.get("transform", {}).get("loc", [])
        loc_s = f"({_vec(loc)})" if loc else ""
        lines.append(f"| {i} | {a.get('label', a.get('name', ''))} | {a.get('class', '')} | {loc_s} |")
    return "\n".join(lines) + "\n"


def actor_details_md(data: dict) -> str:
    lines = [f"## {data.get('label', data.get('name', '?'))} ({data.get('class', '?')})\n"]
    lines.append(f"- **path**: {data.get('path', '')}")
    t = data.get("transform")
    if t:
        lines.append(f"- **transform**: {_transform_line(t).strip()}")
    if data.get("is_hidden"):
        lines.append("- **hidden**: yes")
    tags = data.get("tags", [])
    if tags:
        lines.append(f"- **tags**: {', '.join(tags)}")
    comps = data.get("components", [])
    if comps:
        lines.append(f"\n### Components ({len(comps)})\n")
        lines.append("| Name | Class |")
        lines.append("|------|-------|")
        for c in comps:
            lines.append(f"| {c.get('name', '')} | {c.get('class', '')} |")
    return "\n".join(lines) + "\n"


def component_details_md(data: dict) -> str:
    lines = [f"## {data.get('name', '?')} ({data.get('class', '?')})\n"]
    lines.append(f"- **owner**: {data.get('owner', '')}")
    mob = data.get("mobility")
    if mob:
        lines.append(f"- **mobility**: {mob}")
    t = data.get("relative_transform")
    if t:
        lines.append(f"- **transform**: {_transform_line(t).strip()}")
    props = data.get("properties", [])
    if props:
        lines.append(f"\n### Properties ({len(props)})\n")
        lines.append("| Name | Type | Value |")
        lines.append("|------|------|-------|")
        for p in props:
            val = str(p.get("value", "")).replace("|", "\\|")
            if len(val) > 80:
                val = val[:77] + "..."
            lines.append(f"| {p.get('name', '')} | {p.get('type', '')} | {val} |")
    return "\n".join(lines) + "\n"


def browse_assets_md(data: dict) -> str:
    assets = data.get("assets", [])
    total = data.get("total", len(assets))
    if not assets:
        return "No assets found."
    lines = [f"## Assets ({len(assets)}/{total})\n",
             "| # | Name | Class | Path |",
             "|---|------|-------|------|"]
    for i, a in enumerate(assets, 1):
        lines.append(f"| {i} | {a.get('name', '')} | {a.get('class', '')} | {a.get('path', '')} |")
    return "\n".join(lines) + "\n"


def asset_properties_md(data: dict) -> str:
    lines = [f"## {data.get('class', '?')}\n"]
    lines.append(f"- **path**: {data.get('path', '')}")
    hier = data.get("class_hierarchy", [])
    if hier:
        lines.append(f"- **hierarchy**: {' → '.join(hier)}")
    parent = data.get("parent_class")
    if parent:
        lines.append(f"- **parent**: {parent}")
    bp_type = data.get("blueprint_type")
    if bp_type:
        lines.append(f"- **type**: {bp_type}")

    # Variables
    variables = data.get("variables", [])
    if variables:
        lines.append(f"\n### Variables ({len(variables)})\n")
        lines.append("| Name | Type | Default |")
        lines.append("|------|------|---------|")
        for v in variables:
            if isinstance(v, dict):
                val = str(v.get("default", "")).replace("|", "\\|")
                if len(val) > 60:
                    val = val[:57] + "..."
                lines.append(f"| {v.get('name', '')} | {v.get('type', '')} | {val} |")
            else:
                lines.append(f"| {v} | | |")

    # Functions
    functions = data.get("functions", [])
    if functions:
        lines.append(f"\n### Functions ({len(functions)})\n")
        for f in functions:
            if isinstance(f, dict):
                lines.append(f"- `{f.get('name', '')}` — {f.get('access', '')}")
            else:
                lines.append(f"- `{f}`")

    # Components
    components = data.get("components", [])
    if components:
        lines.append(f"\n### Components ({len(components)})\n")
        lines.append("| Name | Class |")
        lines.append("|------|-------|")
        for c in components:
            if isinstance(c, dict):
                lines.append(f"| {c.get('name', '')} | {c.get('class', '')} |")
            else:
                lines.append(f"| {c} | |")

    # Properties
    props = data.get("properties", [])
    if props:
        lines.append(f"\n### Properties ({len(props)})\n")
        lines.append("| Name | Type | Value |")
        lines.append("|------|------|-------|")
        for p in props:
            val = str(p.get("value", "")).replace("|", "\\|")
            if len(val) > 60:
                val = val[:57] + "..."
            lines.append(f"| {p.get('name', '')} | {p.get('type', '')} | {val} |")
    return "\n".join(lines) + "\n"
