"""Baren uden Home Assistant: flasker, opskrifter, ønsker og regnestykket bag "Kan laves nu".

frontend/logic.js regner på samme måde, og testene holder de to op mod hinanden.
"""

from __future__ import annotations

import copy
import json
import math
import re
import secrets
import unicodedata
from datetime import date
from pathlib import Path
from typing import Any

from .nights import MAX_NIGHTS, Nights
from .nights import clean as clean_night

MAX_ITEMS = 500
MOST = 100_000  # så meget kan der højst stå af én ting
MAX_CODES = 2000  # stregkoder, baren har lært
MAX_SHELVES = 20
MAX_LOG = 100
MAX_LIST = 200
MAX_PEOPLE = 60
MAX_INGREDIENTS = 30
ICE_KG = 0.2  # pr. drink, til glasset og shakeren
# Nemme at lave til mange, når der ikke er noget på hylden
PARTY_DRINKS = ("gin_tonic", "mojito", "virgin_mojito", "home_lemonade", "cranberry_fizz")
# Det, man kan skrive om en flaske: land eller egn, drue, det fra etiketten og ens egen note
FACTS = {"from": 60, "grape": 80, "about": 400, "note": 300}
MAX_CODE_PHOTOS = 200
BOTTLE = "bottle"  # i loggen: hældt op uden at være en drink
ALCOHOL = ("spirit", "liqueur", "wine")
NOT_REQUIRED = ("gar", "opt")
GLASSES = ("low", "high", "martini", "margarita", "wine", "flute", "shot", "mug")
METHODS = ("shake", "stir", "build", "hot", "layer")
ROLES = ("", "mud", "top", "gar", "opt", "float", "sink", "hot")
UNITS = ("", "leaf", "slice", "tsp", "dash", "stk", "pinch", "cl", "rim", "sprig")
COLOUR = re.compile(r"^#[0-9a-fA-F]{6}\Z")
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}\Z")
PHONE = re.compile(r"^mobile_app_[a-z0-9_]{1,80}\Z")
MONTH_DAY = re.compile(r"^(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])\Z")
SPLIT = re.compile(r",|\.\s|\n|\beller\b", re.IGNORECASE)
SIZE = re.compile(r"\d+(?:[.,]\d+)?(?:\s*-\s*\d+(?:[.,]\d+)?)?\s*(?:cl|l|liter)\b", re.I)
KEY = re.compile(r"^[A-Za-z0-9_-]{1,40}\Z")

SEASONS = (
    *("auto", "off", "winter", "spring", "summer", "autumn", "xmas", "newyear", "valentine"),
    *("carnival", "easter", "patrick", "midsummer", "halloween", "flag", "birthday"),
)
MAX_YEARS = 10
ENTITIES = {"todo": ("todo",), "scene": ("scene", "script"), "ai": ("ai_task",)}

DEFAULTS: dict[str, Any] = {
    "name": "BarMate",
    "keeper": "",
    "look": {},
    "language": "auto",
    "low": 25,
    "menumate": True,
    "pair": False,
    "voice": True,
    "season": "auto",
    "days": [],
    "phones": [],
    "low_tell": False,
    "low_shop": False,
    "guest_menu": [],
    "guest_max": 0,
    "guest_water": 2,  # foreslå et glas vand efter så mange med alkohol. 0: aldrig
    "todo": "",
    "scene": "",
    "ai": "",
    "exclude": [],
}


class BarError(ValueError):
    """Noget, brugeren har skrevet, kan ikke bruges."""


def load_catalog() -> dict[str, Any]:
    """Læs opskrifterne. Kaldes uden for Home Assistants tråd."""
    path = Path(__file__).parent / "frontend" / "catalog.json"
    return json.loads(path.read_text(encoding="utf-8"))


def norm(text: str) -> str:
    text = unicodedata.normalize("NFC", str(text or "").lower())
    return re.sub(r"\s+", " ", re.sub("[’´`]", "'", text)).strip()


def guess(catalog: dict[str, Any], name: str, *, whole: bool = False) -> str | None:
    """Det længste kendte ord, der står som et helt ord (eller starten af et) i navnet.

    Med whole tæller kun hele ord, så "sukkerærter" ikke bliver til sukker. Et ord for spiritus
    vinder over juice, som vinder over frugt, så "Rhubarb & Ginger Gin" er gin og ikke ingefær.
    Ordene i "win" slår alt ("Triple Sec sirup" er sirup), og dem i "maybe" er mærker, der laver
    flere slags, eller ord som "mango", der også står i et køkken. "*sirup" må stå sidst i et ord.
    """
    text = norm(name)
    best, size = None, 0
    for key, kind in catalog["kinds"].items():
        plain = 100 if kind["g"] in ALCOHOL else 0 if kind["g"] == "fresh" else 50
        words = [(w, plain) for w in kind["syn"]]
        words += [(w, 200) for w in kind.get("win", ())]
        words += [] if whole else [(w, 25) for w in kind.get("maybe", ())]
        for full, more in words:
            word = full.removeprefix("*")
            weight = len(word) + more
            if weight <= size:
                continue
            at = text.find(word)
            while at >= 0:
                before = text[at - 1] if at else " "
                after = text[at + len(word)] if at + len(word) < len(text) else " "
                start = word != full or not before.isalnum()
                if start and (not after.isalnum() or (len(word) >= 5 and not whole)):
                    best, size = key, weight
                    break
                at = text.find(word, at + 1)
    return best


def says(text: str, word: str) -> bool:
    """Står ordet i retten? "=ost" er kun hele ordet, "*bøf" også sidst i et ord, ellers starten."""
    mode, plain = (word[0], word[1:]) if word[0] in "=*" else ("", word)
    at = text.find(plain)
    while at >= 0:
        start = at == 0 or not text[at - 1].isalnum()
        end = at + len(plain)
        whole = end == len(text) or not text[end].isalnum()
        if mode == "*" or (start and (mode == "" or whole)):
            return True
        at = text.find(plain, at + 1)
    return False


# De kan bruges i stedet for hinanden, men den, der mangler mørk rom, leder ikke efter hvid
ON_THEIR_OWN = ("white_rum", "dark_rum", "bourbon", "scotch", "irish_whiskey", "southern_comfort")


