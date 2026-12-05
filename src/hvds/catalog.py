"""Component catalog.

Every component records where each important fact came from:
  verified    - measured from the .skp geometry or confirmed by a Heritage designer
  inferred    - guessed by software from names/geometry; needs human review
  placeholder - stand-in data for development only; NOT Heritage data
  unknown     - not yet determined

Components with any `placeholder` provenance must never appear in a
customer-facing deliverable without a warning.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

PROVENANCE = {"verified", "inferred", "placeholder", "unknown"}
APPROVAL = {"draft", "needs_review", "approved", "retired"}

# Roles the layout engine understands. New product categories can be added to
# the catalog freely; the engine only needs to know which role a part plays.
ROLES = {
    "individual",   # individual bottle storage column
    "display",      # horizontal / angled display rows
    "bulk",         # diamond bins, rectangular bins, case storage
    "filler",       # resizable filler strip
    "top_trim",     # crown / top filler band
    "toe_kick",
    "lighting",     # LED channel provision
}


@dataclass
class Component:
    id: str
    name: str
    category: str
    role: str
    width: float
    height: float
    depth: float
    capacity: dict[str, int] = field(default_factory=dict)  # bottle type -> count
    capacity_is_estimate: bool = False
    resizable: bool = False
    resize_axis: str | None = None           # "width" for fillers
    min_width: float | None = None
    max_width: float | None = None
    min_height: float | None = None
    max_height: float | None = None
    source_file: str | None = None           # relative path inside protected library
    front_direction: str = "-Y"              # local axis the front faces
    origin: str = "back-left-bottom"
    finishes: list[str] = field(default_factory=list)
    collection: str | None = None
    style_tags: list[str] = field(default_factory=list)
    price_ref: str | None = None             # key into approved pricing table; never a number here
    approval_status: str = "draft"
    provenance: dict[str, str] = field(default_factory=dict)
    notes: str = ""

    def validate(self) -> list[str]:
        errs = []
        if self.role not in ROLES:
            errs.append(f"{self.id}: unknown role {self.role!r}")
        if self.approval_status not in APPROVAL:
            errs.append(f"{self.id}: bad approval_status {self.approval_status!r}")
        for k, v in self.provenance.items():
            if v not in PROVENANCE:
                errs.append(f"{self.id}: bad provenance {k}={v!r}")
        for dim in ("width", "height", "depth"):
            if getattr(self, dim) <= 0:
                errs.append(f"{self.id}: {dim} must be > 0")
        if self.resizable and self.resize_axis == "width":
            if self.min_width is None or self.max_width is None or self.min_width > self.max_width:
                errs.append(f"{self.id}: resizable width needs min_width <= max_width")
        if self.role != "filler" and self.resizable:
            errs.append(f"{self.id}: only fillers may be resized by the layout engine")
        return errs

    @property
    def is_placeholder(self) -> bool:
        return "placeholder" in self.provenance.values()

    @property
    def total_bottles(self) -> int:
        return sum(self.capacity.values())


class Catalog:
    def __init__(self, components: list[Component]):
        self.by_id: dict[str, Component] = {}
        errs = []
        for c in components:
            if c.id in self.by_id:
                errs.append(f"duplicate id {c.id}")
            errs.extend(c.validate())
            self.by_id[c.id] = c
        if errs:
            raise ValueError("Catalog invalid:\n  " + "\n  ".join(errs))

    @classmethod
    def load(cls, path: str | Path) -> "Catalog":
        data = json.loads(Path(path).read_text())
        return cls([Component(**c) for c in data["components"]])

    def __getitem__(self, cid: str) -> Component:
        return self.by_id[cid]

    def find(self, role: str | None = None, collection: str | None = None,
             approved_only: bool = False) -> list[Component]:
        out = []
        for c in self.by_id.values():
            if role and c.role != role:
                continue
            if collection and c.collection != collection:
                continue
            if approved_only and c.approval_status != "approved":
                continue
            out.append(c)
        return sorted(out, key=lambda c: (c.width, c.id))

    def search(self, text: str) -> list[Component]:
        words = text.lower().split()
        hits = []
        for c in self.by_id.values():
            hay = " ".join([c.id, c.name, c.category, c.role, " ".join(c.style_tags)]).lower()
            if all(w in hay for w in words):
                hits.append(c)
        return hits
