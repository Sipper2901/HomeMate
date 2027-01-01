"""FixMate i Home Assistant: gemmer servicebogen, holder øje med følere og sender beskeder."""

from __future__ import annotations

import logging
import re
import tempfile
from contextlib import suppress
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_connect, async_dispatcher_send
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_change,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify

from . import backup, copies, hub, mates, post, problems, scan
from .book import COUNTER, Book, BookError, part_text
from .const import (
    CHECKED,
    DOMAIN,
    DONE,
    EVENT_DONE,
    FILES,
    HOME,
    KEEP,
    LATER,
    PANEL_URL,
    SIGNAL,
    STORAGE_KEY,
    STORAGE_VERSION,
    SWAPPED,
    TAG,
)
from .garage import paint_text
from .speak import Speak, listed
from .undo import KEEP as REGRET
from .undo import Undo

_LOGGER = logging.getLogger(__name__)
MAX_FILE = backup.MAX_FILE
GONE = ".gone"  # en slettet fil, der stadig kan fortrydes
MAGIC = {
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"%PDF-": "application/pdf",
}
SINGLE = 3  # flere opgaver end det samles i én besked
SAY = {
    "backup": (
        "{things} ting, {tasks} opgaver og {files} filer",
        "{things} things, {tasks} tasks and {files} files",
    ),
    "due": ("Tid til: {title}", "Time for: {title}"),
    "done": ("Lavet", "Done"),
    "later": ("Om en uge", "In a week"),
    "many": ("{n} opgaver venter", "{n} tasks are waiting"),
    "warranty": ("Garantien på {thing} udløber {day}", "The warranty on {thing} ends {day}"),
    "claims": (
        "Du kan reklamere over fejl på {thing} indtil {day}",
        "You can claim faults on {thing} until {day}",
    ),
    "receipt": ("kvittering", "receipt"),
    "back": ("Skal {thing} sendes retur?", "Sending {thing} back?"),
    "back_text": ("Det skal være senest {day}.", "The last day is {day}."),
    "back_week": ("Sidste returdag: {thing}", "Last return day: {thing}"),
    "warranty_week": ("Garantien på {thing} udløber", "The warranty on {thing} ends"),
    "claims_week": ("Reklamationen på {thing} udløber", "Your right to claim on {thing} ends"),
    "lent": ("Få {thing} hjem igen", "Get {thing} back"),
    "lent_text": (
        "{to} har lånt den. Den skulle være tilbage {day}.",
        "{to} borrowed it. It was due back {day}.",
    ),
    "lent_week": ("{thing} skal hjem fra {to}", "{thing} is due back from {to}"),
    "check": ("{name} skal synes", "{name} needs its inspection"),
    "check_text": ("Senest {day}.", "By {day}."),
    "check_late": ("Det skulle være sket {day}.", "It was due on {day}."),
    "check_did": ("Den er synet", "It's inspected"),
    "tyres_winter": ("{name}: sæt vinterhjul på", "{name}: put the winter tyres on"),
    "tyres_summer": ("{name}: sæt sommerhjul på", "{name}: put the summer tyres on"),
    "tyres_text": ("De ligger her: {place}", "They are here: {place}"),
    "tyres_none": ("Det er tid til at skifte hjul.", "It's time to change tyres."),
    "tyres_did": ("De er skiftet", "They're changed"),
    "paint": ("Maling: {text}", "Paint: {text}"),
    "contract": ("Vil I beholde {name}?", "Do you want to keep {name}?"),
    "contract_renew": (
        "Det skal siges op senest {last}. Ellers bliver det fornyet {day}.",
        "Cancel by {last}. Otherwise it renews on {day}.",
    ),
    "contract_text": (
        "Bindingen udløber {day}. Sig det op senest {last}, hvis det skal slutte der.",
        "The minimum term ends on {day}. Cancel by {last} to end it then.",
    ),
    "contract_week": ("Sidste dag at sige {name} op", "Last day to cancel {name}"),
    "contract_plan": ("{name}: Sidste dag at sige op", "{name}: Last day to cancel"),
    "keep": ("Behold det", "Keep it"),
    "card": ("Husk gavekortet til {name}", "Remember the gift card for {name}"),
    "card_text": ("Det udløber {day}.", "It expires on {day}."),
    "card_left": ("Der er {left} tilbage.", "There is {left} left."),
    "card_week": ("Gavekortet til {name} udløber", "The gift card for {name} expires"),
    "home": ("Den er kommet tilbage", "It is back"),
    "call": ("Ring til {name}", "Call {name}"),
    "guess": (" (skøn)", " (estimate)"),
    "covered": (
        "Du kan stadig reklamere indtil {day}. Find kvitteringen frem.",
        "You can still make a claim until {day}. Find the receipt.",
    ),
    "covered_warranty": (
        "Der er garanti indtil {day}. Find kvitteringen frem.",
        "It is under warranty until {day}. Find the receipt.",
    ),
    "scanned": ("Der er intet, der skal laves nu.", "Nothing is due right now."),
    "scan_due": ("Skal laves: {names}", "Due: {names}"),
    "open": ("Åbn", "Open"),
    "saved": ("Repareret på garantien", "Repaired under warranty"),
    "track": ("Hold styr på {name}", "Keep track of {name}"),
    "v_did": ("Godt. {title} er lavet.", "Good. {title} is done."),
    "v_which": ("Hvilken mener du: {names}?", "Which one do you mean: {names}?"),
    "v_no_task": ("Den opgave kan jeg ikke finde.", "I can't find that task."),
    "v_due": ("Det her venter: {names}.", "These are waiting: {names}."),
    "v_no_thing": ("Den ting kan jeg ikke finde.", "I can't find that thing."),
    "v_warranty": (
        "Der er garanti på {thing} til {day}.",
        "{thing} is under warranty until {day}.",
    ),
    "v_claims": (
        "Du kan reklamere over fejl på {thing} indtil {day}.",
        "You can claim faults on {thing} until {day}.",
    ),
    "v_over": ("{thing} er ikke dækket mere.", "{thing} is no longer covered."),
    "v_lent": ("{to} har lånt {thing}.", "{to} has borrowed {thing}."),
    "v_not_lent": ("{thing} er ikke lånt ud.", "{thing} is not lent out."),
    "v_unknown": (
        "Jeg ved ikke, hvornår {thing} er købt.",
        "I don't know when {thing} was bought.",
    ),
}
SENTENCES = {
    "did": [
        "{task} er (skiftet|renset|afkalket|smurt|efterset|vedligeholdt)",
        "(i have|i've|we have|we've) (changed|cleaned|descaled|serviced) the {task}",
    ],
    "due": [
        "hvad (skal|trænger til at) (vedligeholdes|blive vedligeholdt|fikses)",
        "what needs (maintenance|fixing)",
    ],
    "lent": [
        "hvem har lånt {thing}",
        "who (borrowed|has borrowed) [the|my] {thing}",
    ],
    "cover": [
        "er der [stadig] garanti på {thing}",
        "(is|are) [the|my] {thing} [still] under warranty",
    ],
}
# De store maskiner, som det giver mening at foreslå med det samme
BIG = (
    ("dryer", r"dryer|tørretumbler"), ("dishwasher", r"dishwasher|opvaskemaskine"),
    ("washer", r"washer|washing machine|vaskemaskine"), ("fridge", r"fridge|refrigerator|køleskab"),
    ("oven", r"\boven\b|\bovn\b"), ("coffee", r"coffee|espresso|kaffemaskine"),
    ("vacuum", r"vacuum|støvsuger|roborock|roomba"), ("heatpump", r"heat ?pump|varmepumpe"),
    ("printer3d", r"3d.?print|bambu|prusa"),
)  # fmt: skip
RECEIPT = re.compile(r"kvit|recei|faktura|invoice|\border|\bbon\b", re.I)
READ = 3  # så mange filer får AI'en med til ét spørgsmål

