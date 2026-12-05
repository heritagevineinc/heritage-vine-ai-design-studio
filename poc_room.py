"""Phase 4 proof-of-concept: a full rectangular room, run with the PLACEHOLDER catalog.

12'-0" W x 10'-0" D x 9'-0" H walk-in cellar, entry door centered on the front wall,
display feature on the back wall, racking on all four walls. Then conversational edits.
"""
import json, sys, pathlib
sys.path.insert(0, "src")
from hvds.catalog import Catalog
from hvds.room import Door, RoomBrief, WallSpec
from hvds.session import DesignSession
from hvds.reports import elevation_svg, plan_svg, validation_md
from hvds.sketchup_codegen import generate_room
from hvds.validate import capacity

OUT = pathlib.Path("out/poc_room"); OUT.mkdir(parents=True, exist_ok=True)
cat = Catalog.load("catalog/placeholder_catalog.json")
s = DesignSession(cat)


def walls(front_racked=True, door_offset=54.0, door_w=36.0):
    return {"back": WallSpec(), "left": WallSpec(), "right": WallSpec(),
            "front": WallSpec(racked=front_racked, note="" if front_racked else "glass",
                              doors=[Door(offset=door_offset, width=door_w)])}


def dump(tag, rev):
    d = rev.design
    (OUT / f"{tag}_plan.svg").write_text(plan_svg(cat, d, f"{tag}: {rev.label}"))
    (OUT / f"{tag}_sketchup_build.py").write_text(generate_room(cat, d))
    for r in d.runs:
        if r.design:
            (OUT / f"{tag}_{r.wall}{r.index}_elevation.svg").write_text(
                elevation_svg(cat, r.design, f"{tag} {r.wall} wall run {r.index}"))
    rpt = [f"# {tag}: {rev.label}", "", d.summary, "", f"Bottles: {capacity(cat, d)['total']} (PLACEHOLDER)",
           "", "## Validation", validation_md(d)]
    (OUT / f"{tag}_report.md").write_text("\n".join(rpt))


log = []
base = s.start(RoomBrief(width=144, depth=120, height=108, walls=walls(), feature_wall="back",
                         material="walnut"), "Room POC original")
dump("R0", base); log.append(("R0", base.label, None))
for tag, label, ch in [
        ("R1", "Make the front wall glass (no racking)", dict(walls=walls(front_racked=False))),
        ("R2", "Room is 14 ft wide instead of 12", dict(width=168, walls=walls(front_racked=False, door_offset=66))),
        ("R3", "Use a 30 in door", dict(walls=walls(front_racked=False, door_offset=69, door_w=30))),
        ("R4", "Switch to white oak", dict(material="white_oak")),
        # 24" leg is a stand-in: no Heritage curved-corner size on file yet.
        ("R5", "Curved racks in both back corners (24 in legs, stand-in size)",
         dict(corners={"back_left": "curved", "back_right": "curved"}, curved_corner_leg=24.0))]:
    rev, imp = s.edit(label, **ch)
    dump(tag, rev); log.append((tag, label, imp))
s.save(OUT / "session.json")

for tag, label, imp in log:
    print(f"{tag} {label}")
    if imp:
        print("   ", json.dumps({"capacity": imp["capacity"], "placements_unchanged": imp["placements_unchanged"],
                                 "new_errors": imp["new_errors"]}))
for r in s.revisions:
    print(" ", r.design.summary)
print("\nR0 issues:"); print(validation_md(s.revisions[0].design))
