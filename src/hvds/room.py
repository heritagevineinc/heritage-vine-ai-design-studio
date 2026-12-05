"""Rectangular wine room: up to four racked walls, doors, corners, room-level checks.

Room frame (plan view, inches):
  x = room width, left to right as seen from the entry (front) wall
  y = room depth, front wall at y=0, back wall at y=depth
  z = height from finished floor

Each wall keeps its own local frame (see layout.py): local x runs left to right as
seen when FACING that wall from inside the room; local y=0 is the rack front and
local y=DMAX is the wall face. `WALL_FRAMES` maps local -> room coordinates.

Corner rule [PLACEHOLDER pending designer input]: back and front walls run corner to
corner; side walls stop short by the rack depth of a racked back/front wall (butt joint).
Corner units (curved/straight corner racks) are not yet modeled; every racked corner is
flagged for designer review.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, replace

from .catalog import Catalog
from .layout import OBJECTIVES, Issue, LayoutError, Placement, WallBrief, WallDesign, solve
from .units import EPS, fmt_in

SIDES = ("back", "left", "right", "front")
CORNERS = ("back_left", "back_right", "front_left", "front_right")
# (corner at local x=0, corner at local x=end) for each wall, facing it from inside
WALL_ENDS = {"back": ("back_left", "back_right"), "right": ("back_right", "front_right"),
             "front": ("front_right", "front_left"), "left": ("front_left", "back_left")}
CORNER_WALLS = {"back_left": ("back", "left"), "back_right": ("back", "right"),
                "front_left": ("front", "left"), "front_right": ("front", "right")}


@dataclass
class Door:
    offset: float            # from the wall's left end, as seen facing the wall from inside
    width: float = 36.0
    height: float = 80.0
    swing: str = "in"        # "in" | "out" | "slider"
    hinge: str | None = None  # "left" | "right" seen from inside facing the door wall; None = unknown


@dataclass
class WallSpec:
    racked: bool = True
    doors: list[Door] = field(default_factory=list)
    note: str = ""           # e.g. "glass wall"


@dataclass
class RoomBrief:
    width: float
    depth: float
    height: float
    walls: dict[str, WallSpec] = field(default_factory=lambda: {s: WallSpec() for s in SIDES})
    feature_wall: str = "back"
    material: str = "walnut"
    style: str = "contemporary_luxury"
    below_display: str = "bulk"
    min_center_width: float = 0.0
    led: bool = True
    objective: str = "balanced"
    door_clearance: float = 2.0      # Heritage confirmed 2026-12-05: racking setback each side of a doorway
    min_aisle: float = 30.0          # Heritage confirmed 2026-12-05: minimum clear floor between facing racks
    # Corner treatment, chosen per corner by the designer (Heritage: "curved racks or dead space, depends").
    corners: dict[str, str] = field(default_factory=dict)   # corner -> "dead_space" | "curved"
    curved_corner_leg: float | None = None   # how far a curved corner unit runs along each wall; no default (unknown)

    def __post_init__(self):
        # Accept plain dicts (from JSON) as well as dataclasses.
        fixed = {}
        for s, w in self.walls.items():
            if isinstance(w, dict):
                w = WallSpec(racked=w.get("racked", True), note=w.get("note", ""),
                             doors=[Door(**d) if isinstance(d, dict) else d for d in w.get("doors", [])])
            fixed[s] = w
        for s in SIDES:
            fixed.setdefault(s, WallSpec(racked=False))
        self.walls = fixed
        self.corners = {c: self.corners.get(c, "dead_space") for c in CORNERS}

    def wall_length(self, side: str) -> float:
        return self.width if side in ("back", "front") else self.depth


@dataclass
class Run:
    wall: str
    index: int
    start: float             # local x of run start on its wall
    length: float
    has_feature: bool
    design: WallDesign | None


@dataclass
class RoomDesign:
    brief: RoomBrief
    rack_depth: float
    runs: list[Run] = field(default_factory=list)
    corner_units: list[dict] = field(default_factory=list)   # curved corner placeholders, room coords
    issues: list[Issue] = field(default_factory=list)
    summary: str = ""

    @property
    def placements(self) -> list[Placement]:
        """All placements in wall-local coordinates, run offset applied, bay prefixed by wall."""
        out = []
        for r in self.runs:
            if not r.design:
                continue
            for p in r.design.placements:
                out.append(replace(p, name=f"{r.wall}{r.index}:{p.name}",
                                   bay=f"{r.wall}{r.index}:{p.bay}", x=p.x + r.start))
        return out

    def wall_placements(self, side: str) -> list[Placement]:
        return [p for p in self.placements if p.bay.startswith(side)]

    def to_dict(self) -> dict:
        return asdict(self)


# ------------------------------------------------------------------ frames

def wall_frames(width: float, depth: float, dmax: float) -> dict[str, tuple[int, float, float]]:
    """(rotation degrees about Z, origin x, origin y): room = R(angle)·local + origin."""
    return {
        "back": (0, 0.0, depth - dmax),
        "left": (90, dmax, 0.0),
        "right": (-90, width - dmax, depth),
        "front": (180, width, dmax),
    }


def _to_room(angle: int, ox: float, oy: float, x: float, y: float) -> tuple[float, float]:
    if angle == 0:
        return ox + x, oy + y
    if angle == 90:
        return ox - y, oy + x
    if angle == -90:
        return ox + y, oy - x
    if angle == 180:
        return ox - x, oy - y
    raise ValueError(angle)


def _rect_to_room(frame, x0, x1, y0, y1):
    pts = [_to_room(*frame, x, y) for x in (x0, x1) for y in (y0, y1)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs), max(xs), min(ys), max(ys))


def room_boxes(design: RoomDesign) -> list[dict]:
    """Every placement as an axis-aligned box in room coordinates (walls are at 90 degree steps)."""
    b = design.brief
    D = design.rack_depth
    frames = wall_frames(b.width, b.depth, D)
    out = []
    for p in design.placements:
        side = p.bay.split(":")[0].rstrip("0123456789")
        if p.role == "toe_kick":
            y0, y1 = D - p.depth, D           # recessed from the rack front
        elif p.role == "lighting":
            y0, y1 = 0.5, 0.5 + p.depth       # LED strip set back under the shelf edge
        else:
            y0, y1 = D - p.depth, D           # rack backs sit on the wall face
        x0, x1, ry0, ry1 = _rect_to_room(frames[side], p.x, p.x + p.width, y0, y1)
        out.append(dict(name=p.name, component_id=p.component_id, role=p.role, wall=side,
                        x=x0, y=ry0, z=p.z, dx=x1 - x0, dy=ry1 - ry0, dz=p.height, resized=p.resized))
    return out


def footprints(design: RoomDesign) -> list[tuple[str, tuple[float, float, float, float]]]:
    """Plan-view footprints (room coords) of every solid placement, curved corner units included."""
    out = [(r["name"], (r["x"], r["x"] + r["dx"], r["y"], r["y"] + r["dy"]))
           for r in room_boxes(design) if r["role"] != "lighting"]
    out += [(c["name"], (c["x"], c["x"] + c["dx"], c["y"], c["y"] + c["dy"])) for c in design.corner_units]
    return out


def door_swing_rect(design: RoomDesign, side: str, door: Door):
    frames = wall_frames(design.brief.width, design.brief.depth, design.rack_depth)
    d = design.rack_depth
    return _rect_to_room(frames[side], door.offset, door.offset + door.width, d - door.width, d)


def door_hinge_point(design: RoomDesign, side: str, door: Door) -> tuple[float, float] | None:
    if door.hinge not in ("left", "right"):
        return None
    frames = wall_frames(design.brief.width, design.brief.depth, design.rack_depth)
    hx = door.offset if door.hinge == "left" else door.offset + door.width
    return _to_room(*frames[side], hx, design.rack_depth)


def _swing_hits(sw, hinge, radius, r) -> bool:
    """Does footprint r intrude on the door's swing? Square if hinge unknown, true arc if known."""
    if not _overlap(sw, r):
        return False
    if hinge is None:
        return True                      # conservative: whole square
    x0, x1 = max(sw[0], r[0]), min(sw[1], r[1])
    y0, y1 = max(sw[2], r[2]), min(sw[3], r[3])
    cx, cy = min(max(hinge[0], x0), x1), min(max(hinge[1], y0), y1)
    return (cx - hinge[0]) ** 2 + (cy - hinge[1]) ** 2 < radius ** 2 - EPS