def match_offers(
    catalog: dict[str, Any], wanted: list[str], rows: list[Any], most: int = 3
) -> dict[str, list[dict[str, Any]]]:
    """Find flasken i tilbud som "Baileys, Gordons gin eller Bacardi rom". Billigst først."""
    out: dict[str, list[dict[str, Any]]] = {kind: [] for kind in wanted}
    for row in rows:
        try:
            name, text = str(row["name"]), str(row.get("text") or "")
            offer = {
                "store": str(row["store"])[:60],
                "price": round(float(row["price"]), 2),
                "until": str(row.get("until") or "")[:10],
                "link": link if (link := str(row.get("link") or "")).startswith("https://") else "",
            }
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
        size = SIZE.search(text)
        # En lang salgstekst nævner alt muligt, så den bruges ikke til at finde varen
        parts = SPLIT.split(f"{name}, {text}" if len(text) <= 250 else name)
        seen = set()
        for part in parts:
            found = guess(catalog, part)
            for kind in out:
                # Krydret rom er også et tilbud til den, der mangler mørk rom
                near = catalog["kinds"].get(kind, {}).get("alt", ())
                fits = found == kind or (found in near and found not in ON_THEIR_OWN)
                if not fits or kind in seen:
                    continue
                seen.add(kind)
                label = " ".join(part.split())[:60]
                out[kind].append({**offer, "name": label, "size": size.group(0) if size else ""})
    for kind, found in out.items():
        found.sort(key=lambda o: (o["price"], o["store"]))
        stores: dict[str, dict[str, Any]] = {}
        for offer in found:
            stores.setdefault(offer["store"], offer)
        out[kind] = list(stores.values())[:most]
    return {kind: found for kind, found in out.items() if found}


def _text(value: Any, limit: int, what: str, *, required: bool = True) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()[:limit].strip()
    if required and not text:
        raise BarError(what)
    return text


def _number(value: Any, low: float, high: float, what: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float) or not low <= value <= high:
        raise BarError(what)
    return round(float(value), 2)


def _day(value: Any) -> str:
    """En dato som 2026-12-28."""
    if not isinstance(value, str) or not DAY.match(value):
        raise BarError("opened")
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError as err:
        raise BarError("opened") from err


def _key(value: Any, what: str) -> str:
    if not isinstance(value, str) or not KEY.match(value):
        raise BarError(what)
    return value


def clean_code(value: Any) -> str:
    """En stregkode med rigtigt kontrolciffer. En amerikansk på 12 tal får et nul foran."""
    code = value if isinstance(value, str) else ""
    if not re.match(r"^(\d{8}|\d{12,14})\Z", code, re.ASCII):
        raise BarError("code")
    total = sum(int(n) * (3 if i % 2 == 0 else 1) for i, n in enumerate(reversed(code[:-1])))
    if (total + int(code[-1])) % 10:
        raise BarError("code")
    return f"0{code}" if len(code) == 12 else code


def _round(value: float) -> float:
    """To decimaler, afrundet som i JavaScript, så skærmen og Home Assistant altid er enige."""
    return math.floor(value * 100 + 0.5) / 100


def new_id() -> str:
    return secrets.token_hex(5)


