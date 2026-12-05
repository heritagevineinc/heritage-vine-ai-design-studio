"""Deterministic wine racking wall layout engine.

The language model turns a request into a `WallBrief`. This module turns the
brief into exact placements. It never stretches a non-filler component.

Wall coordinate frame (matches SketchUp after placement on a wall):
  x = along the wall from its left end (viewer facing the wall), inches
  y = depth into the room from the wall face (components occupy y in [0, depth])
  z = height from finished floor
"""
from __future__ import annotations

import itertools
from dataclasses import asdict, dataclass, field, replace

from .catalog import Catalog, Component
from .units import EPS, fmt_in

# Scoring weights per design objective.
#   capacity  - bottles (per 100)
#   proportion- penalty for center-feature width straying from target share of wall
#   count     - penalty per part (crude cost/complexity proxy until pricing exists)
#   uniform   - bonus when side columns are all one width
#   filler    - penalty per inch of end filler
# center_target values are PLACEHOLDER design rules pending Heritage designer input.
OBJECTIVES = {
    "max_capacity": dict(capacity=1.0, proportion=0.0, center_target=None, count=0.0, uniform=0.05, filler=0.02),
    "balanced": dict(capacity=0.5, proportion=0.3, center_target=0.33, count=0.1, uniform=0.2, filler=0.05),
    "statement_feature": dict(capacity=0.2, proportion=1.0, center_target=0.5, count=0.0, uniform=0.2, filler=0.05),
    "budget_conscious": dict(capacity=0.3, proportion=0.0, center_target=None, count=0.6, uniform=0.2, filler=0.05),
}


@dataclass
class WallBrief:
    wall_width: float
    wall_height: float
    material: str = "walnut"
    style: str = "contemporary_luxury"
    center_feature: str = "display"          # "display" | "none"
    below_display: str = "bulk"              # "bulk" | "individual"
    min_center_width: float = 0.0
    symmetric: bool = True
    led: bool = True
    objective: str = "balanced"
    include_toe_kick: bool = True
    include_top_trim: bool = True


@dataclass
class Placement:
    name: str
    component_id: str
    role: str
    bay: str
    x: float
    z: float
    width: float
    height: float
    depth: float
    resized: bool = False


@dataclass
class Issue:
    severity: str        # "error" | "warning" | "info"
    code: str
    message: str


@dataclass
class WallDesign:
    brief: WallBrief
    placements: list[Placement] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)
    score: float = 0.0
    summary: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class LayoutError(Exception):
    pass


# ---------------------------------------------------------------- helpers

def _body_height(cat: Catalog) -> float:
    """Height of the tall individual columns defines the rack body height."""
    talls = [c.height for c in cat.find("individual") if c.height >= 60]
    if not talls:
        raise LayoutError("Catalog has no full-height individual columns")
    return max(talls)


def _one(cat: Catalog, role: str) -> Component | None:
    found = cat.find(role)
    return found[0] if found else None


@dataclass
class _Center:
    width: float
    lower: Component
    display: Component
    rows: int


