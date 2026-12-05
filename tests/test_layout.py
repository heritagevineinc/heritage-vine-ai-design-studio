import pytest
from dataclasses import replace
from hvds.layout import WallBrief, solve, alternatives, LayoutError

POC = WallBrief(wall_width=120, wall_height=108, material="walnut")

def errors(d): return [i for i in d.issues if i.severity == "error"]

@pytest.mark.parametrize("width", [96, 108, 120, 126.5, 132, 144, 168, 191.25])
def test_fits_exactly_no_errors(cat, width):
    d = solve(cat, replace(POC, wall_width=width))[0]
    assert errors(d) == [], d.issues
    body = [p for p in d.placements if p.role in ("individual", "filler") or p.name == "Center_Lower"]
    assert sum(p.width for p in body) == pytest.approx(width)

def test_poc_has_center_display_and_bulk(cat):
    d = solve(cat, POC)[0]
    roles = {p.role for p in d.placements if p.bay == "CENTER"}
    assert {"display", "bulk", "lighting"} <= roles

def test_no_stretching(cat):
    d = solve(cat, POC)[0]
    for p in d.placements:
        c = cat[p.component_id]
        if not p.resized:
            assert (p.width, p.height) == (c.width, c.height)

def test_symmetric_positions(cat):
    d = solve(cat, replace(POC, wall_width=132))[0]
    W = 132
    left = sorted((round(p.x, 4), p.component_id) for p in d.placements if p.role in ("individual", "filler") and p.x < W/2)
    right = sorted((round(W - p.x - p.width, 4), p.component_id) for p in d.placements if p.role in ("individual", "filler") and p.x >= W/2)
    assert left == right

def test_individual_below_display(cat):
    d = solve(cat, replace(POC, below_display="individual"))[0]
    assert not any(p.role == "bulk" for p in d.placements)
    assert any(p.bay == "CENTER" and p.role == "individual" for p in d.placements)

def test_min_center_width(cat):
    d = solve(cat, replace(POC, min_center_width=48))[0]
    assert next(p for p in d.placements if p.name == "Center_Lower").width == 48

def test_unused_height_warning(cat):
    d = solve(cat, POC)[0]
    assert "UNUSED_HEIGHT" in {i.code for i in d.issues}

def test_too_short_wall(cat):
    with pytest.raises(LayoutError, match="taller than wall"):
        solve(cat, replace(POC, wall_height=80))

def test_impossible_width_reports_custom(cat):
    with pytest.raises(LayoutError, match="custom"):
        solve(cat, replace(POC, wall_width=30))

def test_invalid_inputs(cat):
    with pytest.raises(LayoutError):
        solve(cat, replace(POC, wall_width=0))
    with pytest.raises(LayoutError):
        solve(cat, replace(POC, objective="cheapest_possible"))

def test_alternatives_distinct(cat):
    alts = alternatives(cat, POC)
    assert len(alts) >= 2
    keys = {tuple((p.component_id, p.x) for p in a.placements) for a in alts}
    assert len(keys) == len(alts)

def test_deterministic(cat):
    a, b = solve(cat, POC)[0], solve(cat, POC)[0]
    assert a.to_dict() == b.to_dict()

def test_widen_center_is_relative_and_reports_limit(cat):
    from hvds.session import DesignSession
    from hvds.layout import center_width
    s = DesignSession(cat); r0 = s.start(POC)
    w0 = center_width(r0.design)
    r1, _ = s.widen_center()
    assert center_width(r1.design) > w0
    while True:
        try: s.widen_center()
        except LayoutError as e:
            assert "no wider display" in str(e); break

def test_alternatives_exclude_current(cat):
    from hvds.layout import _key
    base = solve(cat, POC)[0]
    alts = alternatives(cat, POC, n=3, exclude=base)
    assert len(alts) == 3 and _key(base) not in {_key(a) for a in alts}


def test_wall_too_short_for_storage_is_rejected(cat):
    for w in (8, 10, 12):
        with pytest.raises(LayoutError):
            solve(cat, WallBrief(wall_width=w, wall_height=108, center_feature="none"))