# ------------------------------------------------------------------ solver

def _check_brief(b: RoomBrief) -> None:
    if min(b.width, b.depth, b.height) <= 0:
        raise LayoutError("Room dimensions must be positive")
    if b.feature_wall not in SIDES:
        raise LayoutError(f"Unknown feature wall {b.feature_wall!r}")
    if b.objective not in OBJECTIVES:
        raise LayoutError(f"Unknown objective {b.objective!r}")
    for c, t in b.corners.items():
        if c not in CORNERS:
            raise LayoutError(f"Unknown corner {c!r}")
        if t not in ("dead_space", "curved"):
            raise LayoutError(f"Corner treatment must be dead_space or curved, got {t!r}")
    for side, w in b.walls.items():
        if side not in SIDES:
            raise LayoutError(f"Unknown wall {side!r}")
        L = b.wall_length(side)
        for d in w.doors:
            if d.offset < -EPS or d.offset + d.width > L + EPS:
                raise LayoutError(f"Door on {side} wall ({fmt_in(d.offset)} + {fmt_in(d.width)}) "
                                  f"does not fit the {fmt_in(L)} wall")
            if d.height > b.height + EPS:
                raise LayoutError(f"Door on {side} wall is taller than the ceiling")
            if d.swing not in ("in", "out", "slider"):
                raise LayoutError(f"Door swing must be in/out/slider, got {d.swing!r}")
            if d.hinge not in (None, "left", "right"):
                raise LayoutError(f"Door hinge must be left/right, got {d.hinge!r}")


