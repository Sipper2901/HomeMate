"""Baren i Home Assistant: gemmer, henter fra MenuMate og giver besked, når noget ændres."""

from __future__ import annotations

import logging
import random
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_SERVICE_REGISTERED, EVENT_SERVICE_REMOVED
from homeassistant.core import Event, EventStateChangedData, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import copies, hub, mates, post, problems
from .bar import SIZE, Bar, BarError, from_menumate, match_offers, menumate_change, new_id, norm
from .const import (
    DOMAIN,
    EVENT_DRINK_MADE,
    EVENT_LOW,
    EVENT_WISH,
    PHOTO_KEY,
    SIGNAL,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .guest import Guests
from .undo import Undo
from .voice import Voice

_LOGGER = logging.getLogger(__name__)
MENUMATE = "menumate"
MAX_PHOTO = 160_000
MAX_PHOTOS = 700
SOON, OLD = 0.75, 2  # så stor en del af holdbarheden er gået, når der bliver sagt til
BACKUP = 1  # udgaven af indholdet i den samlede backup

type BarMateEntry = ConfigEntry[BarMate]


def _photo(image: Any) -> bool:
    return (
        isinstance(image, str)
        and len(image) <= MAX_PHOTO
        and image.startswith("data:image/jpeg;base64,/9j/")
    )


class BarMate:
    """Én bar."""

    def __init__(self, hass: HomeAssistant, entry: BarMateEntry, catalog: dict[str, Any]) -> None:
        self.hass = hass
        self.entry = entry
        self.catalog = catalog
        self.bar = Bar(catalog)
        self.open = False
        self.kitchen: list[dict[str, Any]] = []
        self.photos: dict[str, str] = {}
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._photo_store: Store[dict[str, str]] = Store(hass, STORAGE_VERSION, PHOTO_KEY)
        self._pantry: str | None = None
        self._stop_pantry: Callable[[], None] | None = None
        self._low: dict[str, bool] = {}
        self._told: dict[str, str] = {}  # hvornår der sidst blev sagt til
        self._ready: list[dict[str, Any]] | None = None
        self.guests = Guests(self)
        self.voice = Voice(self)
        self.regrets = Undo(lambda: self.bar, ("data",))

    async def load(self) -> None:
        stored = await self._store.async_load()
        self.bar = Bar(self.catalog, stored)
        self.guests.load((stored or {}).get("guest"))
        if stored is None and (name := self.entry.data.get("name", "").strip()):
            self.bar.settings({"name": name})
        # En genstart midt i festen lukker ikke baren. Scenen startes ikke igen.
        self.open = bool((stored or {}).get("open"))
        self.watch_low()
        photos = await self._photo_store.async_load() or {}
        used = self._used_photos()
        self.photos = {key: photo for key, photo in photos.items() if key in used}
        self.watch_menumate()
        self.entry.async_on_unload(
            self.hass.bus.async_listen(er.EVENT_ENTITY_REGISTRY_UPDATED, self._registry_changed)
        )
        for event in (EVENT_SERVICE_REGISTERED, EVENT_SERVICE_REMOVED):
            self.entry.async_on_unload(self.hass.bus.async_listen(event, self._service_changed))
        self.entry.async_on_unload(self._forget_pantry)
        self.voice.listen()
        self.entry.async_on_unload(self.voice.stop)
        problems.Problems(self.hass, self.entry, self.problems)

    def problems(self) -> problems.Found:
        """Det, der er galt lige nu, til Reparationer."""
        out = problems.phones(self.hass, self.settings["phones"])
        return out | problems.entity(self.hass, "ai", "AI", self.settings["ai"])

    def _used_photos(self) -> set[str]:
        data = self.bar.data
        rows = [*data["items"], *data["ratings"].values(), *data["codes"].values()]
        return {row["photo"] for row in rows if row.get("photo")}

    async def changed(self) -> None:
        self.regrets.seal()
        self.bar.sync_night(self.open, dt_util.now().replace(microsecond=0), new_id())
        # Gæstelinket ligger ved siden af baren, så det aldrig kommer med i en sikkerhedskopi
        await self._store.async_save(
            {**self.bar.data, "guest": self.guests.save(), "open": self.open}
        )
        self.tell()
        self._tell_low()

    # ---- næsten tom ----

    @callback
    def watch_low(self) -> None:
        """Begynd forfra, så en ny grænse eller en hentet bar ikke giver en bunke beskeder."""
        self._low = self.bar.runs_out()

    @callback
    def _tell_low(self) -> None:
        """Sig til én gang, når noget er ved at slippe op."""
        before, self._low = self._low, self.bar.runs_out()
        today = dt_util.now().date().isoformat()
        rows: dict[str, dict[str, Any]] = {}
        for item in self.bar.data["items"]:
            key = item["id"]
            if not self._low.get(key) or before.get(key) is not False:
                continue  # en ny flaske, der sættes på hylden næsten tom, er ikke en nyhed
            if self._told.get(key) == today:
                continue  # fortrudt og lavet igen
            self._told[key] = today
            alone = item["kind"] == "other" or self.bar.favorite(item)
            same = key if alone else item["kind"]
            if same not in rows or item["left"] > rows[same]["left"]:
                rows[same] = item
        for item in rows.values():
            self.hass.bus.async_fire(
                EVENT_LOW, {k: item[k] for k in ("id", "name", "kind", "left", "size")}
            )
            if self.settings["low_tell"]:
                self._notify(self._low_message(item))
        if rows and self.settings["low_shop"] and self._shopping_target():
            names = [self._shop_name(item) for item in rows.values()]
            self.hass.async_create_task(self._shop_low(names), eager_start=False)

    def _low_message(self, item: dict[str, Any]) -> dict[str, Any]:
        danish, empty = self.language() == "da", item["left"] <= 0
        text = ("er tom." if empty else "er næsten tom.") if danish else None
        text = text or ("is empty." if empty else "is running low.")
        if self.bar.favorite(item):
            text += (
                " Det er en af jeres favoritter." if danish else " It is one of your favourites."
            )
        return {
            "title": self.settings["name"],
            "message": f"{item['name']} {text}",
            "data": {
                "tag": f"barmate-low-{item['id']}",
                "group": "barmate",
                "url": "/barmate",
                "clickAction": "/barmate",
            },
        }

    def _shop_name(self, item: dict[str, Any]) -> str:
        if self.bar.kinds[item["kind"]]["u"] != "cl" or SIZE.search(item["name"]):
            return item["name"]
        size = f"{item['size']:g} cl".replace(".", ",")
        return f"{item['name'][:68]} {size}"

    async def _shop_low(self, names: list[str]) -> None:
        try:
            await self.shop(names)
        except Exception as err:  # listen kan være en andens integration
            _LOGGER.warning("Kunne ikke skrive på indkøbslisten: %s", err)

    @callback
    def tell(self) -> None:
        self._ready = None
        async_dispatcher_send(self.hass, SIGNAL)
        mates.news(self.hass, DOMAIN)

    def pairing(self, dish: str) -> list[str]:
        match = self.bar.pair_food(dish, self.extra) or {}
        choices = [self.title(r) for r in match.get("drinks", [])]
        if bottle := match.get("bottle"):
            choices.insert(0, bottle["name"])
        zero = next((self.title(r) for r in self.ready() if "zero" in r["tags"]), "")
        if zero:
            choices.append(
                ("Alkoholfrit · " if self.language() == "da" else "Alcohol-free · ") + zero
            )
        return choices

    @callback
    def join(self) -> None:
        """Sig til de andre Mate-apps, at baren er her."""
        self.entry.async_on_unload(
            mates.join(
                self.hass,
                DOMAIN,
                "BarMate",
                "/barmate",
                today=self.for_today,
                pairing=self.pairing,
                night=self.for_night,
                trip=self.trip,
                party=self.party,
                setup=self.setup,
                use_setup=self.use_setup,
                backup=self.save_backup,
                look_backup=self.look_backup,
                use_backup=self.use_backup,
                find=self.find,
                week=self.week,
                undo=self.undo,
            )
        )

    async def trip(self, on: bool, back: Any = None) -> list[str]:
        """Baren lukkes, når I rejser. I åbner den selv igen."""
        if not on or not self.open:
            return []
        await self.set_open(False)
        return ["Baren er lukket" if self.language() == "da" else "The bar is closed"]

    async def party(self, data: Mapping[str, Any]) -> list[str]:
        """Gæster i aften: hvad kan baren byde på, og hvad mangler der?"""
        danish = self.language() == "da"
        adults, children = int(data.get("adults") or 0), int(data.get("children") or 0)
        drinks = self.bar.party_drinks(adults, children, 2, self.ready(), [])
        if not drinks or not (self.bar.data["items"] or self.extra):
            return []  # en tom bar har ikke noget at sige
        names = ", ".join(self.title(recipe) for recipe, _ in drinks)
        lines = [f"Baren foreslår {names}" if danish else f"The bar suggests {names}"]
        kinds, lang = self.bar.kinds, "da" if danish else "en"
        if buy := [
            kinds[kind][lang].lower() for kind, _ in self.bar.party(drinks, self.extra)["buy"]
        ]:
            text = ", ".join(buy)
            lines.append(
                f"Til drinks mangler {text}" if danish else f"For the drinks you need {text}"
            )
        return lines

    def setup(self) -> list[dict[str, Any]]:
        settings = self.settings
        chosen = {"phones": settings["phones"], "ai": settings["ai"]}
        return hub.setup_rows(self.hass, self.language() == "da", chosen)

    async def use_setup(self, ids: list[str]) -> None:
        new = {r["id"]: r["value"] for r in self.setup() if r["id"] in ids and not r["done"]}
        self.bar.settings(new)
        await self.changed()

    def for_today(self) -> list[dict[str, Any]]:
        """Bestillinger, der venter, mens baren er åben."""
        orders = self.bar.orders() if self.open else []
        rest = [*self._birthdays(), *self.drink_soon()]
        if not orders:
            return rest
        danish, n = self.language() == "da", len(orders)
        one, many = ("drink venter", "drinks venter") if danish else ("drink", "drinks")
        text = f"{n} {one if n == 1 else many}" + ("" if danish else " waiting")
        names = list(dict.fromkeys(w["who"] for w in orders if w.get("who")))
        row = {"id": "orders", "icon": "🍸", "text": text, "note": ", ".join(names[:4])}
        return [{**row, "level": "now", "url": "/barmate#board"}, *rest]

    def for_night(self) -> list[dict[str, Any]]:
        text = "Baren er stadig åben" if self.language() == "da" else "The bar is still open"
        return [{"icon": "🍸", "text": text}] if self.open else []

    def drink_soon(self) -> list[dict[str, Any]]:
        """Den åbne flaske, der snart taber smagen, og hvad den kan bruges til."""
        danish, today = self.language() == "da", dt_util.now().date()
        for item, days in self.bar.drink_first(today):
            late = days / self.bar.kinds[item["kind"]].get("life", 365)
            if not SOON <= late <= OLD:
                continue
            uses = [
                self.title(r)
                for r in self.ready()
                if any(u["id"] == item["id"] for u in self.bar.plan(r, 1, self.extra)["used"])
            ][:3]
            text = f"Drik snart: {item['name']}" if danish else f"Drink soon: {item['name']}"
            note = f"Åbnet for {days} dage siden" if danish else f"Opened {days} days ago"
            if uses:
                note += (". Prøv " if danish else ". Try ") + ", ".join(uses)
            return [{"id": f"soon-{item['id']}", "icon": "🍸", "text": text, "note": note,
                     "level": "info", "url": "/barmate"}]  # fmt: skip
        return []

    def week(self) -> list[dict[str, Any]]:
        """Til ugens overblik i ✨-menuen."""
        day = dt_util.now().date().isoformat()
        return [{"icon": r["icon"], "text": r["text"], "day": day} for r in self.drink_soon()]

    def _birthdays(self) -> list[dict[str, Any]]:
        """Er der snart fødselsdag i PostMate, så foreslår baren drinks og det, der mangler."""
        rows, danish = [], self.language() == "da"
        for row in mates.ask(self.hass, "birthdays").get("postmate", []):
            if row["days"] > 3 or not (self.bar.data["items"] or self.extra):
                continue
            child = bool(row["age"]) and row["age"] < 18
            guests = (0, 6) if child else (6, 0)
            drinks = self.bar.party_drinks(*guests, 2, self.ready(), [])
            if not drinks:
                continue
            names = ", ".join(self.title(recipe) for recipe, _ in drinks)
            buy = [self.bar.kinds[kind]["da" if danish else "en"].lower()
                   for kind, _ in self.bar.party(drinks, self.extra)["buy"]]  # fmt: skip
            text = f"Drinks til {row['name']}: {names}" if danish else f"For {row['name']}: {names}"
            note = ("Mangler " if danish else "Missing: ") + ", ".join(buy) if buy else ""
            rows.append({"id": f"birthday-{row['id']}", "icon": "🎂", "text": text, "note": note,
                         "level": "info", "url": "/barmate"})  # fmt: skip
        return rows

    def find(self) -> list[dict[str, Any]]:
        """Flasker og drinks, til søgningen i ✨-menuen."""
        danish, kinds = self.language() == "da", self.bar.kinds
        rows = [
            {"icon": "🍾", "text": i["name"], "note": kinds[i["kind"]]["da" if danish else "en"],
             "url": "/barmate"}
            for i in self.bar.data["items"]
        ]  # fmt: skip
        rows += [
            {"icon": "🍸", "text": self.title(r), "note": "Drink", "url": "/barmate",
             "words": " ".join(kinds[p[0]]["da" if danish else "en"] for p in r["ing"]
                               if p[0] in kinds)}
            for r in self.bar.recipes
        ]  # fmt: skip
        return rows

    async def undo(self, key: Any) -> bool:
        """Læg det, der lige blev slettet, tilbage."""
        if not self.regrets.use(key):
            return False
        self.watch_low()
        await self.changed()
        return True

    def ready(self) -> list[dict[str, Any]]:
        """Drinks, der kan laves nu. Regnes kun ud igen, når noget er ændret."""
        if self._ready is None:
            self._ready = self.bar.can_make(self.extra)
        return self._ready

    # ---- MenuMate ----

    @property
    def settings(self) -> dict[str, Any]:
        return self.bar.data["settings"]

    @property
    def extra(self) -> list[dict[str, Any]]:
        """Det, køkkenet kan bidrage med. Tomt, når forbindelsen er slået fra."""
        if not self.settings["menumate"]:
            return []
        return [i for i in self.kitchen if i["id"] not in self.settings["exclude"]]

    def _find_pantry(self) -> str | None:
        for entity in er.async_get(self.hass).entities.values():
            if (
                entity.platform == MENUMATE
                and entity.domain == "sensor"
                and entity.unique_id.endswith("_pantry")
            ):
                return entity.entity_id
        return None

    @callback
    def _registry_changed(self, event: Event[Any]) -> None:
        # Der kan komme tusindvis af de her under opstart, så kun MenuMates egne undersøges
        entity_id = event.data["entity_id"]
        entity = er.async_get(self.hass).async_get(entity_id)
        known = self._pantry in (entity_id, event.data.get("old_entity_id"))
        if not known and (entity is None or entity.platform != MENUMATE):
            return
        if self._find_pantry() != self._pantry:
            self.watch_menumate()
            self.tell()

    @callback
    def _service_changed(self, event: Event[Any]) -> None:
        """MenuMate er startet eller stoppet, så indkøbslisten kan være kommet eller gået."""
        domain, service = event.data["domain"], event.data["service"]
        if (domain == MENUMATE and service in ("add_shopping_item", "find_offers")) or (
            domain == "notify" and service.startswith("mobile_app_")
        ):
            self.tell()

    @callback
    def _forget_pantry(self) -> None:
        if self._stop_pantry:
            self._stop_pantry()
            self._stop_pantry = None

    @callback
    def watch_menumate(self) -> None:
        """Følg MenuMates lager, hvis den er installeret."""
        self._forget_pantry()
        self._pantry = self._find_pantry()
        self.kitchen = []
        if self._pantry is None:
            return
        self._read_pantry(self.hass.states.get(self._pantry))
        self._stop_pantry = async_track_state_change_event(
            self.hass, self._pantry, self._pantry_changed
        )

    @callback
    def _read_pantry(self, state: Any) -> None:
        self.kitchen = from_menumate(self.catalog, state.attributes.get("items") if state else [])

    @callback
    def _pantry_changed(self, event: Event[EventStateChangedData]) -> None:
        before = self.kitchen
        self._read_pantry(event.data["new_state"])
        if before != self.kitchen:
            self.tell()

    # ---- det, skærmen skal bruge ----

    def _entities(self, domain: str) -> list[dict[str, str]]:
        states = self.hass.states.async_all(domain)
        return sorted(
            ({"id": s.entity_id, "name": str(s.name)} for s in states), key=lambda e: e["name"]
        )

    def _phones(self) -> list[dict[str, str]]:
        """Telefoner med Home Assistants app."""
        found = self.hass.services.async_services_for_domain("notify")
        return [
            {"id": name, "name": name.removeprefix("mobile_app_").replace("_", " ").capitalize()}
            for name in sorted(found)
            if name.startswith("mobile_app_")
        ]

    def _has_menumate(self) -> bool:
        return self.hass.services.has_service(MENUMATE, "add_shopping_item")

    def public(self) -> dict[str, Any]:
        return {
            # De lærte stregkoder kan fylde meget, så skærmen spørger, når den skal bruge en
            "bar": {key: rows for key, rows in self.bar.data.items() if key != "codes"},
            "kitchen": self.extra,
            "kitchen_all": [{"id": i["id"], "name": i["name"]} for i in self.kitchen],
            "open": self.open,
            "guest": self.guests.public(),
            "tasting": self.guests.tasting.public(),
            "tastings": self.guests.tasting.old,
            "links": {
                "menumate": self._has_menumate(),
                "shopping": self._shopping_target() is not None,
                "offers": self._has_offers(),
                "phones": self._phones(),
                "ai": self._entities("ai_task"),
                "todo": self._entities("todo"),
                "scene": [*self._entities("scene"), *self._entities("script")],
            },
        }

    # ---- handlinger ----

    def _shopping_target(self) -> tuple[str, str] | None:
        if self.settings["menumate"] and self._has_menumate():
            return (MENUMATE, "add_shopping_item")
        if self.settings["todo"]:
            return ("todo", "add_item")
        return None

    async def shop(self, items: list[str]) -> int:
        """Skriv på MenuMates indkøbsliste eller den valgte liste."""
        if (target := self._shopping_target()) is None:
            raise BarError("no_list")
        for item in items:
            text = item.strip()[:80]
            if not text:
                raise BarError("name")
            # Direkte til MenuMate er teksten altid én vare, også med et komma i navnet
            if target[0] == MENUMATE and await mates.call(
                self.hass, MENUMATE, "shop", "BarMate", text
            ):
                continue
            data: dict[str, Any] = {"item": text}
            if target[0] == "todo":
                data["entity_id"] = self.settings["todo"]
            await self.hass.services.async_call(*target, data, blocking=True)
        return len(items)

    async def make(
        self,
        recipe: str,
        servings: int,
        used: list[dict[str, Any]] | None = None,
        people: list[str] | None = None,
        stars: int | None = None,
        orders: list[str] | None = None,
    ) -> dict[str, Any]:
        """Drinken er lavet: træk fra på hylden og i køkkenet."""
        drink = self.bar.recipe(recipe)
        if used is None:
            plan = self.bar.plan(drink, servings, self.extra)
            if not plan["ok"]:
                raise BarError("missing")
            used = plan["used"]
        kitchen = {i["id"]: i for i in self.extra}
        other = self.bar.made(recipe, servings, used, dt_util.now().isoformat(timespec="seconds"))
        row = self.bar.data["log"][-1]
        log = row["id"]

        def counts() -> dict[str, int]:
            return {p["id"]: p["had"].get(recipe, {}).get("n", 0) for p in self.bar.data["people"]}

        before = counts()
        # Et navn, der både er valgt her og står på en bestilling, tæller kun med én gang
        asked = {norm(w["who"]) for w in self.bar.orders() if w.get("recipe") == recipe}
        waiting = self.bar.orders()
        ready = self.bar.served(recipe, servings) if orders is None else self.bar.serve(orders)
        left = {norm(w["who"]) for w in self.bar.orders() if w.get("recipe") == recipe}
        names = [str(w.get("who") or "") for w in waiting if w["id"] in ready]
        for person in self.bar.data["people"]:
            if person["id"] in (people or []):
                counted = norm(person["name"]) in asked - left
                names += [] if counted else [person["name"]]
                self.bar.had(person["id"], recipe, 0 if counted else 1, stars or None)
        # Husk, hvem der fik den, så det også kan fortrydes
        if who := {key: n - before[key] for key, n in counts().items() if n > before[key]}:
            row["who"] = who
        self.bar.give(row, names)
        self._ready_for_guests([w for w in waiting if w["id"] in ready])
        await self.changed()
        failed = False
        for use in other:
            item = kitchen.get(use["id"])
            change = menumate_change(item, use["amt"]) if item else None
            if change is None or not self.hass.services.has_service(MENUMATE, "update_pantry_item"):
                continue
            try:
                await self.hass.services.async_call(
                    MENUMATE, "update_pantry_item", change, blocking=True
                )
            except Exception:
                failed = True  # drinken er lavet, selv om MenuMate ikke svarer
        self.hass.bus.async_fire(
            EVENT_DRINK_MADE, {"recipe": recipe, "name": drink["name"], "servings": servings}
        )
        return {"kitchen_failed": failed, "kitchen": bool(other), "log": log}

    async def serve(self, ids: list[str]) -> dict[str, Any]:
        """Bestillingerne er klar. Drinks fra kortet trækkes fra, når hylden rækker."""
        rows = [w for w in self.bar.orders() if w["id"] in ids]
        if not rows:
            raise BarError("not_found")
        kinds = {w.get("recipe") for w in rows}
        if len(kinds) == 1 and (recipe := kinds.pop()):
            try:
                return await self.make(recipe, min(24, len(rows)), orders=ids)
            except BarError:
                pass  # noget er sluppet op eller slettet, men gæsten skal stadig have besked
        self.bar.serve(ids)
        self._ready_for_guests(rows)
        await self.changed()
        return {"log": None}

    @callback
    def _ready_for_guests(self, rows: list[dict[str, Any]]) -> None:
        self.guests.ready(rows)
        for row in rows:
            self.forget_message(row["id"])

    @callback
    def forget_message(self, key: str) -> None:
        """Fjern beskeden fra telefonerne, når bestillingen er væk."""
        self._notify({"message": "clear_notification", "data": {"tag": f"barmate-{key}"}})

    @callback
    def _notify(self, data: dict[str, Any], level: str = "normal") -> None:
        """Send til de valgte telefoner. En telefon, der er væk, må ikke stoppe bestillingen."""
        for phone in self.settings["phones"]:
            if self.hass.services.has_service("notify", phone):
                self.hass.async_create_task(self._send(phone, data, level), eager_start=False)

    async def _send(self, phone: str, data: dict[str, Any], level: str) -> None:
        try:
            await post.send(self.hass, phone, data, level)
        except (HomeAssistantError, vol.Invalid) as err:
            _LOGGER.warning("Beskeden til %s kunne ikke sendes: %s", phone, err)

    # ---- tilbud fra MenuMate ----

    def _has_offers(self) -> bool:
        return self.settings["menumate"] and self.hass.services.has_service(MENUMATE, "find_offers")

    async def offers(self, kinds: list[str]) -> dict[str, list[dict[str, Any]]]:
        """Ugens tilbud på det, der mangler. MenuMate søger, og BarMate finder flasken."""
        if not self._has_offers():
            raise BarError("no_offers")
        known = [k for k in dict.fromkeys(kinds) if k in self.catalog["kinds"] and k != "other"]
        if not known:
            return {}
        names = [self.catalog["kinds"][k]["da"].split(" / ")[0] for k in known]
        answer = await self.hass.services.async_call(
            MENUMATE, "find_offers", {"items": names}, blocking=True, return_response=True
        )
        rows = (answer or {}).get("offers")
        return match_offers(self.catalog, known, rows if isinstance(rows, list) else [])

    async def add_wish(self, row: dict[str, Any]) -> dict[str, Any]:
        wish = self.bar.wish(row)
        await self.changed()
        self.hass.bus.async_fire(
            EVENT_WISH,
            {"who": wish["who"], "text": wish["text"], "order": bool(wish.get("order"))},
        )
        if wish.get("order"):
            danish = self.language() == "da"
            place = "/barmate#board"
            self._notify(
                {
                    "title": self.settings["name"],
                    "message": f"{wish['who']} "
                    + ("vil gerne have: " if danish else "would like: ")
                    + wish["text"],
                    "data": {
                        "tag": f"barmate-{wish['id']}",
                        "group": "barmate",
                        "url": place,
                        "clickAction": place,
                    },
                },
                "now",
            )
        return wish

    def spin(self) -> dict[str, Any]:
        """En tilfældig drink, der kan laves nu. Ikke en af de tre seneste, hvis der er andre."""
        ready = self.ready()
        if not ready:
            raise BarError("missing")
        recent = {row["recipe"] for row in self.bar.data["log"][-3:]}
        return random.choice([r for r in ready if r["id"] not in recent] or ready)

    async def set_open(self, value: bool) -> None:
        """Åbn eller luk baren. Når den åbnes, startes den valgte scene."""
        was, self.open = self.open, value
        if value == was:
            return
        if value:
            self.guests.had.clear()  # en ny aften
            self.guests.calls.clear()
            if (last := self.guests.tasting.data) and last["done"]:
                self.guests.tasting.clear()
        await self.changed()
        scene = self.settings["scene"]
        if value and scene and self.hass.states.get(scene):
            await self.hass.services.async_call(
                scene.split(".")[0], "turn_on", {"entity_id": scene}, blocking=False
            )

    def backup(self) -> dict[str, Any]:
        """Hele baren med fotos, som den gemmes i en fil."""
        used = self._used_photos()
        return {
            "barmate": 1,
            "saved": dt_util.now().isoformat(timespec="seconds"),
            "bar": self.bar.data,
            "photos": {key: photo for key, photo in self.photos.items() if key in used},
        }

    async def save_backup(self) -> Path:
        """Til den samlede backup af alle Mate-apps."""
        return await copies.save(self.hass, DOMAIN, BACKUP, self.backup())

    async def look_backup(self, path: Path) -> str:
        new, _ = await self._open_backup(path)
        items, drinks = len(new.data["items"]), len(new.data["recipes"])
        if self.language() == "da":
            return f"{items} flasker og varer, {drinks} egne drinks"
        return f"{items} bottles and items, {drinks} own drinks"

    async def _open_backup(self, path: Path) -> tuple[Bar, dict[str, str]]:
        """Baren og de fotos, der er rigtige billeder."""
        data = await copies.load(self.hass, path, DOMAIN, BACKUP)
        new = Bar(self.catalog, None)
        try:
            new.restore(data["bar"])
            photos = {str(k): p for k, p in (data.get("photos") or {}).items() if _photo(p)}
        except (AttributeError, LookupError, OverflowError, TypeError, ValueError) as err:
            raise copies.CopyError("backup") from err
        return new, dict(list(photos.items())[:MAX_PHOTOS])

    async def use_backup(self, path: Path) -> bool:
        self.bar, self.photos = await self._open_backup(path)
        await self._photo_store.async_save(self.photos)
        self.voice.listen()
        self.watch_low()
        await self.changed()
        return True

    async def save_photo(self, key: str, image: str) -> None:
        if not _photo(image):
            raise BarError("photo")
        if len(self.photos) >= MAX_PHOTOS:  # ryd op efter slettede flasker, før der siges nej
            used = self._used_photos()
            self.photos = {k: photo for k, photo in self.photos.items() if k in used}
        if len(self.photos) >= MAX_PHOTOS:
            raise BarError("full")
        self.photos[key] = image
        await self._photo_store.async_save(self.photos)

    def drink_first(self) -> list[tuple[dict[str, Any], int]]:
        """Åbne flasker og antal dage, den mest presserende først."""
        return self.bar.drink_first(dt_util.now().date())

    def language(self) -> str:
        chosen = self.settings["language"]
        return chosen if chosen != "auto" else norm(self.hass.config.language)[:2]

    def title(self, recipe: dict[str, Any]) -> str:
        return recipe["name"] if self.language() == "da" else recipe.get("en", recipe["name"])
