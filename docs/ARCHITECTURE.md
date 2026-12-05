# Architecture

```
 User (chat / later web UI)
        │  natural language
        ▼
 AI orchestration (Claude) ── turns intent into a WallBrief / edit; explains results
        │  structured brief (JSON)                      ▲ impact report, issues
        ▼                                               │
 Design engine (Python, deterministic, tested)  ────────┘
   catalog.py   component catalog + provenance + approval
   layout.py    solver: enumerates legal arrangements, scores by objective
   validate.py  fit, overlap, gaps, symmetry, fillers, no-stretch, capacity
   session.py   revisions, undo/redo, alternatives, save/load
   reports.py   elevation SVG, schedule, capacity, validation, questions
        │  placement list (literal data only)
        ▼
 Execution backend adapter (sketchup_codegen.py)
   A) Trimble SketchUp cloud connector (working today)
   B) Heritage-owned Ruby extension on SketchUp desktop (planned, Mac)
        ▼
 Native .skp: components, tags, scenes, materials
```

## Key principles
1. **Design state is the source of truth, not the SketchUp file.** The model is regenerated from
   the current revision. This gives reliable undo (the cloud engine has none), reproducible
   designs and backend independence.
2. **Determinism.** Same brief + same catalog = same design. Tests depend on it.
3. **Library parts are never altered.** Real components load by reference from a read-only
   library (`load_definition_with_status`). Variations live in project files.
4. **Provenance everywhere.** Every catalog fact is tagged verified/inferred/placeholder/unknown.
5. **AI provider is swappable.** The engine has no LLM dependency. The orchestration layer is thin.

## Coordinate frame (per wall)
x along the wall from the left end (facing the wall); y depth into the rack, front at y=0;
z height from finished floor. Internal unit: inches (float, 1e-6 tolerance). Shown to users in ft-in.

## Not yet built
Multi-wall rooms, corners, openings, plan import, RAG over past projects, pricing, JobTread,
rendering, web UI. See ROADMAP.md.
