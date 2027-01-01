"""BarMate: din hjemmebar i Home Assistant."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from aiohttp import web
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import HomeAssistantView, StaticPathConfig
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.http import KEY_HASS
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration
from homeassistant.util import dt as dt_util

from . import barcode, hub, library, mates, scan
from .bar import ALCOHOL, KEY, BarError, clean_code, load_catalog, new_id
from .const import DOMAIN, PANEL_URL, SIGNAL, STATIC_URL
from .coordinator import BarMate, BarMateEntry
from .guest import GuestMenu, GuestPage, ScreenData, ScreenPage

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = ["sensor", "switch"]
FRONTEND = Path(__file__).parent / "frontend"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Det, der kun må registreres én gang: filer, kommandoer og handlinger."""
    version = (await async_get_integration(hass, "homemate" if ".homemate.bundled." in __name__ else DOMAIN)).version
    # Versionen står i stien, så browseren henter alle filer igen efter en opdatering
    url = f"{STATIC_URL}/{version}"
    await hass.http.async_register_static_paths([StaticPathConfig(url, str(FRONTEND), True)])
    hass.data[DOMAIN] = {"url": f"{url}/barmate.js"}
    for command in (ws_subscribe, ws_do, ws_photo, ws_scan, ws_prices):
        websocket_api.async_register_command(hass, command)
    for view in (BackupView, GuestPage, GuestMenu, ScreenPage, ScreenData):
        hass.http.register_view(view())
    _register_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: BarMateEntry) -> bool:
    catalog = await hass.async_add_executor_job(load_catalog)
    mate = entry.runtime_data = BarMate(hass, entry, catalog)
    await mate.load()
    await hub.attach(hass, entry)
    url = hass.data[DOMAIN]["url"]
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL,
        webcomponent_name="barmate-panel",
        sidebar_title=None if any(
            e.disabled_by is None
            for e in hass.config_entries.async_entries("homemate", include_ignore=False)
        ) else "BarMate",
        sidebar_icon="mdi:glass-cocktail",
        module_url=url,
        embed_iframe=False,
        require_admin=False,
    )
    entry.async_on_unload(lambda: frontend.async_remove_panel(hass, PANEL_URL))
    frontend.add_extra_js_url(hass, url)  # kortet til dashboards
    entry.async_on_unload(lambda: frontend.remove_extra_js_url(hass, url))
    hass.data[DOMAIN]["mate"] = mate
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    mate.join()
    mate.tell()  # skærme, der allerede er åbne, får baren nu
    return True


async def async_unload_entry(hass: HomeAssistant, entry: BarMateEntry) -> bool:
    """Luk baren. Flaskerne bliver gemt, så de er der igen ved en ny installation."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    hass.data[DOMAIN].pop("mate", None)
    return True


def _mate(hass: HomeAssistant) -> BarMate | None:
    return hass.data.get(DOMAIN, {}).get("mate")


class BackupView(HomeAssistantView):
    """Sikkerhedskopien som en fil. Skærmen henter den med et underskrevet link."""

    url = "/api/barmate/backup"
    name = "api:barmate:backup"

    async def get(self, request: web.Request) -> web.Response:
        if (mate := _mate(request.app[KEY_HASS])) is None:
            return self.json_message("BarMate is not set up", 404)
        response = self.json(mate.backup())
        name = f"barmate-{dt_util.now():%Y-%m-%d}.json"
        response.headers["Content-Disposition"] = f'attachment; filename="{name}"'
        return response


# ---- skærmen ----


@websocket_api.websocket_command({vol.Required("type"): "barmate/subscribe"})
@callback
def ws_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send baren nu, og hver gang den ændres."""

    @callback
    def send() -> None:
        if mate := _mate(hass):
            connection.send_message(websocket_api.event_message(msg["id"], mate.public()))

    mates.watch(connection, msg["id"], async_dispatcher_connect(hass, SIGNAL, send))
    connection.send_result(msg["id"])
    send()


Action = Callable[[BarMate, dict[str, Any]], Awaitable[Any]]


