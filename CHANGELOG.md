# Changelog

## 0.2.0 - 2026-12-05 (Phase 4: rectangular rooms)
- `room.py`: rooms with up to four racked walls, door openings that split runs, corner ownership,
  feature wall, per-run solving, room alternatives.
- Room checks in plan coordinates: corner collisions, parts outside the room, inward door swing
  blocked by racking, minimum aisle between facing racks, unusable short runs.
- Sessions accept room briefs: edits, undo/redo, impact, alternatives, save/load (revision `kind`).
- `generate_room()` for the cloud SketchUp backend (floor, walls with openings, one group per wall);
  same refusal of proprietary library files (D-004).
- Plan-view SVG with door swing zones. `poc_room.py` added to CI.
- Fix: the wall solver no longer returns a "design" made of only fillers on very short walls.
- Heritage confirmed: 2" doorway setback, 30" minimum aisle, corners are curved racks or dead space per corner.
- Per-corner treatment (`dead_space` | `curved`). Curved corners need a leg length from the designer; the
  unit is a placeholder box with unknown capacity.
- Door hinge side: when known, the true swing arc is checked instead of the full square.

## 0.1.0 - 2026-12-05 (Phase 1 proof of concept)
- Unit parser: feet/inches/fractions/metric to inches; ft-in formatter.
- Component catalog with per-field provenance (verified/inferred/placeholder/unknown) and approval status.
- Deterministic symmetric wall solver with center display feature, end fillers, toe kick, top trim, LED provisions.
- Objectives: max_capacity, balanced, statement_feature, budget_conscious; diverse alternatives.
- Validator: bounds, overlap, gaps, width match, symmetry, filler range, no-stretch, unused height, placeholder use.
- Design session: revisions, undo/redo, impact reports, save/load by re-solving.
- SketchUp code generator (Trimble cloud connector) with tags, scenes, per-instance materials, library .skp loading.
- Reports: SVG front elevation, component schedule, capacity, validation, open questions.
- Verified live against SketchUp cloud engine: build, external .skp load, save (see docs/TESTING.md).
