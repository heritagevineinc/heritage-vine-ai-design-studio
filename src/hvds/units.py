"""Unit parsing and formatting.

Internal unit: inches (float). User-facing default: feet and inches with
fractional inches to the nearest 1/16".
"""
from __future__ import annotations

import re
from fractions import Fraction

EPS = 1e-6

_MM_PER_IN = 25.4


class UnitError(ValueError):
    pass


def _num(token: str) -> Fraction:
    """Parse '10', '10.5', '3/4', '10 3/4', '10-3/4' into a Fraction."""
    token = token.strip()
    m = re.fullmatch(r"(\d+(?:\.\d+)?)?(?:[\s-]+)?(?:(\d+)/(\d+))?", token)
    if not m or (m.group(1) is None and m.group(2) is None):
        raise UnitError(f"Not a number: {token!r}")
    whole = Fraction(m.group(1)) if m.group(1) else Fraction(0)
    frac = Fraction(int(m.group(2)), int(m.group(3))) if m.group(2) else Fraction(0)
    if m.group(3) and int(m.group(3)) == 0:
        raise UnitError("Zero denominator")
    return whole + frac


def parse_length(text: str | float | int) -> float:
    """Parse a user length into inches.

    Bare numbers are inches. Accepts: 120, 120", 10', 10'-6", 10' 6 1/2",
    10ft 6in, 9 feet, 3/4", 2438mm, 243.8cm, 2.4m.
    """
    if isinstance(text, (int, float)):
        if text < 0:
            raise UnitError("Negative length")
        return float(text)
    s = text.strip().lower().replace("’", "'").replace("”", '"').replace("''", '"')
    if not s:
        raise UnitError("Empty length")
    if s.startswith("-"):
        raise UnitError("Negative length")
    for suffix, factor in (("mm", 1 / _MM_PER_IN), ("cm", 10 / _MM_PER_IN), ("m", 1000 / _MM_PER_IN)):
        m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*" + suffix, s)
        if m:
            return float(Fraction(m.group(1)) * Fraction(factor).limit_denominator(10**9))
    s = re.sub(r"\s*(feet|foot|ft)\b\.?", "'", s)
    s = re.sub(r"\s*(inches|inch|in)\b\.?", '"', s)
    m = re.fullmatch(r"(?:([\d./\s-]+?)\s*')?\s*-?\s*(?:([\d./\s-]+?)\s*\"?)?", s)
    if not m or (m.group(1) is None and m.group(2) is None):
        raise UnitError(f"Cannot parse length: {text!r}")
    feet = _num(m.group(1)) if m.group(1) else Fraction(0)
    inches = _num(m.group(2)) if m.group(2) and m.group(2).strip() else Fraction(0)
    total = feet * 12 + inches
    if total < 0:
        raise UnitError("Negative length")
    return float(total)


def fmt_in(inches: float, denom: int = 16) -> str:
    """Format inches as 10'-6 1/2" (or 6 1/2" when under a foot)."""
    sign = "-" if inches < -EPS else ""
    x = Fraction(abs(inches)).limit_denominator(10**6)
    x = Fraction(round(x * denom), denom)
    feet, rem = divmod(x, 12)
    whole = int(rem)
    frac = rem - whole
    in_str = str(whole)
    if frac:
        in_str = (f"{whole} " if whole else "") + f"{frac.numerator}/{frac.denominator}"
    if feet:
        return f'{sign}{int(feet)}\'-{in_str}"'
    return f'{sign}{in_str}"'


def fmt_both(inches: float) -> str:
    return f'{fmt_in(inches)} ({inches:g}")'
