"""Design session: structured design state with revision history.

The brief (what the customer wants) is the source of truth. Every edit makes a
new revision; nothing is overwritten. Undo/redo move a pointer. The SketchUp
model is regenerated from the current revision, so undo never depends on
SketchUp's own undo stack (the cloud engine has none).
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

from .catalog import Catalog
from .layout import LayoutError, WallBrief, WallDesign, alternatives, center_width, solve
from .room import RoomBrief, room_alternatives, solve_room
from .validate import capacity


@dataclass
class Revision:
    label: str
    brief: WallBrief
    design: WallDesign


@dataclass
class DesignSession:
    catalog: Catalog
    revisions: list[Revision] = field(default_factory=list)
    pointer: int = -1
    saved_alternatives: dict[str, WallDesign] = field(default_factory=dict)

    @property
    def current(self) -> Revision:
        if self.pointer < 0:
            raise RuntimeError("No design yet")
        return self.revisions[self.pointer]

    def start(self, brief: WallBrief, label: str = "Initial design") -> Revision:
        return self._commit(label, brief)

    def edit(self, label: str, **changes) -> tuple[Revision, dict]:
        """Apply brief changes, re-solve, and report the impact."""
        before = self.current
        rev = self._commit(label, replace(before.brief, **changes))
        return rev, self.impact(before, rev)

    def widen_center(self, label: str = "Increase display section width") -> tuple[Revision, dict]:
        """Relative edit: next wider center feature that still fits the wall."""
        if isinstance(self.current.brief, RoomBrief):
            raise LayoutError("widen_center is for single walls; edit min_center_width on the room")
        cur = center_width(self.current.design)
        try:
            return self.edit(label, min_center_width=cur + 0.01)
        except LayoutError as e:
            raise LayoutError(f"Center is {cur:g} in; no wider display fits this wall with current "
                              f"components ({e})") from e

    def _solve(self, brief):
        if isinstance(brief, RoomBrief):
            return solve_room(self.catalog, brief)
        return solve(self.catalog, brief)[0]

    def _commit(self, label: str, brief) -> Revision:
        design = self._solve(brief)
        rev = Revision(label, brief, design)
        del self.revisions[self.pointer + 1:]   # editing after undo discards the redo branch
        self.revisions.append(rev)
        self.pointer = len(self.revisions) - 1
        return rev

    def undo(self) -> Revision:
        if self.pointer <= 0:
            raise RuntimeError("Nothing to undo")
        self.pointer -= 1
        return self.current

    def redo(self) -> Revision:
        if self.pointer >= len(self.revisions) - 1:
            raise RuntimeError("Nothing to redo")
        self.pointer += 1
        return self.current

    def generate_alternatives(self) -> list[WallDesign]:
        if isinstance(self.current.brief, RoomBrief):
            cur = {(p.bay, p.component_id, round(p.x, 3), round(p.z, 3)) for p in self.current.design.placements}
            alts = [d for d in room_alternatives(self.catalog, self.current.brief)
                    if {(p.bay, p.component_id, round(p.x, 3), round(p.z, 3)) for p in d.placements} != cur]
        else:
            alts = alternatives(self.catalog, self.current.brief, exclude=self.current.design)
        for d in alts:
            self.saved_alternatives[f"{self.current.label} / {d.brief.objective}"] = d
        return alts

    def impact(self, a: Revision, b: Revision) -> dict:
        ca, cb = capacity(self.catalog, a.design), capacity(self.catalog, b.design)
        changed = {k: (getattr(a.brief, k), getattr(b.brief, k)) for k in asdict(a.brief)
                   if getattr(a.brief, k) != getattr(b.brief, k)}
        pa = {(p.bay.split(":")[0] if ":" in p.bay else "", p.component_id, round(p.x, 3), round(p.z, 3)) for p in a.design.placements}
        pb = {(p.bay.split(":")[0] if ":" in p.bay else "", p.component_id, round(p.x, 3), round(p.z, 3)) for p in b.design.placements}
        return {"brief_changes": changed,
                "capacity": {"before": ca["total"], "after": cb["total"], "delta": cb["total"] - ca["total"]},
                "placements_added": len(pb - pa), "placements_removed": len(pa - pb),
                "placements_unchanged": len(pa & pb),
                "new_errors": [i.message for i in b.design.issues if i.severity == "error"]}

    def save(self, path: str | Path) -> None:
        data = {"pointer": self.pointer,
                "revisions": [{"label": r.label, "kind": "room" if isinstance(r.brief, RoomBrief) else "wall",
                               "brief": asdict(r.brief)} for r in self.revisions]}
        Path(path).write_text(json.dumps(data, indent=2))

    @classmethod
    def load(cls, catalog: Catalog, path: str | Path) -> "DesignSession":
        """Rebuild a session by re-solving each saved brief (deterministic)."""
        data = json.loads(Path(path).read_text())
        s = cls(catalog)
        for r in data["revisions"]:
            kind = r.get("kind", "wall")
            if kind not in ("wall", "room"):
                raise ValueError(f"Unknown revision kind {kind!r}")
            brief = RoomBrief(**r["brief"]) if kind == "room" else WallBrief(**r["brief"])
            s.revisions.append(Revision(r["label"], brief, s._solve(brief)))
        s.pointer = data["pointer"]
        return s
