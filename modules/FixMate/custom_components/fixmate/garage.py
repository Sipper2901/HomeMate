"""Bilen med syn, kilometer og tankninger, og malingen på væggene."""

from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import date
from typing import Any

from .fields import THING_ID, BookError, add, day, new_id, number, plain, text

MAX_CARS = 20
MAX_FUELS = 2000
MAX_PAINTS = 300
CHECK_NOTICE = (7, 30)  # dage før synet
FAR = 5_000_000  # så langt kan en bil højst have kørt
TOP = 10_000_000
TYRES = ("summer", "winter")
SOUTH = ("AU", "NZ", "ZA", "AR", "CL")  # her er det vinter, når det er sommer hos os
FUELS = ("petrol", "diesel", "electric", "other")
COLOR = re.compile(r"^#[0-9a-f]{6}$")


def tyres_due(on: str, today: date, south: bool = False) -> bool:
    """Er det tid til de andre hjul? Vinterhjul fra 15. oktober, sommerhjul fra 1. april.

    Er vinteren næsten ovre, kan det ikke betale sig at skifte til vinterhjul."""
    month = (today.month + 5) % 12 + 1 if south else today.month
    if on == "winter":
        return 4 <= month <= 9
    return on == "summer" and (month in (11, 12, 1, 2) or (month == 10 and today.day >= 15))


def _tread(raw: Any) -> dict[str, float | None]:
    raw = raw if isinstance(raw, Mapping) else {}
    return {k: number(raw.get(k), 20) for k in TYRES}


def _fuel(raw: Mapping[str, Any]) -> dict[str, Any]:
    when, km = day(raw.get("day")), number(plain(raw.get("km")), FAR)
    if when is None:
        raise BookError("date")
    if km is None:
        raise BookError("km")
    amount, cost = number(raw.get("amount"), 10_000), number(plain(raw.get("cost")), TOP)
    return {"id": new_id(), "day": when, "km": km, "amount": amount, "cost": cost}


