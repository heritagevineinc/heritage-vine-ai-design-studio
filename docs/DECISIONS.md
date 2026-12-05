# Decision log

## D-001 Don't fork sketchup-agent-harness (2026-12-05)
Audited the repo. The code was written by one author over 9 days and looks mostly AI-generated.
Nothing has been tested against real SketchUp. Its Unix socket has no authentication, and it
writes to any file path a caller supplies. Its .skp loading is fragile: it picks
`definitions.last` and matches definitions by name substring. Nested undo is broken. Its
dependencies are unpinned, and a fresh install already fails. Its installer clears macOS
quarantine and turns off SketchUp's update prompts. Ideas worth borrowing: a whitelisted
operation dispatcher, an undo wrapper, the component manifest concept.

## D-002 Don't adopt sketchup-mcp2 as-is (2026-12-05)
Its authenticated TCP bridge is well built: HMAC handshake, framing limits, loopback by default.
Its undo wrapper is good too. Against it: arbitrary `eval_ruby` is ON by default and can only
be turned off with a user checkbox. It has no way to load a .skp component, no save tool and
no camera tool. It has one maintainer, the wire protocol broke twice in 6 months, macOS is
untested, and all of its tests are mocked. Candidate to fork the transport/auth layer only,
with eval removed in code. MIT license.

## D-003 Deterministic engine owns geometry; SketchUp is a renderer (2026-12-05)
The LLM never computes positions. This removes a whole class of errors. It also makes undo and
alternatives cheap: each one is a new revision, re-solved and re-rendered.

## D-004 Execution backend: DECIDED 2026-12-05 by owner
**Decision:** Trimble cloud connector for development with placeholder data. Proprietary library
files and customer data wait for the desktop path. Enforced in code: `sketchup_codegen.generate()`
refuses any component with a `source_file` on the cloud backend.

Options considered:
- **A. Trimble SketchUp cloud connector.** Works today and is verified. It loads native .skp
  files, needs no install, and runs on any device. Against it: geometry is sent to Trimble's
  cloud (a confidentiality review is needed before real library or customer files go there),
  saves are capped at 30 per plan period, there's no rendered image export besides the save
  thumbnail, and the sandbox is limited.
- **B. Heritage Ruby extension in SketchUp desktop on the Mac.** Files stay local, there are no
  save caps, it can export full images (view.write_image) and it has full API access. Against
  it: it must be built and tested on the Mac, the Mac has to be running, and it needs a Claude
  Code session on that Mac (or Remote Control) to reach it.
- Recommendation: use A for development with placeholder data. Build B for production and for
  any confidential library or customer data. The engine is unchanged either way.

## D-005 Brute-force enumeration instead of OR-Tools for single walls
A single wall has few module widths, so complete enumeration takes milliseconds and can be
fully explained. Revisit CP-SAT for multi-wall rooms with shared corners (Phase 4).

## D-006 Center feature sized by proportion, not maximized
The first scoring version always picked the widest display. A designer sizes it relative to the
wall. Target shares (balanced 33%, statement 50%) are PLACEHOLDER rules pending designer input.

## D-007 GitHub home: heritagevineinc/heritage-vine-ai-design-studio (private) (2026-12-05)
Owner-confirmed organization. Repo must be created by an org member; Claude GitHub App needs access.
