"""Deliverables generated straight from design state: elevation SVG,
component schedule, capacity, validation and open-questions reports."""
from __future__ import annotations

from collections import Counter
from html import escape

from .catalog import Catalog
from .units import fmt_in
from .validate import capacity

_FILL = {"individual": "#c9a77c", "display": "#e3c89b", "bulk": "#a8875f", "filler": "#d9c2a0",
         "top_trim": "#8d6e4c", "toe_kick": "#5f4a35", "lighting": "#ffe08a"}


def elevation_svg(cat: Catalog, design, title: str = "Front Elevation") -> str:
    b = design.brief
    s = 6.0  # px per inch
    m = 90
    W, H = b.wall_width * s + 2 * m, b.wall_height * s + 2 * m + 60
    Y = lambda z: m + (b.wall_height - z) * s  # noqa: E731
    X = lambda x: m + x * s  # noqa: E731
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" '
         f'viewBox="0 0 {W:.0f} {H:.0f}" font-family="Helvetica,Arial,sans-serif">',
         f'<rect width="100%" height="100%" fill="white"/>',
         f'<rect x="{X(0)}" y="{Y(b.wall_height)}" width="{b.wall_width*s}" height="{b.wall_height*s}" '
         f'fill="#f4f1ea" stroke="#999" stroke-dasharray="6 4"/>']
    for p in sorted(design.placements, key=lambda p: p.role == "lighting"):
        h = max(p.height * s, 2)
        o.append(f'<rect x="{X(p.x):.2f}" y="{Y(p.z + p.height):.2f}" width="{p.width*s:.2f}" height="{h:.2f}" '
                 f'fill="{_FILL.get(p.role, "#ccc")}" stroke="#3b2e22" stroke-width="1"/>')
        if p.role in {"individual", "bulk"} or (p.role == "display" and p.name.endswith("_1")):
            label = p.bay if p.role != "display" else "DISPLAY"
            o.append(f'<text x="{X(p.x + p.width/2):.1f}" y="{Y(p.z + p.height/2):.1f}" font-size="13" '
                     f'text-anchor="middle" fill="#2b2118">{escape(label)}</text>')
            o.append(f'<text x="{X(p.x + p.width/2):.1f}" y="{Y(p.z + p.height/2)+16:.1f}" font-size="11" '
                     f'text-anchor="middle" fill="#2b2118">{escape(fmt_in(p.width))}</text>')
    # Overall dimension strings
    yb = Y(0) + 30
    o.append(f'<line x1="{X(0)}" y1="{yb}" x2="{X(b.wall_width)}" y2="{yb}" stroke="#000"/>')
    o.append(f'<text x="{X(b.wall_width/2)}" y="{yb-6}" font-size="14" text-anchor="middle">'
             f'{escape(fmt_in(b.wall_width))}</text>')
    xr = X(b.wall_width) + 30
    o.append(f'<line x1="{xr}" y1="{Y(0)}" x2="{xr}" y2="{Y(b.wall_height)}" stroke="#000"/>')
    o.append(f'<text x="{xr+8}" y="{Y(b.wall_height/2)}" font-size="14">{escape(fmt_in(b.wall_height))}</text>')
    # Bay widths chain
    yc = Y(0) + 55
    for p in sorted([p for p in design.placements if p.role in {"individual", "filler"} or
                     (p.bay == "CENTER" and p.name == "Center_Lower")], key=lambda p: p.x):
        o.append(f'<line x1="{X(p.x)}" y1="{yc-5}" x2="{X(p.x)}" y2="{yc+5}" stroke="#000"/>')
        o.append(f'<text x="{X(p.x+p.width/2)}" y="{yc-4}" font-size="10" text-anchor="middle">'
                 f'{escape(fmt_in(p.width))}</text>')
    o.append(f'<line x1="{X(0)}" y1="{yc}" x2="{X(b.wall_width)}" y2="{yc}" stroke="#000"/>')
    o.append(f'<text x="{m}" y="30" font-size="18" font-weight="bold">{escape(title)}</text>')
    o.append(f'<text x="{m}" y="52" font-size="12" fill="#a00">PRELIMINARY - NOT FOR MANUFACTURING. '
             f'{"PLACEHOLDER COMPONENT DATA." if capacity(cat, design)["placeholder_data"] else ""}</text>')
    o.append("</svg>")
    return "\n".join(o)


def schedule_md(cat: Catalog, design) -> str:
    rows = Counter()
    sizes = {}
    for p in design.placements:
        key = (p.component_id, round(p.width, 4), round(p.height, 4))
        rows[key] += 1
        sizes[key] = p
    out = ["| Component | Name | Qty | W | H | D | Bottles ea | Data |", "|---|---|---|---|---|---|---|---|"]
    for (cid, w, h), n in sorted(rows.items()):
        c, p = cat[cid], sizes[(cid, w, h)]
        prov = "PLACEHOLDER" if c.is_placeholder else c.approval_status
        out.append(f"| {cid} | {c.name} | {n} | {fmt_in(p.width)} | {fmt_in(p.height)} | {fmt_in(p.depth)} | "
                   f"{c.total_bottles or '-'}{' (est.)' if c.capacity_is_estimate else ''} | {prov} |")
    return "\n".join(out)


def capacity_md(cat: Catalog, design) -> str:
    cap = capacity(cat, design)
    out = [f"**Total: {cap['total']} bottles**" + (" (includes estimates)" if cap["includes_estimates"] else "")]
    if cap["placeholder_data"]:
        out.append("> Capacities come from PLACEHOLDER data and are not Heritage figures.")
    out.append("\n| Bottle type | Count |\n|---|---|")
    out += [f"| {t} | {n} |" for t, n in sorted(cap["by_type"].items())]
    out.append("\n| Bay | Bottles |\n|---|---|")
    out += [f"| {bay} | {n} |" for bay, n in sorted(cap["by_bay"].items())]
    return "\n".join(out)


