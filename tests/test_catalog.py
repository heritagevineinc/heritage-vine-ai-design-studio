import pytest
from hvds.catalog import Catalog, Component

def test_loads_and_flags_placeholder(cat):
    assert all(c.is_placeholder for c in cat.by_id.values())

def test_rejects_stretchable_rack():
    with pytest.raises(ValueError, match="only fillers"):
        Catalog([Component("X", "x", "c", "individual", 24, 84, 13.5, resizable=True,
                           resize_axis="width", min_width=1, max_width=2)])

def test_rejects_duplicate_and_bad_provenance():
    a = Component("A", "a", "c", "individual", 24, 84, 13.5, provenance={"dims": "guess"})
    with pytest.raises(ValueError):
        Catalog([a, a])

def test_search(cat):
    assert {c.id for c in cat.search("horizontal display 48")} == {"PH-DISP-48"}
