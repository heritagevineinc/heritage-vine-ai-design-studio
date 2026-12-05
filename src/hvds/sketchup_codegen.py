"""Turn a WallDesign into code for a SketchUp execution backend.

Backend today: Trimble SketchUp cloud connector (`build_model`, Python SDK).
Planned: a Heritage-owned Ruby extension for SketchUp desktop on Mac. Both
receive the same placement list, so the design engine never changes.

Generated code contains only literal data from our own design state. No text
from component names or uploaded files is ever executed: names are passed as
JSON-escaped string literals.
"""
from __future__ import annotations

from .catalog import Catalog

FINISH_RGB = {
    "walnut": (92, 64, 44),
    "white_oak": (203, 176, 132),
    "mahogany": (110, 52, 36),
    "black_metal": (35, 35, 38),
}
ROLE_SHADE = {  # small shade shifts so parts read in a flat-colour preview
    "individual": 0, "display": 18, "bulk": -12, "filler": 8,
    "top_trim": -18, "toe_kick": -30,
}
WALL_DEPTH_BEHIND = 5.0


def _shade(rgb, d):
    return tuple(max(0, min(255, v + d)) for v in rgb)


BACKENDS = {"trimble_cloud", "desktop"}


class ConfidentialDataBlocked(Exception):
    """Raised when proprietary library geometry would be sent to a cloud backend."""


def generate(cat: Catalog, design, wall_name: str = "Wall_A", backend: str = "trimble_cloud") -> str:
    """Emit sandbox code with the data as Python literals (the sandbox has no json/eval).

    Owner decision 2026-12-05 (DECISIONS.md D-004): proprietary library files stay off the cloud
    backend until the desktop path exists. Any component with a `source_file` (a real library
    .skp) is refused for `trimble_cloud`.
    """
    if backend not in BACKENDS:
        raise ValueError(f"Unknown backend {backend!r}")
    if backend == "desktop":
        raise NotImplementedError("Desktop SketchUp bridge not built yet")
    lib = sorted({p.component_id for p in design.placements if cat[p.component_id].source_file})
    if lib:
        raise ConfidentialDataBlocked(
            f"{len(lib)} library component(s) {lib} cannot be sent to the cloud backend. "
            "Use the desktop path (owner decision D-004).")
    b = design.brief
    base = FINISH_RGB.get(b.material)
    if base is None:
        raise ValueError(f"No preview colour for material {b.material!r}")
    mats = {role: _shade(base, d) for role, d in ROLE_SHADE.items()}
    led_rgb = (255, 236, 180)
    defs, parts = {}, []
    for p in design.placements:
        c = cat[p.component_id]
        parts.append((p.name, c.id, p.role, p.bay, round(p.x, 6), round(p.z, 6), round(p.width, 6),
                      round(p.height, 6), round(p.depth, 6), bool(p.resized)))
        if not p.resized and c.id not in defs:
            defs[c.id] = (c.width, c.height, c.depth, c.source_file)
    lines = [
        f"WALL = {wall_name!r}",
        f"W, H, BEHIND = {b.wall_width!r}, {b.wall_height!r}, {WALL_DEPTH_BEHIND!r}",
        f"MATS = {mats!r}",
        f"FINISH = {b.material!r}",
        f"LED_RGB = {led_rgb!r}",
        f"DEFS = {defs!r}",
        f"PARTS = {parts!r}",
        _BODY,
    ]
    return "\n".join(lines)