async def _items(mate: BarMate, data: dict[str, Any]) -> Any:
    saved = mate.bar.save_items(data["items"], dt_util.now().date().isoformat())
    await mate.changed()
    return {"ids": saved}


async def _remove(mate: BarMate, data: dict[str, Any]) -> None:
    ordered = data["what"] == "wishes" and data["id"] in [w["id"] for w in mate.bar.orders()]
    mate.bar.remove(data["what"], data["id"])
    if ordered:
        mate.forget_message(data["id"])
        mate.guests.had.pop(data["id"], None)  # den blev ikke til noget og tæller ikke
    await mate.changed()


async def _recipe(mate: BarMate, data: dict[str, Any]) -> Any:
    saved = mate.bar.save_recipe(data["recipe"])
    await mate.changed()
    return {"id": saved}


async def _rate(mate: BarMate, data: dict[str, Any]) -> None:
    mate.bar.rate(data["recipe"], data["rating"])
    await mate.changed()


async def _wish(mate: BarMate, data: dict[str, Any]) -> Any:
    return await mate.add_wish(data["wish"])


async def _served(mate: BarMate, data: dict[str, Any]) -> Any:
    """Bestillinger er klar. Er det drinks fra kortet, trækkes de fra lageret, hvis det rækker."""
    return await mate.serve([str(i) for i in data["ids"]])


async def _person(mate: BarMate, data: dict[str, Any]) -> Any:
    saved = mate.bar.save_person(data["person"])
    await mate.changed()
    return {"id": saved}


async def _had(mate: BarMate, data: dict[str, Any]) -> None:
    mate.bar.had(data["id"], data["recipe"], 0, data["stars"])
    await mate.changed()


async def _offers(mate: BarMate, data: dict[str, Any]) -> Any:
    return {"offers": await mate.offers([str(k) for k in data["kinds"]][:20])}


async def _make(mate: BarMate, data: dict[str, Any]) -> Any:
    servings = int(data.get("servings", 1))
    if not 1 <= servings <= 24:
        raise BarError("servings")
    people = [str(p) for p in data.get("who", [])][:20]
    return await mate.make(data["recipe"], servings, data["used"], people, data.get("stars"))


async def _barcode(mate: BarMate, data: dict[str, Any]) -> Any:
    if own := mate.bar.by_code(clean_code(data["code"])):
        return {"item": own}
    return {"item": await barcode.lookup(mate.hass, mate.catalog, data["code"])}


async def _find(mate: BarMate, data: dict[str, Any]) -> Any:
    """Forslag fra den indbyggede database, mens man skriver et navn."""
    text = str(data["text"])[:80]
    return {"items": await mate.hass.async_add_executor_job(library.search, mate.catalog, text)}


async def _shelves(mate: BarMate, data: dict[str, Any]) -> None:
    mate.bar.save_shelves(data["shelves"])
    await mate.changed()


async def _undo(mate: BarMate, data: dict[str, Any]) -> None:
    mate.bar.undo(data.get("id"))
    await mate.changed()


async def _shop(mate: BarMate, data: dict[str, Any]) -> Any:
    items = data["items"]
    if not isinstance(items, list) or not 1 <= len(items) <= 30:
        raise BarError("name")
    return {"added": await mate.shop([str(i) for i in items])}


async def _refresh(mate: BarMate, data: dict[str, Any]) -> None:
    """Friske lister over AI, indkøbslister og scener, når indstillingerne åbnes."""
    mate.tell()


async def _open(mate: BarMate, data: dict[str, Any]) -> None:
    await mate.set_open(bool(data["open"]))


async def _settings(mate: BarMate, data: dict[str, Any]) -> None:
    voice = mate.settings["voice"]
    mate.bar.settings(data["settings"])
    mate.watch_low()
    if voice != mate.settings["voice"]:
        mate.voice.listen()
    await mate.changed()


async def _guest(mate: BarMate, data: dict[str, Any]) -> None:
    """Tænd eller sluk gæstemenuen, eller skift linket ud, så det gamle holder op med at virke."""
    await mate.guests.change(bool(data["on"]), bool(data.get("renew")))