class Bar(Nights):
    """Alt, der gemmes, og de ændringer, man kan lave."""

    def __init__(self, catalog: dict[str, Any], data: dict[str, Any] | None = None) -> None:
        self.catalog = catalog
        self.kinds: dict[str, Any] = catalog["kinds"]
        self.data = self._clean(data or {})

    def _clean(self, data: dict[str, Any]) -> dict[str, Any]:
        """Tag kun det, der kan bruges, så en ødelagt fil aldrig lukker baren."""

        def keep(key: str, check: Any, limit: int) -> list[Any]:
            out = []
            rows = data.get(key)
            for row in rows if isinstance(rows, list) else []:
                try:
                    out.append(check(row))
                except (BarError, TypeError, KeyError, AttributeError, ValueError):
                    continue
            unique = {row["id"]: row for row in out}  # to med samme id ville følges ad
            return list(unique.values())[:limit]

        ratings = {}
        rows = data.get("ratings")
        for key, row in (rows if isinstance(rows, dict) else {}).items():
            try:
                ratings[_key(key, "recipe")] = self._rating(row)
            except (BarError, TypeError, AttributeError):
                continue
        try:
            settings = self._settings({**DEFAULTS, **(data.get("settings") or {})})
        except (BarError, TypeError):
            settings = self._settings(copy.deepcopy(DEFAULTS))
        log = data.get("log")
        clean = {
            "settings": settings,
            "items": keep("items", self._item, MAX_ITEMS),
            "recipes": keep("recipes", self._recipe, MAX_LIST),
            "ratings": ratings,
            "wishes": keep("wishes", self._wish, MAX_LIST),
            "log": keep("log", self._log, len(log))[-MAX_LOG:] if isinstance(log, list) else [],
            "people": keep("people", self._person, MAX_PEOPLE),
            "nights": keep("nights", clean_night, MAX_NIGHTS),
            "codes": {},
            "shelves": self._shelves(data.get("shelves")),
        }
        codes = data.get("codes")
        for code, row in list((codes if isinstance(codes, dict) else {}).items())[-MAX_CODES:]:
            try:
                clean["codes"][clean_code(code)] = self._thing(row)
            except (BarError, TypeError, AttributeError):
                continue
        clean["stats"] = self._stats(data.get("stats"), clean)
        return clean

    # ---- kontrol af det, der kommer ind ----

    def _thing(self, row: dict[str, Any]) -> dict[str, Any]:
        """Det, en stregkode altid betyder: varen, men ikke hvor meget der er."""
        item = self._item(row)
        known = ("name", "kind", "size", "abv", "price", "est", "photo", *FACTS, "year")
        return {k: item[k] for k in known if k in item}

    def by_code(self, code: str) -> dict[str, Any] | None:
        """En vare, nogen her i huset har gemt med koden, også selv om flasken er væk igen."""
        row = self.data["codes"].get(code)
        return {**row, "left": row["size"], "code": code} if row else None

    def _item(self, row: dict[str, Any]) -> dict[str, Any]:
        kind = row.get("kind")
        if kind not in self.kinds:
            raise BarError("kind")
        item = {
            "id": _key(row.get("id") or new_id(), "id"),
            "name": _text(row.get("name"), 80, "name"),
            "kind": kind,
            "size": _number(row.get("size", self.kinds[kind]["size"]), 1, 1000, "size"),
            "left": _number(row.get("left", 0), 0, MOST, "left"),
        }
        if row.get("price") is not None:
            item["price"] = _number(row["price"], 0, 1_000_000, "price")
        if row.get("abv") is not None:
            item["abv"] = _number(row["abv"], 0, 96, "abv")
        if row.get("photo"):
            item["photo"] = _key(row["photo"], "photo")
        for key, limit in FACTS.items():
            if text := _text(row.get(key), limit, key, required=False):
                item[key] = text
        if row.get("year"):
            item["year"] = int(_number(row["year"], 1800, 2100, "year"))
        if row.get("stars"):
            item["stars"] = int(_number(row["stars"], 1, 5, "stars"))
        if row.get("code"):
            item["code"] = clean_code(row["code"])
        if row.get("opened"):
            item["opened"] = _day(row["opened"])
        if row.get("keep") is True:
            item["keep"] = True  # må ikke røres: tæller med på hylden, men bruges aldrig
        if row.get("est") is True and "price" in item:
            item["est"] = True  # prisen er AI'ens skøn
        return item

    def _shelves(self, rows: Any) -> list[dict[str, Any]]:
        """Hylderne i den rækkefølge, de hænger, og det, nogen selv har stillet på dem.

        En ting, der ikke er nævnt, står på den hylde, dens slags hører til på.
        """
        out: dict[str, dict[str, Any]] = {}
        placed: set[str] = set()
        for row in rows if isinstance(rows, list) else []:
            key = row.get("id") if isinstance(row, dict) else None
            if not isinstance(key, str) or not KEY.match(key) or key in out:
                continue
            name = _text(row.get("name"), 30, "name", required=False)
            if key not in self.catalog["shelves"] and not name:
                continue
            items = row.get("items")
            texts = [i for i in items if isinstance(i, str)] if isinstance(items, list) else []
            ids = [i for i in dict.fromkeys(texts) if 0 < len(i) <= 120 and i not in placed]
            ids = ids[: MAX_ITEMS * 2]
            placed.update(ids)
            out[key] = {"id": key, "items": ids, **({"name": name} if name else {})}
            if len(out) >= MAX_SHELVES:
                break
        for key in self.catalog["shelves"]:
            out.setdefault(key, {"id": key, "items": []})
        return list(out.values())

    def save_shelves(self, rows: Any) -> None:
        """Gem hylderne. Flasker, der ikke findes mere, ryger ud. Køkkenets kan komme igen."""
        if not isinstance(rows, list):
            raise BarError("shelf")
        shelves = self._shelves(rows)
        known = {item["id"] for item in self.data["items"]}
        for shelf in shelves:
            shelf["items"] = [i for i in shelf["items"] if i in known or i.startswith("mm-")]
        self.data["shelves"] = shelves

    def _recipe(self, row: dict[str, Any]) -> dict[str, Any]:
        lines = row.get("ing")
        if not isinstance(lines, list) or not 1 <= len(lines) <= MAX_INGREDIENTS:
            raise BarError("ingredients")
        ing: list[list[Any]] = []
        for line in lines:
            kind, amount, role, unit = (*line, "", "")[:4] if len(line) == 2 else (*line, "")[:4]
            if (
                (kind not in self.kinds and kind != "water")
                or role not in ROLES
                or unit not in UNITS
            ):
                raise BarError("ingredients")
            ing.append([kind, _number(amount, 0.01, 200, "amount"), role, unit])
        if all(line[0] in ("water", "ice") for line in ing):
            raise BarError("ingredients")
        # Regnes altid ud, for børn får kun drinks med det mærke
        strong = any(self.kinds[line[0]].get("abv") for line in ing if line[0] != "water")
        tags = [t for t in row.get("tags", []) if isinstance(t, str) and KEY.match(t)]
        tags = [t for t in dict.fromkeys(tags) if t != "zero"][:10]
        glass, how = row.get("glass", "low"), row.get("how", "build")
        colour = row.get("col", "#eebc62")
        if glass not in GLASSES or how not in METHODS or not COLOUR.match(str(colour)):
            raise BarError("recipe")
        return {
            "id": _key(row.get("id") or f"own-{new_id()}", "id"),
            "name": _text(row.get("name"), 60, "name"),
            "own": True,
            "glass": glass,
            "how": how,
            "col": colour,
            "tags": tags if strong else [*tags, "zero"],
            "ing": ing,
        }

    @staticmethod
    def _rating(row: dict[str, Any]) -> dict[str, Any]:
        out: dict[str, Any] = {"stars": int(_number(row.get("stars", 0), 0, 5, "stars"))}
        if row.get("photo"):
            out["photo"] = _key(row["photo"], "photo")
        if note := _text(row.get("note"), 300, "note", required=False):
            out["note"] = note
        return out

    @staticmethod
    def _wish(row: dict[str, Any]) -> dict[str, Any]:
        out = {
            "id": _key(row.get("id") or new_id(), "id"),
            "who": _text(row.get("who"), 30, "who", required=False),
            "text": _text(row.get("text"), 140, "text"),
        }
        if row.get("recipe"):
            out["recipe"] = _key(row["recipe"], "recipe")
        if row.get("order") is True:
            out["order"] = True  # bestilt af en gæst og ikke lavet endnu
            out["at"] = _text(row.get("at"), 40, "at", required=False)
        return out

    def _log(self, row: dict[str, Any]) -> dict[str, Any]:
        used = [
            {
                "id": str(use["id"]),
                "amt": _number(use["amt"], 0, 10_000, "amount"),
                **({"kind": str(use["kind"])[:40]} if use.get("kind") else {}),
                **({"opened": _day(use["opened"])} if use.get("opened") else {}),
            }
            for use in row.get("used", [])
        ]
        return {
            "worth": _number(row.get("worth", 0), 0, 1e12, "worth"),
            "id": _key(row.get("id") or new_id(), "id"),
            "recipe": _key(row["recipe"], "recipe"),
            "servings": int(_number(row.get("servings", 1), 1, 24, "servings")),
            "at": _text(row.get("at"), 40, "at", required=False),
            "used": used,
            **({"who": who} if (who := self._who(row.get("who"))) else {}),
            **({"night": str(row["night"])[:40]} if row.get("night") else {}),
            **({"names": [str(n)[:30] for n in row["names"][:100]]} if row.get("names") else {}),
        }

    @staticmethod
    def _who(rows: Any) -> dict[str, int]:
        """Hvem der fik drinken, og hvor mange, så det kan fortrydes."""
        return {
            _key(key, "who"): int(_number(n, 1, 10_000, "who"))
            for key, n in (rows if isinstance(rows, dict) else {}).items()
        }

    def _person(self, row: dict[str, Any]) -> dict[str, Any]:
        """En gæst med en smag. Kun dem, nogen selv har oprettet."""
        had = {}
        for key, drink in (row.get("had") or {}).items():
            had[_key(key, "recipe")] = {
                "n": int(_number(drink.get("n", 0), 0, 10_000, "n")),
                "stars": int(_number(drink.get("stars", 0), 0, 5, "stars")),
            }
        return {
            "id": _key(row.get("id") or new_id(), "id"),
            "name": _text(row.get("name"), 30, "name"),
            "likes": _text(row.get("likes"), 140, "likes", required=False),
            "had": had,
        }

    def _stats(self, saved: Any, data: dict[str, Any]) -> dict[str, Any]:
        """Tal for hvert år. En bar fra før tallene fandtes får dem regnet ud fra loggen."""
        out: dict[str, Any] = {}
        if not isinstance(saved, dict):
            kinds = {item["id"]: item for item in data["items"]}
            for row in data["log"]:
                for use in row["used"]:
                    if "kind" not in use and use["id"] in kinds:
                        use["kind"] = kinds[use["id"]]["kind"]
                self._count(out, row, 1)
            return out
        for year, row in saved.items():
            try:
                if not re.match(r"^\d{4}\Z", str(year)):
                    continue
                months = [int(_number(n, 0, 1_000_000, "stats")) for n in row["months"]]
                out[str(year)] = {
                    "drinks": {
                        _key(k, "stats"): int(_number(n, 1, 1_000_000, "stats"))
                        for k, n in row["drinks"].items()
                    },
                    "cl": {
                        k: _number(n, 0, 10_000_000, "stats")
                        for k, n in row["cl"].items()
                        if k in self.kinds
                    },
                    "worth": _number(row["worth"], 0, 1e15, "stats"),
                    "months": [*months, *[0] * 12][:12],
                }
            except (BarError, TypeError, KeyError, AttributeError, ValueError):
                continue
        return {year: out[year] for year in sorted(out)[-MAX_YEARS:]}

    def _count(self, stats: dict[str, Any], row: dict[str, Any], sign: int) -> None:
        """Læg en linje fra loggen til årets tal, eller træk den fra igen."""
        at = row["at"]
        if not DAY.match(at[:10]) or not 1 <= int(at[5:7]) <= 12:
            return
        year = stats.setdefault(at[:4], {"drinks": {}, "cl": {}, "worth": 0, "months": [0] * 12})
        if row["recipe"] != BOTTLE:
            servings = row["servings"] * sign
            count = year["drinks"].get(row["recipe"], 0) + servings
            if count > 0:
                year["drinks"][row["recipe"]] = count
            else:
                year["drinks"].pop(row["recipe"], None)
            month = int(at[5:7]) - 1
            year["months"][month] = max(0, year["months"][month] + servings)
        for use in row["used"]:
            kind = use.get("kind")
            if kind in self.kinds and self.kinds[kind]["u"] == "cl":
                cl = round(year["cl"].get(kind, 0) + use["amt"] * sign, 2)
                if cl > 0:
                    year["cl"][kind] = cl
                else:
                    year["cl"].pop(kind, None)
        year["worth"] = max(0, round(year["worth"] + row.get("worth", 0) * sign, 2))

    def _settings(self, row: dict[str, Any]) -> dict[str, Any]:
        language = row.get("language", "auto")
        if language not in ("auto", "da", "en"):
            raise BarError("language")
        for key, domains in ENTITIES.items():
            if (entity := row.get(key)) and str(entity).split(".")[0] not in domains:
                raise BarError(key)
        exclude = row.get("exclude", [])
        return {
            "name": _text(row.get("name"), 24, "name", required=False) or DEFAULTS["name"],
            "keeper": _text(row.get("keeper"), 14, "keeper", required=False),
            "look": self._look(row.get("look")),
            "language": language,
            "low": int(_number(row.get("low", 25), 5, 90, "low")),
            "menumate": bool(row.get("menumate", True)),
            "pair": bool(row.get("pair", False)),
            "voice": bool(row.get("voice", True)),
            "season": row.get("season") if row.get("season") in SEASONS else "auto",
            "days": self._days(row.get("days")),
            "phones": [p for p in row.get("phones") or [] if isinstance(p, str) and PHONE.match(p)][
                :10
            ],
            "low_tell": bool(row.get("low_tell", False)),
            "low_shop": bool(row.get("low_shop", False)),
            "guest_menu": self._keys(row.get("guest_menu")),
            "guest_max": int(_number(row.get("guest_max", 0), 0, 20, "guest_max")),
            "guest_water": int(_number(row.get("guest_water", 2), 0, 10, "guest_water")),
            "todo": _text(row.get("todo"), 255, "todo", required=False),
            "scene": _text(row.get("scene"), 255, "scene", required=False),
            "ai": _text(row.get("ai"), 255, "ai", required=False),
            "exclude": [e for e in exclude if isinstance(e, str)][:200]
            if isinstance(exclude, list)
            else [],
        }

    @staticmethod
    def _keys(rows: Any) -> list[str]:
        rows = rows if isinstance(rows, list) else []
        return list(dict.fromkeys(r for r in rows if isinstance(r, str) and KEY.match(r)))[:300]

    def _look(self, row: Any) -> dict[str, str]:
        """Bartenderens udseende. Det første valg i kataloget er den oprindelige."""
        row = row if isinstance(row, dict) else {}
        looks = self.catalog["looks"].items()
        return {key: row[key] if row.get(key) in known else known[0] for key, known in looks}

    @staticmethod
    def _days(rows: Any) -> list[dict[str, str]]:
        """Husets egne mærkedage: måned og dag, og hvad den hedder."""
        out = []
        for row in rows if isinstance(rows, list) else []:
            if isinstance(row, dict) and MONTH_DAY.match(str(row.get("day"))):
                name = _text(row.get("name"), 30, "name", required=False)
                out.append({"day": row["day"], "name": name})
        return out[:40]

    # ---- ændringer ----

    @staticmethod
    def _put(rows: list[dict[str, Any]], row: dict[str, Any], limit: int) -> None:
        for index, old in enumerate(rows):
            if old["id"] == row["id"]:
                rows[index] = row
                return
        if len(rows) >= limit:
            raise BarError("full")
        rows.append(row)

    def _pour(self, item: dict[str, Any], left: float, day: str) -> None:
        """Sæt mængden, og husk, hvornår den åbne flaske blev åbnet."""
        before, item["left"] = item["left"], round(min(max(0, left), MOST), 2)
        self._opened(item, before, day)

    def _use(self, item: dict[str, Any], taken: float, day: str) -> dict[str, Any]:
        """Hæld op, og giver linjen til loggen. Datoen huskes, så den også kan fortrydes."""
        use = {"id": item["id"], "amt": taken, "kind": item["kind"]}
        if "opened" in item:
            use["opened"] = item["opened"]
        self._pour(item, item["left"] - taken, day)
        return use

    def _opened(self, item: dict[str, Any], before: float, day: str) -> None:
        size, after = item["size"], item["left"]
        if self.kinds[item["kind"]]["u"] != "cl" or not round(after % size, 2):
            item.pop("opened", None)  # ingen flaske er åben
        elif (
            DAY.match(day)
            and after < before
            and (not round(before % size, 2) or math.ceil(after / size) < math.ceil(before / size))
        ):
            item["opened"] = day

    def save_items(self, items: list[dict[str, Any]], day: str = "") -> list[str]:
        """Gem flere ting på én gang. Er én af dem forkert, gemmes ingen."""
        rows, saved = list(self.data["items"]), []
        for raw in items:
            item = self._item(raw)
            old = next((i for i in rows if i["id"] == item["id"]), None)
            # Har nogen selv skrevet en ny dato, gælder den
            if old and day and item.get("opened") in (None, old.get("opened")):
                self._opened(item, old["left"], day)
            elif self.kinds[item["kind"]]["u"] != "cl" or not round(item["left"] % item["size"], 2):
                item.pop("opened", None)
            self._put(rows, item, MAX_ITEMS)
            saved.append(item["id"])
        self.data["items"] = rows
        codes = self.data["codes"]
        for item in rows:
            if item["id"] in saved and "code" in item:
                codes.pop(item["code"], None)  # den nyeste står sidst
                codes[item["code"]] = self._thing(item)
        for old in list(codes)[:-MAX_CODE_PHOTOS]:
            codes[old].pop("photo", None)
        for old in list(codes)[:-MAX_CODES]:
            del codes[old]
        return saved

    def remove(self, what: str, key: str) -> None:
        if what not in ("items", "recipes", "wishes", "people", "nights"):
            raise BarError("what")
        rows = [row for row in self.data[what] if row["id"] != key]
        if len(rows) == len(self.data[what]):
            raise BarError("not_found")
        self.data[what] = rows
        if what == "recipes":
            self.data["ratings"].pop(key, None)
            for person in self.data["people"]:
                person["had"].pop(key, None)

    def save_recipe(self, row: dict[str, Any]) -> str:
        recipe = self._recipe(row)
        if any(recipe["id"] == known["id"] for known in self.catalog["recipes"]):
            raise BarError("id")
        self._put(self.data["recipes"], recipe, MAX_LIST)
        return recipe["id"]

    def rate(self, recipe: str, row: dict[str, Any]) -> None:
        self.recipe(recipe)
        self.data["ratings"][recipe] = self._rating(row)

    def wish(self, row: dict[str, Any]) -> dict[str, Any]:
        wish = self._wish(row)
        self._put(self.data["wishes"], wish, MAX_LIST)
        return wish

    def orders(self) -> list[dict[str, Any]]:
        return [w for w in self.data["wishes"] if w.get("order")]

    def served(self, recipe: str, servings: int) -> list[str]:
        """Drinken er lavet, så de ældste bestillinger på den er klar."""
        rows = [w for w in self.orders() if w.get("recipe") == recipe][:servings]
        return self.serve([row["id"] for row in rows])

    def serve(self, ids: list[str]) -> list[str]:
        """Disse bestillinger er klar. Giver dem, der stadig ventede."""
        rows = [w for w in self.orders() if w["id"] in ids]
        for row in rows:
            self.data["wishes"].remove(row)
            person = next(
                (p for p in self.data["people"] if norm(p["name"]) == norm(row["who"])), None
            )
            # Drinken kan være slettet, siden den blev bestilt
            if person and any(r["id"] == row.get("recipe") for r in self.recipes):
                self.had(person["id"], row["recipe"])
        return [row["id"] for row in rows]

    # ---- gæsternes smag ----

    def save_person(self, row: dict[str, Any]) -> str:
        """Navn og smag. Det, personen har drukket, bliver stående."""
        old = next((p for p in self.data["people"] if p["id"] == row.get("id")), None)
        person = self._person({**row, "had": old["had"] if old else {}})
        self._put(self.data["people"], person, MAX_PEOPLE)
        return person["id"]

    def had(self, key: str, recipe: str, count: int = 1, stars: int | None = None) -> None:
        """Personen har fået en drink, eller har givet den stjerner."""
        person = next((p for p in self.data["people"] if p["id"] == key), None)
        if person is None:
            raise BarError("not_found")
        self.recipe(recipe)
        drink = person["had"].setdefault(recipe, {"n": 0, "stars": 0})
        drink["n"] += count
        if stars is not None:
            drink["stars"] = int(_number(stars, 0, 5, "stars"))
        if not drink["n"] and not drink["stars"]:
            del person["had"][recipe]

    def settings(self, row: dict[str, Any]) -> None:
        self.data["settings"] = self._settings({**self.data["settings"], **row})

    def restore(self, data: dict[str, Any]) -> None:
        """Hent en sikkerhedskopi. Den skal ligne en bar, ellers røres intet."""
        if not isinstance(data, dict) or not isinstance(data.get("items"), list):
            raise BarError("backup")
        # En kopieret tekst har ikke de lærte stregkoder med, så dem, der er her, bliver
        self.data = self._clean({"codes": self.data["codes"], **data})

    def add_missing(self, data: dict[str, Any]) -> int:
        """Tilføj det fra en sikkerhedskopi, som ikke er her. Alt eller intet."""
        if not isinstance(data, dict) or not isinstance(data.get("items"), list):
            raise BarError("backup")
        new = Bar(self.catalog, data).data
        result: dict[str, list[dict[str, Any]]] = {}
        renamed: dict[str, str] = {}
        added, moved = 0, {}
        for what, limit in (("items", MAX_ITEMS), ("recipes", MAX_LIST), ("wishes", MAX_LIST)):

            def same(row: dict[str, Any]) -> tuple[Any, ...]:
                """Det, der gør to ens for et menneske. Id'et kan være forskelligt."""
                return (
                    norm(row.get("name") or row.get("text")),
                    row.get("kind"),
                    row.get("size"),
                    norm(row.get("who", "")),
                )

            rows = self.data[what]
            known, ids = {same(row) for row in rows}, {row["id"] for row in rows}
            # En gammel bestilling skal ikke dukke op på barskærmen igen
            wanted = [r for r in new[what] if same(r) not in known and not r.get("order")]
            if len(rows) + len(wanted) > limit:
                raise BarError("full")
            for row in wanted:
                if row.get("recipe") in renamed:  # ønsker kommer efter drinks
                    row["recipe"] = renamed[row["recipe"]]
                old = row["id"]
                if old in ids:
                    row["id"] = f"own-{new_id()}" if what == "recipes" else new_id()
                    renamed[old] = row["id"]
                if what == "items":
                    moved[old] = row["id"]
            result[what] = [*rows, *wanted]
            added += len(wanted)
        known = {norm(person["name"]) for person in self.data["people"]}
        people = [person for person in new["people"] if norm(person["name"]) not in known]
        if len(self.data["people"]) + len(people) > MAX_PEOPLE:
            raise BarError("full")
        self.data.update(result)
        here = {night["id"] for night in self.data["nights"]}
        nights = [*self.data["nights"], *(n for n in new["nights"] if n["id"] not in here)]
        self.data["nights"] = sorted(nights, key=lambda n: n["from"])[-MAX_NIGHTS:]
        codes = {**new["codes"], **self.data["codes"]}
        self.data["codes"] = dict(list(codes.items())[-MAX_CODES:])
        self._merge_shelves(new["shelves"], moved)
        mine = {recipe["id"] for recipe in self.recipes}
        ids = {person["id"] for person in self.data["people"]}
        for person in people:
            if person["id"] in ids:
                person["id"] = new_id()
            had = {renamed.get(key, key): drink for key, drink in person["had"].items()}
            person["had"] = {key: drink for key, drink in had.items() if key in mine}
            self.data["people"].append(person)
        added += len(people)
        for old, rating in new["ratings"].items():
            key = renamed.get(old, old)
            if key in mine:
                self.data["ratings"].setdefault(key, rating)
        return added

    def _merge_shelves(self, rows: list[dict[str, Any]], moved: dict[str, str]) -> None:
        """De nye flasker kommer på den hylde, de stod på. Vores egne bliver stående."""
        mine = {shelf["id"]: shelf for shelf in self.data["shelves"]}
        for row in rows:
            if row["id"] not in mine and len(mine) >= MAX_SHELVES:
                continue
            shelf = mine.setdefault(row["id"], {**row, "items": []})
            shelf["items"] += [moved[i] for i in row["items"] if i in moved]
        self.data["shelves"] = list(mine.values())

    def clear(self) -> None:
        self.data = self._clean({"settings": self.data["settings"]})

    def made(self, recipe: str, servings: int, used: list[dict[str, Any]], when: str) -> list[Any]:
        """Træk det brugte fra. Giver det, der hører til MenuMates lager."""
        self.recipe(recipe)
        # Alt kontrolleres, før noget hældes op, så en fejl aldrig efterlader halve ændringer
        checked = [(str(row["id"]), _number(row["amt"], 0, 10_000, "amount")) for row in used]
        mine = {item["id"]: item for item in self.data["items"]}
        done, other, worth = [], [], 0.0
        for key, amount in checked:
            if (item := mine.get(key)) is not None:
                taken = round(min(amount, item["left"]), 2)
                done.append(self._use(item, taken, when[:10]))
                worth += taken / item["size"] * item.get("price", 0)
            elif key.startswith("mm-"):
                other.append({"id": key, "amt": amount})
        self._write(recipe, servings, when, done, worth)
        return other

    def _write(
        self, recipe: str, servings: int, when: str, used: list[dict[str, Any]], worth: float
    ) -> dict[str, Any]:
        """Skriv i loggen og i årets tal."""
        row = {
            "id": new_id(),
            "recipe": recipe,
            "servings": servings,
            "at": when,
            "used": used,
            "worth": round(worth, 2),
        }
        if night := self.night():
            row["night"] = night["id"]
            self.count_night(row, 1)
        self.data["log"] = [*self.data["log"], row][-MAX_LOG:]
        self._count(self.data["stats"], row, 1)
        return row

    def use_bottle(self, wanted: str, amount: float | None, when: str) -> dict[str, Any]:
        """Hæld op af en flaske uden at lave en drink. Uden mængde bruges resten af den åbne."""
        name = norm(wanted)
        rows = [i for i in self.data["items"] if i["id"] == wanted]
        rows = rows or [i for i in self.data["items"] if name and norm(i["name"]) == name]
        rows = [i for i in rows if self.kinds[i["kind"]]["u"] == "cl"]
        if not rows:
            raise BarError("bottle")
        if all(i.get("keep") for i in rows):
            raise BarError("locked")
        # Den, der er taget mest af, er den åbne
        item = min(
            (i for i in rows if i["left"] > 0 and not i.get("keep")),
            key=lambda i: (not round(i["left"] % i["size"], 2), i["left"] / i["size"], i["id"]),
            default=None,
        )
        if item is None:
            raise BarError("empty")
        # Den sidste sjat kan være mindre end det, man selv må skrive
        wanted_cl = (
            self.open_left(item) if amount is None else _number(amount, 0.1, 10_000, "amount")
        )
        taken = round(min(wanted_cl, item["left"]), 2)
        used = [self._use(item, taken, when[:10])]
        worth = taken / item["size"] * item.get("price", 0)
        log = self._write(BOTTLE, 1, when, used, worth)
        return {
            "id": item["id"],
            "name": item["name"],
            "used": taken,
            "left": item["left"],
            "log": log["id"],
        }

    def set_prices(self, prices: dict[str, float]) -> int:
        """Skriv skøn på flasker uden pris. En pris, nogen selv har skrevet, røres ikke."""
        found = 0
        for item in self.data["items"]:
            if "price" not in item and (price := prices.get(item["id"])):
                item["price"], item["est"] = price, True
                found += 1
        return found

    def undo(self, key: str | None = None) -> None:
        """Fortryd en drink, og hæld tilbage på flaskerne. Uden key er det den seneste."""
        rows = self.data["log"]
        row = next((r for r in reversed(rows) if key is None or r["id"] == key), None)
        if row is None:
            raise BarError("nothing")
        rows.remove(row)
        self._count(self.data["stats"], row, -1)
        self.count_night(row, -1)
        self.give(row, row.get("names") or [], -1)
        mine = {item["id"]: item for item in self.data["items"]}
        for use in row["used"]:
            if (item := mine.get(use["id"])) is not None:
                size, before = item["size"], item["left"]
                self._pour(item, before + use["amt"], "")
                # Den gamle flaske er åben igen, så dens dato gælder og ikke den nyes
                again = math.ceil(item["left"] / size) > math.ceil(before / size)
                if again and use.get("opened") and round(item["left"] % size, 2):
                    item["opened"] = use["opened"]
        for person in self.data["people"]:
            drink = person["had"].get(row["recipe"])
            if drink and (count := row.get("who", {}).get(person["id"])):
                drink["n"] = max(0, drink["n"] - count)
                if not drink["n"] and not drink["stars"]:
                    del person["had"][row["recipe"]]

    # ---- opslag ----

    @property
    def recipes(self) -> list[dict[str, Any]]:
        return [*self.catalog["recipes"], *self.data["recipes"]]

    def recipe(self, key: str) -> dict[str, Any]:
        for recipe in self.recipes:
            if recipe["id"] == key:
                return recipe
        raise BarError("recipe")

    def find_recipe(self, text: str) -> dict[str, Any]:
        """Find en drink på navn eller id."""
        wanted = norm(text)
        for recipe in self.recipes:
            names = {recipe["id"], norm(recipe["name"]), norm(recipe.get("en", ""))}
            if wanted and wanted in names:
                return recipe
        raise BarError("recipe")

    def _ways(self, kind: str) -> list[tuple[str, float]]:
        """Tingen selv, frugten den presses af, og til sidst det, der kan erstatte den."""

        def own(key: str) -> list[tuple[str, float]]:
            source = self.kinds[key].get("from")
            return [
                (key, 1.0),
                *([(source[0], 1 / source[1] if source[1] else 0.0)] if source else []),
            ]

        out = own(kind)
        for other in self.kinds[kind].get("alt", []):
            out += own(other)
        return out

    def _take(self, pool: list[dict[str, Any]], kind: str, need: float) -> list[Any] | None:
        if self.kinds[kind]["u"] == "-":
            found = next((i for i in pool if i["kind"] == kind and i["left"] > 0), None)
            return [{"id": found["id"], "amt": 0}] if found else None
        mine = sorted(
            (i for i in pool if i["kind"] == kind and i["left"] > 0.001),
            key=lambda i: (i["left"] / i["size"], i.get("price") or 0, i["id"]),
        )
        if _round(sum(i["left"] for i in mine)) + 0.001 < need:
            return None
        used = []
        for item in mine:
            amount = _round(min(need, item["left"]))
            if amount <= 0:
                break
            item["left"] = _round(item["left"] - amount)
            need = _round(need - amount)
            used.append({"id": item["id"], "amt": amount})
            if need <= 0.001:
                break
        return used

    def plan(
        self, recipe: dict[str, Any], servings: int = 1, extra: list[dict[str, Any]] | None = None
    ) -> dict[str, Any]:
        """Kan drinken laves, hvad mangler der, og hvad bliver brugt?"""
        pool = [
            dict(i)
            for i in [*self.data["items"], *(extra or [])]
            if i["left"] > 0 and not i.get("keep")
        ]
        missing: list[str] = []
        used: list[dict[str, Any]] = []
        for line in recipe["ing"]:
            kind, amount = line[0], line[1]
            if kind == "water":
                continue
            got = None
            for other, factor in self._ways(kind):
                got = self._take(pool, other, _round(amount * servings * factor))
                if got is not None:
                    break
            if got is not None:
                used += [u for u in got if u["amt"] > 0]
            elif (line[2] if len(line) > 2 else "") not in NOT_REQUIRED and kind not in missing:
                missing.append(kind)
        return {"ok": not missing, "missing": missing, "used": used}

    def party_drinks(
        self, adults: int, children: int, each: int, ready: list[dict[str, Any]], without: list[str]
    ) -> list[tuple[dict[str, Any], int]]:
        """To drinks til de voksne og én uden alkohol. Børnene får kun den uden.

        Det, der kan laves nu, og som I har givet flest stjerner, kommer først."""
        stars = self.data["ratings"]

        def wanted(recipe: dict[str, Any]) -> bool:
            tags = set(recipe["tags"])
            return recipe["id"] not in without and not tags & {"shot", "hot"}

        def ranked(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
            by = [r for r in rows if wanted(r)]
            return sorted(by, key=lambda r: (-stars.get(r["id"], {}).get("stars", 0), r["id"]))

        safe = [self.recipe(key) for key in PARTY_DRINKS]
        rows = [*ranked(ready), *(r for r in safe if wanted(r) and r not in ready)]
        strong = [r for r in rows if "zero" not in r["tags"]][:2]
        # Børn skal ikke have kaffe
        zero = [r for r in rows if "zero" in r["tags"] and all(i[0] != "coffee" for i in r["ing"])]
        out = []
        if adults:
            chosen = [*strong, *zero[:1]]
            total = adults * each
            for index, recipe in enumerate(chosen):
                n = total // len(chosen) + (index < total % len(chosen))
                out.append([recipe, n])
        if children and zero:
            mine = next((row for row in out if row[0] is zero[0]), None)
            if mine is None:
                out.append(mine := [zero[0], 0])
            mine[1] += children * each
        return [(recipe, n) for recipe, n in out if n]

    def party(
        self, drinks: list[tuple[dict[str, Any], int]], extra: list[dict[str, Any]] | None = None
    ) -> dict[str, Any]:
        """Det, der mangler til festen, efter det på hylden er brugt. logic.js regner ens."""
        pool = [
            dict(i)
            for i in [*self.data["items"], *(extra or [])]
            if i["left"] > 0 and not i.get("keep")
        ]
        need: dict[str, float] = {}
        for recipe, count in drinks:
            for line in recipe["ing"]:
                if line[0] != "water" and (line[2] if len(line) > 2 else "") != "opt":
                    need[line[0]] = need.get(line[0], 0) + line[1] * count
        buy: dict[str, float] = {}
        for kind, amount in need.items():
            if kind == "ice":
                continue
            if self.kinds[kind]["u"] == "-":
                if not any(i["kind"] == kind for i in pool):
                    buy[kind] = 1
                continue
            rest = amount
            for other, factor in self._ways(kind):
                for item in (i for i in pool if i["kind"] == other):
                    if rest <= 0.001:
                        break
                    if not factor:  # sukker kan altid blive til sirup
                        rest = 0
                        break
                    use = min(item["left"], rest * factor)
                    item["left"] -= use
                    rest -= use / factor
            if rest <= 0.001:
                continue
            source = self.kinds[kind].get("from")
            if source and source[1] and kind != "orange_juice":  # hel frugt frem for færdig saft
                buy[source[0]] = buy.get(source[0], 0) + rest / source[1]
            else:
                buy[kind] = buy.get(kind, 0) + rest

        def packs(kind: str, amount: float) -> int:
            unit = self.kinds[kind]["u"]
            size = self.kinds[kind]["size"] if unit == "cl" else 1
            return math.ceil(_round(amount / size)) if unit != "-" else 1

        cold = sum(n for recipe, n in drinks if recipe["how"] != "hot")
        return {
            "buy": [(kind, packs(kind, amount)) for kind, amount in buy.items()],
            "ice": math.ceil(cold * ICE_KG),
        }

    def can_make(self, extra: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
        return [r for r in self.recipes if self.plan(r, extra=extra)["ok"]]

    def _food(self, dish: str) -> dict[str, Any] | None:
        text = norm(dish)
        return next(
            (f for f in self.catalog["food"] if any(says(text, w) for w in f["words"])), None
        )

    def bottles_for(self, dish: str) -> list[dict[str, Any]]:
        """Egne flasker, der passer til maden. Bedst først, og den åbne før den nye."""
        if (rule := self._food(dish)) is None:
            return []
        free = sorted(
            (i for i in self.data["items"] if i["left"] > 0 and not i.get("keep")),
            key=lambda i: (i["left"] / i["size"], i["id"]),
        )
        return [i for kind in rule["kinds"] for i in free if i["kind"] == kind]

    def glass(self, item: dict[str, Any]) -> int:
        """Et almindeligt glas i cl: vin, hedvin eller snaps."""
        kind = self.kinds[item["kind"]]
        if kind["g"] != "wine":
            return 3
        return 15 if kind["abv"] < 15 else 6

    def open_left(self, item: dict[str, Any]) -> float:
        """Hvad der er i den åbne flaske. Er ingen åben, er det en hel."""
        rest = round(item["left"] % item["size"], 2)
        return rest or min(item["left"], item["size"])

    def drink_first(self, today: date) -> list[tuple[dict[str, Any], int]]:
        """Åbne flasker og antal dage. Det, der taber smagen hurtigst, kommer først."""
        rows = []
        for item in self.data["items"]:
            if item.get("keep") or item["left"] <= 0 or "opened" not in item:
                continue
            days = max(0, (today - date.fromisoformat(item["opened"])).days)
            rows.append((-days / self.kinds[item["kind"]].get("life", 365), item["id"], item, days))
        return [(item, days) for _, _, item, days in sorted(rows, key=lambda r: r[:2])]

    def pair_food(
        self, dish: str, extra: list[dict[str, Any]] | None = None
    ) -> dict[str, Any] | None:
        """Hvad på hylden passer til maden? None, når intet gør."""
        if (rule := self._food(dish)) is None:
            return None
        bottle = next(iter(self.bottles_for(dish)), None)
        fits = []
        for recipe in self.recipes:
            hits = len(set(rule["tags"]) & set(recipe["tags"]))
            if hits >= 2 and not {"hot", "shot", "zero"} & set(recipe["tags"]):
                fits.append((-hits, recipe["id"], recipe))
        ready = [r for _, _, r in sorted(fits, key=lambda f: f[:2]) if self.plan(r, 1, extra)["ok"]]
        return {"bottle": bottle, "drinks": ready[:2]} if bottle or ready else None

    def count(self) -> int:
        """Antal flasker med alkohol, talt med den åbne."""
        return sum(
            math.ceil(round(i["left"] / i["size"], 2))
            for i in self.data["items"]
            if self.kinds[i["kind"]]["g"] in ALCOHOL
        )

    def value(self) -> int:
        return round(
            sum(i["left"] / i["size"] * i["price"] for i in self.data["items"] if "price" in i)
        )

    def runs_out(self) -> dict[str, bool]:
        """Er tingen ved at være tom? Ikke når der står en fuld af samme slags ved siden af.

        En favorit siger til alligevel: en anden gin er ikke den samme. Kun en til af den samme
        flaske tæller.
        """
        low = {i["id"] for i in self.low()}
        mine = [i for i in self.data["items"] if not i.get("keep")]
        full = {i["kind"] for i in mine if i["id"] not in low and i["kind"] != "other"}
        same = {(i["kind"], norm(i["name"])) for i in mine if i["id"] not in low}
        return {
            i["id"]: i["id"] in low
            and (
                (i["kind"], norm(i["name"])) not in same
                if self.favorite(i)
                else i["kind"] not in full
            )
            for i in mine
        }

    @staticmethod
    def favorite(item: dict[str, Any]) -> bool:
        """Fire eller fem stjerner: det er en, man gerne vil have igen."""
        return item.get("stars", 0) >= 4

    def low(self) -> list[dict[str, Any]]:
        limit = self.data["settings"]["low"]
        return [
            i
            for i in self.data["items"]
            if (
                i["left"] <= i["size"] * limit / 100
                if self.kinds[i["kind"]]["u"] == "cl"
                else i["left"] <= 0
            )
        ]


# ---- MenuMates lager ----

TO_CL = {"cl": 1.0, "dl": 10.0, "l": 100.0, "ml": 0.1, "liter": 100.0}
# Varer med et kendt ord i navnet, som ikke hører til i en drink
NOT_DRINK = re.compile(
    r"\b(cheese|ost|marmelade|jam|chips|yoghurt|skyr|kage|cake|dressing|sæbe|soap|eddike|vinegar"
    r"|gær|yeast|sauce|sovs|slik|candy|vingummi|bouillon|fond|stock|gelé|jelly|is|ice cream"
    r"|kiks|biscuits?|chokolade|chocolate|te|tea|krydderi|konfekt|syltede?|pickled|tomater"
    r"|leverpostej|paté|pølser?|sausages?|marinade|marineret|aroma|essens|essence|juleknas)\b"
)


def from_menumate(catalog: dict[str, Any], rows: Any) -> list[dict[str, Any]]:
    """Gør MenuMates varer til ting på en hylde. Kun det, der hører til i en drink, tages med.

    Mængden regnes kun med, når enheden kan regnes om. Ellers tæller varen som "er der".
    """
    out = []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict) or not (name := str(row.get("name") or "").strip()):
            continue
        kind = None if NOT_DRINK.search(norm(name)) else guess(catalog, name, whole=True)
        info = catalog["kinds"].get(kind or "")
        if info is None or kind == "other" or (row.get("frozen") and kind != "ice"):
            continue
        amount, unit = row.get("amount"), norm(row.get("unit") or "")
        known = isinstance(amount, int | float) and not isinstance(amount, bool)
        if known and amount <= 0:
            continue
        item = {"id": f"mm-{norm(name)}", "name": name, "kind": kind, "size": info["size"]}
        item["text"] = str(row.get("text") or name)
        if info["u"] == "-":
            item["left"] = 1.0
        elif info["u"] == "cl":
            if known and unit in TO_CL:
                item["left"], item["unit"] = round(amount * TO_CL[unit], 2), unit
            else:
                count = amount if known and unit in ("stk", "ds", "fl", "pk", "") else 1
                item["left"] = round(info["size"] * count, 2)
        else:
            item["left"] = float(amount) if known and unit in ("stk", "") else 1.0
            if known and unit in ("stk", ""):
                item["unit"] = "stk"
        out.append(item)
    return out


def menumate_change(item: dict[str, Any], amount: float) -> dict[str, Any] | None:
    """Det kald, der trækker fra i MenuMate. None, når mængden ikke kan regnes om."""
    unit = item.get("unit")
    if unit is None or amount <= 0:
        return None
    # Frugt trækkes fra i hele stykker, når der er brugt mere end en skive
    taken = amount / TO_CL[unit] if unit in TO_CL else math.floor(amount + 0.5)
    if taken <= 0:
        return None
    return {"name": item["name"], "unit": unit, "change": -round(taken, 3)}
