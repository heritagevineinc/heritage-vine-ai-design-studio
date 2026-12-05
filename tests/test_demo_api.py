import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "demo"))
import api  # noqa: E402

FORM = dict(width="12'", depth="10'", height="9'", walls=dict(back=1, left=1, right=1, front=1),
            doors=[dict(wall="front", offset="54", width="36", swing="in", hinge="")],
            feature="back", material="walnut", objective="balanced", below="bulk", corners={}, leg="")


def setup_module():
    api.init((ROOT / "catalog" / "placeholder_catalog.json").read_text())


def test_run_returns_design():
    r = json.loads(api.run(json.dumps(FORM)))
    assert r["ok"] and r["bottles"] > 0 and r["plan"].startswith("<svg")
    assert set(r["styles"]) == {"max_capacity", "balanced", "statement_feature", "budget_conscious"}


def test_bad_input_is_a_message_not_a_crash():
    r = json.loads(api.run(json.dumps({**FORM, "width": "banana"})))
    assert not r["ok"] and r["error"]
    r = json.loads(api.run(json.dumps({**FORM, "corners": {"back_left": "curved"}})))
    assert not r["ok"] and "curved corner size" in r["error"]


def test_build_bundles_placeholder_only(tmp_path):
    sys.path.insert(0, str(ROOT / "demo"))
    import build
    html = build.build(tmp_path).read_text()
    assert "__BUNDLE__" not in html and "loadPyodide" in html