async def _tasting(mate: BarMate, data: dict[str, Any]) -> None:
    """Start en smagning, find vinderen, eller fjern den igen."""
    tasting = mate.guests.tasting
    if data["do"] == "start":
        tasting.start(data.get("name"), data["samples"], bool(data.get("blind")))
    elif data["do"] == "stop":
        tasting.stop(dt_util.now().date())
    elif data["do"] == "forget":
        tasting.forget(data["id"])
    else:
        tasting.clear()
    await mate.changed()


async def _split(mate: BarMate, data: dict[str, Any]) -> None:
    """Hvor mange der deler aftenens regning, og hvad der ellers er købt."""
    mate.bar.split(data["id"], data.get("people"), data.get("extra"))
    await mate.changed()


async def _restore(mate: BarMate, data: dict[str, Any]) -> Any:
    """Erstat alt, eller tilføj kun det, der mangler."""
    if data.get("add"):
        added = mate.bar.add_missing(data["bar"])
    else:
        mate.bar.restore(data["bar"])
        mate.voice.listen()
        added = len(mate.bar.data["items"])
        mate.watch_low()
    await mate.changed()
    return {"added": added}


async def _clear(mate: BarMate, data: dict[str, Any]) -> None:
    mate.bar.clear()
    await mate.changed()


ACTIONS: dict[str, Action] = {
    "items": _items,
    "remove": _remove,
    "recipe": _recipe,
    "rate": _rate,
    "wish": _wish,
    "make": _make,
    "served": _served,
    "person": _person,
    "had": _had,
    "offers": _offers,
    "barcode": _barcode,
    "find": _find,
    "shelves": _shelves,
    "undo": _undo,
    "shop": _shop,
    "open": _open,
    "refresh": _refresh,
    "tasting": _tasting,
    "split": _split,
}
# Alle i huset må bruge baren. Kun administratorer må ændre opsætningen eller rydde den.
ADMIN_ACTIONS: dict[str, Action] = {
    "settings": _settings,
    "guest": _guest,
    "restore": _restore,
    "clear": _clear,
}


@websocket_api.websocket_command(
    {
        vol.Required("type"): "barmate/do",
        vol.Required("action"): vol.In([*ACTIONS, *ADMIN_ACTIONS]),
        vol.Optional("data", default=dict): dict,
    }
)
@websocket_api.async_response
async def ws_do(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Én ændring af baren."""
    action = msg["action"]
    if (mate := _mate(hass)) is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "BarMate is not set up")
        return
    if action in ADMIN_ACTIONS and not connection.user.is_admin:
        connection.send_error(msg["id"], websocket_api.ERR_UNAUTHORIZED, "admin")
        return
    try:
        work = {**ACTIONS, **ADMIN_ACTIONS}[action](mate, msg["data"])
        result = await (mate.regrets.run(work) if action == "remove" else work)
    except BarError as err:
        connection.send_error(msg["id"], "bar", str(err))
    except (KeyError, TypeError, AttributeError, ValueError, vol.Invalid):
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "invalid")
    except HomeAssistantError as err:
        connection.send_error(msg["id"], "home_assistant", str(err)[:200])
    else:
        connection.send_result(msg["id"], result)


@websocket_api.websocket_command(
    {
        vol.Required("type"): "barmate/photo",
        vol.Optional("get"): vol.All([str], vol.Length(max=800)),
        vol.Optional("save"): str,
        vol.Optional("key"): vol.Match(KEY),
    }
)
@websocket_api.async_response
async def ws_photo(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Hent fotos, eller gem ét. De sendes for sig, så baren er hurtig at åbne."""
    if (mate := _mate(hass)) is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "BarMate is not set up")
        return
    if "save" in msg:
        # Med key lægges et foto fra en sikkerhedskopi tilbage. Et foto, der er her, røres ikke.
        key = msg.get("key") or new_id()
        if key in mate.photos:
            connection.send_result(msg["id"], {"photo": key})
            return
        try:
            await mate.save_photo(key, msg["save"])
        except BarError as err:
            connection.send_error(msg["id"], "bar", str(err))
            return
        connection.send_result(msg["id"], {"photo": key})
        return
    wanted = {key: mate.photos[key] for key in msg.get("get", []) if key in mate.photos}
    connection.send_result(msg["id"], {"photos": wanted})


