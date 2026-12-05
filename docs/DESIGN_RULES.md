# Design rules

Every rule is marked **[PLACEHOLDER]** until a Heritage designer confirms it. Confirmed rules
change only with designer/admin approval.

| Rule | Current value | Status |
|---|---|---|
| Rack body height | Tallest individual column in catalog (84") | [PLACEHOLDER] |
| Toe kick | 4" tall, 12" deep, recessed 1.5" | [PLACEHOLDER] |
| Top trim | 4" band | [PLACEHOLDER] |
| End scribe fillers | 3/4" min, 6" max, equal both ends | [PLACEHOLDER] |
| Fillers between sections | Not allowed | [PLACEHOLDER] |
| Display row height | 12" each, stacked to fill the center above the lower section | [PLACEHOLDER] |
| Lower section under display | 36" tall, bulk or individual, same width as display | [PLACEHOLDER] |
| Center feature width (balanced) | ~33% of wall | [PLACEHOLDER] |
| Center feature width (statement) | ~50% of wall | [PLACEHOLDER] |
| Column order | Narrower columns toward the walls, mirrored | [PLACEHOLDER] |
| LED provision | One per display row, top front of row | [PLACEHOLDER] |
| Unused height > 1" | Warning, designer decides | Engine behavior |
| Non-filler stretching | Never | Confirmed by brief (section 12) |

## Room rules (Phase 4)

| Rule | Current value | Status |
|---|---|---|
| Corner treatment | Curved corner rack or dead space, chosen per corner by the designer. Default dead space | **Confirmed by Heritage 2026-12-05** |
| Dead-space geometry | Back and front walls run corner to corner; side walls butt against them | [PLACEHOLDER] |
| Curved corner unit size | No Heritage size on file. Designer must enter the leg length; the engine refuses to guess | Unknown |
| Curved corner capacity | Unknown, not counted in bottle totals | Unknown |
| Racking setback at door openings | 2" each side of the opening | **Confirmed by Heritage 2026-12-05** |
| Inward door swing | Racking may not sit in the door's swing arc. With the hinge side known, the true arc is checked; units in the far corner of the swing square are allowed. Hinge unknown = whole square checked | Engine behavior (a door leaf sweeps full height, so short units under the swing don't work) |
| Minimum clear floor between facing racks | 30" (error below) | **Confirmed by Heritage 2026-12-05** |
| Feature wall | One center display on the feature wall's longest run; other runs plain storage | [PLACEHOLDER] |
| Feature that won't fit | Falls back to plain storage with `FEATURE_DROPPED` warning | Engine behavior |
| Run too short for any storage part | Left open, `UNUSABLE_RUN` warning, needs custom design | Engine behavior |

## Unresolved (need Heritage input)
See `out/poc/open_questions.md`, generated per design.
