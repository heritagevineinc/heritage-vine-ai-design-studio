"""Section 30 proof-of-concept, run end to end with the PLACEHOLDER catalog."""
import json, sys, pathlib
sys.path.insert(0, "src")
from hvds.catalog import Catalog
from hvds.layout import WallBrief
from hvds.session import DesignSession
from hvds.reports import elevation_svg, schedule_md, capacity_md, validation_md, open_questions
from hvds.sketchup_codegen import generate
from hvds.units import fmt_in

OUT = pathlib.Path("out/poc"); OUT.mkdir(parents=True, exist_ok=True)
cat = Catalog.load("catalog/placeholder_catalog.json")
s = DesignSession(cat)

def dump(tag, rev):
    d = rev.design
    (OUT / f"{tag}_elevation.svg").write_text(elevation_svg(cat, d, f"{tag}: {rev.label}"))
    (OUT / f"{tag}_sketchup_build.py").write_text(generate(cat, d))
    rpt = [f"# {tag}: {rev.label}", "", d.summary, "", "## Component schedule", schedule_md(cat, d),
           "", "## Bottle capacity", capacity_md(cat, d), "", "## Dimensional validation", validation_md(d)]
    (OUT / f"{tag}_report.md").write_text("\n".join(rpt))

base = s.start(WallBrief(wall_width=120, wall_height=108, material="walnut",
                         style="contemporary_luxury", center_feature="display",
                         below_display="bulk", symmetric=True, led=True), "POC original")
dump("R0", base)
log = [("R0", base.label, None)]
for tag, label, ch in [("R1", "Change walnut to white oak", dict(material="white_oak")),
                       ("R3", "Replace bulk storage with individual storage", dict(below_display="individual")),
                       ("R4", "Change wall width to 132 in", dict(wall_width=132))]:
    rev, imp = s.edit(label, **ch)
    dump(tag, rev); log.append((tag, label, imp))
    if tag == "R1":
        rev, imp = s.widen_center(); dump("R2", rev); log.append(("R2", rev.label, imp))
alts = s.generate_alternatives()
for i, a in enumerate(alts, 1):
    (OUT / f"ALT{i}_{a.brief.objective}_elevation.svg").write_text(elevation_svg(cat, a, f"Alternative {i}: {a.brief.objective}"))
s.save(OUT / "session.json")
(OUT / "open_questions.md").write_text("\n".join(f"- {q}" for q in open_questions(cat, s.current.design)))

from hvds.validate import capacity
for tag, label, imp in log:
    print(f"{tag} {label}")
    if imp: print("   ", json.dumps({k: imp[k] for k in ("brief_changes", "capacity", "placements_unchanged", "new_errors")}))
r = s.revisions
print("\nR0:", r[0].design.summary, "| bottles", capacity(cat, r[0].design)["total"])
print("R4:", r[-1].design.summary, "| bottles", capacity(cat, r[-1].design)["total"])
print("\nAlternatives on R4 brief:")
for a in alts: print(" ", a.brief.objective, "|", a.summary, "|", capacity(cat, a)["total"], "bottles")
print("\nR0 issues:"); print(validation_md(r[0].design))
