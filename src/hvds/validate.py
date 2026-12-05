"""Dimensional and rule validation for a wall design."""
from __future__ import annotations

from collections import defaultdict

from .catalog import Catalog
from .units import EPS, fmt_in

# Roles that occupy the rack's front plane and must not overlap each other.
_SOLID = {"individual", "display", "bulk", "filler", "toe_kick", "top_trim"}


def capacity(cat: Catalog, design) -> dict:
    by_type: dict[str, int] = defaultdict(int)
    by_bay: dict[str, int] = defaultdict(int)
    by_comp: list[dict] = []
    estimated = False
    for p in design.placements:
        c = cat[p.component_id]
        if not c.capacity:
            continue
        for t, n in c.capacity.items():
            by_type[t] += n
            by_bay[p.bay] += n
        by_comp.append({"name": p.name, "component": c.id, "bottles": c.total_bottles,
                        "estimate": c.capacity_is_estimate})
        estimated |= c.capacity_is_estimate
    return {"total": sum(by_type.values()), "by_type": dict(by_type), "by_bay": dict(by_bay),
            "by_component": by_comp, "includes_estimates": estimated,
            "placeholder_data": any(cat[p.component_id].is_placeholder for p in design.placements)}


def validate(cat: Catalog, design) -> list:
    from .layout import Issue
    b = design.brief
    out: list[Issue] = []
    solids = [p for p in design.placements if p.role in _SOLID]

    for p in design.placements:
        if p.x < -EPS or p.x + p.width > b.wall_width + EPS:
            out.append(Issue("error", "OUT_OF_BOUNDS_X", f"{p.name} extends past the wall ends"))
        if p.z < -EPS or p.z + p.height > b.wall_height + EPS:
            out.append(Issue("error", "OUT_OF_BOUNDS_Z", f"{p.name} extends past the ceiling"))
        c = cat[p.component_id]
        if p.resized and c.role == "filler":
            if not (c.min_width - EPS <= p.width <= c.max_width + EPS):
                out.append(Issue("error", "FILLER_RANGE",
                                 f"{p.name} {fmt_in(p.width)} outside {fmt_in(c.min_width)}-{fmt_in(c.max_width)}"))
        elif not p.resized and (abs(p.width - c.width) > EPS or abs(p.height - c.height) > EPS):
            out.append(Issue("error", "STRETCHED", f"{p.name} is not at catalog size"))

    for i, a in enumerate(solids):
        for bb in solids[i + 1:]:
            ox = min(a.x + a.width, bb.x + bb.width) - max(a.x, bb.x)
            oz = min(a.z + a.height, bb.z + bb.height) - max(a.z, bb.z)
            if ox > EPS and oz > EPS:
                out.append(Issue("error", "OVERLAP", f"{a.name} overlaps {bb.name}"))

    # Rack body must span the wall exactly (fillers close the gaps).
    body = sorted([p for p in solids if p.role in {"individual", "filler"} or p.bay == "CENTER"],
                  key=lambda p: p.x)
    spans = sorted({(round(p.x, 6), round(p.x + p.width, 6)) for p in body})
    cursor = 0.0
    for s, e in spans:
        if s > cursor + EPS:
            out.append(Issue("error", "GAP", f"Gap of {fmt_in(s - cursor)} at {fmt_in(cursor)} from left"))
        cursor = max(cursor, e)
    if abs(cursor - b.wall_width) > EPS:
        out.append(Issue("error", "WIDTH_MISMATCH",
                         f"Racking spans {fmt_in(cursor)} but wall is {fmt_in(b.wall_width)}"))

    if b.symmetric:
        mid = b.wall_width / 2
        sig = sorted((round(p.width, 4), round(p.z, 4), p.component_id) for p in solids
                     if p.role not in {"toe_kick", "top_trim"} and p.x + p.width <= mid + EPS)
        mir = sorted((round(p.width, 4), round(p.z, 4), p.component_id) for p in solids
                     if p.role not in {"toe_kick", "top_trim"} and p.x >= mid - EPS)
        if sig != mir:
            out.append(Issue("error", "ASYMMETRIC", "Left and right halves do not mirror"))

    top = max((p.z + p.height for p in solids), default=0)
    unused = b.wall_height - top
    if unused > 1.0:
        out.append(Issue("warning", "UNUSED_HEIGHT",
                         f"{fmt_in(unused)} between top of racking and ceiling. Options: taller modules, "
                         "an upper section, a soffit, or confirm open space is intended."))

    if b.led and not any(p.role == "lighting" for p in design.placements):
        out.append(Issue("warning", "NO_LED", "LED requested but no lighting provision was placed"))

    ph = sorted({p.component_id for p in design.placements if cat[p.component_id].is_placeholder})
    if ph:
        out.append(Issue("warning", "PLACEHOLDER_DATA",
                         f"{len(ph)} component types use placeholder data. Not valid for customer use."))
    unapproved = sorted({p.component_id for p in design.placements
                         if cat[p.component_id].approval_status != "approved"})
    if unapproved:
        out.append(Issue("info", "UNAPPROVED_COMPONENTS",
                         f"{len(unapproved)} component types are not designer-approved"))
    return out
