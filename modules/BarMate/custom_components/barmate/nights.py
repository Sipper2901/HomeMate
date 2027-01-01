"""Aftenens regnskab: hvad der blev drukket, mens baren var åben, og hvad det kostede.

Ren data uden Home Assistant. En aften begynder, når baren åbnes, og slutter, når den lukkes."""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Any

MAX_NIGHTS = 60
MAX_NAMES = 100
AGAIN = timedelta(hours=3)  # åbnes baren igen så hurtigt, er det den samme aften


def _at(value: Any) -> str:
    when = datetime.fromisoformat(value)
    if when.tzinfo is None:
        raise ValueError("naive")
    return when.isoformat()


def _sum(value: Any, top: float) -> float:
    number = float(value)
    if not math.isfinite(number) or not 0 <= number <= top:
        raise ValueError("number")
    return round(number, 2)


def _name(value: Any) -> str:
    return " ".join(str(value or "").split())[:30].strip()


def clean(row: dict[str, Any]) -> dict[str, Any]:
    """En aften, der er gemt."""
    who = [
        {"name": name, "n": int(_sum(w["n"], 100_000)), "worth": _sum(w["worth"], 1e9)}
        for w in row["who"][:MAX_NAMES]
        if (name := _name(w["name"]))
    ]
    drinks = {str(k)[:40]: int(_sum(n, 100_000)) for k, n in row["drinks"].items()}
    # Aftener fra før 0.19 ved ikke, hvad der blev hældt op af de enkelte flasker
    poured = {str(k)[:40]: _sum(n, 1e6) for k, n in (row.get("poured") or {}).items()}
    return {
        "id": str(row["id"])[:40],
        "from": _at(row["from"]),
        "to": _at(row["to"]) if row["to"] else "",
        "drinks": {k: n for k, n in drinks.items() if n},
        "worth": _sum(row["worth"], 1e9),
        "poured": {k: n for k, n in poured.items() if n},
        "who": who,
        "people": int(_sum(row["people"], 999)),
        "extra": _sum(row["extra"], 1e6),
    }


class Nights:
    data: dict[str, Any]

    def _night(self, key: Any) -> dict[str, Any] | None:
        return next((n for n in self.data["nights"] if n["id"] == key), None)

    def night(self) -> dict[str, Any] | None:
        """Den, der er i gang."""
        return next((n for n in reversed(self.data["nights"]) if not n["to"]), None)

    def sync_night(self, is_open: bool, now: datetime, key: str) -> None:
        """Er baren åben, er der én aften i gang. Er den lukket, er der ingen."""
        nights, current = self.data["nights"], self.night() if is_open else None
        for row in nights:
            if not row["to"] and row is not current:
                row["to"] = now.isoformat()
        if is_open and current is None:
            last = nights[-1] if nights else None
            if last and now - AGAIN <= datetime.fromisoformat(last["to"]) <= now:
                last["to"] = ""
            else:
                head = {"id": key, "from": now.isoformat(), "to": "", "drinks": {}, "worth": 0.0}
                nights.append({**head, "poured": {}, "who": [], "people": 0, "extra": 0.0})
        # En aften, hvor der ikke skete noget, er ikke noget at huske
        self.data["nights"] = [
            n for n in nights if not n["to"] or n["drinks"] or n["worth"] or n["extra"]
        ][-MAX_NIGHTS:]

    def count_night(self, row: dict[str, Any], sign: int) -> None:
        """Læg en linje fra loggen til aftenen, eller træk den fra igen."""
        if (night := self._night(row.get("night"))) is None:
            return
        drinks = night["drinks"]
        count = drinks.get(row["recipe"], 0) + row["servings"] * sign
        if count > 0:
            drinks[row["recipe"]] = count
        else:
            drinks.pop(row["recipe"], None)
        night["worth"] = max(0.0, round(night["worth"] + row["worth"] * sign, 2))
        poured = night["poured"]
        for use in row["used"]:
            amount = round(poured.pop(use["id"], 0) + use["amt"] * sign, 2)
            if amount > 0:
                poured[use["id"]] = amount

    def give(self, row: dict[str, Any], names: list[str], sign: int = 1) -> None:
        """Hvem der fik drinken. Hver får sin del af, hvad den kostede."""
        names = [name for n in names if (name := _name(n))][:MAX_NAMES]
        night = self._night(row.get("night"))
        if night is None or not names:
            return
        row["names"] = names
        part = row["worth"] / max(row["servings"], len(names)) * sign
        for name in names:
            known = name.casefold()
            one = next((w for w in night["who"] if w["name"].casefold() == known), None)
            if one is None:
                if sign < 0 or len(night["who"]) >= MAX_NAMES:
                    continue
                one = {"name": name, "n": 0, "worth": 0.0}
                night["who"].append(one)
            one["n"] = max(0, one["n"] + sign)
            one["worth"] = max(0.0, round(one["worth"] + part, 2))
        night["who"] = [w for w in night["who"] if w["n"]]

    def split(self, key: Any, people: Any = None, extra: Any = None) -> None:
        """Hvor mange der deler, og hvad der ellers er købt. None ændrer ikke noget."""
        if (night := self._night(key)) is None:
            raise KeyError("night")
        new = {
            "people": night["people"] if people is None else int(_sum(people, 999)),
            "extra": night["extra"] if extra is None else _sum(extra, 1e6),
        }
        night.update(new)
