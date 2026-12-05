# Testing

Run: `.venv/bin/python -m pytest -q` (50 tests, all passing as of 2026-12-05).

## Automated (deterministic)
Unit parsing/formatting, catalog validation, exact wall fit across 8 widths, no stretching,
mirrored symmetry, center width constraints, unused-height warning, too-short wall, impossible
width, invalid inputs, alternatives distinct and excluding current, determinism, edit chain with
undo/redo/branching, original preserved, save/load round trip, capacity has no double counting,
generated code sandbox safety, unknown material rejected, report content.

## Verified live against real SketchUp (Trimble cloud engine, 2026-12-05)
| Capability (brief §5) | Result |
|---|---|
| 1 Connect | ✅ |
| 2 Inspect model | ✅ model snapshot, bounding boxes, names |
| 3 Create geometry | ✅ |
| 4 Import native .skp component | ✅ `load_definition_with_status` → SUCCESS, placed 3 instances |
| 5 Place at precise coordinates | ✅ engine positions matched to 1e-4 in |
| 6 Rotate/orient | ✅ rotation_z verified by bounding box |
| 7 Modify existing components | ✅ transform/material changes on instances |
| 8 Read dimensions | ✅ |
| 9 Retrieve component info | ✅ definition names, instance counts, faces |
| 10 Change materials | ✅ per-instance |
| 11 Camera views | ✅ perspective + orthographic front scene |
| 12 Screenshots/export views | ⚠️ only the thumbnail returned on save. Elevations come from our SVG renderer instead |
| 13 Save native .skp | ✅ (quota: 30 saves/plan, 4 used) |
| 14 Undo safely | ⚠️ no undo in cloud engine. Solved by design-state revisions (tested) |

## Room build verified live (2026-12-05)
`poc_room.py` R0 (12'-0" x 10'-0" x 9'-0", door centered on the front wall, racking on four walls):
51 parts placed, one group per wall, door opening cut with header. Every group's bounding box in
SketchUp matched the engine's room coordinates exactly. Saved as HV_POC_ROOM_R0_walnut_12x10_PLACEHOLDER.skp.
The cloud preview uses boxes in room coordinates, not rotated component instances (see generate_room).

## Not yet tested
Mac desktop SketchUp; real Heritage components; dynamic components; nested definitions;
reopening a saved file in desktop SketchUp; textures; files over 50 MB.

## Planned
Regression fixtures from approved Heritage designs once provided; golden-file tests on
placements per fixture.
