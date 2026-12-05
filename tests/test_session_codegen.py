from html import escape
import re
import pytest
from hvds.layout import WallBrief
from hvds.session import DesignSession
from hvds.validate import capacity
from hvds.sketchup_codegen import generate
from hvds.reports import elevation_svg, schedule_md

POC = WallBrief(wall_width=120, wall_height=108, material="walnut")

def test_edit_chain_and_undo(cat, tmp_path):
    s = DesignSession(cat); s.start(POC)
    r, imp = s.edit("White oak", material="white_oak")
    assert imp["capacity"]["delta"] == 0 and imp["placements_unchanged"] > 0
    r, imp = s.widen_center()
    assert imp["brief_changes"]
    r, imp = s.edit("Individual below display", below_display="individual")
    assert not any(p.role == "bulk" for p in r.design.placements)
    r, imp = s.edit("132 wide", wall_width=132)
    assert imp["new_errors"] == []
    assert s.undo().brief.wall_width == 120
    assert s.redo().brief.wall_width == 132
    s.undo(); s.edit("Branch", material="walnut")
    with pytest.raises(RuntimeError): s.redo()
    p = tmp_path / "s.json"; s.save(p)
    s2 = DesignSession.load(cat, p)
    assert s2.current.design.to_dict() == s.current.design.to_dict()

def test_original_preserved(cat):
    s = DesignSession(cat); first = s.start(POC)
    s.edit("w", wall_width=132)
    assert s.revisions[0].brief.wall_width == 120 and first.design.brief.wall_width == 120

def test_capacity_no_double_count(cat):
    s = DesignSession(cat); r = s.start(POC)
    cap = capacity(cat, r.design)
    assert cap["total"] == sum(c["bottles"] for c in cap["by_component"])
    assert cap["placeholder_data"] is True

def test_codegen_sandbox_safe(cat):
    s = DesignSession(cat); r = s.start(POC)
    code = generate(cat, r.design)
    for banned in [r"\bimport\b", r"\beval\(", r"\bexec\(", r"\bopen\(", r"__\w+__", r"\.format\("]:
        assert not re.search(banned, code), banned
    compile(code, "<gen>", "exec")

def test_codegen_rejects_unknown_material(cat):
    s = DesignSession(cat); r = s.start(POC)
    r.design.brief.material = "unobtainium"
    with pytest.raises(ValueError): generate(cat, r.design)

def test_reports(cat):
    s = DesignSession(cat); r = s.start(POC)
    svg = elevation_svg(cat, r.design)
    assert svg.startswith("<svg") and "PLACEHOLDER" in svg and escape("10'-0\"") in svg
    assert "PH-DISP-36" in schedule_md(cat, r.design) or "PH-DISP-48" in schedule_md(cat, r.design)


def test_cloud_backend_refuses_library_files(cat):
    from hvds.sketchup_codegen import ConfidentialDataBlocked
    s = DesignSession(cat); r = s.start(POC)
    cid = r.design.placements[1].component_id
    cat[cid].source_file = "library/heritage/some_rack.skp"
    with pytest.raises(ConfidentialDataBlocked):
        generate(cat, r.design)
    with pytest.raises(NotImplementedError):
        generate(cat, r.design, backend="desktop")
