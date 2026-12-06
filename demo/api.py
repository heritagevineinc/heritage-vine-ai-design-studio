"""Browser entry point for the demo page (runs under Pyodide). JSON in, JSON out.

All geometry comes from the hvds engine; this file only translates the form into a RoomBrief
and the RoomDesign into things the page can show.
"""
import json
from collections import Counter
from dataclasses import replace

from hvds.catalog import Catalog
from hvds.layout import OBJECTIVES, LayoutError
from hvds.reports import elevation_svg, plan_svg
from hvds.room import SIDES, Door, RoomBrief, WallSpec, room_boxes, solve_room
from hvds.sketchup_codegen import FINISH_RGB, ROLE_SHADE, WALL_DEPTH_BEHIND, _shade, generate_room
from hvds.units import UnitError, fmt_in, parse_length
from hvds.validate import capacity

CAT = None


def init(catalog_json: str) -> None:
    global CAT
    from hvds.catalog import Component
    CAT = Catalog([Component(**c) for c in json.loads(catalog_json)["components"]])


def _brief(f: dict) -> RoomBrief:
    walls = {s: WallSpec(racked=bool(f["walls"].get(s))) for s in ("back", "left", "right", "front")}
    for d in f.get("doors", []):
        walls[d["wall"]].doors.append(Door(offset=parse_length(d["offset"]), width=parse_length(d["width"]),
                                           swing=d["swing"], hinge=d["hinge"] or None))
    leg = f.get("leg", "").strip()
    return RoomBrief(width=parse_length(f["width"]), depth=parse_length(f["depth"]), height=parse_length(f["height"]),
                     walls=walls, feature_wall=f["feature"], material=f["material"], objective=f["objective"],
                     below_display=f["below"], corners=dict(f["corners"]),
                     curved_corner_leg=parse_length(leg) if leg else None)


def _schedule(d) -> list:
    rows = Counter()
    for p in d.placements:
        rows[(p.component_id, round(p.width, 3), round(p.height, 3))] += 1
    out = []
    for (cid, w, h), n in sorted(rows.items()):
        c = CAT[cid]
        out.append({"id": cid, "name": c.name, "qty": n, "w": fmt_in(w), "h": fmt_in(h),
                    "bottles": (c.total_bottles or 0) * n})
    return out


def _scene(b, d) -> dict:
    """Boxes in room coordinates for the 3D view. Same numbers the SketchUp build uses."""
    base = FINISH_RGB[b.material]
    col = {r: _shade(base, v) for r, v in ROLE_SHADE.items()}
    col["lighting"], col["corner"] = (255, 236, 180), _shade(base, 25)
    boxes = [{"role": r["role"], "wall": r["wall"], "x": r["x"], "y": r["y"], "z": r["z"], "dx": r["dx"], "dy": r["dy"], "dz": r["dz"],
              "c": col.get(r["role"], (180, 180, 180))} for r in room_boxes(d)]
    boxes += [{"role": "corner", "wall": c["corner"], "x": c["x"], "y": c["y"], "z": 0, "dx": c["dx"], "dy": c["dy"], "dz": c["dz"],
               "c": col["corner"]} for c in d.corner_units]
    doors = [{"wall": s, "offset": x.offset, "width": x.width, "height": x.height}
             for s in SIDES for x in b.walls[s].doors]
    return {"W": b.width, "D": b.depth, "H": b.height, "T": WALL_DEPTH_BEHIND, "boxes": boxes, "doors": doors}


def run(form_json: str) -> str:
    f = json.loads(form_json)
    try:
        b = _brief(f)
        d = solve_room(CAT, b)
    except (LayoutError, UnitError, ValueError, KeyError) as e:
        return json.dumps({"ok": False, "error": str(e)})
    styles = {}
    for obj in OBJECTIVES:
        try:
            styles[obj] = capacity(CAT, solve_room(CAT, replace(b, objective=obj)))["total"]
        except LayoutError:
            styles[obj] = None
    elev = [{"title": f"{r.wall.capitalize()} wall" + (f" run {r.index}" if
                       sum(1 for x in d.runs if x.wall == r.wall) > 1 else ""),
             "len": fmt_in(r.length), "feature": r.has_feature,
             "svg": elevation_svg(CAT, r.design, f"{r.wall} wall, run {r.index}") if r.design else None}
            for r in d.runs]
    return json.dumps({
        "ok": True,
        "summary": d.summary,
        "dims": f"{fmt_in(b.width)} x {fmt_in(b.depth)} x {fmt_in(b.height)}",
        "bottles": capacity(CAT, d)["total"],
        "plan": plan_svg(CAT, d, "Floor plan"),
        "elevations": elev,
        "issues": [{"sev": i.severity, "code": i.code, "msg": i.message} for i in d.issues],
        "styles": styles,
        "schedule": _schedule(d),
        "corner_units": len(d.corner_units),
        "scene": _scene(b, d),
    })


def sketchup_code(form_json: str) -> str:
    try:
        return generate_room(CAT, solve_room(CAT, _brief(json.loads(form_json))))
    except Exception as e:  # shown to the user as text
        return f"# Could not generate: {e}"
