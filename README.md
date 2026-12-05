# Heritage Vine AI Design Studio

Describe a wine racking wall in plain English and get an editable SketchUp model with exact
dimensions, a component schedule, bottle capacity, a validation report, and open questions.

**Status: Phase 1 proof of concept.** It runs end to end against real SketchUp, but uses
PLACEHOLDER components. It does not use Heritage products yet. See docs/ROADMAP.md.

## How it works (one paragraph)
Claude turns a request into a structured brief. A deterministic engine picks catalog components
and computes every position, never stretching a rack. A validator checks fit, overlaps,
symmetry and filler limits. A code generator sends the result to SketchUp, which builds native
components with tags and scenes. Every change makes a new revision, so undo works and the
original is never lost.

## Quick start (developers)
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
.venv/bin/python poc_wall.py   # single wall -> out/poc/
.venv/bin/python poc_room.py   # full room   -> out/poc_room/
```
Docs: [Architecture](docs/ARCHITECTURE.md) · [Roadmap](docs/ROADMAP.md) · [Decisions](docs/DECISIONS.md) ·
[Security](docs/SECURITY.md) · [Testing](docs/TESTING.md) · [User guide](docs/USER_GUIDE.md)
