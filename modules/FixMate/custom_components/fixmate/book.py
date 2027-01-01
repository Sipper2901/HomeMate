"""Husets servicebog: ting, opgaver, garantier og historik. Kender ikke til Home Assistant."""

from __future__ import annotations

import re
import uuid
from collections.abc import Iterable, Mapping
from copy import deepcopy
from datetime import date, timedelta
from typing import Any

from .cover import CLAIMS, PRIVATE, estimate
from .fields import THING_ID, BookError, add, new_id, plain
from .fields import day as _day
from .fields import number as _number
from .fields import phone as _phone
from .fields import text as _text
from .garage import Garage
from .papers import Papers

MAX_LOOSE = 20  # kvitteringer, der er sendt, men endnu ikke sat på en ting
MAX_THINGS, MAX_TASKS, MAX_HISTORY, MAX_FILES = 1000, 2000, 100, 10
FILE_ID = re.compile(r"^[0-9a-f]{32}$")
FILE_TYPES = ("image/jpeg", "image/png", "image/webp", "application/pdf")
REMIND_EVERY = 7  # dage mellem beskeder om den samme opgave
WARRANTY_NOTICE = 30  # dage før garantien udløber
RETURN_NOTICE = 3  # dage før den sidste dag, den kan sendes retur
MAX_PARTS = 30  # reservedele på en ting
MAX_CRAFTS = 100  # håndværkere
MAX_PICS = 8  # før- og efterbilleder til én gang
PIC_ROWS = 20  # de seneste gange, hvor billederne bliver gemt
UNITS = ("days", "weeks", "months", "years")
KINDS = (
    "other", "washer", "dryer", "dishwasher", "fridge", "oven", "hood", "coffee", "vacuum",
    "ventilation", "heatpump", "heating", "smoke", "bathroom", "roof", "garden", "car", "bike",
    "computer", "printer3d", "tool", "tv", "light", "sensor", "phone", "furniture",
)  # fmt: skip
SETTINGS: dict[str, Any] = {"phones": [], "hour": 17, "list": "", "ai": "", "auto_shop": True,
                            "voice": True}  # fmt: skip
SHOP_AHEAD = 14  # dage før opgaven, hvor det, den skal bruge, kommer på indkøbslisten
COUNTER = re.compile(r"^[a-z]{1,20}:[\w-]{1,60}:(runs|hours)$")  # app:maskine:hvad der tælles
# Det på en opgave, der er kommet til siden, så en ældre servicebog stadig kan læses
LATER_FIELDS: dict[str, Any] = {
    "count": "", "count_name": "", "per": None, "from": None, "used": None, "ref": "",
    "shopped": False, "pics": [], "craft": "",
}  # fmt: skip


def _months(value: Any) -> int | None:
    number = _number(value, 600)
    return None if number is None else int(number)


def _file(raw: Mapping[str, Any]) -> dict[str, Any]:
    if not FILE_ID.match(str(raw["id"])) or raw["type"] not in FILE_TYPES:
        raise BookError("backup")
    row = {"id": raw["id"], "name": _text(raw["name"]) or "fil", "type": raw["type"]}
    return {**row, "receipt": True} if raw.get("receipt") else row


def _pics(raw: Any) -> list[dict[str, Any]]:
    """Billeder fra før og efter, opgaven blev lavet."""
    rows = [
        {**_file(p), "when": "after" if p.get("when") == "after" else "before"}
        for p in list(raw or [])[:MAX_PICS]
    ]
    if any(not p["type"].startswith("image/") for p in rows):
        raise BookError("backup")
    return rows


def _part(raw: Mapping[str, Any]) -> dict[str, str]:
    """En reservedel: det, der skal købes, varenummeret og et link."""
    url = str(raw.get("url") or "").strip()[:500]
    if url and (not re.match(r"https?://[^\s/]", url, re.IGNORECASE) or re.search(r"\s", url)):
        raise BookError("url")
    key = str(raw.get("id") or "") or new_id()
    if not THING_ID.match(key):
        raise BookError("backup")
    name, number = _text(raw.get("name"), need=True), _text(raw.get("number"))
    return {"id": key, "name": name, "number": number, "url": url}


def _craft(raw: Mapping[str, Any]) -> dict[str, str]:
    """En håndværker: navnet, faget, nummeret og mailen."""
    phone, mail = _phone(raw.get("phone")), _text(raw.get("mail"), 120)
    if mail and not re.match(r"^[^\s@<>?&]+@[^\s@<>?&]+$", mail):
        raise BookError("mail")
    if not phone and not mail:
        raise BookError("phone")
    row = {"name": _text(raw.get("name"), need=True), "trade": _text(raw.get("trade"))}
    return {**row, "phone": phone, "mail": mail, "note": _text(raw.get("note"), 300)}


