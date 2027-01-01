"""Det, der bliver skrevet i felterne, læst og tjekket. Bruges af alle dele af servicebogen."""

from __future__ import annotations

import calendar
import math
import re
import uuid
from datetime import date, timedelta
from typing import Any

THING_ID = re.compile(r"^[0-9a-f]{12}$")
PHONE = re.compile(r"^\+?[\d ()./-]{3,30}$")


class BookError(ValueError):
    """Noget er ikke skrevet rigtigt. Teksten er en nøgle, skærmen oversætter."""


def new_id() -> str:
    return uuid.uuid4().hex[:12]


def add(start: date, n: int, unit: str) -> date:
    """Dagen n enheder senere. 31. januar plus en måned er den sidste dag i februar."""
    if unit in ("days", "weeks"):
        return start + timedelta(days=n * (7 if unit == "weeks" else 1))
    months = start.month - 1 + n * (12 if unit == "years" else 1)
    year, month = start.year + months // 12, months % 12 + 1
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


def text(value: Any, size: int = 80, need: bool = False) -> str:
    words = " ".join(str(value or "").split())[:size].strip()
    if need and not words:
        raise BookError("name")
    return words


def day(value: Any) -> str | None:
    if value in (None, ""):
        return None
    try:
        found = date.fromisoformat(str(value))
    except ValueError as err:
        raise BookError("date") from err
    if not 1950 <= found.year <= 2200:
        raise BookError("date")
    return found.isoformat()


DOTS = re.compile(r"[1-9]\d{0,2}(?:\.\d{3})+(?:,\d+)?")
COMMAS = re.compile(r"[1-9]\d{0,2}(?:,\d{3})+(?:\.\d+)?")


def plain(value: Any) -> Any:
    """Beløb, som folk skriver dem: "1.500", "1.250,50", "1,500" og "1,250.50" med tusinder."""
    if not isinstance(value, str):
        return value
    found = "".join(value.split())
    if COMMAS.fullmatch(found):
        return found.replace(",", "")
    return found.replace(".", "") if DOTS.fullmatch(found) else found


def number(value: Any, top: float, low: float = 0) -> float | None:
    if value in (None, ""):
        return None
    try:
        found = float(str(value).replace(",", "."))
    except ValueError as err:
        raise BookError("number") from err
    if not math.isfinite(found) or not low <= found <= top:
        raise BookError("number")
    return round(found, 2)


def phone(value: Any) -> str:
    """Et nummer, man kan ringe til, eller intet."""
    found = text(value, 40)
    if found and (not PHONE.match(found) or sum(c.isdigit() for c in found) < 3):
        raise BookError("phone")
    return found