def _in_order(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Kilometertælleren kan kun gå fremad."""
    rows = sorted(rows, key=lambda r: (r["day"], r["km"]))
    if any(a["km"] > b["km"] for a, b in zip(rows, rows[1:], strict=False)):
        raise BookError("km")
    return rows


class Garage:
    """Den del af bogen, der ved noget om bilen og malingen."""

    cars: dict[str, dict[str, Any]]
    paints: dict[str, dict[str, Any]]
    things: dict[str, dict[str, Any]]
    tasks: dict[str, dict[str, Any]]
    home: str

    def load_garage(self, data: Mapping[str, Any]) -> None:
        # {id: {name, plate, fuel, thing: tingen, der har service og pris, check: næste syn,
        #       every: måneder mellem to syn, note, told: 30, 7 eller None,
        #       tyres: hjulene på bilen nu, "" = skal ikke skiftes, store: hvor de andre ligger,
        #       tread: {summer, winter: mm mønster}, swapped: dagen, de blev skiftet,
        #       tyre_told: er der sagt til om det næste skifte?,
        #       fuels: [{id, day, km, amount: liter eller kWh, cost}]}}
        self.cars = data.get("cars") or {}
        for row in self.cars.values():  # biler fra før, hjulene kom med
            for name, value in (("tyres", ""), ("store", ""), ("swapped", None)):
                row.setdefault(name, value)
            row.setdefault("tread", _tread(None))
            row.setdefault("tyre_told", False)
        # {id: {room, name, code, gloss, brand, shop, color, day, left, note}}
        self.paints = data.get("paints") or {}

    # --- bilen -----------------------------------------------------------------------------

    def save_car(self, raw: Mapping[str, Any]) -> str:
        key = str(raw.get("id") or "")
        old = self.car(key) if key else {}
        if not key and len(self.cars) >= MAX_CARS:
            raise BookError("full")
        tyres = raw["tyres"] if raw.get("tyres") in TYRES else ""
        same = bool(old) and old["tyres"] == tyres
        check, thing = day(raw.get("check")), str(raw.get("thing") or "")
        self.cars[key := key or new_id()] = {
            "name": text(raw.get("name"), need=True),
            "plate": text(raw.get("plate"), 12).upper(),
            "fuel": raw["fuel"] if raw.get("fuel") in FUELS else "petrol",
            "thing": thing if thing in self.things else "",
            "check": check,
            "every": int(number(raw.get("every"), 120, 1) or 24),
            "note": text(raw.get("note"), 300),
            "told": old["told"] if old and old["check"] == check else None,
            "fuels": old.get("fuels", []),
            "tyres": tyres,
            "store": text(raw.get("store")),
            "tread": _tread(raw["tread"]) if "tread" in raw else old.get("tread", _tread(None)),
            "swapped": old["swapped"] if same else None,
            "tyre_told": old["tyre_told"] if same else False,
        }
        return key

    def car(self, key: Any) -> dict[str, Any]:
        if not isinstance(key, str) or key not in self.cars:
            raise BookError("gone")
        return self.cars[key]

    def remove_car(self, key: Any) -> None:
        self.car(key)
        del self.cars[key]

    def checked(self, key: Any, today: date) -> None:
        """Bilen er synet i dag."""
        row = self.car(key)
        row["check"] = add(today, row["every"], "months").isoformat()
        row["told"] = None

    def swap(self, key: Any, raw: Mapping[str, Any], today: date) -> None:
        """De andre hjul er sat på i dag. Mønsteret gælder dem, der lige er taget af."""
        row = self.car(key)
        if not (off := row["tyres"]):
            raise BookError("gone")
        store, tread = text(raw.get("store")) or row["store"], number(raw.get("tread"), 20)
        if tread is not None:
            row["tread"] = {**row["tread"], off: tread}
        row["tyres"] = TYRES[off == "summer"]
        row.update(store=store, swapped=today.isoformat(), tyre_told=False)

    def south(self) -> bool:
        return self.home in SOUTH

    def tyres(self, today: date) -> list[str]:
        """Biler, der skal have de andre hjul på nu."""
        rows = [k for k, r in self.cars.items() if tyres_due(r["tyres"], today, self.south())]
        return sorted(rows, key=lambda k: self.cars[k]["name"])

    def tyre_news(self, today: date) -> list[str]:
        """Skiftet bliver sagt én gang, og igen til næste sæson."""
        due = self.tyres(today)
        found = [k for k in due if not self.cars[k]["tyre_told"]]
        for key, row in self.cars.items():
            row["tyre_told"] = key in due
        return found

    def add_fuel(self, key: Any, raw: Mapping[str, Any], today: date) -> str:
        """Tanket eller ladet, eller bare et kig på kilometertælleren."""
        row, fuel = self.car(key), _fuel(raw)
        if fuel["day"] > today.isoformat():
            raise BookError("date")
        if len(row["fuels"]) >= MAX_FUELS:
            raise BookError("full")
        row["fuels"] = _in_order([*row["fuels"], fuel])
        return fuel["id"]

    def remove_fuel(self, key: Any, fuel: Any) -> None:
        row = self.car(key)
        left = [f for f in row["fuels"] if f["id"] != fuel]
        if len(left) == len(row["fuels"]):
            raise BookError("gone")
        row["fuels"] = left

    def drive(self, key: str) -> dict[str, float | None]:
        """Hvor langt den har kørt, og hvad en kilometer koster.

        Den første tankning er kun begyndelsen. Tankes der op hver gang, er det, der bliver
        fyldt på senere, netop det, der er kørt op siden."""
        row = self.cars[key]
        rows = row["fuels"]
        out: dict[str, float | None] = {
            "km": rows[-1]["km"] if rows else None, "driven": None, "per_km": None, "per_100": None,
        }  # fmt: skip
        if len(rows) < 2 or not (driven := rows[-1]["km"] - rows[0]["km"]):
            return out
        cost = sum(r["cost"] or 0 for r in rows[1:])
        first, last = rows[0]["day"], rows[-1]["day"]
        service = sum(
            h["cost"] or 0
            for t in self.tasks.values()
            if row["thing"] and t["thing"] == row["thing"]
            for h in t["history"]
            if first < h["day"] <= last
        )
        amount = sum(r["amount"] or 0 for r in rows[1:])
        out["driven"] = round(driven, 1)
        out["per_km"] = round((cost + service) / driven, 2) if cost + service else None
        out["per_100"] = round(amount / driven * 100, 1) if amount else None
        return out

    def checks(self, today: date, within: int = max(CHECK_NOTICE)) -> list[str]:
        """Biler, der snart skal synes, eller hvor dagen er gået. Den første først."""
        rows = {
            k: r["check"]
            for k, r in self.cars.items()
            if r["check"] and (date.fromisoformat(r["check"]) - today).days <= within
        }
        return sorted(rows, key=lambda k: (rows[k], self.cars[k]["name"]))

    def car_news(self, today: date) -> list[str]:
        """Synet skal siges 30 og 7 dage før. Det bliver husket som sagt."""
        found = []
        for key in self.checks(today):
            row = self.cars[key]
            left = (date.fromisoformat(row["check"]) - today).days
            step = next(n for n in CHECK_NOTICE if left <= n)
            if row["told"] is None or row["told"] > step:
                row["told"] = step
                found.append(key)
        return found

    # --- maling ----------------------------------------------------------------------------

    def save_paint(self, raw: Mapping[str, Any]) -> str:
        key = str(raw.get("id") or "")
        if key:
            self.paint(key)
        elif len(self.paints) >= MAX_PAINTS:
            raise BookError("full")
        color = str(raw.get("color") or "").casefold()
        self.paints[key or (key := new_id())] = {
            "room": text(raw.get("room"), need=True),
            **{k: text(raw.get(k)) for k in ("name", "code", "gloss", "brand", "shop")},
            "color": color if COLOR.match(color) else "",
            "day": day(raw.get("day")),
            "left": number(raw.get("left"), 10_000),
            "note": text(raw.get("note"), 300),
        }
        return key

    def paint(self, key: Any) -> dict[str, Any]:
        if not isinstance(key, str) or key not in self.paints:
            raise BookError("gone")
        return self.paints[key]

    def remove_paint(self, key: Any) -> None:
        self.paint(key)
        del self.paints[key]

    # --- skærm og backup -------------------------------------------------------------------

    def public_garage(self, today: date) -> dict[str, Any]:
        cars = []
        for key, row in self.cars.items():
            left = (date.fromisoformat(row["check"]) - today).days if row["check"] else None
            shown = {k: v for k, v in row.items() if k not in ("told", "tyre_told")}
            swap = tyres_due(row["tyres"], today, self.south())
            cars.append({**shown, "id": key, "days": left, "swap": swap, **self.drive(key)})
        paints = [{**p, "id": k} for k, p in self.paints.items()]
        return {
            "cars": sorted(cars, key=lambda c: c["name"].casefold()),
            "paints": sorted(paints, key=lambda p: (p["room"].casefold(), p["name"].casefold())),
        }

    def restore_garage(self, raw: Garage) -> None:
        """Alt fra filen bliver tjekket, som var det skrevet ind. Tingene skal være hentet først."""
        if len(raw.cars) > MAX_CARS or len(raw.paints) > MAX_PAINTS:
            raise BookError("backup")
        if not all(THING_ID.match(k) for k in (*raw.cars, *raw.paints)):
            raise BookError("backup")
        for key, row in raw.cars.items():
            new = self.cars.pop(self.save_car({**row, "id": ""}))
            if len(row["fuels"]) > MAX_FUELS:
                raise BookError("backup")
            if not all(THING_ID.match(f["id"]) for f in row["fuels"]):
                raise BookError("backup")
            fuels = _in_order([{**_fuel(f), "id": f["id"]} for f in row["fuels"]])
            told = row["told"] if row["told"] in CHECK_NOTICE else None
            seen = {"swapped": day(row.get("swapped")), "tyre_told": bool(row.get("tyre_told"))}
            self.cars[key] = {**new, **seen, "told": told, "fuels": fuels}
        for key, row in raw.paints.items():
            self.paints[key] = self.paints.pop(self.save_paint({**row, "id": ""}))

    def new_garage(self, other: Garage) -> tuple[dict[str, Any], dict[str, Any]]:
        """Dem, der ikke er her i forvejen. Er der ikke plads, må intet blive hentet."""
        cars = {k: r for k, r in other.cars.items() if k not in self.cars}
        paints = {k: r for k, r in other.paints.items() if k not in self.paints}
        if len(self.cars) + len(cars) > MAX_CARS or len(self.paints) + len(paints) > MAX_PAINTS:
            raise BookError("full")
        return cars, paints


def paint_text(paint: Mapping[str, str]) -> str:
    """Til indkøbslisten: "Maling: Flügger Dekso 5, S 0502-Y, glans 5"."""
    return ", ".join(paint[k] for k in ("brand", "name", "code", "gloss") if paint[k])