type FixMateEntry = ConfigEntry[FixMate]


def file_type(data: bytes) -> str | None:
    """Slå typen op i selve filen. Det, browseren siger, bliver ikke brugt."""
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return next((mime for start, mime in MAGIC.items() if data.startswith(start)), None)


def dial(phone: str) -> str:
    """Kun det, en telefon kan ringe til."""
    return ("+" if phone.startswith("+") else "") + re.sub(r"\D", "", phone)


class FixMate:
    def __init__(self, hass: HomeAssistant, entry: FixMateEntry) -> None:
        self.hass = hass
        self.entry = entry
        self.book = Book()
        self.store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.folder = Path(hass.config.path(FILES))
        self.regrets = Undo(
            lambda: self.book, ("things", "tasks", "crafts", "contracts", "cards", "cars", "paints")
        )
        self._hidden: dict[str, CALLBACK_TYPE] = {}  # filer, der snart bliver slettet
        self._import: tuple[Path, datetime] | None = None  # en backup, der er set, men ikke valgt
        self._watched: set[str] = set()
        self._stop_watch: CALLBACK_TYPE | None = None
        self._shopping = False
        self._shop_again = dt_util.utcnow()
        self.speak = Speak(
            hass, "FixMate", SENTENCES, self.spoken, lambda: self.book.settings["voice"]
        )

    async def load(self) -> None:
        self.book = Book(await self.store.async_load(), self.hass.config.country or "DK")
        await self.hass.async_add_executor_job(self._sweep)
        self.book.roll(self.today)
        self.watch()
        self.entry.async_on_unload(self._unwatch)
        self.entry.async_on_unload(self._forget_hidden)
        self.entry.async_on_unload(self.forget_import)
        self.entry.async_on_unload(
            async_track_time_change(self.hass, self._hourly, minute=0, second=0)
        )
        self.entry.async_on_unload(
            self.hass.bus.async_listen("mobile_app_notification_action", self._pressed)
        )
        self.entry.async_on_unload(self.hass.bus.async_listen("tag_scanned", self._scanned))
        self.speak.listen()
        self.entry.async_on_unload(self.speak.stop)
        problems.Problems(self.hass, self.entry, self.problems)
        for signal in (mates.APPS, mates.NEWS):
            self.entry.async_on_unload(async_dispatcher_connect(self.hass, signal, self._mates))

    def problems(self) -> problems.Found:
        """Det, der er galt lige nu, til Reparationer."""
        out = problems.phones(self.hass, self.book.settings["phones"])
        return out | problems.entity(self.hass, "ai", "AI", self.book.settings["ai"])

    @property
    def today(self):
        return dt_util.now().date()

    def say(self, key: str, **values: Any) -> str:
        danish = (self.hass.config.language or "en").startswith("da")
        return SAY[key][0 if danish else 1].format(**values)

    async def changed(self) -> None:
        """Gem, og fortæl det til skærme og enheder."""
        self.regrets.seal()
        self.speak.listen()
        self.watch()
        self.count()
        await self.store.async_save(self.book.dump())
        self.tell()
        self.buy()

    @callback
    def tell(self) -> None:
        async_dispatcher_send(self.hass, SIGNAL)
        mates.news(self.hass, DOMAIN)

    # --- de andre Mate-apps ----------------------------------------------------------------

    def part_names(self) -> list[str]:
        names = [p["name"] for thing in self.book.things.values() for p in thing["parts"]]
        names.extend(self.book.tasks[key]["needs"] for key in self.book.waiting(self.today))
        return list(dict.fromkeys(x for x in names if x))[:100]

    @callback
    def join(self) -> None:
        self.entry.async_on_unload(
            mates.join(
                self.hass,
                DOMAIN,
                "FixMate",
                f"/{PANEL_URL}",
                today=self.for_today,
                part_names=self.part_names,
                task=self.mate_task,
                thing=self.mate_thing,
                setup=self.setup,
                use_setup=self.use_setup,
                saved=self.for_saved,
                receipt=self.mate_receipt,
                insurance=self.insurance,
                backup=self.export,
                find=self.find,
                week=self.week,
                undo=self.undo,
                look_backup=self.look_backup,
                use_backup=self.use_backup,
            )
        )

    def for_today(self) -> list[dict[str, Any]]:
        rows = []
        for key in self.book.waiting(self.today):
            task = self.book.tasks[key]
            thing = self.book.things.get(task["thing"]) or {}
            rows.append(
                {
                    "id": key,
                    "icon": "🔧",
                    "text": self.book.title(key),
                    "note": task["needs"] or task["note"],
                    "area": thing.get("area", ""),
                    "level": "now",
                    "url": f"/{PANEL_URL}" + (f"?thing={task['thing']}" if thing else ""),
                    "devices": [thing["device"]] if thing.get("device") else [],
                }
            )
        for key in self.book.overdue(self.today):
            thing = self.book.things[key]
            rows.append(
                {
                    "id": f"lent-{key}",
                    "icon": "🤝",
                    "text": self.say("lent", thing=thing["name"]),
                    "note": self._lent_text(thing["lent"]),
                    "level": "today",
                    "url": f"/{PANEL_URL}?thing={key}",
                }
            )
        rows += [
            {
                "id": f"contract-{key}",
                "icon": "📑",
                "text": self.say("contract", name=self.book.contracts[key]["name"]),
                "note": self._contract_text(self.book.contracts[key]),
                "level": "today",
                "url": f"/{PANEL_URL}?contracts=1",
            }
            for key in self.book.deciding(self.today)
        ]
        rows += [
            {
                "id": f"card-{key}",
                "icon": "🎁",
                "text": self.say("card", name=self.book.cards[key]["name"]),
                "note": self._card_text(self.book.cards[key]),
                "level": "today",
                "url": f"/{PANEL_URL}?cards=1",
            }
            for key in self.book.expiring(self.today, 7)
        ]
        rows += [
            {
                "id": f"check-{key}",
                "icon": "🚗",
                "text": self.say("check", name=self.book.cars[key]["name"]),
                "note": self._check_text(self.book.cars[key]),
                "level": "today",
                "url": f"/{PANEL_URL}?cars=1",
            }
            for key in self.book.checks(self.today, 7)
        ]
        rows += [
            {
                "id": f"tyres-{key}",
                "icon": "🚗",
                "text": self._tyres_title(key),
                "note": self._tyres_text(key),
                "level": "info",
                "url": f"/{PANEL_URL}?cars=1",
            }
            for key in self.book.tyres(self.today)
        ]
        return rows

    def _tyres_title(self, key: str) -> str:
        row = self.book.cars[key]
        want = "summer" if row["tyres"] == "winter" else "winter"
        return self.say(f"tyres_{want}", name=row["name"])

    def _tyres_text(self, key: str) -> str:
        place = self.book.cars[key]["store"]
        return self.say("tyres_text", place=place) if place else self.say("tyres_none")

    def _check_text(self, row: dict[str, Any]) -> str:
        day = date.fromisoformat(row["check"])
        return self.say("check_late" if day < self.today else "check_text", day=f"{day:%d.%m.%Y}")

    def money(self, value: float) -> str:
        text = f"{value:.2f}".removesuffix(".00")
        currency = self.hass.config.currency
        text = text.replace(".", ",") if self.danish else text
        return f"{text} {'kr.' if currency == 'DKK' else currency}"

    def _contract_text(self, row: dict[str, Any]) -> str:
        last = self.book.last_call(row)
        until = date.fromisoformat(row["until"])
        # Den fornyer sig dagen efter, perioden slutter
        day = until + timedelta(days=1) if row["renew"] else until
        what = "contract_renew" if row["renew"] else "contract_text"
        return self.say(what, last=f"{last:%d.%m.%Y}", day=f"{day:%d.%m.%Y}")

    def _card_text(self, row: dict[str, Any]) -> str:
        text = self.say("card_text", day=f"{date.fromisoformat(row['until']):%d.%m.%Y}")
        return (
            f"{text} {self.say('card_left', left=self.money(row['left']))}" if row["left"] else text
        )

    def _lent_text(self, lent: dict[str, Any]) -> str:
        day = f"{date.fromisoformat(lent['back']):%d.%m.%Y}"
        return self.say("lent_text", to=lent["to"], day=day)

    def find(self) -> list[dict[str, Any]]:
        """Alt, man kan søge i fra ✨-menuen."""
        rows = []
        for key, thing in self.book.things.items():
            to = {"url": f"/{PANEL_URL}?thing={key}"}
            about = " ".join(x for x in (thing["brand"], thing["model"]) if x)
            lent = thing["lent"]["to"] if thing["lent"] else ""
            words = " ".join(x for x in (thing["serial"], thing["shop"], thing["note"], lent) if x)
            rows.append({"icon": "🧰", "text": thing["name"], "note": about, "words": words, **to})
            rows += [{"icon": "🔩", "text": part_text(p), "note": thing["name"], **to}
                     for p in thing["parts"]]  # fmt: skip
            rows += [{"icon": "📄", "text": f["name"], "note": thing["name"], **to}
                     for f in thing["files"]]  # fmt: skip
        for key, task in self.book.tasks.items():
            to = f"?thing={task['thing']}" if task["thing"] in self.book.things else ""
            rows.append({"icon": "🔧", "text": self.book.title(key), "note": task["needs"],
                         "words": task["note"], "url": f"/{PANEL_URL}{to}"})  # fmt: skip
        for craft in self.book.crafts.values():
            about = " · ".join(x for x in (craft["trade"], craft["phone"]) if x)
            rows.append({"icon": "👷", "text": craft["name"], "note": about,
                         "words": craft["note"], "url": f"/{PANEL_URL}?crafts=1"})  # fmt: skip
        for icon, what, papers in (
            ("📑", "contracts", self.book.contracts), ("🎁", "cards", self.book.cards),
        ):  # fmt: skip
            rows += [{"icon": icon, "text": r["name"], "note": r["note"],
                      "url": f"/{PANEL_URL}?{what}=1"} for r in papers.values()]  # fmt: skip
        rows += [{"icon": "🚗", "text": c["name"], "note": c["plate"], "words": c["note"],
                  "url": f"/{PANEL_URL}?cars=1"} for c in self.book.cars.values()]  # fmt: skip
        rows += [{"icon": "🎨", "text": p["room"], "note": paint_text(p),
                  "words": f"{p['shop']} {p['note']}", "url": f"/{PANEL_URL}?paints=1"}
                 for p in self.book.paints.values()]  # fmt: skip
        return rows

    def week(self) -> list[dict[str, Any]]:
        """Service, garantier og returfrister de næste syv dage, til ugens overblik."""
        last, rows = self.today + timedelta(days=7), []
        for key in self.book.tasks:
            if (day := self.book.due(key)) and day <= last:
                rows.append({"icon": "🔧", "text": self.book.title(key), "day": day.isoformat()})
        for key, thing in self.book.things.items():
            back = date.fromisoformat(thing["back"]) if thing["back"] else None
            for what, end in {**self.book.ends(key), "back": back}.items():
                if end and self.today <= end <= last:
                    icon = {"claims": "⚖️", "warranty": "🛡️"}.get(what, "↩️")
                    text = self.say(f"{what}_week", thing=thing["name"])
                    rows.append({"icon": icon, "text": text, "day": end.isoformat()})
            lent = thing["lent"]
            if lent and lent["back"] and lent["back"] <= last.isoformat():
                text = self.say("lent_week", thing=thing["name"], to=lent["to"])
                rows.append({"icon": "🤝", "text": text, "day": lent["back"]})
        for key in self.book.deciding(self.today):
            row = self.book.contracts[key]
            if (end := self.book.last_call(row)) and end <= last:
                text = self.say("contract_week", name=row["name"])
                rows.append({"icon": "📑", "text": text, "day": end.isoformat()})
        for key in self.book.expiring(self.today, 7):
            row = self.book.cards[key]
            text = self.say("card_week", name=row["name"])
            rows.append({"icon": "🎁", "text": text, "day": row["until"]})
        for key in self.book.checks(self.today, 7):
            row = self.book.cars[key]
            text = self.say("check", name=row["name"])
            rows.append({"icon": "🚗", "text": text, "day": row["check"]})
        return rows

    def for_saved(self) -> list[dict[str, Any]]:
        month = f"{self.today:%Y-%m}"
        row = {"id": "warranty", "icon": "🛡️", "text": self.say("saved"), "guess": False}
        return [{**row, "month": self.book.saved(month), "year": self.book.saved(month[:4])}]

    def insurance(self) -> list[dict[str, Any]]:
        """Alle ting med pris og kvittering, så RoomMate kan lave en liste for hvert rum."""
        keep = ("name", "brand", "model", "serial", "price", "bought", "shop", "area", "files")
        rows = self.book.things.items()
        return [{"id": key, **{k: thing[k] for k in keep}} for key, thing in rows]

    async def mate_receipt(self, photo: bytes, ending: str) -> dict[str, str] | None:
        """Et foto af en kvittering fra scanneren. Den bliver læst, når siden åbner."""
        if len(photo) > MAX_FILE or (mime := file_type(photo)) is None:
            return None
        file_id = await self.add_file("", f"{self.say('receipt')}.{ending}", photo, mime)
        return {"url": f"/{PANEL_URL}?receipt={file_id}"}

    # --- kom i gang ------------------------------------------------------------------------

    def _machines(self) -> list[dict[str, str]]:
        """Maskiner i Home Assistant, der ikke er i servicebogen endnu."""
        have = {t["device"] for t in self.book.things.values() if t["device"]}
        found, registry = [], dr.async_get(self.hass)
        # Via integrationerne, for registret kan ikke længere læses som en dict. En enhed kan
        # høre til flere integrationer, men skal kun med én gang
        devices = {
            device.id: device
            for entry in self.hass.config_entries.async_entries()
            for device in dr.async_entries_for_config_entry(registry, entry.entry_id)
        }
        for device in devices.values():
            if device.entry_type is not None or device.disabled or device.id in have:
                continue
            name = device.name_by_user or device.name or ""
            text = f"{name} {device.model or ''}".casefold()
            kind = next((k for k, words in BIG if re.search(words, text)), "")
            if name and kind:
                row = {"name": name[:80], "kind": kind, "device": device.id}
                row.update(brand=device.manufacturer or "", model=device.model or "")
                found.append({**row, "area": device.area_id or ""})
        return found[:12]

    def setup(self) -> list[dict[str, Any]]:
        """Det, FixMate selv har fundet i Home Assistant."""
        rows = [
            {"id": m["device"], "icon": "🔧", "text": self.say("track", name=m["name"]),
             "done": False, "value": m} for m in self._machines()
        ]  # fmt: skip
        settings = self.book.settings
        chosen = {"phones": settings["phones"], "ai": settings["ai"]}
        return [*rows, *hub.setup_rows(self.hass, self.danish, chosen)]

    async def use_setup(self, ids: list[str]) -> None:
        for row in self.setup():
            if row["done"] or row["id"] not in ids:
                continue
            if row["id"] in ("phones", "ai"):
                self.book.set_settings({row["id"]: row["value"]})
            else:
                with suppress(BookError):  # servicebogen er fuld, men resten skal med
                    self.book.save_thing(row["value"])
        await self.changed()

    @property
    def danish(self) -> bool:
        return (self.hass.config.language or "en").startswith("da")

    # --- mærker på tingene -----------------------------------------------------------------

    async def _scanned(self, event: Event) -> None:
        """Et QR- eller NFC-mærke blev scannet: vis tingen på den telefon, der gjorde det."""
        tag = str(event.data.get("tag_id") or "")
        key = tag.removeprefix(TAG) if tag.startswith(TAG) else self.book.by_tag(tag)
        if (thing := self.book.things.get(key)) is None:
            return
        device = dr.async_get(self.hass).async_get(str(event.data.get("device_id") or ""))
        for entry_id in device.config_entries if device else ():
            entry = self.hass.config_entries.async_get_entry(entry_id)
            if entry is None or entry.domain != "mobile_app":
                continue
            phone = f"mobile_app_{slugify(entry.data.get('device_name') or '')}"
            url = f"/{PANEL_URL}?thing={key}"
            if str(entry.data.get("os_name") or "").casefold() == "android":
                # Android kan åbne siden med det samme. En iPhone skal have en besked at trykke på
                await self._send(
                    phone, {"message": "command_webview", "data": {"command": url}}, "now"
                )
                return
            due = [k for k in self.book.waiting(self.today) if self.book.tasks[k]["thing"] == key]
            names = listed([self.book.tasks[k]["name"] for k in due], self.danish)
            text = self.say("scan_due", names=names) if due else self.say("scanned")
            data: dict[str, Any] = {"tag": f"fixmate-scan-{key}", "url": url, "clickAction": url}
            data["actions"] = [{"action": "URI", "title": self.say("open"), "uri": url}]
            if len(due) == 1:
                data["actions"].append({"action": DONE + due[0], "title": self.say("done")})
            row = {"title": thing["name"], "message": text, "data": data}
            await self._send(phone, row, "now")
            return

    # --- spørg manualen --------------------------------------------------------------------

    async def ask(self, key: str, question: str) -> dict[str, Any]:
        """Spørg om en ting. Kvitteringer bliver aldrig sendt med."""
        if key not in self.book.things:
            raise BookError("gone")
        thing = self.book.things[key]
        files = [
            f for f in thing["files"] if not f.get("receipt") and not RECEIPT.search(f["name"])
        ]
        files.sort(key=lambda f: f["type"] != "application/pdf")
        rows = [(self.folder / f["id"], f["type"]) for f in files[:READ]]
        text = await scan.ask(self.hass, self.book.settings["ai"], thing, question, rows)
        return {"text": text, "files": [f["name"] for f in files[:READ]]}

    # --- stemme ----------------------------------------------------------------------------

    async def spoken(self, what: str, slots: dict[str, str]) -> str:
        if what == "due":
            names = [self.book.title(k) for k in self.book.waiting(self.today)][:8]
            if not names:
                return self.say("scanned")
            return self.say("v_due", names=listed(names, self.danish))
        if what == "did":
            keys = self.book.hear(slots.get("task", ""), self.today)
            if not keys:
                return self.say("v_no_task")
            if len(keys) > 1:
                names = [self.book.title(k) for k in keys[:5]]
                return self.say("v_which", names=listed(names, self.danish))
            title = self.book.title(keys[0])
            await self.done(keys[0])
            return self.say("v_did", title=title)
        wanted = slots.get("thing", "").casefold()
        for key, thing in self.book.things.items():
            name = thing["name"].casefold()
            if not wanted or not (wanted in name or wanted.startswith(name)):
                continue
            if what == "lent":
                to = thing["lent"]["to"] if thing["lent"] else ""
                return self.say("v_lent" if to else "v_not_lent", to=to, thing=thing["name"])
            if not thing["bought"]:
                return self.say("v_unknown", thing=thing["name"])
            ends = self.book.ends(key)
            for kind in ("warranty", "claims"):
                if (day := ends[kind]) and day >= self.today:
                    return self.say(f"v_{kind}", thing=thing["name"], day=f"{day:%d.%m.%Y}")
            return self.say("v_over", thing=thing["name"])
        return self.say("v_no_thing")

    async def mate_task(self, data: dict[str, Any]) -> dict[str, Any]:
        """En anden app har set en fejl. Opgaven kommer på tingen, og garantien står med."""
        registry = er.async_get(self.hass)
        entities = [registry.async_get(e) for e in data.get("entities") or []]
        devices = [e.device_id for e in entities if e and e.device_id]
        thing = self.book.match(str(data.get("thing") or ""), devices)
        note = str(data.get("note") or "")
        ends = self.book.ends(thing) if thing else {}
        for what, text in (("claims", "covered"), ("warranty", "covered_warranty")):
            if (day := ends.get(what)) and day >= self.today:
                note = f"{note} {self.say(text, day=f'{day:%d.%m.%Y}')}".strip()
                break
        name = str(data["name"])
        if not thing and data.get("thing"):  # tingen er her ikke, så navnet skal stå på opgaven
            name = f"{data['thing']}: {name}"
        try:
            key, new = self.book.ask_for(
                str(data.get("ref") or ""), name[:80], note[:1000], thing, self.today
            )
        except BookError as err:  # et nej med en grund er ikke en fejl i loggen
            raise ServiceValidationError(str(err)) from err
        if new:
            await self.changed()
        return {"id": key, "new": new, "thing": thing}

    async def mate_thing(self, data: dict[str, Any], file: bytes | None = None) -> dict[str, Any]:
        """Noget købt i en anden app. Kvitteringen kommer med, når den kan læses."""
        fields = ("name", "price", "shop", "bought", "kind")
        try:
            thing = self.book.save_thing({k: data[k] for k in fields if data.get(k) is not None})
        except BookError as err:
            raise ServiceValidationError(str(err)) from err
        await self.changed()
        if file and len(file) <= MAX_FILE and (mime := file_type(file)):
            try:
                await self.add_file(thing, str(data.get("file_name") or ""), file, mime)
            except (BookError, OSError) as err:
                _LOGGER.warning("Kvitteringen kunne ikke gemmes: %s", err)
        return {"id": thing, "url": f"/{PANEL_URL}?thing={thing}"}

    @callback
    def _mates(self, domain: str = "") -> None:
        """En app er kommet, gået eller har nyt. Kun tællerne er vigtige her."""
        if domain == DOMAIN:
            return
        if self.count():
            self.hass.async_create_task(self.changed(), eager_start=False)
        elif not domain:
            async_dispatcher_send(self.hass, SIGNAL)
            self.buy()

    def counters(self) -> dict[str, dict[str, Any]]:
        """Alt, de andre apps tæller: "wattmate:<maskine>:runs" -> navn og stand."""
        found = {}
        for domain, rows in mates.ask(self.hass, "counts", DOMAIN).items():
            for row in rows:
                key = f"{domain}:{row.get('id')}:{row.get('unit')}"
                value = row.get("value")
                if COUNTER.match(key) and isinstance(value, int | float) and value >= 0:
                    found[key] = {**row, "id": key, "app": domain}
        return found

    @callback
    def count(self) -> bool:
        if not any(t["count"] for t in self.book.tasks.values()):
            return False
        now = self.counters()
        return any(
            [
                self.book.counted(k, now[t["count"]]["value"], self.today)
                for k, t in list(self.book.tasks.items())
                if t["count"] in now
            ]
        )

    def public(self) -> dict[str, Any]:
        return {
            **self.book.public(self.today),
            "mates": mates.apps(self.hass, DOMAIN),
            "counters": list(self.counters().values()),
            "can_shop": self.can_shop,
        }

    # --- indkøb ----------------------------------------------------------------------------

    @property
    def can_shop(self) -> bool:
        """Den liste, man selv har valgt, eller MenuMates fælles."""
        return bool(self.book.settings["list"]) or mates.has(self.hass, "menumate", "shop")

    @callback
    def buy(self) -> None:
        """Det, de næste opgaver skal bruge, kommer selv på listen."""
        ready = self.book.settings["auto_shop"] and self.can_shop and not self._shopping
        if not ready or dt_util.utcnow() < self._shop_again:
            return
        if keys := self.book.buy(self.today):
            self._shopping = True
            self.entry.async_create_background_task(self.hass, self._buy(keys), "fixmate shop")

    async def _buy(self, keys: list[str]) -> None:
        bought = False
        try:
            there = await self._on_list()
            for key in keys:
                task = self.book.tasks.get(key)
                if task is None:
                    continue
                text = self.book.wants(key)
                if text.casefold() in there or await self.shop(text, quiet=True):
                    there.add(text.casefold())
                    task["shopped"] = bought = True
                else:  # listen svarer ikke, så vent lidt med at prøve igen
                    self._shop_again = dt_util.utcnow() + timedelta(hours=1)
                    break
        finally:
            self._shopping = False
        if bought:
            await self.store.async_save(self.book.dump())
            self.tell()

    async def _on_list(self) -> set[str]:
        """Det, der allerede står på den valgte liste. MenuMate holder selv øje med sin."""
        if not (entity := self.book.settings["list"]):
            return set()
        try:
            answer = await self.hass.services.async_call(
                "todo",
                "get_items",
                {"entity_id": entity, "status": "needs_action"},
                blocking=True,
                return_response=True,
            )
        except Exception:  # listen kan være en andens integration
            return set()
        rows = ((answer or {}).get(entity) or {}).get("items") or []
        return {str(r.get("summary") or "").casefold() for r in rows}

    # --- følere ----------------------------------------------------------------------------

    @callback
    def watch(self) -> None:
        """Følg de følere, opgaverne bruger, og læs dem med det samme."""
        wanted = {t["entity"] for t in self.book.tasks.values() if t["entity"]}
        if wanted != self._watched:
            self._unwatch()
            self._watched = wanted
            if wanted:
                self._stop_watch = async_track_state_change_event(self.hass, wanted, self._moved)
        for entity in wanted:
            self._read(entity)

    @callback
    def _unwatch(self) -> None:
        if self._stop_watch:
            self._stop_watch()
        self._stop_watch = None
        self._watched = set()

    def _read(self, entity: str) -> bool:
        state = self.hass.states.get(entity)
        try:
            value = float(state.state) if state else None
        except ValueError:  # "unavailable" og "unknown" er ikke en måling
            value = None
        if value is not None and value != value:  # nan
            value = None
        tasks = [k for k, t in self.book.tasks.items() if t["entity"] == entity]
        return any([self.book.feel(k, value, self.today) for k in tasks])

    async def _moved(self, event: Event[EventStateChangedData]) -> None:
        if self._read(event.data["entity_id"]):
            await self.changed()

    # --- beskeder --------------------------------------------------------------------------

    async def _hourly(self, now: datetime) -> None:
        moved = self.book.roll(self.today)
        if dt_util.as_local(now).hour == self.book.settings["hour"]:
            await self.remind()
        if self._import and now - self._import[1] > timedelta(hours=1):
            await self.forget_import()
        gone = self.book.drop_loose(self.today)
        if gone or self.count() or moved:
            await self.changed()
            await self.drop_files(gone)
        self.buy()
        self.tell()  # efter midnat er der en dag mindre til alt

    async def remind(self) -> None:
        """Dagens besked. Uden en telefon huskes intet, så den første telefon får det hele."""
        has = self.hass.services.has_service
        if not any(has("notify", phone) for phone in self.book.settings["phones"]):
            return
        tasks, ending = self.book.news(self.today)
        # Alle tekster laves først, for noget kan blive rettet eller fjernet, mens der sendes
        ends = []
        for key, what in ending:
            thing, day = self.book.things[key], self.book.ends(key)[what]
            text = self.say(what, thing=thing["name"], day=f"{day:%d.%m.%Y}")
            if thing[what] is None:
                text += self.say("guess")
            ends.append(("FixMate", text, f"fixmate-{what}-{key}"))
        back = self.book.going_back(self.today)
        for key in back:
            thing = self.book.things[key]
            day = f"{date.fromisoformat(thing['back']):%d.%m.%Y}"
            text = self.say("back_text", day=day)
            ends.append((self.say("back", thing=thing["name"]), text, f"fixmate-back-{key}"))
        lent = self.book.ask_back(self.today)
        home = []
        for key in lent:
            thing = self.book.things[key]
            title, text = self.say("lent", thing=thing["name"]), self._lent_text(thing["lent"])
            actions = [{"action": HOME + key, "title": self.say("home")}]
            home.append((title, text, f"fixmate-lent-{key}", actions))
        deciding, cards = self.book.paper_news(self.today)
        for key in deciding:
            row = self.book.contracts[key]
            actions = [{"action": KEEP + key, "title": self.say("keep")}]
            if row["phone"]:
                call = {"action": "URI", "uri": f"tel:{dial(row['phone'])}"}
                actions.append({**call, "title": self.say("call", name=row["name"])})
            title = self.say("contract", name=row["name"])
            home.append((title, self._contract_text(row), f"fixmate-contract-{key}", actions))
        for key in cards:
            row = self.book.cards[key]
            title = self.say("card", name=row["name"])
            ends.append((title, self._card_text(row), f"fixmate-card-{key}"))
        cars = self.book.car_news(self.today)
        for key in cars:
            row = self.book.cars[key]
            actions = [{"action": CHECKED + key, "title": self.say("check_did")}]
            title = self.say("check", name=row["name"])
            home.append((title, self._check_text(row), f"fixmate-check-{key}", actions))
        known = [r["tyre_told"] for r in self.book.cars.values()]
        tyres = self.book.tyre_news(self.today)
        season = known != [r["tyre_told"] for r in self.book.cars.values()]
        for key in tyres:
            on = self.book.cars[key]["tyres"]
            actions = [{"action": f"{SWAPPED}{on}_{key}", "title": self.say("tyres_did")}]
            title, note = self._tyres_title(key), self._tyres_text(key)
            home.append((title, note, f"fixmate-tyres-{key}", actions))
        if len(tasks) > SINGLE:
            names = "\n".join(f"• {self.book.title(k)}" for k in tasks[:10])
            await self._push(self.say("many", n=len(tasks)), names, "fixmate")
        else:
            rows = []
            for key in tasks:
                actions = [
                    {"action": DONE + key, "title": self.say("done")},
                    {"action": LATER + key, "title": self.say("later")},
                ]
                craft = self.book.crafts.get(self.book.tasks[key]["craft"])
                if craft and craft["phone"]:
                    call = {"action": "URI", "uri": f"tel:{dial(craft['phone'])}"}
                    actions.append({**call, "title": self.say("call", name=craft["name"])})
                title = self.say("due", title=self.book.title(key))
                note = self.book.tasks[key]["note"] or self.book.wants(key) or "FixMate"
                rows.append((title, note, f"fixmate-{key}", actions))
            for row in rows:
                await self._push(*row)
        for row in (*ends, *home):
            await self._push(*row)
        if tasks or ending or back or lent or deciding or cards or cars or season:
            await self.changed()

    async def test(self) -> int:
        return await self._push("FixMate", "🔧 ✓", "fixmate-test", level="now")

    async def _push(
        self,
        title: str,
        message: str,
        tag: str,
        actions: list[dict[str, str]] | None = None,
        level: str = "normal",
    ) -> int:
        """Send til de valgte telefoner. Svarer med, hvor mange der fik den."""
        data: dict[str, Any] = {"tag": tag, "url": "/fixmate", "clickAction": "/fixmate"}
        if actions:
            data["actions"] = actions
        row = {"title": title, "message": message, "data": data}
        sent = [await self._send(p, row, level) for p in self.book.settings["phones"]]
        return sum(sent)

    async def _send(self, phone: str, row: dict[str, Any], level: str) -> bool:
        if not self.hass.services.has_service("notify", phone):
            return False
        try:
            await post.send(self.hass, phone, row, level)
        except HomeAssistantError as err:
            _LOGGER.warning("Beskeden til %s kunne ikke sendes: %s", phone, err)
            return False
        return True

    async def _clear(self, key: str) -> None:
        for phone in self.book.settings["phones"]:
            if self.hass.services.has_service("notify", phone):
                gone = {"message": "clear_notification", "data": {"tag": f"fixmate-{key}"}}
                try:
                    await post.send(self.hass, phone, gone, "now")
                except (HomeAssistantError, vol.Invalid) as err:
                    _LOGGER.warning("Beskeden på %s kunne ikke fjernes: %s", phone, err)

    async def _pressed(self, event: Event) -> None:
        action = str(event.data.get("action") or "")
        if action.startswith(HOME) and (key := action.removeprefix(HOME)) in self.book.things:
            if self.book.things[key]["lent"]:
                await self.home(key)
            return
        if action.startswith(KEEP):
            if (key := action.removeprefix(KEEP)) in self.book.deciding(self.today):
                await self.keep(key)
            return
        if action.startswith(CHECKED):
            # Et tryk på en gammel besked må ikke flytte det næste syn
            if (key := action.removeprefix(CHECKED)) in self.book.checks(self.today):
                await self.checked(key)
            return
        if action.startswith(SWAPPED):
            on, _, key = action.removeprefix(SWAPPED).partition("_")
            if key in self.book.tyres(self.today) and self.book.cars[key]["tyres"] == on:
                await self.swap(key, {})
            return
        for start, act in ((DONE, self.done), (LATER, self.later)):
            key = action.removeprefix(start)
            # Trykket kan komme fra en gammel besked, så opgaven skal stadig vente
            if key != action and key in self.book.waiting(self.today):
                await act(key)

    # --- det, man kan gøre -----------------------------------------------------------------

    async def done(
        self, key: str, cost: Any = None, note: Any = "", day: Any = None, saved: Any = None
    ) -> None:
        told = self.book.tasks.get(key, {}).get("told")
        old = self.book.done(key, self.today, cost, note, day, saved)
        self.hass.bus.async_fire(EVENT_DONE, {"task": key, "name": self.book.title(key)})
        await self.changed()
        await self.drop_files(old)
        if told:
            await self._clear(key)

    async def later(self, key: str, days: int = 7) -> None:
        told = self.book.tasks.get(key, {}).get("told")
        self.book.later(key, self.today, days)
        await self.changed()
        if told:
            await self._clear(key)

    async def home(self, key: str) -> None:
        """Det udlånte er kommet tilbage."""
        self.book.home_again(key)
        await self.changed()
        await self._clear(f"lent-{key}")

    async def keep(self, key: str) -> None:
        """Abonnementet skal fortsætte."""
        self.book.keep(key)
        await self.changed()
        await self._clear(f"contract-{key}")

    async def swap(self, key: str, raw: dict[str, Any]) -> None:
        """De andre hjul er sat på."""
        self.book.swap(key, raw, self.today)
        await self.changed()
        await self._clear(f"tyres-{key}")

    async def checked(self, key: str) -> None:
        """Bilen er synet, og der er en ny dag til næste gang."""
        self.book.checked(key, self.today)
        await self.changed()
        await self._clear(f"check-{key}")

    async def shop(self, text: str, quiet: bool = False) -> bool:
        """Sæt varen på den valgte liste eller på MenuMates."""
        if not self.book.settings["list"]:
            done = await mates.call(self.hass, "menumate", "shop", "FixMate", text)
            if not done and not quiet:
                raise BookError("failed")
            return bool(done)
        try:
            await self.hass.services.async_call(
                "todo",
                "add_item",
                {"entity_id": self.book.settings["list"], "item": text},
                blocking=True,
            )
        except Exception as err:  # listen kan være en andens integration
            if not quiet:
                raise
            _LOGGER.warning("%s kunne ikke komme på listen: %s", text, err)
            return False
        return True

    # --- filer -----------------------------------------------------------------------------

    async def add_file(self, thing: str, name: str, data: bytes, mime: str) -> str:
        """Til en ting, eller uden en ting som en kvittering, der skal læses først."""
        if thing:
            file_id = self.book.add_file(thing, name, mime)
        else:
            file_id = self.book.add_loose(name, mime, self.today)
        try:
            await self.hass.async_add_executor_job(self._write, file_id, data)
        except OSError:
            if thing:
                self.book.remove_file(file_id, thing)
            else:
                self.book.drop_loose(file_id=file_id)
            raise
        await self.changed()
        return file_id

    async def add_pic(self, task: str, name: str, data: bytes, mime: str, after: bool) -> str:
        """Et billede fra før eller efter. Det hører til næste gang, opgaven bliver lavet."""
        file_id = self.book.add_pic(task, name, mime, after)
        try:
            await self.hass.async_add_executor_job(self._write, file_id, data)
        except OSError:
            with suppress(BookError):  # opgaven er slettet imens
                self.book.remove_pic(task, file_id)
            raise
        await self.changed()
        return file_id

    def _write(self, file_id: str, data: bytes) -> None:
        self.folder.mkdir(exist_ok=True)
        (self.folder / file_id).write_bytes(data)

    # --- backup ----------------------------------------------------------------------------

    async def export(self) -> Path:
        """Lav en backup i en midlertidig mappe. Den, der kalder, sletter mappen bagefter."""
        data = self.book.dump()
        text = Book(data).dump()  # en kopi, så intet ændrer sig, mens der skrives

        def make() -> Path:
            path = Path(tempfile.mkdtemp(prefix="fixmate-")) / "backup.zip"
            try:
                backup.write(path, text, self.folder, dt_util.now())
            except OSError:
                backup.clean(path.parent)
                raise
            return path

        return await self.hass.async_add_executor_job(make)

    async def look(self, path: Path) -> dict[str, Any]:
        """Se, hvad der er i en backup. Filen huskes, til man har valgt."""
        found = await self.hass.async_add_executor_job(
            backup.look, path, self.book.home, self.today
        )
        await self.forget_import()
        self._import = (path, dt_util.utcnow())
        return found[1]

    async def forget_import(self) -> None:
        if self._import:
            path, self._import = self._import[0], None
            await self.hass.async_add_executor_job(backup.clean, path.parent)

    async def use_import(self, replace: bool) -> None:
        """Hent den backup, der lige er set. Går noget galt, er alt, som det var."""
        if self._import is None:
            raise BookError("gone")
        path = self._import[0]
        run = self.hass.async_add_executor_job
        new, _ = await run(backup.look, path, self.book.home, self.today)
        wanted = new.files()
        done = await run(backup.unpack, path, self.folder, wanted, file_type)
        there = await run(lambda: {f for f in wanted if (self.folder / f).is_file()})
        before = self.book.files()
        for thing in new.things.values():  # en fil, der mangler i backuppen, skal ikke stå der
            thing["files"] = [f for f in thing["files"] if f["id"] in there]
        for task in new.tasks.values():
            for row in (task, *task["history"]):
                if row.get("pics"):
                    row["pics"] = [p for p in row["pics"] if p["id"] in there]
        try:
            if replace:
                new.loose = self.book.loose
                self.book = new
            else:
                self.book.add_missing(new)
        except BookError:
            await self.drop_files(sorted(done - before))
            raise
        await self.changed()
        await self.drop_files(sorted((before | done) - self.book.files()))
        await self.forget_import()

    async def look_backup(self, path: Path) -> str:
        """Til den samlede backup af alle Mate-apps."""
        try:
            _, found = await self.hass.async_add_executor_job(
                backup.look, path, self.book.home, self.today
            )
        except BookError as err:
            raise copies.CopyError(str(err)) from err
        return self.say("backup", **{k: found[k] for k in ("things", "tasks", "files")})

    async def use_backup(self, path: Path) -> bool:
        try:
            await self.look(path)
            await self.use_import(True)
        except BookError as err:
            raise copies.CopyError(str(err)) from err
        return True

    async def hide_files(self, ids: list[str]) -> None:
        """Slet dem først, når det ikke kan fortrydes mere. Imens hedder de noget andet."""
        if not ids:
            return

        def hide() -> None:
            for file_id in ids:
                with suppress(OSError):  # den er der ikke
                    (self.folder / file_id).rename(self.folder / f"{file_id}{GONE}")

        await self.hass.async_add_executor_job(hide)

        async def later(_now: datetime) -> None:
            self._hidden.pop(ids[0], None)
            await self.drop_files([f"{i}{GONE}" for i in ids])

        if old := self._hidden.pop(ids[0], None):
            old()
        self._hidden[ids[0]] = async_call_later(self.hass, REGRET + 60, later)

    @callback
    def _forget_hidden(self) -> None:
        while self._hidden:
            self._hidden.popitem()[1]()

    def _sweep(self) -> None:
        """Blev Home Assistant genstartet, før de var slettet, sker det nu."""
        for file in self.folder.glob(f"*{GONE}"):
            file.unlink(missing_ok=True)

    async def undo(self, key: Any) -> bool:
        """Læg det, der lige blev slettet, tilbage, og filerne med."""
        if not self.regrets.use(key):
            return False
        self.book.let_go()

        def show() -> None:
            for file_id in self.book.files():
                with suppress(OSError):  # den var ikke slettet
                    (self.folder / f"{file_id}{GONE}").rename(self.folder / file_id)

        await self.hass.async_add_executor_job(show)
        await self.changed()
        return True

    async def drop_files(self, ids: list[str]) -> None:
        def remove() -> None:
            for file_id in ids:
                (self.folder / file_id).unlink(missing_ok=True)

        await self.hass.async_add_executor_job(remove)
