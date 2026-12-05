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
    html = (ROOT / "demo" / "template.html").read_text().replace("__BUNDLE__", blob)
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(html)
    return out / "index.html"


if __name__ == "__main__":
    print(build(ROOT / "out" / "demo"))
