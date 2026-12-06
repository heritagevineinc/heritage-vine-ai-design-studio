"""Assemble the browser demo: template + engine source + PLACEHOLDER catalog -> out/demo/index.html.

The page runs the same hvds engine as the tests (via Pyodide), so there is no second copy of
the layout logic. Only the placeholder catalog is bundled; never point this at real library data.
"""
import base64, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MODULES = ["__init__", "units", "catalog", "layout", "validate", "room", "reports", "sketchup_codegen"]
CATALOG = ROOT / "catalog" / "placeholder_catalog.json"


def build(out: pathlib.Path) -> pathlib.Path:
    sys.path.insert(0, str(ROOT / "src"))
    from hvds.catalog import Catalog
    cat = Catalog.load(CATALOG)
    bad = [c.id for c in cat.by_id.values() if c.source_file or not c.is_placeholder]
    if bad:
        sys.exit(f"Refusing to bundle non-placeholder components: {bad}")
    files = {f"hvds/{m}.py": (ROOT / "src" / "hvds" / f"{m}.py").read_text() for m in MODULES}
    files["api.py"] = (ROOT / "demo" / "api.py").read_text()
    files["catalog.json"] = CATALOG.read_text()
    blob = base64.b64encode(json.dumps(files).encode()).decode()
    presets = json.loads((ROOT / "demo" / "presets.json").read_text())
    # Pre-compute each preset with the same engine so the page shows a design before Python loads.
    sys.path.insert(0, str(ROOT / "demo"))
    import api
    api.init(files["catalog.json"])
    baked = {}
    for k, form in presets.items():
        r = json.loads(api.run(json.dumps(form)))
        if not r["ok"]:
            sys.exit(f"Preset {k!r} does not solve: {r['error']}")
        r["code"] = api.sketchup_code(json.dumps(form))
        baked[k] = r
    safe = lambda o: json.dumps(o).replace("</", "<\\/")   # keep "</script>" out of the inline script
    html = ((ROOT / "demo" / "template.html").read_text().replace("__BUNDLE__", blob)
            .replace("__PRESETS__", safe(presets)).replace("__BAKED__", safe(baked)))
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html)
    return out / "index.html"


if __name__ == "__main__":
    out = ROOT / "out" / "demo"
    print(build(out))