def validation_md(design) -> str:
    if not design.issues:
        return "No issues."
    return "\n".join(f"- **{i.severity.upper()}** `{i.code}`: {i.message}" for i in design.issues)


def open_questions(cat: Catalog, design) -> list[str]:
    q = []
    if capacity(cat, design)["placeholder_data"]:
        q.append("Real Heritage component files and metadata are needed; every dimension and capacity here is placeholder.")
    codes = {i.code for i in design.issues}
    if "UNUSED_HEIGHT" in codes:
        q.append("Space above racking: standard approach for this ceiling height (taller modules, upper cabinets, soffit, open)?")
    q += [
        "Filler rules: approved minimum/maximum scribe filler widths, and whether fillers go at walls only or also between sections.",
        "Toe kick and crown: standard heights, setbacks, and whether crown runs to ceiling.",
        "Display rows: approved row heights and how many rows Heritage typically stacks in a center feature.",
        "Bulk storage under display: diamond bin vs rectangular bin preference for contemporary walnut.",
        "LED: channel location (front edge of display shelf vs back), driver location, and electrical rough-in requirements.",
        "Rack depth and wall anchoring method for a 108\" tall wall.",
    ]
    return q


def plan_svg(cat: Catalog, room_design, title: str = "Floor Plan") -> str:
    """Top-down plan of a room: walls, door openings and swings, rack footprints, aisle."""
    from .room import SIDES, door_swing_rect, room_boxes

    b = room_design.brief
    s, m, T = 5.0, 80, 5.0
    Wpx, Hpx = b.width * s + 2 * m, b.depth * s + 2 * m + 50
    X = lambda x: m + x * s            # noqa: E731
    Y = lambda y: m + (b.depth - y) * s  # back wall at the top of the sheet  # noqa: E731
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wpx:.0f}" height="{Hpx:.0f}" '
         f'viewBox="0 0 {Wpx:.0f} {Hpx:.0f}" font-family="Helvetica,Arial,sans-serif">',
         '<rect width="100%" height="100%" fill="white"/>',
         f'<rect x="{X(-T)}" y="{Y(b.depth + T)}" width="{(b.width + 2*T)*s}" height="{(b.depth + 2*T)*s}" fill="#777"/>',
         f'<rect x="{X(0)}" y="{Y(b.depth)}" width="{b.width*s}" height="{b.depth*s}" fill="#f4f1ea"/>']
    # door openings: punch the wall, draw swing area
    for side in SIDES:
        for d in b.walls[side].doors:
            if side == "back":
                r = (d.offset, b.depth, d.width, T)
            elif side == "front":
                r = (b.width - d.offset - d.width, -T, d.width, T)
            elif side == "left":
                r = (-T, d.offset, T, d.width)
            else:
                r = (b.width, b.depth - d.offset - d.width, T, d.width)
            o.append(f'<rect x="{X(r[0]):.1f}" y="{Y(r[1] + r[3]):.1f}" width="{r[2]*s:.1f}" height="{r[3]*s:.1f}" fill="white"/>')
            if d.swing == "in":
                x0, x1, y0, y1 = door_swing_rect(room_design, side, d)
                o.append(f'<rect x="{X(x0):.1f}" y="{Y(y1):.1f}" width="{(x1-x0)*s:.1f}" height="{(y1-y0)*s:.1f}" '
                         'fill="none" stroke="#c0392b" stroke-dasharray="5 4"/>')
    for r in room_boxes(room_design):
        if r["role"] in ("lighting", "top_trim", "toe_kick"):
            continue
        o.append(f'<rect x="{X(r["x"]):.2f}" y="{Y(r["y"] + r["dy"]):.2f}" width="{r["dx"]*s:.2f}" '
                 f'height="{r["dy"]*s:.2f}" fill="{_FILL.get(r["role"], "#ccc")}" stroke="#3b2e22" stroke-width="0.8"/>')
    for c in room_design.corner_units:
        o.append(f'<rect x="{X(c["x"]):.2f}" y="{Y(c["y"] + c["dy"]):.2f}" width="{c["dx"]*s:.2f}" '
                 f'height="{c["dy"]*s:.2f}" fill="#efe2cc" stroke="#3b2e22" stroke-dasharray="4 3"/>')
        o.append(f'<text x="{X(c["x"] + c["dx"]/2):.1f}" y="{Y(c["y"] + c["dy"]/2):.1f}" font-size="10" '
                 'text-anchor="middle">CURVED</text>')
    # overall dimensions
    o.append(f'<text x="{X(b.width/2)}" y="{Y(b.depth + T) - 12}" font-size="14" text-anchor="middle">'
             f'{escape(fmt_in(b.width))} (back wall)</text>')
    o.append(f'<text x="{X(-T) - 12}" y="{Y(b.depth/2)}" font-size="14" text-anchor="middle" '
             f'transform="rotate(-90 {X(-T) - 12} {Y(b.depth/2)})">{escape(fmt_in(b.depth))}</text>')
    tot = capacity(cat, room_design)["total"]
    o.append(f'<text x="{m}" y="{Hpx - 38}" font-size="15" font-weight="bold">{escape(title)} - {tot} bottles</text>')
    o.append(f'<text x="{m}" y="{Hpx - 18}" font-size="12" fill="#b03a2e">PRELIMINARY - NOT FOR MANUFACTURING. '
             'PLACEHOLDER COMPONENT DATA AND CORNER/DOOR RULES.</text>')
    o.append('</svg>')
    return "\n".join(o)