def _center_options(cat: Catalog, brief: WallBrief, body_h: float) -> list[_Center | None]:
    if brief.center_feature == "none":
        return [None]
    opts = []
    for disp in cat.find("display"):
        if disp.width + EPS < brief.min_center_width:
            continue
        lowers = [c for c in cat.find(brief.below_display)
                  if abs(c.width - disp.width) < EPS and c.height < body_h - EPS]
        for low in lowers:
            free = body_h - low.height
            rows = int((free + EPS) // disp.height)
            if rows < 1:
                continue
            opts.append(_Center(disp.width, low, disp, rows))
    return opts


def _side_combos(widths: list[float], side: float, fmin: float, fmax: float, max_n: int = 12):
    """Yield tuples of column widths whose total leaves a legal end filler."""
    for n in range(0, max_n + 1):
        for combo in itertools.combinations_with_replacement(sorted(widths, reverse=True), n):
            rem = side - sum(combo)
            if fmin - EPS <= rem <= fmax + EPS:
                yield combo, rem


# ---------------------------------------------------------------- solver

def solve(cat: Catalog, brief: WallBrief, top_k: int = 1) -> list[WallDesign]:
    if brief.objective not in OBJECTIVES:
        raise LayoutError(f"Unknown objective {brief.objective!r}")
    if brief.wall_width <= 0 or brief.wall_height <= 0:
        raise LayoutError("Wall dimensions must be positive")
    if not brief.symmetric:
        raise LayoutError("Asymmetric layouts are not implemented yet")

    body_h = _body_height(cat)
    toe = _one(cat, "toe_kick") if brief.include_toe_kick else None
    trim = _one(cat, "top_trim") if brief.include_top_trim else None
    filler = _one(cat, "filler")
    if filler is None:
        raise LayoutError("Catalog has no filler component")
    base_z = toe.height if toe else 0.0
    stack_h = base_z + body_h + (trim.height if trim else 0.0)
    if stack_h > brief.wall_height + EPS:
        raise LayoutError(
            f"Rack stack {fmt_in(stack_h)} is taller than wall {fmt_in(brief.wall_height)}")

    tall_cols = [c for c in cat.find("individual") if abs(c.height - body_h) < EPS]
    col_by_w = {}
    for c in tall_cols:
        col_by_w.setdefault(c.width, c)
    w = OBJECTIVES[brief.objective]

    candidates = []
    for center in _center_options(cat, brief, body_h):
        cw = center.width if center else 0.0
        side = (brief.wall_width - cw) / 2
        if side < filler.min_width - EPS:
            continue
        for combo, rem in _side_combos(list(col_by_w), side, filler.min_width, filler.max_width):
            if not center and not combo:
                continue   # fillers and trim alone are not a design
            side_cap = sum(col_by_w[x].total_bottles for x in combo)
            cap = 2 * side_cap
            n_parts = 2 * len(combo) + 2
            if center:
                cap += center.lower.total_bottles + center.rows * center.display.total_bottles
                n_parts += 1 + center.rows
            uniform = 1.0 if len(set(combo)) <= 1 else 0.0
            prop = 0.0
            if w["center_target"] is not None and center:
                prop = abs(cw - w["center_target"] * brief.wall_width) / 12
            score = (w["capacity"] * cap / 100 - w["proportion"] * prop - w["count"] * n_parts
                     + w["uniform"] * 10 * uniform - w["filler"] * rem)
            candidates.append((score, center, combo, rem, cap))

    if not candidates:
        raise LayoutError(
            "No legal arrangement with current components and filler limits "
            f"({fmt_in(filler.min_width)}-{fmt_in(filler.max_width)}). "
            "This wall needs a custom-width section or a different center feature.")

    candidates.sort(key=lambda t: (-t[0], -t[4], t[3]))
    designs, seen = [], set()
    for score, center, combo, rem, cap in candidates:
        key = (center.width if center else 0, center.lower.id if center else None, tuple(sorted(combo)))
        if key in seen:
            continue
        seen.add(key)
        designs.append(_build(cat, brief, body_h, base_z, toe, trim, filler, center, combo, rem, score))
        if len(designs) >= top_k:
            break
    return designs


def _build(cat, brief, body_h, base_z, toe, trim, filler, center, combo, rem, score) -> WallDesign:
    P: list[Placement] = []
    x = 0.0
    # Order columns so the widest sit next to the center feature (mirrored).
    left_cols = sorted(combo)
    right_cols = list(reversed(left_cols))

    def col(cid_w, bay, xpos):
        c = next(c for c in cat.find("individual") if abs(c.width - cid_w) < EPS and abs(c.height - body_h) < EPS)
        P.append(Placement(f"{bay}", c.id, c.role, bay, xpos, base_z, c.width, c.height, c.depth))
        return c.width

    P.append(Placement("Filler_L", filler.id, "filler", "L-END", x, base_z, rem, body_h, filler.depth, True))
    x += rem
    for i, cw in enumerate(left_cols, 1):
        x += col(cw, f"L{i}", x)
    if center:
        cz = base_z
        P.append(Placement("Center_Lower", center.lower.id, center.lower.role, "CENTER", x, cz,
                           center.lower.width, center.lower.height, center.lower.depth))
        cz += center.lower.height
        for r in range(center.rows):
            P.append(Placement(f"Center_Display_{r+1}", center.display.id, "display", "CENTER", x, cz,
                               center.display.width, center.display.height, center.display.depth))
            cz += center.display.height
        x += center.width
    n = len(right_cols)
    for i, cw in enumerate(right_cols):
        x += col(cw, f"R{n - i}", x)
    P.append(Placement("Filler_R", filler.id, "filler", "R-END", x, base_z, rem, body_h, filler.depth, True))
    x += rem

    width = brief.wall_width
    if toe:
        P.append(Placement("Toe_Kick", toe.id, "toe_kick", "BASE", 0, 0, width, toe.height, toe.depth, True))
    if trim:
        P.append(Placement("Top_Trim", trim.id, "top_trim", "TOP", 0, base_z + body_h, width, trim.height,
                           trim.depth, True))
    if brief.led and center:
        led = _one(cat, "lighting")
        if led:
            cx = next(p.x for p in P if p.bay == "CENTER")
            for p in [p for p in P if p.role == "display"]:
                P.append(Placement(f"LED_{p.name}", led.id, "lighting", "CENTER", cx, p.z + p.height - led.height,
                                   center.width, led.height, led.depth, True))

    d = WallDesign(brief=brief, placements=P, score=round(score, 3))
    from .validate import validate  # local import to avoid cycle
    d.issues = validate(cat, d)
    d.summary = describe(d)
    return d


def describe(d: WallDesign) -> str:
    center = [p for p in d.placements if p.bay == "CENTER" and p.role != "lighting"]
    sides = [p for p in d.placements if p.role == "individual" and p.bay != "CENTER"]
    fill = next(p for p in d.placements if p.name == "Filler_L")
    parts = [f"{fmt_in(d.brief.wall_width)} wall"]
    if center:
        rows = sum(1 for p in center if p.role == "display")
        parts.append(f"{fmt_in(center[0].width)} center: {center[0].component_id} below {rows} display rows")
    parts.append("sides: " + " + ".join(fmt_in(p.width) for p in sides if p.bay.startswith("L")) + " each side")
    parts.append(f"end fillers {fmt_in(fill.width)}")
    return "; ".join(parts)


# ------------------------------------------------------------ alternatives

def _key(d: WallDesign) -> tuple:
    return tuple((p.component_id, round(p.x, 3), round(p.z, 3)) for p in d.placements)


def center_width(d: WallDesign) -> float:
    return next((p.width for p in d.placements if p.name == "Center_Lower"), 0.0)


def alternatives(cat: Catalog, brief: WallBrief, n: int = 3, exclude: WallDesign | None = None) -> list[WallDesign]:
    """Up to n genuinely different designs, each the best remaining for some objective.

    Objectives are visited round-robin; each takes its highest-scoring design not
    already chosen, so options differ even when objectives agree on the optimum.
    """
    seen = {_key(exclude)} if exclude else set()
    ranked = {}
    for obj in OBJECTIVES:
        try:
            ranked[obj] = solve(cat, replace(brief, objective=obj), top_k=25)
        except LayoutError:
            pass
    out = []
    while len(out) < n and any(ranked.values()):
        for obj in list(ranked):
            while ranked[obj] and _key(ranked[obj][0]) in seen:
                ranked[obj].pop(0)
            if ranked[obj]:
                d = ranked[obj].pop(0)
                seen.add(_key(d))
                out.append(d)
                if len(out) >= n:
                    break
    return out