def _lent(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Hvem der har lånt tingen, fra hvornår, og hvornår den skal være hjemme igen."""
    since, back = _day(raw["since"]), _day(raw.get("back"))
    if since is None or (back and back < since):
        raise BookError("date")
    to = _text(raw.get("to"), need=True)
    return {"to": to, "since": since, "back": back, "told": _day(raw.get("told"))}


def _state(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Det på en opgave, man ikke selv skriver: historik, og hvor langt den er."""
    history = [
        {
            "day": date.fromisoformat(h["day"]).isoformat(),
            "cost": _number(h["cost"], 10_000_000),
            "note": _text(h["note"], 300),
            "saved": _number(h.get("saved"), 10_000_000),
            "before": {**_progress(h["before"]), "next": _day(h["before"].get("next"))},
            **({"pics": pics} if (pics := _pics(h.get("pics"))) else {}),
        }
        for h in raw["history"][-MAX_HISTORY:]
    ]
    return {
        **_progress(raw),
        "next": _day(raw["next"]),
        "closed": bool(raw["closed"]),
        "ref": _text(raw.get("ref"), 120),
        "history": history,
        "pics": _pics(raw.get("pics")),
    }


def _progress(raw: Mapping[str, Any]) -> dict[str, Any]:
    kept = raw.get("kept")
    return {
        "since": _day(raw.get("since")),
        "told": _day(raw.get("told")),
        "muted": bool(raw.get("muted")),
        "kept": {"next": _day(kept["next"])} if kept else None,
        "from": _number(raw.get("from"), 1e9),
        "used": _number(raw.get("used"), 1e9),
        "shopped": bool(raw.get("shopped")),
    }


def part_text(part: Mapping[str, str]) -> str:
    return f"{part['name']} ({part['number']})" if part["number"] else part["name"]


def shots(task: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Alle billeder på en opgave: dem til næste gang og dem i historikken."""
    return [*task["pics"], *(p for h in task["history"] for p in h.get("pics", []))]


def used_files(data: Mapping[str, Any]) -> set[str]:
    """Filerne på ting og opgaver i en servicebog, som den er gemt."""
    files = {f["id"] for t in data["things"].values() for f in t["files"]}
    return files | {p["id"] for t in data["tasks"].values() for p in shots(t)}


class Book(Papers, Garage):
    """Al data som almindelige ordbøger, så den kan gemmes direkte."""

    def __init__(self, data: Mapping[str, Any] | None = None, home: str = "DK") -> None:
        self.home = home  # landet, man bor i
        data = deepcopy(dict(data or {}))
        self.things: dict[str, dict[str, Any]] = data.get("things") or {}
        self.tasks: dict[str, dict[str, Any]] = data.get("tasks") or {}
        self.loose: dict[str, dict[str, Any]] = data.get("loose") or {}
        self.crafts: dict[str, dict[str, str]] = data.get("crafts") or {}
        self.load_papers(data)
        self.load_garage(data)
        self.settings: dict[str, Any] = {**SETTINGS, **(data.get("settings") or {})}
        for thing in self.things.values():
            if "claims" not in thing:  # fra 0.1.0, hvor garanti og reklamation var ét felt
                if thing["warranty"] == 24:
                    thing["warranty"] = None
                thing.update(claims=None, country="", warned=[])
            later = {"tag": "", "back": None, "back_told": False, "parts": [], "past": {},
                     "lent": None}  # fmt: skip
            for name, empty in later.items():
                thing.setdefault(name, deepcopy(empty))
        self.tasks = {k: {**LATER_FIELDS, **t} for k, t in self.tasks.items()}
        for task in self.tasks.values():  # til og med 0.9.0 kunne fortryd tage datoen fra en opgave
            if not (task["next"] or task["entity"] or task["count"]):
                task["next"] = date.today().isoformat()

    def dump(self) -> dict[str, Any]:
        return {
            "things": self.things,
            "tasks": self.tasks,
            "loose": self.loose,
            "crafts": self.crafts,
            "contracts": self.contracts,
            "cards": self.cards,
            "cars": self.cars,
            "paints": self.paints,
            "settings": self.settings,
        }

    # --- ting ------------------------------------------------------------------------------

    def save_thing(self, raw: Mapping[str, Any]) -> str:
        key = str(raw.get("id") or "")
        if key and key not in self.things:
            raise BookError("gone")
        if not key and len(self.things) >= MAX_THINGS:
            raise BookError("full")
        old = self.things.get(key, {})
        country = str(raw.get("country") or "")
        row = {
            "name": _text(raw.get("name"), need=True),
            "kind": raw.get("kind") if raw.get("kind") in KINDS else "other",
            "area": _text(raw.get("area"), 100),
            "brand": _text(raw.get("brand")),
            "model": _text(raw.get("model")),
            "serial": _text(raw.get("serial")),
            "shop": _text(raw.get("shop")),
            "bought": _day(raw.get("bought")),
            "price": _number(plain(raw.get("price")), 10_000_000),
            "country": country if country in CLAIMS or country == PRIVATE else "",
            # Måneder. None = brug skønnet, 0 = ingen
            "claims": _months(raw.get("claims")),
            "warranty": _months(raw.get("warranty")),
            "note": str(raw.get("note") or "").strip()[:1000].strip(),
            "device": _text(raw.get("device", old.get("device", "")), 100),
            "files": old.get("files", []),
            # Et NFC-mærke, der allerede findes i Home Assistant. FixMates egne skal ikke skrives
            "tag": _text(raw.get("tag", old.get("tag", "")), 200),
            "back": _day(raw.get("back", old.get("back"))),  # sidste dag, den kan sendes retur
            "parts": old.get("parts", []),
            "lent": old.get("lent"),
            "past": old.get("past", {}),  # det, opgaver, der er slettet igen, har kostet
        }
        # En ny dato giver en ny besked
        before = self._ends(old) if old else {}
        now = self._ends(row)
        row["warned"] = [w for w in old.get("warned", []) if now[w] == before.get(w)]
        row["back_told"] = bool(old.get("back_told")) and row["back"] == old.get("back")
        key = key or new_id()
        self.things[key] = row
        return key

    def add_many(self, rows: list[Mapping[str, Any]]) -> list[str]:
        """Mange ting på én gang. Går det galt med én, kommer ingen af dem med."""
        if not rows:
            raise BookError("pick")
        before = dict(self.things)
        try:
            return [self.save_thing({**row, "id": ""}) for row in rows]
        except Exception:
            self.things = before
            raise

    def remove_thing(self, key: str) -> list[str]:
        """Fjern tingen og dens opgaver. Svarer med de filer, der skal slettes."""
        thing = self.things.pop(key, None)
        if thing is None:
            raise BookError("gone")
        gone = {k: t for k, t in self.tasks.items() if t["thing"] == key}
        self.tasks = {k: t for k, t in self.tasks.items() if k not in gone}
        self.let_go()
        ids = [f["id"] for f in thing["files"]] + [p["id"] for t in gone.values() for p in shots(t)]
        return [i for i in ids if self.file(i) is None]

    # --- udlån -----------------------------------------------------------------------------

    def lend(self, key: str, to: Any, back: Any, today: date) -> None:
        """Tingen er lånt ud. Er den det i forvejen, bliver navnet og dagen rettet."""
        if key not in self.things:
            raise BookError("gone")
        thing = self.things[key]
        old = thing["lent"] or {"since": today.isoformat()}
        new = _lent({"since": old["since"], "to": to, "back": back})
        if new["back"] == old.get("back"):
            new["told"] = old.get("told")
        thing["lent"] = new

    def home_again(self, key: str) -> None:
        if key not in self.things or not self.things[key]["lent"]:
            raise BookError("gone")
        self.things[key]["lent"] = None

    def overdue(self, today: date) -> list[str]:
        """Udlånte ting, der skulle være hjemme nu. Den ældste først."""
        rows = {k: t["lent"]["back"] for k, t in self.things.items() if t["lent"]}
        late = [k for k, back in rows.items() if back and back <= today.isoformat()]
        return sorted(late, key=lambda k: (rows[k], self.things[k]["name"]))

    def ask_back(self, today: date) -> list[str]:
        """Dem, der skal mindes om nu, og igen efter en uge. De huskes som sagt."""
        found = []
        for key in self.overdue(today):
            told = self.things[key]["lent"]["told"]
            if not told or (today - date.fromisoformat(told)).days >= REMIND_EVERY:
                self.things[key]["lent"]["told"] = today.isoformat()
                found.append(key)
        return found

    # --- håndværkere -----------------------------------------------------------------------

    def save_craft(self, raw: Mapping[str, Any]) -> str:
        key = str(raw.get("id") or "")
        if key and key not in self.crafts:
            raise BookError("gone")
        if not key and len(self.crafts) >= MAX_CRAFTS:
            raise BookError("full")
        row = _craft(raw)
        key = key or new_id()
        self.crafts[key] = row
        return key

    def remove_craft(self, key: str) -> None:
        if key not in self.crafts:
            raise BookError("gone")
        del self.crafts[key]
        self.let_go()

    # --- reservedele -----------------------------------------------------------------------

    def save_part(self, key: str, raw: Mapping[str, Any]) -> str:
        if key not in self.things:
            raise BookError("gone")
        rows, part = self.things[key]["parts"], _part(raw)
        at = next((i for i, p in enumerate(rows) if p["id"] == part["id"]), None)
        if at is not None:
            rows[at] = part
        elif raw.get("id"):
            raise BookError("gone")
        elif len(rows) >= MAX_PARTS:
            raise BookError("full")
        else:
            rows.append(part)
        return part["id"]

    def part(self, key: str, part: Any) -> dict[str, str]:
        rows = self.things[key]["parts"] if key in self.things else []
        if (row := next((p for p in rows if p["id"] == part), None)) is None:
            raise BookError("gone")
        return row

    def remove_part(self, key: str, part: Any) -> None:
        self.things[key]["parts"].remove(self.part(key, part))

    def wants(self, key: str) -> str:
        """Det, opgaven skal bruge, med varenummer, når det er en af tingens reservedele."""
        task = self.tasks[key]
        parts = (self.things.get(task["thing"]) or {}).get("parts") or []
        name = task["needs"].casefold()
        return next((part_text(p) for p in parts if p["name"].casefold() == name), task["needs"])

    def add_file(self, key: str, name: str, mime: str) -> str:
        self.check_file(key)
        file = {"id": uuid.uuid4().hex, "name": _text(name) or "fil", "type": mime}
        self.things[key]["files"].append(file)
        return file["id"]

    def check_file(self, key: str) -> None:
        if key not in self.things:
            raise BookError("gone")
        if len(self.things[key]["files"]) >= MAX_FILES:
            raise BookError("files")

    def file(self, file_id: str) -> dict[str, Any] | None:
        files = [f for t in self.things.values() for f in t["files"]]
        files += [p for t in self.tasks.values() for p in shots(t)]
        return self.loose.get(file_id) or next((f for f in files if f["id"] == file_id), None)

    def remove_file(self, file_id: str, key: str) -> bool:
        """Tag filen af tingen. Sandt, hvis ingen andre ting bruger den mere."""
        files = self.things[key]["files"] if key in self.things else []
        if not any(f["id"] == file_id for f in files):
            raise BookError("gone")
        self.things[key]["files"] = [f for f in files if f["id"] != file_id]
        return self.file(file_id) is None

    # --- kvitteringer ----------------------------------------------------------------------

    def add_loose(self, name: str, mime: str, today: date) -> str:
        """En kvittering, der skal læses, før den bliver sat på en eller flere ting."""
        if len(self.loose) >= MAX_LOOSE:
            raise BookError("full")
        file = {"id": uuid.uuid4().hex, "name": _text(name) or "fil", "type": mime}
        self.loose[file["id"]] = {**file, "day": today.isoformat()}
        return file["id"]

    def drop_loose(self, today: date | None = None, file_id: str = "") -> list[str]:
        """Den, der blev fortrudt, eller alle fra før i går. Svarer med det, der skal slettes."""
        old = (today - timedelta(days=1)).isoformat() if today else ""
        gone = [k for k, f in self.loose.items() if k == file_id or f["day"] < old]
        for key in gone:
            del self.loose[key]
        return gone

    def use_receipt(self, raw: Mapping[str, Any]) -> list[str]:
        """Sæt kvitteringen på tingene, og giv dem butik og dato. Alt eller intet.

        lines er varerne på den: {thing, name, brand, model, serial, price, warranty}. Uden thing
        bliver varen en ny ting. things er andre ting, der bare skal have kvitteringen."""
        file = self.file(str(raw.get("file") or ""))
        if file is None:
            raise BookError("gone")
        lines = list(raw.get("lines") or [])
        others = [str(k) for k in raw.get("things") or []]
        if not lines and not others:
            raise BookError("pick")
        given = {k: raw[k] for k in ("shop", "bought", "country") if raw.get(k)}
        before = deepcopy(self.things)
        try:
            keys = []
            for line in lines:
                key = str(line.get("thing") or "")
                if key and key not in self.things:
                    raise BookError("gone")
                # Tomme felter på kvitteringen sletter ikke det, der allerede står på tingen
                fields = ("brand", "model", "serial", "price", "warranty")
                own = {k: line[k] for k in fields if line.get(k) not in (None, "")}
                old = self.things[key] if key else {"name": line.get("name")}
                kind = {} if key else {"kind": line.get("kind")}
                keys.append(self.save_thing({**old, **kind, **given, **own, "id": key}))
            for key in others:
                if key not in self.things:
                    raise BookError("gone")
                keys.append(self.save_thing({**self.things[key], **given, "id": key}))
            keys = list(dict.fromkeys(keys))
            row = {k: file[k] for k in ("id", "name", "type")} | {"receipt": True}
            for key in keys:
                if all(f["id"] != row["id"] for f in self.things[key]["files"]):
                    self.check_file(key)
                    self.things[key]["files"] = [*self.things[key]["files"], row]
        except Exception:
            self.things = before
            raise
        self.loose.pop(file["id"], None)
        return keys

    # --- backup ----------------------------------------------------------------------------

    @classmethod
    def restore(cls, data: Any, home: str, today: date) -> Book:
        """En bog fra en fil, man selv har valgt. Alt bliver tjekket, som var det skrevet ind."""
        try:
            raw = cls(data, home)
            raw.let_go()
            book = cls(None, home)
            for key, thing in raw.things.items():
                if not THING_ID.match(key) or len(book.things) >= MAX_THINGS:
                    raise BookError("backup")
                row = book.things.pop(book.save_thing({**thing, "id": ""}))
                row["files"] = [_file(f) for f in thing["files"][:MAX_FILES]]
                row["warned"] = [w for w in ("claims", "warranty") if w in thing["warned"]]
                row["back_told"] = bool(thing["back_told"])
                row["past"] = {
                    k: _number(v, 1e12) or 0
                    for k, v in dict(thing["past"]).items()
                    if THING_ID.match(k)
                }
                row["lent"] = _lent(thing["lent"]) if thing["lent"] else None
                row["parts"] = [_part({**p, "id": p["id"]}) for p in thing["parts"][:MAX_PARTS]]
                book.things[key] = row
            for key, craft in raw.crafts.items():
                if not THING_ID.match(key) or len(book.crafts) >= MAX_CRAFTS:
                    raise BookError("backup")
                book.crafts[key] = _craft(craft)
            book.restore_papers(raw)
            book.restore_garage(raw)
            for key, task in raw.tasks.items():
                if not THING_ID.match(key):
                    raise BookError("backup")
                new = book.save_task({**task, "id": ""}, today)
                book.tasks[key] = book.tasks.pop(new)
                book.tasks[key].update(_state(task))
            book.set_settings({k: v for k, v in raw.settings.items() if k in SETTINGS})
        except (AttributeError, KeyError, TypeError, ValueError) as err:
            raise BookError("backup") from err
        return book

    def let_go(self) -> None:
        """Er tingen slettet, og bliver kun opgaven lagt tilbage, hører den til hjemmet.

        En håndværker, der er slettet, står heller ikke på opgaven mere."""
        for task in self.tasks.values():
            if task["craft"] and task["craft"] not in self.crafts:
                task["craft"] = ""
            if task["thing"] and task["thing"] not in self.things:
                task["thing"] = ""
        for car in self.cars.values():
            if car["thing"] and car["thing"] not in self.things:
                car["thing"] = ""

    def add_missing(self, other: Book) -> None:
        """Tag det med fra en backup, som ikke er her i forvejen. Intet bliver ændret."""
        things = {k: t for k, t in other.things.items() if k not in self.things}
        tasks = {
            k: t
            for k, t in other.tasks.items()
            if k not in self.tasks
            and (not t["thing"] or t["thing"] in things or t["thing"] in self.things)
        }
        crafts = {k: c for k, c in other.crafts.items() if k not in self.crafts}
        if len(self.things) + len(things) > MAX_THINGS or len(self.tasks) + len(tasks) > MAX_TASKS:
            raise BookError("full")
        if len(self.crafts) + len(crafts) > MAX_CRAFTS:
            raise BookError("full")
        cars, paints = self.new_garage(other)  # før noget bliver ændret: enten alt eller intet
        self.add_papers(other)
        self.cars = {**self.cars, **cars}
        self.paints = {**self.paints, **paints}
        self.crafts = {**self.crafts, **crafts}
        self.things = {**self.things, **things}
        self.tasks = {**self.tasks, **tasks}
        self.let_go()

    def files(self) -> set[str]:
        """Alle filer, der er i brug."""
        return used_files(self.dump()) | set(self.loose)

    # --- garanti og reklamation ------------------------------------------------------------

    def cover(self, thing: Mapping[str, Any]) -> dict[str, Any]:
        """Skønnet, og de måneder, der gælder, når ens egne valg er brugt."""
        guess = estimate(thing["shop"], thing["country"], thing["brand"], thing["kind"], self.home)
        both = ("claims", "warranty")
        return {
            "guess": guess,
            "months": {k: guess[k] if thing[k] is None else thing[k] for k in both},
        }

    def _ends(self, thing: Mapping[str, Any]) -> dict[str, date | None]:
        months = self.cover(thing)["months"]
        bought = date.fromisoformat(thing["bought"]) if thing["bought"] else None
        return {k: add(bought, n, "months") if bought and n else None for k, n in months.items()}

    def ends(self, key: str) -> dict[str, date | None]:
        """{"claims": sidste dag for reklamation, "warranty": sidste dag for garanti}"""
        return self._ends(self.things[key])

    # --- opgaver ---------------------------------------------------------------------------

    def save_task(self, raw: Mapping[str, Any], today: date) -> str:
        key = str(raw.get("id") or "")
        if key and key not in self.tasks:
            raise BookError("gone")
        if not key and len(self.tasks) >= MAX_TASKS:
            raise BookError("full")
        old = self.tasks.get(key, {})
        thing = str(raw.get("thing") or "")
        if thing and thing not in self.things:
            raise BookError("gone")
        craft = str(raw.get("craft", old.get("craft")) or "")
        if craft and craft not in self.crafts:
            raise BookError("gone")
        every = _number(raw.get("every"), 3650)
        unit = raw.get("unit") if raw.get("unit") in UNITS else "months"
        if every is not None and (every < 1 or every != int(every)):
            raise BookError("number")
        if every and every > {"years": 50, "months": 600}.get(unit, 3650):
            raise BookError("number")
        entity = _text(raw.get("entity"), 255)
        limit = _number(raw.get("limit"), 1e9, -1e9) if entity else None
        if entity and limit is None:
            raise BookError("limit")
        count = "" if entity else str(raw.get("count") or "")
        per = _number(raw.get("per"), 1_000_000, 1) if count else None
        if count and (not COUNTER.match(count) or per is None):
            raise BookError("limit")
        same = bool(count) and count == old.get("count")
        source = (entity, count) == (old.get("entity"), old.get("count"))
        due = _day(raw.get("next"))
        if due is None and every:
            due = add(today, int(every), unit).isoformat()
        if due is None and not entity and not count:
            raise BookError("when")
        row = {
            "thing": thing,
            "name": _text(raw.get("name"), need=True),
            "every": int(every) if every else None,
            "unit": unit,
            "next": due,
            "entity": entity,
            "limit": limit,
            "above": bool(raw.get("above")),
            "count": count,
            "count_name": _text(raw.get("count_name"), 120) if count else "",
            "per": per,
            "from": old.get("from") if same else None,
            "used": old.get("used") if same else None,
            "ref": old.get("ref", ""),
            "craft": craft,
            "shopped": bool(old.get("shopped")) and raw.get("needs") == old.get("needs"),
            "needs": _text(raw.get("needs"), 120),
            "note": str(raw.get("note") or "").strip()[:1000].strip(),
            "closed": bool(old.get("closed")) and due == old.get("next"),
            "history": old.get("history", []),
            "pics": old.get("pics", []),
            "since": old.get("since") if source and per == old.get("per") else None,
            "muted": bool(old.get("muted")) and source,
            # Udsat fra føleren: den rigtige dato huskes stadig, når kun navnet bliver rettet
            "kept": old.get("kept") if due == old.get("next") and source else None,
            "told": old.get("told") if due == old.get("next") else None,
        }
        if old and not source:  # en anden føler: det, den gamle havde målt, må ikke komme igen
            empty = {"since": None, "muted": False, "kept": None, "from": None, "used": None}
            row["history"] = [{**h, "before": {**h["before"], **empty}} for h in row["history"]]
        key = key or new_id()
        self.tasks[key] = row
        return key

    def _task(self, key: str) -> dict[str, Any]:
        if key not in self.tasks:
            raise BookError("gone")
        return self.tasks[key]

    def remove_task(self, key: str) -> list[str]:
        """Slet opgaven. Svarer med dens billeder. Det, den har kostet, tæller stadig på tingen."""
        task = self._task(key)
        del self.tasks[key]
        self._keep_cost(key, task, task["history"])
        return [p["id"] for p in shots(task)]

    def _keep_cost(self, key: str, task: Mapping[str, Any], rows: list[dict[str, Any]]) -> None:
        """Hver opgave for sig, så en sletning kan fortrydes, uden at noget tæller to gange."""
        cost, thing = sum(h["cost"] or 0 for h in rows), self.things.get(task["thing"])
        if thing and cost:
            old = thing["past"].get(key, 0)
            thing["past"] = {**thing["past"], key: round(old + cost, 2)}

    # --- billeder før og efter -------------------------------------------------------------

    def add_pic(self, key: str, name: str, mime: str, after: bool) -> str:
        task = self._task(key)
        if task["closed"]:
            raise BookError("closed")
        if not mime.startswith("image/"):
            raise BookError("type")
        if len(task["pics"]) >= MAX_PICS:
            raise BookError("files")
        pic = {"id": uuid.uuid4().hex, "name": _text(name) or "foto", "type": mime}
        task["pics"] = [*task["pics"], {**pic, "when": "after" if after else "before"}]
        return pic["id"]

    def remove_pic(self, key: str, pic: str) -> None:
        task = self._task(key)
        if all(p["id"] != pic for p in task["pics"]):
            raise BookError("gone")
        task["pics"] = [p for p in task["pics"] if p["id"] != pic]

    def done(
        self,
        key: str,
        today: date,
        cost: Any = None,
        note: Any = "",
        day: Any = None,
        saved: Any = None,
    ) -> list[str]:
        """Opgaven er lavet. Næste gang regnes fra den dag, den blev lavet.

        Svarer med de billeder, der er blevet for gamle og skal slettes."""
        task = self._task(key)
        if task["closed"]:
            raise BookError("closed")
        on = date.fromisoformat(_day(day) or today.isoformat())
        if on > today:
            raise BookError("date")
        price, free = _number(plain(cost), 10_000_000), _number(plain(saved), 10_000_000)
        fields = ("next", "since", "muted", "told", "kept", "from", "used", "shopped")
        before = {k: task[k] for k in fields}
        row = {"day": on.isoformat(), "cost": price, "note": _text(note, 300), "before": before}
        row["saved"] = free  # det, det havde kostet uden garantien
        if task["pics"]:
            row["pics"], task["pics"] = task["pics"], []
        rows = [*task["history"], row]
        self._keep_cost(key, task, rows[:-MAX_HISTORY])
        gone = [p["id"] for h in rows[:-PIC_ROWS] for p in h.get("pics", [])]
        rows[:-PIC_ROWS] = [{k: v for k, v in h.items() if k != "pics"} for h in rows[:-PIC_ROWS]]
        task["history"] = rows[-MAX_HISTORY:]
        if task["every"]:
            task["next"] = add(on, task["every"], task["unit"]).isoformat()
        elif not task["entity"] and not task["count"]:
            task["closed"] = True
        else:
            task["next"] = None
        # Føleren skal først tilbage til det normale, før den kan bede om det igen
        over = before["since"] is not None or before["muted"]
        task.update(since=None, told=None, kept=None, muted=bool(task["entity"]) and over)
        task["shopped"] = False
        if task["count"] and task["from"] is not None:  # tæl forfra fra det, der er nået nu
            task.update({"from": round(task["from"] + (task["used"] or 0), 2), "used": 0})
        return gone

    def undo(self, key: str) -> None:
        """Den seneste gang var en fejl: alt bliver, som det var."""
        task = self._task(key)
        if not task["history"]:
            raise BookError("history")
        last = task["history"][-1]
        task["history"] = task["history"][:-1]
        before = dict(last["before"])
        if not (before["next"] or task["entity"] or task["count"]):
            before["next"] = task["next"]  # føleren er taget af siden, så datoen er alt, den har
        task.update(before, closed=False)
        # Alle billederne er stadig i brug, også hvis der er taget nye imens
        task["pics"] = [*last.get("pics", []), *task["pics"]]

    def later(self, key: str, today: date, days: int = 7) -> None:
        task = self._task(key)
        if task["closed"]:
            raise BookError("closed")
        if not 1 <= days <= 365:
            raise BookError("number")
        if task["since"]:  # føleren bad om det, så den rigtige dato skal huskes imens
            task.update(kept={"next": task["next"]}, muted=True, since=None)
        task.update(next=(today + timedelta(days=days)).isoformat(), told=None)

    def feel(self, key: str, value: float | None, today: date) -> bool:
        """Ny måling fra opgavens føler. Sandt, hvis noget blev ændret."""
        task = self.tasks[key]
        if value is None or task["limit"] is None or task["closed"]:
            return False
        over = value >= task["limit"] if task["above"] else value <= task["limit"]
        before = (task["muted"], task["since"])
        if not over:
            if task["kept"]:  # det løste sig, mens opgaven var udsat
                task.update(next=task["kept"]["next"], kept=None)
            task.update(muted=False, since=None)
        elif not task["muted"] and not task["since"]:
            task["since"] = today.isoformat()
        return before != (task["muted"], task["since"])

    def counted(self, key: str, value: float | None, today: date) -> bool:
        """Ny stand fra en tæller i en anden app. Sandt, hvis noget blev ændret."""
        task = self.tasks[key]
        if value is None or not task["count"] or task["closed"]:
            return False
        before = {k: task[k] for k in ("from", "used", "since", "muted", "next", "kept")}
        # Første gang, eller tælleren er begyndt forfra: herfra bliver der talt
        if task["from"] is None or value < task["from"]:
            task["from"] = round(value, 2)
        task["used"] = round(value - task["from"], 2)
        if task["used"] < task["per"]:
            if task["kept"]:  # tælleren blev sat tilbage, mens opgaven var udsat
                task.update(next=task["kept"]["next"], kept=None)
            task.update(muted=False, since=None)
        elif not task["muted"] and not task["since"]:
            task["since"] = today.isoformat()
        return before != {k: task[k] for k in before}

    # --- fra de andre apps -----------------------------------------------------------------

    def match(self, name: str, devices: Iterable[str]) -> str:
        """Tingen, en anden app taler om: den samme enhed eller, hvis kun én passer, navnet."""
        ids = {d for d in devices if d}
        for key, thing in self.things.items():
            if thing["device"] and thing["device"] in ids:
                return key
        name = _text(name).casefold()
        found = [k for k, t in self.things.items() if name and t["name"].casefold() == name]
        return found[0] if len(found) == 1 else ""

    def ask_for(self, ref: str, name: str, note: str, thing: str, today: date) -> tuple[str, bool]:
        """En anden app beder om en opgave. Den samme bliver aldrig lavet to gange."""
        for key, task in self.tasks.items():
            if ref and task["ref"] == ref and not task["closed"]:
                return key, False
        row = {"name": name, "note": note, "thing": thing, "next": today.isoformat()}
        key = self.save_task(row, today)
        self.tasks[key]["ref"] = _text(ref, 120)
        return key, True

    def buy(self, today: date) -> list[str]:
        """Opgaver, der snart skal laves, og som mangler noget. Kun én gang for hver runde."""
        last = today + timedelta(days=SHOP_AHEAD)
        found = []
        for key, task in self.tasks.items():
            if not task["needs"] or task["shopped"] or task["closed"]:
                continue
            due = self.due(key)
            near = task["count"] and task["per"] and (task["used"] or 0) >= task["per"] * 0.9
            if near or (due and due <= last):
                found.append(key)
        return found

    def due(self, key: str) -> date | None:
        """Dagen, opgaven skal laves: datoen eller den dag, føleren sagde til."""
        task = self.tasks[key]
        if task["closed"]:
            return None
        days = [d for d in (task["next"], task["since"]) if d]
        return date.fromisoformat(min(days)) if days else None

    def title(self, key: str) -> str:
        task = self.tasks[key]
        thing = self.things.get(task["thing"])
        return f"{thing['name']}: {task['name']}" if thing else task["name"]

    def waiting(self, today: date) -> list[str]:
        """Opgaver, der skal laves nu. Den ældste først."""
        days = {k: d for k in self.tasks if (d := self.due(k)) and d <= today}
        return sorted(days, key=lambda k: (days[k], self.title(k)))

    # --- beskeder --------------------------------------------------------------------------

    def news(self, today: date) -> tuple[list[str], list[tuple[str, str]]]:
        """Opgaver og garantier, der skal sendes besked om nu. De huskes som sendt."""
        tasks = []
        for key in self.waiting(today):
            told = self.tasks[key]["told"]
            if not told or (today - date.fromisoformat(told)).days >= REMIND_EVERY:
                self.tasks[key]["told"] = today.isoformat()
                tasks.append(key)
        ending = []
        for key, thing in self.things.items():
            for what, ends in self.ends(key).items():
                if what in thing["warned"] or not ends:
                    continue
                if 0 <= (ends - today).days <= WARRANTY_NOTICE:
                    thing["warned"] = [*thing["warned"], what]
                    ending.append((key, what))
        return tasks, ending

    def going_back(self, today: date) -> list[str]:
        """Ting, der snart ikke kan sendes retur mere. De huskes som sagt."""
        found = []
        for key, thing in self.things.items():
            if thing["back_told"] or not thing["back"]:
                continue
            if 0 <= (date.fromisoformat(thing["back"]) - today).days <= RETURN_NOTICE:
                thing["back_told"] = True
                found.append(key)
        return found

    def set_settings(self, raw: Mapping[str, Any]) -> None:
        new = dict(self.settings)
        if "phones" in raw:
            if not isinstance(raw["phones"], list):
                raise BookError("phones")
            new["phones"] = [str(p)[:100] for p in raw["phones"]][:20]
        if "hour" in raw:
            hour = _number(raw["hour"], 23)
            if hour is None:
                raise BookError("number")
            new["hour"] = int(hour)
        if "list" in raw:
            new["list"] = _text(raw["list"], 255)
        if "ai" in raw:
            new["ai"] = _text(raw["ai"], 255)
        if "auto_shop" in raw:
            new["auto_shop"] = raw["auto_shop"] is True
        if "voice" in raw:
            new["voice"] = raw["voice"] is True
        self.settings = new

    def spent(self, year: int) -> float:
        """Det, service og reparationer har kostet i år."""
        rows: Iterable[dict[str, Any]] = (h for t in self.tasks.values() for h in t["history"])
        return round(sum(h["cost"] or 0 for h in rows if h["day"].startswith(f"{year}-")), 2)

    def upkeep(self, key: str) -> float:
        """Det, service og reparationer på tingen har kostet i hele dens tid."""
        rows = (h for t in self.tasks.values() if t["thing"] == key for h in t["history"])
        past = sum(self.things[key]["past"].values())
        return round(past + sum(h["cost"] or 0 for h in rows), 2)

    def saved(self, start: str) -> float:
        """Det, garantien har betalt i en måned eller et år: "2026-12" eller "2026"."""
        rows = (h for t in self.tasks.values() for h in t["history"])
        found = (h.get("saved") or 0 for h in rows if h["day"].startswith(f"{start}-"))
        return round(sum(found), 2)

    def by_tag(self, tag: str) -> str:
        """Tingen, mærket sidder på."""
        return next((k for k, t in self.things.items() if tag and t["tag"] == tag), "")

    def hear(self, text: str, today: date) -> list[str]:
        """Opgaver, der passer til det, der bliver sagt: "filteret" er også "Skift filter"."""
        words = [w[:5] for w in _text(text).casefold().split() if len(w) > 3]
        if not words:
            return []
        rows = [
            k for k, t in self.tasks.items()
            if not t["closed"] and all(w in self.title(k).casefold() for w in words)
        ]  # fmt: skip
        now = self.waiting(today)
        return [k for k in now if k in rows] or rows

    def public(self, today: date) -> dict[str, Any]:
        """Til skærmen, med alt det regnet ud, som den skal vise."""
        things = []
        for key, thing in self.things.items():
            ends = {
                **self.ends(key),
                "back": date.fromisoformat(thing["back"]) if thing["back"] else None,
            }
            lent = thing["lent"]
            home = date.fromisoformat(lent["back"]) if lent and lent["back"] else None
            things.append(
                {
                    **{k: v for k, v in thing.items() if k not in ("warned", "back_told", "past")},
                    "id": key,
                    "lent": {k: lent[k] for k in ("to", "since", "back")}
                    | {"left": (home - today).days if home else None}
                    if lent
                    else None,
                    "upkeep": self.upkeep(key),
                    "guess": self.cover(thing)["guess"],
                    "ends": {k: d.isoformat() if d else None for k, d in ends.items()},
                    "left": {k: (d - today).days if d else None for k, d in ends.items()},
                }
            )
        tasks = []
        for key, task in self.tasks.items():
            due = self.due(key)
            tasks.append(
                {
                    **{
                        k: v
                        for k, v in task.items()
                        if k not in ("told", "muted", "kept", "from", "ref")
                    },
                    "history": [
                        {k: v for k, v in h.items() if k != "before"} for h in task["history"]
                    ],
                    "id": key,
                    "title": self.title(key),
                    "due": due.isoformat() if due else None,
                    "days": (due - today).days if due else None,
                }
            )
        crafts = [{**c, "id": k} for k, c in self.crafts.items()]
        return {
            "crafts": sorted(crafts, key=lambda c: (c["trade"].casefold(), c["name"].casefold())),
            "things": sorted(things, key=lambda t: t["name"].casefold()),
            "tasks": sorted(tasks, key=lambda t: (t["due"] or "9999", t["title"].casefold())),
            **self.public_papers(today),
            **self.public_garage(today),
            "settings": self.settings,
            "spent": self.spent(today.year),
            "today": today.isoformat(),
        }