@websocket_api.websocket_command(
    {
        vol.Required("type"): "barmate/scan",
        vol.Required("images"): [str],
        vol.Optional("one", default=False): bool,
    }
)
@websocket_api.async_response
async def ws_scan(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Læs flaskerne på et foto. Intet gemmes, før brugeren har set listen."""
    if (mate := _mate(hass)) is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "BarMate is not set up")
        return
    try:
        items = await scan.read(
            hass,
            mate.catalog,
            mate.settings["ai"],
            msg["images"],
            one=msg["one"],
            language=mate.language(),
        )
    except scan.ScanError as err:
        connection.send_error(msg["id"], "scan", str(err))
        return
    # En flaske, nogen her i huset har gemt med koden, er altid rigtig
    items = [
        {**item, **own, "left": item["left"]}
        if (own := mate.bar.by_code(item.get("code", ""))) and own["size"] == item["size"]
        else item
        for item in items
    ]
    connection.send_result(msg["id"], {"items": items})


@websocket_api.websocket_command({vol.Required("type"): "barmate/prices"})
@websocket_api.async_response
async def ws_prices(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Anslå prisen på de flasker, der ikke har en."""
    if (mate := _mate(hass)) is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "BarMate is not set up")
        return
    kinds = mate.catalog["kinds"]
    rows = [
        i
        for i in mate.bar.data["items"]
        if "price" not in i and i["left"] > 0 and kinds[i["kind"]]["g"] in ALCOHOL
    ][:60]
    try:
        prices = await scan.prices(hass, mate.settings["ai"], rows) if rows else {}
    except scan.ScanError as err:
        connection.send_error(msg["id"], "scan", str(err))
        return
    found = mate.bar.set_prices(prices)
    if found:
        await mate.changed()
    connection.send_result(msg["id"], {"found": found})


# ---- handlinger til automatiseringer og stemmestyring ----


