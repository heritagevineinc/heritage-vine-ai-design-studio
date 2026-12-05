import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import pytest
from hvds.catalog import Catalog

@pytest.fixture
def cat():
    return Catalog.load(ROOT / "catalog" / "placeholder_catalog.json")
