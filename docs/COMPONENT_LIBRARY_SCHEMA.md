# Component library schema

Source of truth: `src/hvds/catalog.py` (`Component`). One JSON entry per component definition.

| Field | Meaning | How it gets filled |
|---|---|---|
| id | Stable unique ID (e.g. HS-IND-24-84) | Assigned at ingestion, never reused |
| name, category, collection | Display name, taxonomy path, product line | Inferred from file/def names → designer confirms |
| role | individual / display / bulk / filler / top_trim / toe_kick / lighting (extensible) | Designer confirms |
| width, height, depth (in) | Bounding size in the component's own axes | **Verified** from geometry |
| origin, front_direction | Insertion point and the axis the front faces | Inferred from geometry → designer confirms |
| capacity {type: count} | Bottles by type (standard_750, magnum, display, bulk_750...) | Heritage spec sheet, never guessed |
| capacity_is_estimate | True when it depends on stacking (bins) | Designer |
| resizable, resize_axis, min/max_width | Only fillers. Racks are never stretched | Heritage manufacturing rule |
| source_file | Path inside the read-only master library | Ingestion |
| finishes, style_tags | Available finishes, style profile tags | Designer |
| price_ref | Key into the approved pricing table (never a number here) | Sales/admin |
| approval_status | draft / needs_review / approved / retired | Designer |
| provenance {field: verified/inferred/placeholder/unknown} | Where each fact came from | Automatic + designer |

Planned additions when real files arrive: compatible_neighbors, required_clearances,
installation_method, manufacturing_complexity, labor_ref, thumbnail, version, nested definition
list, existing SketchUp attributes, dynamic-component flag.

## Rules
- Master library is read-only. Ingestion copies nothing back into it.
- Anything not measurable from geometry starts as `inferred` or `unknown` and goes to the
  designer review queue. The layout engine can be set to approved-only.
