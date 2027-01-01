"""Gæstemenuen: gæster scanner en QR-kode og bestiller fra deres egen telefon uden at logge ind.

Siden er slået fra, til en administrator tænder den. Linket har en lang, tilfældig nøgle, som kan
skiftes. En gæst kan kun se, hvad der kan laves nu, og lægge en bestilling, mens baren er åben."""

from __future__ import annotations

import hmac
import secrets
import time
from collections import deque
from pathlib import Path
from typing import TYPE_CHECKING, Any

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.helpers.http import KEY_HASS
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.util import dt as dt_util

from .bar import BarError, new_id, norm
from .const import DOMAIN
from .tasting import Tasting

if TYPE_CHECKING:
    from .coordinator import BarMate

URL = "/api/barmate/guest"
MAX_BODY = 2000
MAX_WAITING = 40  # så mange bestillinger kan der ligge på én gang
PER_MINUTE = 15
VOTES_PER_MINUTE = 200
SHOWN = 10 * 60  # så længe står en færdig drink på festskærmen, i sekunder
HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Robots-Tag": "noindex",
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'unsafe-inline'; connect-src 'self'; "
        "img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
}


class Guests:
    """Det, gæsterne må."""

    def __init__(self, mate: BarMate) -> None:
        self.mate = mate
        self.on = False
        self.token = ""
        self.done: deque[str] = deque(maxlen=100)  # klar, så gæsten kan få det at vide
        self.had: dict[str, str] = {}  # bestilling med alkohol -> navn, siden baren blev åbnet
        self.calls: deque[dict[str, Any]] = deque(maxlen=12)  # klar nu, til festskærmen
        self.tasting = Tasting()
        self._recent: deque[float] = deque(maxlen=PER_MINUTE)
        self._votes: deque[float] = deque(maxlen=VOTES_PER_MINUTE)

    def load(self, data: Any) -> None:
        if isinstance(data, dict) and isinstance(token := data.get("token"), str):
            self.token = token if len(token) >= 20 else ""
            self.on = bool(data.get("on")) and bool(self.token)
            had = data.get("had")
            self.had = {str(k): str(v) for k, v in had.items()} if isinstance(had, dict) else {}
            self.tasting.load(data.get("tasting"))
            self.tasting.load_old(data.get("tastings"))

    def save(self) -> dict[str, Any]:
        tasting = {"tasting": self.tasting.data, "tastings": self.tasting.old}
        return {"on": self.on, "token": self.token, "had": self.had, **tasting}

    async def change(self, on: bool, renew: bool) -> None:
        if on and (renew or not self.token):
            self.token = secrets.token_urlsafe(18)
        self.on = on
        await self.mate.changed()

    def knows(self, token: str) -> bool:
        return self.on and hmac.compare_digest(self.token.encode(), token.encode())

    def public(self) -> dict[str, Any]:
        """Linkene, som skærmen viser. Er begge adresser ens, er der kun ét."""
        links = []
        for kind in ("internal", "external") if self.on else ():
            try:
                base = get_url(
                    self.mate.hass,
                    allow_internal=kind == "internal",
                    allow_external=kind == "external",
                    allow_cloud=kind == "external",
                )
            except NoURLAvailableError:
                continue
            url = f"{base}{URL}/{self.token}"
            if url not in [x["url"] for x in links]:
                links.append({"kind": kind, "url": url})
        return {"on": self.on, "links": links, "path": f"{URL}/{self.token}" if self.on else ""}

    def drinks(self) -> list[dict[str, Any]]:
        """Det, der kan laves nu, og som står på kortet. Er intet valgt, er alt på kortet."""
        known = {r["id"] for r in self.mate.bar.recipes}  # en slettet drink må ikke tømme kortet
        chosen = known.intersection(self.mate.settings["guest_menu"])
        return [r for r in self.mate.ready() if not chosen or r["id"] in chosen]

    def menu(self) -> dict[str, Any]:
        mate = self.mate
        kinds = mate.catalog["kinds"]
        drinks = []
        for recipe in self.drinks() if mate.open else []:
            used = [i[0] for i in recipe["ing"] if i[0] in kinds and i[0] != "ice"]
            drinks.append(
                {
                    **{key: recipe.get(key, "") for key in ("id", "name", "en", "glass", "col")},
                    "tags": recipe["tags"],
                    "ing": recipe["ing"],
                    "has": {k: [kinds[k]["da"], kinds[k]["en"]] for k in used},
                    "strong": any(kinds[k].get("abv") for k in used),
                }
            )
        return {
            "name": mate.settings["name"],
            "keeper": mate.settings["keeper"],
            "language": mate.settings["language"],
            "open": mate.open,
            "max": mate.settings["guest_max"],
            # Kun om der er en mærkedag i dag, aldrig hvis
            "season": mate.settings["season"],
            "special": any(d["day"] == f"{dt_util.now():%m-%d}" for d in mate.settings["days"]),
            "drinks": drinks,
            "waiting": [w["id"] for w in mate.bar.orders()],
            "done": list(self.done),
            "tasting": self.tasting.public(),
        }

    def ready(self, rows: list[dict[str, Any]]) -> None:
        """Bestillingerne kan hentes nu."""
        now = time.monotonic()
        self.done.extend(row["id"] for row in rows)
        self.calls.extend(
            {"id": r["id"], "who": r["who"], "text": self.title(r), "at": now} for r in rows
        )

    def title(self, order: dict[str, Any]) -> str:
        """Drinkens navn, som den hedder nu. Et ønske med egne ord står, som det blev skrevet."""
        drink = next((r for r in self.mate.bar.recipes if r["id"] == order.get("recipe")), None)
        return self.mate.title(drink) if drink else order["text"]

    def screen(self) -> dict[str, Any]:
        """Festskærmen: hvem der venter, hvis drink er klar, og hvad der er på kortet."""
        mate, now = self.mate, time.monotonic()
        menu = self.menu()
        keep = ("name", "keeper", "language", "open", "season", "special", "tasting", "drinks")
        ready = [c for c in self.calls if now - c["at"] < SHOWN]
        return {
            **{k: menu[k] for k in keep},
            "queue": [
                {"id": w["id"], "who": w["who"], "text": self.title(w)} for w in mate.bar.orders()
            ],
            "ready": [
                {**{k: c[k] for k in ("id", "who", "text")}, "new": now - c["at"] < 20}
                for c in reversed(ready)
            ],
        }

    async def vote(self, data: dict[str, Any]) -> None:
        now = time.monotonic()
        if len(self._votes) == VOTES_PER_MINUTE and now - self._votes[0] < 60:
            raise BarError("busy")
        self.tasting.vote(data.get("key"), data.get("vote"), data.get("stars"))
        self._votes.append(now)
        await self.mate.changed()

    async def order(self, data: Any) -> dict[str, Any]:
        """Læg en bestilling i baren. Giver dens id, så gæsten kan se, når den er klar, og om det
        er tid til et glas vand."""
        mate = self.mate
        if not mate.open:
            raise BarError("closed")
        if not isinstance(data, dict):
            raise BarError("text")
        now = time.monotonic()
        if len(self._recent) == PER_MINUTE and now - self._recent[0] < 60:
            raise BarError("busy")
        if len(mate.bar.orders()) >= MAX_WAITING:
            raise BarError("busy")
        wish: dict[str, Any] = {"who": data.get("who"), "text": data.get("text"), "order": True}
        wish["at"] = dt_util.now().isoformat(timespec="seconds")
        if not isinstance(wish["who"], str) or not wish["who"].strip():
            raise BarError("who")
        water = data.get("water") is True
        if water:
            wish["text"] = "Et glas vand" if mate.language() == "da" else "A glass of water"
        elif (key := data.get("recipe")) is not None:
            drink = next((r for r in self.drinks() if r["id"] == key), None)
            if drink is None:
                raise BarError("recipe")
            wish.update(recipe=drink["id"], text=mate.title(drink))
        elif not isinstance(wish["text"], str):
            raise BarError("text")
        # Et ønske med egne ord kan være hvad som helst, så det tæller som en med alkohol
        strong = not water and (key is None or "zero" not in drink["tags"])
        name, most = norm(wish["who"])[:30].strip(), mate.settings["guest_max"]
        if strong and most and list(self.had.values()).count(name) >= most:
            raise BarError("limit")
        self._recent.append(now)
        wish["id"] = new_id()
        if strong:
            self.had[wish["id"]] = name
        try:
            await mate.add_wish(wish)
        except BarError:
            self.had.pop(wish["id"], None)
            raise
        every, count = mate.settings["guest_water"], list(self.had.values()).count(name)
        return {"id": wish["id"], "water": bool(strong and every and count % every == 0)}


