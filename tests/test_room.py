import re

import pytest

from hvds.layout import LayoutError
from hvds.reports import plan_svg
from hvds.room import (Door, RoomBrief, WallSpec, footprints, room_alternatives, room_boxes, solve_room,
                       wall_frames, _to_room)
from hvds.session import DesignSession
from hvds.sketchup_codegen import ConfidentialDataBlocked, generate_room


def four_walls(w=144, d=120, h=108, front_doors=None, **kw):
    return RoomBrief(width=w, depth=d, height=h, walls={
        "back": WallSpec(), "left": WallSpec(), "right": WallSpec(),
        "front": WallSpec(doors=front_doors if front_doors is not None else [Door(offset=54, width=36)])}, **kw)


def codes(d):
    return {i.code for i in d.issues}


def errors(d):
    return [i for i in d.issues if i.severity == "error"]


def test_frames_map_wall_ends_to_correct_corners():
    W, D, dm = 144, 120, 13.5
    f = wall_frames(W, D, dm)
    # facing each wall from inside, local x=0 is that wall's left end
    assert _to_room(*f["back"], 0, dm) == (0, D)          # back-left corner
    assert _to_room(*f["left"], 0, dm) == (0, 0)          # left wall starts at the front
    assert _to_room(*f["right"], 0, dm) == (W, D)         # right wall starts at the back
    assert _to_room(*f["front"], 0, dm) == (W, 0)         # front wall starts at the right


def test_four_wall_room_is_clean(cat):
    d = solve_room(cat, four_walls())
    assert not errors(d), errors(d)
    assert "CORNER_DEAD_SPACE" in codes(d) and "CORNER_PLACEHOLDER" not in codes(d)
    assert {r.wall for r in d.runs} == {"back", "left", "right", "front"}
    assert [r for r in d.runs if r.has_feature][0].wall == "back"


def test_no_part_outside_room_or_colliding(cat):
    for w, dep in [(96, 96), (120, 144), (144, 120), (168, 132), (191.25, 150.5)]:
        d = solve_room(cat, four_walls(w, dep))
        fps = footprints(d)
        for _, (x0, x1, y0, y1) in fps:
            assert x0 >= -1e-6 and y0 >= -1e-6 and x1 <= w + 1e-6 and y1 <= dep + 1e-6
        assert not [i for i in d.issues if i.code in ("CORNER_COLLISION", "OUTSIDE_ROOM")]


def test_side_walls_shortened_only_by_racked_back_front(cat):
    b = four_walls()
    d = solve_room(cat, b)
    left = [r for r in d.runs if r.wall == "left"][0]
    assert left.start == pytest.approx(d.rack_depth) and left.length == pytest.approx(120 - 2 * d.rack_depth)
    b2 = RoomBrief(width=144, depth=120, height=108,
                   walls={"left": WallSpec(), "right": WallSpec(), "back": WallSpec(racked=False)})
    d2 = solve_room(cat, b2)
    left2 = [r for r in d2.runs if r.wall == "left"][0]
    assert left2.start == 0 and left2.length == pytest.approx(120)


def test_door_splits_run_with_clearance(cat):
    d = solve_room(cat, four_walls())
    front = sorted((r for r in d.runs if r.wall == "front"), key=lambda r: r.start)
    assert len(front) == 2
    assert front[0].start + front[0].length == pytest.approx(54 - 2)
    assert front[1].start == pytest.approx(90 + 2)
    for p in d.wall_placements("front"):
        assert p.x + p.width <= 52 + 1e-6 or p.x >= 92 - 1e-6


def test_door_swing_into_racking_is_an_error(cat):
    # door on the left wall right at the back corner: swing hits the back wall racks
    b = RoomBrief(width=144, depth=120, height=108, door_clearance=0,
                  walls={"back": WallSpec(), "left": WallSpec(doors=[Door(offset=90, width=30)])})
    d = solve_room(cat, b)
    assert "DOOR_SWING" in codes(d)
    b.walls["left"].doors[0].swing = "out"
    assert "DOOR_SWING" not in codes(solve_room(cat, b))


def test_aisle_minimum_is_30(cat):
    # 60" wide room, racks both sides: 60 - 27 = 33" clear -> ok at 30" minimum
    assert "AISLE" not in codes(solve_room(cat, four_walls(w=60, front_doors=[])))
    err = solve_room(cat, four_walls(w=56, front_doors=[]))     # 29" clear
    assert [i.severity for i in err.issues if i.code == "AISLE"] == ["error"]


def test_short_run_reported_not_crashed(cat):
    # door leaves a 10" stub left of it on the front wall
    d = solve_room(cat, four_walls(front_doors=[Door(offset=12, width=36)]))
    assert "UNUSABLE_RUN" in codes(d)
    assert any(r.design is None for r in d.runs)
    # and the door swing into the right-wall racking is caught
    assert "DOOR_SWING" in codes(d)


def test_no_stretching_in_rooms(cat):
    d = solve_room(cat, four_walls(168, 132))
    for p in d.placements:
        c = cat[p.component_id]
        if not p.resized:
            assert (p.width, p.height) == (c.width, c.height)
        else:
            assert c.role in ("filler", "toe_kick", "top_trim", "lighting")


def test_bad_door_and_wall_rejected(cat):
    with pytest.raises(LayoutError):
        solve_room(cat, four_walls(front_doors=[Door(offset=130, width=36)]))
    with pytest.raises(LayoutError):
        solve_room(cat, RoomBrief(width=100, depth=100, height=96, feature_wall="ceiling"))