_BODY = r'''
clear_model()
set_display_units('in')
mat = {}
for role in MATS:
    r, g, b_ = MATS[role]
    mat[role] = get_or_create_material(f"HV_{FINISH}_{role}", r, g, b_)
mat["lighting"] = get_or_create_material("HV_LED_Provision", LED_RGB[0], LED_RGB[1], LED_RGB[2])
wall_mat = get_or_create_material("Room_Wall_Paint", 236, 233, 226)

layers = {}
def tag(name):
    if name not in layers:
        lyr = Layer(); lyr.set_name(name); model.add_layers([lyr]); layers[name] = lyr
    return layers[name]

# Context: the room wall behind the racking (not part of the product).
DMAX = max([p[8] for p in PARTS])
room = place_box("Room_Wall_Context", -6, DMAX, 0, W + 12, BEHIND, H, material=wall_mat)
room.set_layer(tag("HV Context"))

assembly = Group(); model.get_entities().add_group(assembly); assembly.set_name(f"{WALL}_Racking")
ents = assembly.get_entities()

cdefs = {}
loaded = []
for cid in DEFS:
    w, h, d, src = DEFS[cid]
    if src:
        cd, status = model.load_definition_with_status(session_files.path(src))
        loaded.append([cid, cd.get_name(), str(status)])
    else:
        cd, is_new = get_or_create_definition(f"PLACEHOLDER_{cid}")
        if is_new:
            cd.get_entities().fill(make_quad_box(w, d, h), weld_vertices=True)
    cdefs[cid] = cd

placed = []
for (name, cid, role, bay, x, z, w, h, d, resized) in PARTS:
    if role == "lighting":
        # LED provision: thin strip set back under the display shelf front edge.
        g = place_box(f"{bay}|{name}", x, 0.5, z, w, d, h, material=mat["lighting"], parent_entities=ents)
        g.set_material(mat["lighting"]); g.set_layer(tag("HV Lighting"))
        placed.append(name); continue
    if resized or cid not in cdefs:
        y0 = DMAX - d if role == "toe_kick" else 0   # toe kick recessed from the rack front
        g = place_box(f"{bay}|{name}", x, y0, z, w, d, h, material=mat.get(role), parent_entities=ents)
        g.set_material(mat.get(role)); g.set_layer(tag(f"HV {role}"))
    else:
        inst = cdefs[cid].create_instance()
        inst.set_name(f"{bay}|{name}|{cid}")
        inst.set_transform(translation(x, 0, z))
        ents.add_instance(inst)
        inst.set_material(mat.get(role))
        inst.set_layer(tag(f"HV {role}"))
    placed.append(name)

for nm in ["Front Elevation", "Perspective"]:
    if model.get_scene_with_name(nm) is None:
        sc = Scene(); sc.set_name(nm); model.add_scenes([sc])

bb = assembly.get_bounding_box()
result = {"placed": len(placed), "definitions": len(cdefs), "loaded_from_library": loaded,
          "assembly_size_in": [round(bb.max_point[k] - bb.min_point[k], 4) for k in range(3)],
          "assembly_min": [round(bb.min_point[k], 4) for k in range(3)]}
'''


# ------------------------------------------------------------------ rooms

def generate_room(cat: Catalog, room_design, room_name: str = "Room_A", backend: str = "trimble_cloud") -> str:
    """Emit sandbox code for a whole room.

    Every wall sits at a 90 degree step, so each part is emitted as an axis-aligned box already in
    room coordinates (computed and tested in room.py). The cloud preview therefore needs no
    rotated transforms. The desktop bridge will place rotated component instances instead.
    Same D-004 rule: library geometry is refused for the cloud backend.
    """
    from .room import SIDES, room_boxes

    if backend not in BACKENDS:
        raise ValueError(f"Unknown backend {backend!r}")
    if backend == "desktop":
        raise NotImplementedError("Desktop SketchUp bridge not built yet")
    lib = sorted({p.component_id for p in room_design.placements if cat[p.component_id].source_file})
    if lib:
        raise ConfidentialDataBlocked(
            f"{len(lib)} library component(s) {lib} cannot be sent to the cloud backend. "
            "Use the desktop path (owner decision D-004).")
    b = room_design.brief
    base = FINISH_RGB.get(b.material)
    if base is None:
        raise ValueError(f"No preview colour for material {b.material!r}")
    mats = {role: _shade(base, d) for role, d in ROLE_SHADE.items()}
    boxes = [(r["wall"], r["name"], r["role"], *(round(r[k], 6) for k in ("x", "y", "z", "dx", "dy", "dz")))
             for r in room_boxes(room_design)]
    boxes += [("corners", c["name"], "corner", *(round(c[k], 6) for k in ("x", "y", "z", "dx", "dy", "dz")))
              for c in room_design.corner_units]
    mats["corner"] = _shade(base, 25)
    doors = [(side, d.offset, d.width, d.height) for side in SIDES for d in b.walls[side].doors]
    lines = [
        f"ROOM = {room_name!r}",
        f"RW, RD, RH, T = {b.width!r}, {b.depth!r}, {b.height!r}, {WALL_DEPTH_BEHIND!r}",
        f"MATS = {mats!r}",
        f"FINISH = {b.material!r}",
        f"LED_RGB = {(255, 236, 180)!r}",
        f"DOORS = {doors!r}",
        f"BOXES = {boxes!r}",
        _ROOM_BODY,
    ]
    return "\n".join(lines)