def _guests(request: web.Request, token: str) -> Guests | None:
    mate = request.app[KEY_HASS].data.get(DOMAIN, {}).get("mate")
    return mate.guests if mate and mate.guests.knows(token) else None


async def _page(request: web.Request, token: str, name: str) -> web.Response:
    hass = request.app[KEY_HASS]
    if _guests(request, token) is None:
        return web.Response(status=404, text="404", headers=HEADERS)
    page = await hass.async_add_executor_job(
        (Path(__file__).parent / "frontend" / f"{name}.html").read_text, "utf-8"
    )
    script = hass.data[DOMAIN]["url"].replace("barmate.js", f"{name}.js")
    return web.Response(
        text=page.replace("{{script}}", script), content_type="text/html", headers=HEADERS
    )


class GuestPage(HomeAssistantView):
    """Selve siden."""

    url = URL + "/{token}"
    name = "api:barmate:guest"
    requires_auth = False

    async def get(self, request: web.Request, token: str) -> web.Response:
        return await _page(request, token, "guest")


class ScreenPage(HomeAssistantView):
    """Festskærmen til et TV. Den bruger gæsternes link og kan kun kigge."""

    url = URL + "/{token}/screen"
    name = "api:barmate:guest:screen"
    requires_auth = False

    async def get(self, request: web.Request, token: str) -> web.Response:
        return await _page(request, token, "screen")


class ScreenData(HomeAssistantView):
    url = URL + "/{token}/screen/data"
    name = "api:barmate:guest:screen:data"
    requires_auth = False

    async def get(self, request: web.Request, token: str) -> web.Response:
        if (guests := _guests(request, token)) is None:
            return self.json_message("unknown", 404)
        return self.json(guests.screen(), headers={"Cache-Control": "no-store"})


class GuestMenu(HomeAssistantView):
    """Hvad der kan bestilles, og bestillingerne."""

    url = URL + "/{token}/menu"
    name = "api:barmate:guest:menu"
    requires_auth = False

    async def get(self, request: web.Request, token: str) -> web.Response:
        if (guests := _guests(request, token)) is None:
            return self.json_message("unknown", 404)
        return self.json(guests.menu(), headers={"Cache-Control": "no-store"})

    async def post(self, request: web.Request, token: str) -> web.Response:
        if (guests := _guests(request, token)) is None:
            return self.json_message("unknown", 404)
        if request.content_length is None or request.content_length > MAX_BODY:
            return self.json_message("text", 413)
        try:
            data = await request.json()
            if isinstance(data, dict) and "vote" in data:
                await guests.vote(data)
                return self.json({})
            return self.json(await guests.order(data))
        except BarError as err:
            return self.json_message(str(err), 429 if str(err) == "busy" else 400)
        except ValueError:
            return self.json_message("text", 400)