def test_capacity_sums_runs(cat):
    from hvds.validate import capacity
    d = solve_room(cat, four_walls())
    per_run = sum(capacity(cat, r.design)["total"] for r in d.runs if r.design)
    assert capacity(cat, d)["total"] == per_run > 0


def test_room_session_edit_undo_save_load(cat, tmp_path):
    s = DesignSession(cat)
    s.start(four_walls())
    rev, imp = s.edit("Make the front wall glass", walls={
        "back": WallSpec(), "left": WallSpec(), "right": WallSpec(),
        "front": WallSpec(racked=False, note="glass", doors=[Door(offset=54, width=36)])})
    assert imp["capacity"]["delta"] < 0
    left = [r for r in rev.design.runs if r.wall == "left"][0]
    assert left.length == pytest.approx(120 - rev.design.rack_depth)    # front corner freed
    p = tmp_path / "room.json"
    s.save(p)
    s2 = DesignSession.load(cat, p)
    assert s2.current.design.summary == s.current.design.summary
    s.undo()
    assert len([r for r in s.current.design.runs if r.wall == "front"]) == 2


def test_room_alternatives_distinct(cat):
    alts = room_alternatives(cat, four_walls(168, 132))
    keys = {tuple((p.bay, p.component_id, p.x) for p in a.placements) for a in alts}
    assert len(keys) == len(alts) >= 2


def test_room_codegen_is_literal_data_only(cat):
    code = generate_room(cat, solve_room(cat, four_walls()))
    for bad in (r"\bimport\b", r"\beval\(", r"\bexec\(", r"\bopen\(", r"\.format\(", r"__"):
        assert not re.search(bad, code), bad
    assert "BOXES = [" in code and "DOORS = [('front', 54" in code


def test_room_codegen_refuses_library_parts(cat):
    d = solve_room(cat, four_walls())
    cid = d.placements[0].component_id
    cat[cid].source_file = "library/racks/real.skp"
    try:
        with pytest.raises(ConfidentialDataBlocked):
            generate_room(cat, d)
    finally:
        cat[cid].source_file = None


def test_plan_svg(cat):
    svg = plan_svg(cat, solve_room(cat, four_walls()))
    assert svg.startswith("<svg") and "PRELIMINARY" in svg and "bottles" in svg
    assert 'stroke="#c0392b"' in svg     # door swing drawn


def test_room_boxes_led_inside_rack_depth(cat):
    d = solve_room(cat, four_walls())
    for r in room_boxes(d):
        assert r["dx"] > 0 and r["dy"] > 0


def curved(b, corners, leg=24.0):
    b.corners.update({c: "curved" for c in corners})
    b.curved_corner_leg = leg
    return b


def test_curved_corner_needs_a_size(cat):
    b = four_walls()
    b.corners["back_left"] = "curved"
    with pytest.raises(LayoutError, match="curved corner size"):
        solve_room(cat, b)
    with pytest.raises(LayoutError, match="less than the rack depth"):
        solve_room(cat, curved(four_walls(), ["back_left"], leg=10))


def test_curved_corner_insets_both_walls(cat):
    d = solve_room(cat, curved(four_walls(), ["back_left", "back_right"]))
    back = [r for r in d.runs if r.wall == "back"][0]
    left = [r for r in d.runs if r.wall == "left"][0]
    right = [r for r in d.runs if r.wall == "right"][0]
    assert back.start == pytest.approx(24) and back.length == pytest.approx(144 - 48)
    assert left.start + left.length == pytest.approx(120 - 24)      # stops at the curved unit
    assert right.start == pytest.approx(24)                          # right wall starts at back corner
    assert len(d.corner_units) == 2 and "CORNER_PLACEHOLDER" in codes(d)
    assert not errors(d), errors(d)


def test_curved_corner_ignored_when_wall_not_racked(cat):
    b = curved(four_walls(), ["front_left"])
    b.walls["front"].racked = False
    d = solve_room(cat, b)
    assert not d.corner_units and "CORNER_IGNORED" in codes(d)


def test_corner_settings_survive_save_load(cat, tmp_path):
    s = DesignSession(cat)
    s.start(curved(four_walls(), ["back_right"]))
    s.save(tmp_path / "r.json")
    s2 = DesignSession.load(cat, tmp_path / "r.json")
    assert s2.current.brief.corners["back_right"] == "curved" and len(s2.current.design.corner_units) == 1


def test_curved_corner_in_codegen_and_plan(cat):
    d = solve_room(cat, curved(four_walls(), ["back_left"]))
    assert "'corner:back_left', 'corner'" in generate_room(cat, d)
    assert "CURVED" in plan_svg(cat, d)


def test_hinge_side_uses_true_arc(cat):
    # Rack sits in the swing square but outside the arc (far corner from the hinge).
    from hvds.room import _swing_hits
    sw = (0, 36, 0, 36)
    rack_far_corner = (30, 36, 30, 36)
    assert _swing_hits(sw, None, 36, rack_far_corner)                  # unknown hinge: blocked
    assert not _swing_hits(sw, (0, 0), 36, rack_far_corner)             # arc misses the far corner
    assert _swing_hits(sw, (0, 0), 36, (0, 6, 0, 6))                    # near the hinge: blocked


def test_door_swing_message_mentions_unknown_hinge(cat):
    b = RoomBrief(width=144, depth=120, height=108, door_clearance=0,
                  walls={"back": WallSpec(), "left": WallSpec(doors=[Door(offset=90, width=30)])})
    msg = [i.message for i in solve_room(cat, b).issues if i.code == "DOOR_SWING"][0]
    assert "hinge side unknown" in msg