_ROOM_BODY = r'''
clear_model()
set_display_units('in')
mat = {}
for role in MATS:
    r, g, b_ = MATS[role]
    mat[role] = get_or_create_material(f"HV_{FINISH}_{role}", r, g, b_)
mat["lighting"] = get_or_create_material("HV_LED_Provision", LED_RGB[0], LED_RGB[1], LED_RGB[2])
wall_mat = get_or_create_material("Room_Wall_Paint", 236, 233, 226)
floor_mat = get_or_create_material("Room_Floor", 120, 110, 100)

layers = {}
def tag(name):
    if name not in layers:
        lyr = Layer(); lyr.set_name(name); model.add_layers([lyr]); layers[name] = lyr
    return layers[name]

# Context (not product): floor slab and walls, with door openings left open.
ctx = []
ctx.append(place_box("Room_Floor", -T, -T, -1, RW + 2 * T, RD + 2 * T, 1, material=floor_mat))
# wall: (side, start xy, along-axis, length, thickness offset)
def wall_segments(side, length):
    cuts = sorted([(o, w, h) for (s, o, w, h) in DOORS if s == side])
    segs, cur = [], 0.0
    for (o, w, h) in cuts:
        if o > cur:
            segs.append((cur, o - cur, 0.0, RH))
        segs.append((o, w, h, RH - h))     # header above the opening
        cur = o + w
    if length > cur:
        segs.append((cur, length - cur, 0.0, RH))
    return segs
for side in ["back", "left", "right", "front"]:
    L = RW if side in ("back", "front") else RD
    for (s0, ln, z0, hz) in wall_segments(side, L):
        if hz <= 0:
            continue
        # local s runs left to right facing the wall from inside
        if side == "back":
            g = place_box(f"Wall_{side}", s0, RD, z0, ln, T, hz, material=wall_mat)
        elif side == "front":
            g = place_box(f"Wall_{side}", RW - s0 - ln, -T, z0, ln, T, hz, material=wall_mat)
        elif side == "left":
            g = place_box(f"Wall_{side}", -T, s0, z0, T, ln, hz, material=wall_mat)
        else:
            g = place_box(f"Wall_{side}", RW, RD - s0 - ln, z0, T, ln, hz, material=wall_mat)
        ctx.append(g)
for g in ctx:
    g.set_layer(tag("HV Context"))

groups = {}
placed = 0
for (wall, name, role, x, y, z, dx, dy, dz) in BOXES:
    if wall not in groups:
        grp = Group(); model.get_entities().add_group(grp); grp.set_name(f"{ROOM}_{wall}_Racking")
        groups[wall] = grp
    g = place_box(name, x, y, z, dx, dy, dz, material=mat.get(role), parent_entities=groups[wall].get_entities())
    g.set_material(mat.get(role))
    g.set_layer(tag("HV Lighting" if role == "lighting" else f"HV {role}"))
    placed += 1

for nm in ["Plan", "Entry View", "Perspective"]:
    if model.get_scene_with_name(nm) is None:
        sc = Scene(); sc.set_name(nm); model.add_scenes([sc])

result = {"placed": placed, "walls_racked": sorted(groups.keys()), "context_parts": len(ctx)}
'''
