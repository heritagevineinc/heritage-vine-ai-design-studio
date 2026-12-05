import pytest
from hvds.units import parse_length, fmt_in, UnitError

@pytest.mark.parametrize("s,exp", [
    ("120", 120), ('120"', 120), ("10'", 120), ("10'-6\"", 126), ("10' 6 1/2\"", 126.5),
    ("10ft 6in", 126), ("9 feet", 108), ('3/4"', 0.75), ("10-3/4", 10.75), ("2438.4mm", 96),
    ("243.84cm", 96), (132, 132), ("11'", 132),
])
def test_parse(s, exp):
    assert parse_length(s) == pytest.approx(exp)

@pytest.mark.parametrize("bad", ["", "abc", "10'-x", "-5"])
def test_parse_bad(bad):
    with pytest.raises(UnitError):
        parse_length(bad)

def test_fmt():
    assert fmt_in(126.5) == "10'-6 1/2\""
    assert fmt_in(0.75) == '3/4"'
    assert fmt_in(120) == "10'-0\""
    assert fmt_in(3.0625) == '3 1/16"'