def _corner_is_curved(b: RoomBrief, corner: str) -> bool:
    a, c = CORNER_WALLS[corner]
    return b.corners[corner] == "curved" and b.walls[a].racked and b.walls[c].racked


def _end_inset(b: RoomBrief, side: str, corner: str, dmax: float) -> float:
    if _corner_is_curved(b, corner):
        return b.curved_corner_leg
    # dead space: back/front walls run into the corner, side walls butt against them
    other = [w for w in CORNER_WALLS[corner] if w != side][0]
    return dmax if side in ("left", "right") and b.walls[other].racked else 0.0


def _free_intervals(b: RoomBrief, side: str, dmax: float) -> list[tuple[float, float]]:
    L = b.wall_length(side)
    c0, c1 = WALL_ENDS[side]
    lo, hi = _end_inset(b, side, c0, dmax), L - _end_inset(b, side, c1, dmax)
    blocks = sorted((d.offset - b.door_clearance, d.offset + d.width + b.door_clearance)
                    for d in b.walls[side].doors)
    out, cur = [], lo
    for s, e in blocks:
        if s > cur + EPS:
            out.append((cur, min(s, hi)))
        cur = max(cur, e)
    if hi > cur + EPS:
        out.append((cur, hi))
    return [(s, e) for s, e in out if e - s > EPS]


def solve_room(cat: Catalog, b: RoomBrief) -> RoomDesign:
    _check_brief(b)
    dmax = max(c.depth for c in cat.find("individual"))
    rd = RoomDesign(brief=b, rack_depth=dmax)
    issues: list[Issue] = []
    curved = [c for c in CORNERS if _corner_is_curved(b, c)]
    for c in CORNERS:
        if b.corners[c] == "curved" and c not in curved:
            issues.append(Issue("info", "CORNER_IGNORED", f"{c} set to curved but both walls are not racked"))
    if curved:
        leg = b.curved_corner_leg
        if leg is None:
            raise LayoutError("A curved corner is selected: enter the curved corner size (how far the unit runs "
                              "along each wall). No Heritage size is on file yet, so the engine won't guess.")
        if leg < dmax - EPS:
            raise LayoutError(f"Curved corner leg {fmt_in(leg)} is less than the rack depth {fmt_in(dmax)}")
        for c in curved:
            x = 0.0 if c.endswith("left") else b.width - leg
            y = 0.0 if c.startswith("front") else b.depth - leg
            rd.corner_units.append(dict(name=f"corner:{c}", corner=c, x=x, y=y, dx=leg, dy=leg,
                                        z=0.0, dz=None))

    for side in SIDES:
        w = b.walls[side]
        if not w.racked:
            continue
        ivs = _free_intervals(b, side, dmax)
        if not ivs:
            issues.append(Issue("warning", "NO_RUN", f"{side} wall has no usable length for racking"))
            continue
        feature_idx = max(range(len(ivs)), key=lambda i: ivs[i][1] - ivs[i][0]) if side == b.feature_wall else -1
        for i, (s, e) in enumerate(ivs, 1):
            has_feature = (i - 1) == feature_idx
            wb = WallBrief(wall_width=e - s, wall_height=b.height, material=b.material, style=b.style,
                           center_feature="display" if has_feature else "none",
                           below_display=b.below_display, min_center_width=b.min_center_width if has_feature else 0.0,
                           led=b.led, objective=b.objective)
            try:
                d = solve(cat, wb)[0]
            except LayoutError as ex:
                if has_feature:
                    # Fall back to plain storage rather than leave the feature wall empty.
                    try:
                        d = solve(cat, replace(wb, center_feature="none", min_center_width=0.0))[0]
                        issues.append(Issue("warning", "FEATURE_DROPPED",
                                            f"{side} wall run {i}: center display does not fit ({ex}); plain storage used"))
                        has_feature = False
                    except LayoutError:
                        d = None
                else:
                    d = None
                if d is None:
                    issues.append(Issue("warning", "UNUSABLE_RUN",
                                        f"{side} wall run {i} ({fmt_in(e - s)}) cannot be filled with standard "
                                        "components; needs custom design or stays open"))
            if d is not None and not any(p.role in ("individual", "display", "bulk") for p in d.placements):
                d = None    # fillers and trim only: not a real run
                issues.append(Issue("warning", "UNUSABLE_RUN",
                                    f"{side} wall run {i} ({fmt_in(e - s)}) is too short for any storage "
                                    "component; needs custom design or stays open"))
            rd.runs.append(Run(side, i, s, e - s, has_feature, d))

    top = max((p.z + p.height for p in rd.placements if p.role != "lighting"), default=0.0)
    for c in rd.corner_units:
        c["dz"] = top
    _validate_room(cat, rd, issues)
    rd.issues = issues
    rd.summary = describe_room(cat, rd)
    return rd