def _register_services(hass: HomeAssistant) -> None:
    def mate() -> BarMate:
        if (found := _mate(hass)) is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_loaded")
        return found

    def refuse(err: BarError) -> ServiceValidationError:
        known = {"recipe", "missing", "no_list", "bottle", "locked", "empty"}
        key = str(err) if str(err) in known else "invalid"
        return ServiceValidationError(translation_domain=DOMAIN, translation_key=key)

    async def make_drink(call: ServiceCall) -> None:
        bar = mate()
        try:
            recipe = bar.bar.find_recipe(call.data["drink"])
            await bar.make(recipe["id"], call.data["servings"])
        except BarError as err:
            raise refuse(err) from err

    async def add_wish(call: ServiceCall) -> None:
        try:
            await mate().add_wish({"who": call.data["who"], "text": call.data["wish"]})
        except BarError as err:
            raise refuse(err) from err

    async def spin_wheel(call: ServiceCall) -> ServiceResponse:
        bar = mate()
        try:
            recipe = bar.spin()
        except BarError as err:
            raise refuse(err) from err
        return {"id": recipe["id"], "name": bar.title(recipe)}

    async def get_drinks(call: ServiceCall) -> ServiceResponse:
        bar = mate()
        rows = [{"id": r["id"], "name": bar.title(r), "tags": r["tags"]} for r in bar.ready()]
        return {"drinks": rows}

    async def pair_food(call: ServiceCall) -> ServiceResponse:
        bar = mate()
        fit = bar.bar.pair_food(call.data["dish"], bar.extra) or {"bottle": None, "drinks": []}
        return {
            "bottle": fit["bottle"]["name"] if fit["bottle"] else None,
            "drinks": [bar.title(r) for r in fit["drinks"]],
            "bottles": [
                {
                    "id": i["id"],
                    "name": i["name"],
                    "left": i["left"],
                    "open": bar.bar.open_left(i),
                    "size": i["size"],
                    "glass": bar.bar.glass(i),
                }
                for i in bar.bar.bottles_for(call.data["dish"])[:4]
            ],
        }

    async def use_bottle(call: ServiceCall) -> ServiceResponse:
        bar = mate()
        try:
            now = dt_util.now().isoformat(timespec="seconds")
            used = bar.bar.use_bottle(call.data["bottle"], call.data.get("cl"), now)
        except BarError as err:
            raise refuse(err) from err
        await bar.changed()
        return used

    async def put_back(call: ServiceCall) -> ServiceResponse:
        """Fortryd ``use_bottle``. Er det allerede fortrudt, sker der ikke noget."""
        bar = mate()
        try:
            bar.bar.undo(call.data["log"])
        except BarError:
            return {"done": False}
        await bar.changed()
        return {"done": True}

    async def plan_party(call: ServiceCall) -> ServiceResponse:
        """Drinks og indkøb til en aften med gæster. MenuMate bruger den."""
        bar, data = mate(), call.data
        drinks = bar.bar.party_drinks(
            data["guests"], data["children"], data["drinks_per_guest"], bar.ready(), data["without"]
        )
        plan = bar.bar.party(drinks, bar.extra)
        lang = "da" if bar.language() == "da" else "en"
        shopping = []
        for kind, count in plan["buy"]:
            row = bar.bar.kinds[kind]
            if row["u"] == "cl":  # "2 x Gin 70 cl" læses rigtigt af MenuMate
                many = f"{count} x " if count > 1 else ""
                shopping.append(f"{many}{row[lang]} {row['size']:g} cl".replace(".", ","))
            else:
                many = f"{count} " if row["u"] == "stk" else ""
                shopping.append(f"{many}{row[lang].lower()}")
        return {
            "drinks": [
                {
                    "id": recipe["id"],
                    "name": bar.title(recipe),
                    "count": count,
                    # På dansk, så allergier kan kontrolleres
                    "ingredients": [
                        bar.bar.kinds[line[0]]["da"] for line in recipe["ing"] if line[0] != "water"
                    ],
                }
                for recipe, count in drinks
            ],
            "shopping": shopping,
            "ice_kg": plan["ice"],
        }

    servings = vol.All(vol.Coerce(int), vol.Range(1, 24))
    heads = vol.All(vol.Coerce(int), vol.Range(0, 99))
    hass.services.async_register(
        DOMAIN,
        "plan_party",
        plan_party,
        vol.Schema(
            {
                vol.Required("guests"): heads,
                vol.Optional("children", default=0): heads,
                vol.Optional("drinks_per_guest", default=2): vol.All(
                    vol.Coerce(int), vol.Range(1, 8)
                ),
                vol.Optional("without", default=[]): vol.All(cv.ensure_list, [cv.string]),
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        "make_drink",
        make_drink,
        vol.Schema(
            {vol.Required("drink"): cv.string, vol.Optional("servings", default=1): servings}
        ),
    )
    hass.services.async_register(
        DOMAIN,
        "add_wish",
        add_wish,
        vol.Schema({vol.Required("wish"): cv.string, vol.Optional("who", default=""): cv.string}),
    )
    only = SupportsResponse.ONLY
    empty = vol.Schema({})
    hass.services.async_register(DOMAIN, "spin_wheel", spin_wheel, empty, supports_response=only)
    hass.services.async_register(
        DOMAIN,
        "pair_food",
        pair_food,
        vol.Schema({vol.Required("dish"): cv.string}),
        supports_response=only,
    )
    optional = SupportsResponse.OPTIONAL
    hass.services.async_register(
        DOMAIN,
        "use_bottle",
        use_bottle,
        vol.Schema(
            {
                vol.Required("bottle"): cv.string,
                vol.Optional("cl"): vol.All(vol.Coerce(float), vol.Range(0.1, 1000)),
            }
        ),
        supports_response=optional,
    )
    hass.services.async_register(
        DOMAIN,
        "put_back",
        put_back,
        vol.Schema({vol.Required("log"): cv.string}),
        supports_response=optional,
    )
    hass.services.async_register(DOMAIN, "get_drinks", get_drinks, empty, supports_response=only)
