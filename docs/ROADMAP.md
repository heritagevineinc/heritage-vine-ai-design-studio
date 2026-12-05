# Roadmap

| Phase | Goal | Status |
|---|---|---|
| 1 | Claude ↔ SketchUp connectivity, basic natural-language modeling | **Mostly done (cloud). Mac desktop path not yet tested** |
| 2 | Ingest a sample of the real component library and catalog it | Blocked: waits for desktop bridge (D-004) |
| 3 | Automatic racking wall with real components | Engine done with placeholders, waiting on Phase 2 |
| 4 | Complete rectangular rooms (multi-wall, corners, openings) | **Engine done with placeholder corner/door/aisle rules (0.2.0).** Corner units, angled walls, soffits not yet |
| 5 | Design intelligence (approved past projects, style profiles, feedback) | Not started |
| 6 | Non-CAD user interface | Not started (deliberately) |
| 7 | Estimating and rendering | Not started |
| 8 | JobTread, schedules, manufacturing docs | Not started |
| 9 | Heritage Saunas | Not started (architecture allows it: roles/catalog are generic) |

## Next 3 steps
1. Build the desktop SketchUp bridge on the Mac (D-004). Needs a Claude Code session on the Mac.
2. Receive the sample library (see USER_GUIDE.md "Files we need") and write the ingestion script:
   load each .skp, read bounds/axes/definitions/materials/tags/attributes, emit catalog entries
   marked `verified` (geometry) or `needs_review` (everything else).
3. Rerun the section 30 POC with real components, plus designer review of the output.