def _overlap(a, c) -> bool:
    return (min(a[1], c[1]) - max(a[0], c[0]) > EPS) and (min(a[3], c[3]) - max(a[2], c[2]) > EPS)


def _validate_room(cat: Catalog, rd: RoomDesign, issues: list[Issue]) -> None:
    b = rd.brief
    # Per-run issues, prefixed; collapse repeated catalog-wide warnings.
    seen_global = set()
    for r in rd.runs:
        if not r.design:
            continue
        for i in r.design.issues:
            if i.code in {"PLACEHOLDER_DATA", "UNAPPROVED_COMPONENTS", "UNUSED_HEIGHT"}:
                if i.code in seen_global:
                    continue
                seen_global.add(i.code)
                issues.append(i)
            elif i.code == "NO_LED" and not r.has_feature:
                continue   # LED only expected where there is a display
            else:
                issues.append(Issue(i.severity, i.code, f"{r.wall} run {r.index}: {i.message}"))

    fps = footprints(rd)
    for i, (na, ra) in enumerate(fps):
        for nb, rb_ in fps[i + 1:]:
            if na.split(":")[0] != nb.split(":")[0] and _overlap(ra, rb_):
                issues.append(Issue("error", "CORNER_COLLISION", f"{na} collides with {nb}"))
        if ra[0] < -EPS or ra[1] > b.width + EPS or ra[2] < -EPS or ra[3] > b.depth + EPS:
            issues.append(Issue("error", "OUTSIDE_ROOM", f"{na} extends outside the room"))

    for side in SIDES:
        for d in b.walls[side].doors:
            if d.swing != "in":
                continue
            sw = door_swing_rect(rd, side, d)
            hinge = door_hinge_point(rd, side, d)
            hits = [n for n, r in fps if _swing_hits(sw, hinge, d.width, r)]
            if hits:
                issues.append(Issue("error", "DOOR_SWING",
                                    f"{side} door swing is blocked by {len(hits)} part(s), e.g. {hits[0]}"
                                    + ("" if hinge else " (hinge side unknown: checked the full swing square)")))

    racked = {s: any(r.design for r in rd.runs if r.wall == s) for s in SIDES}
    for a, c, span, label in (("left", "right", b.width, "side-to-side"), ("back", "front", b.depth, "front-to-back")):
        clear = span - rd.rack_depth * (racked[a] + racked[c])
        if clear < b.min_aisle - EPS:
            issues.append(Issue("error", "AISLE",
                                f"{label} clear floor is {fmt_in(clear)} (minimum {fmt_in(b.min_aisle)})"))

    dead = [c for c in CORNERS if racked[CORNER_WALLS[c][0]] and racked[CORNER_WALLS[c][1]]
            and not _corner_is_curved(b, c)]
    if dead:
        issues.append(Issue("info", "CORNER_DEAD_SPACE",
                            f"Dead-space corner(s): {', '.join(dead)}. Confirm per corner, or set curved."))
    if rd.corner_units:
        issues.append(Issue("warning", "CORNER_PLACEHOLDER",
                            f"Curved corner unit(s) at {', '.join(c['corner'] for c in rd.corner_units)} are "
                            f"placeholder boxes ({fmt_in(b.curved_corner_leg)} legs); component and bottle "
                            "capacity unknown, not counted"))


def describe_room(cat: Catalog, rd: RoomDesign) -> str:
    from .validate import capacity
    b = rd.brief
    parts = [f"{fmt_in(b.width)} W x {fmt_in(b.depth)} D x {fmt_in(b.height)} H room"]
    for side in SIDES:
        runs = [r for r in rd.runs if r.wall == side]
        if not runs:
            continue
        txt = ", ".join(f"{fmt_in(r.length)}{' (feature)' if r.has_feature else ''}{'' if r.design else ' EMPTY'}"
                        for r in runs)
        parts.append(f"{side}: {txt}")
    parts.append(f"{capacity(cat, rd)['total']} bottles")
    return "; ".join(parts)


def room_alternatives(cat: Catalog, b: RoomBrief) -> list[RoomDesign]:
    out, keys = [], set()
    for obj in OBJECTIVES:
        d = solve_room(cat, replace(b, objective=obj))
        key = tuple((p.bay, p.component_id, round(p.x, 3), round(p.z, 3)) for p in d.placements)
        if key not in keys:
            keys.add(key)
            out.append(d)
    return out
