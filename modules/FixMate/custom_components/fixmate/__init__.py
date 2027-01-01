"""FixMate: husets servicebog i Home Assistant."""

from __future__ import annotations

import tempfile
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any
from urllib.parse import quote

import homeassistant.helpers.config_validation as cv
import voluptuous as vol
from aiohttp import web
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import HomeAssistantView, StaticPathConfig
from homeassistant.components.http.const import KEY_HASS_USER
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError, Unauthorized
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.http import KEY_HASS
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from . import backup, hub, mates, scan
from .book import FILE_ID, BookError, part_text
from .const import DOMAIN, PANEL_URL, SIGNAL, STATIC_URL
from .coordinator import MAX_FILE, FixMate, FixMateEntry, file_type
from .cover import estimate
from .garage import paint_text

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = ["calendar", "sensor", "todo"]
FRONTEND = Path(__file__).parent / "frontend"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Det, der kun må registreres én gang: filer, kommandoer og handlinger."""
    version = (await async_get_integration(hass, "homemate" if ".homemate.bundled." in __name__ else DOMAIN)).version
    # Versionen står i stien, så browseren henter alle filer igen efter en opdatering
    url = f"{STATIC_URL}/{version}"
    await hass.http.async_register_static_paths([StaticPathConfig(url, str(FRONTEND), True)])
    hass.data[DOMAIN] = {"url": f"{url}/fixmate.js"}
    for command in (ws_subscribe, ws_do):
        websocket_api.async_register_command(hass, command)
    hass.http.register_view(UploadView())
    hass.http.register_view(FileView())
    hass.http.register_view(BackupView())
    _register_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: FixMateEntry) -> bool:
    mate = entry.runtime_data = FixMate(hass, entry)
    await mate.load()
    await hub.attach(hass, entry)
    url = hass.data[DOMAIN]["url"]
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL,
        webcomponent_name="fixmate-panel",
        sidebar_title=None if any(
            e.disabled_by is None
            for e in hass.config_entries.async_entries("homemate", include_ignore=False)
        ) else "FixMate",
        sidebar_icon="mdi:tools",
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
    mate.tell()  # skærme, der allerede er åbne, får servicebogen nu
    return True


async def async_unload_entry(hass: HomeAssistant, entry: FixMateEntry) -> bool:
    """Servicebogen og filerne bliver liggende, så de er der igen ved en ny installation."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    hass.data[DOMAIN].pop("mate", None)
    return True


def _mate(hass: HomeAssistant) -> FixMate | None:
    return hass.data.get(DOMAIN, {}).get("mate")


# ---- skærmen ----


@websocket_api.websocket_command({vol.Required("type"): "fixmate/subscribe"})
@callback
def ws_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Send servicebogen nu, og hver gang den ændres."""

    @callback
    def send() -> None:
        if mate := _mate(hass):
            connection.send_message(websocket_api.event_message(msg["id"], mate.public()))

    mates.watch(connection, msg["id"], async_dispatcher_connect(hass, SIGNAL, send))
    connection.send_result(msg["id"])
    send()


type Action = Callable[[FixMate, dict[str, Any]], Awaitable[Any]]


async def _thing(mate: FixMate, data: dict[str, Any]) -> Any:
    """Gem tingen, og ved en ny også de opgaver, der er valgt til den. Alt eller intet."""
    book = mate.book
    new = not data["thing"].get("id")
    key = book.save_thing(data["thing"])
    try:
        for task in data.get("tasks") or []:
            book.save_task({**task, "id": "", "thing": key}, mate.today)
    except (BookError, TypeError, AttributeError):
        if new:
            book.remove_thing(key)
        raise
    await mate.changed()
    return {"id": key}


async def _remove_thing(mate: FixMate, data: dict[str, Any]) -> None:
    files = mate.book.remove_thing(data["id"])
    await mate.changed()
    await mate.hide_files(files)


async def _task(mate: FixMate, data: dict[str, Any]) -> Any:
    key = mate.book.save_task(data["task"], mate.today)
    await mate.changed()
    return {"id": key}


async def _remove_task(mate: FixMate, data: dict[str, Any]) -> None:
    files = mate.book.remove_task(data["id"])
    await mate.changed()
    await mate.hide_files(files)


async def _remove_pic(mate: FixMate, data: dict[str, Any]) -> None:
    mate.book.remove_pic(data["task"], data["id"])
    await mate.changed()
    await mate.hide_files([data["id"]])


async def _done(mate: FixMate, data: dict[str, Any]) -> None:
    await mate.done(data["id"], data.get("cost"), data.get("note"), data.get("day"),
                    data.get("saved"))  # fmt: skip


async def _undo(mate: FixMate, data: dict[str, Any]) -> None:
    mate.book.undo(data["id"])
    await mate.changed()


async def _later(mate: FixMate, data: dict[str, Any]) -> None:
    await mate.later(data["id"], int(data.get("days", 7)))


async def _remove_file(mate: FixMate, data: dict[str, Any]) -> None:
    last = mate.book.remove_file(data["id"], data["thing"])
    await mate.changed()
    if last:
        await mate.hide_files([data["id"]])


async def _things(mate: FixMate, data: dict[str, Any]) -> Any:
    """Mange enheder på én gang."""
    keys = mate.book.add_many(data["things"])
    await mate.changed()
    return {"ids": keys}


async def _estimate(mate: FixMate, data: dict[str, Any]) -> Any:
    fields = {k: str(data.get(k) or "")[:100] for k in ("shop", "country", "brand", "kind")}
    return estimate(**fields, home=mate.book.home)


async def _read(mate: FixMate, data: dict[str, Any]) -> Any:
    """Lad AI'en læse en kvittering. Svaret er kun et forslag."""
    file = mate.book.file(str(data["id"]))
    if file is None:
        raise BookError("gone")
    path, ai = mate.folder / file["id"], mate.book.settings["ai"]
    return await scan.read(mate.hass, ai, path, file["type"], mate.today)


async def _receipt(mate: FixMate, data: dict[str, Any]) -> Any:
    keys = mate.book.use_receipt(data)
    await mate.changed()
    return {"ids": keys}


async def _drop(mate: FixMate, data: dict[str, Any]) -> None:
    """Kvitteringen blev fortrudt, før den kom på en ting."""
    gone = mate.book.drop_loose(file_id=str(data["id"]))
    await mate.changed()
    await mate.drop_files(gone)


async def _device(mate: FixMate, data: dict[str, Any]) -> Any:
    """Det, FixMate ved om en enhed i Home Assistant. RoomMate viser det på enheden."""
    rows = mate.book.public(mate.today)["things"]
    keep = ("id", "name", "bought", "shop", "claims", "warranty", "ends", "left")
    found = [t for t in rows if t["device"] and t["device"] == data["device"]]
    return {"things": [{**{k: t[k] for k in keep}, "files": len(t["files"])} for t in found]}


async def _ask(mate: FixMate, data: dict[str, Any]) -> Any:
    return await mate.ask(str(data["id"]), str(data["question"]))


async def _tag(mate: FixMate, data: dict[str, Any]) -> None:
    """Brug et NFC-mærke, der allerede findes i Home Assistant."""
    if data["id"] not in mate.book.things:
        raise BookError("gone")
    mate.book.save_thing({**mate.book.things[data["id"]], "id": data["id"], "tag": data["tag"]})
    await mate.changed()


async def _import(mate: FixMate, data: dict[str, Any]) -> None:
    if data["how"] not in ("add", "replace"):
        raise BookError("invalid")
    await mate.use_import(data["how"] == "replace")


async def _settings(mate: FixMate, data: dict[str, Any]) -> None:
    mate.book.set_settings(data["settings"])
    await mate.changed()


async def _test(mate: FixMate, data: dict[str, Any]) -> Any:
    return {"sent": await mate.test()}


async def _part(mate: FixMate, data: dict[str, Any]) -> Any:
    key = mate.book.save_part(data["thing"], data["part"])
    await mate.changed()
    return {"id": key}


async def _remove_part(mate: FixMate, data: dict[str, Any]) -> None:
    mate.book.remove_part(data["thing"], data["id"])
    await mate.changed()


async def _shop_part(mate: FixMate, data: dict[str, Any]) -> None:
    part = mate.book.part(data["thing"], data["id"])
    if not mate.can_shop:
        raise BookError("list")
    await mate.shop(part_text(part))


async def _shop(mate: FixMate, data: dict[str, Any]) -> None:
    task = mate.book.tasks.get(data["id"])
    if task is None or not task["needs"] or not mate.can_shop:
        raise BookError("list")
    await mate.shop(mate.book.wants(data["id"]))
    task["shopped"] = True
    await mate.changed()


async def _lend(mate: FixMate, data: dict[str, Any]) -> None:
    mate.book.lend(str(data["id"]), data.get("to"), data.get("back"), mate.today)
    await mate.changed()


async def _home(mate: FixMate, data: dict[str, Any]) -> None:
    await mate.home(str(data["id"]))


async def _craft(mate: FixMate, data: dict[str, Any]) -> Any:
    key = mate.book.save_craft(data["craft"])
    await mate.changed()
    return {"id": key}


async def _remove_craft(mate: FixMate, data: dict[str, Any]) -> None:
    mate.book.remove_craft(str(data["id"]))
    await mate.changed()


async def _contract(mate: FixMate, data: dict[str, Any]) -> Any:
    key = mate.book.save_contract(data["contract"])
    mate.book.roll(mate.today)  # en dag, der er gået, er allerede fornyet
    await mate.changed()
    return {"id": key}


async def _remove_contract(mate: FixMate, data: dict[str, Any]) -> None:
    mate.book.remove_contract(data["id"])
    await mate.changed()


async def _keep(mate: FixMate, data: dict[str, Any]) -> None:
    await mate.keep(data["id"])


async def _card(mate: FixMate, data: dict[str, Any]) -> Any:
    key = mate.book.save_card(data["card"])
    await mate.changed()
    return {"id": key}


async def _remove_card(mate: FixMate, data: dict[str, Any]) -> None:
    mate.book.remove_card(data["id"])
    await mate.changed()


async def _spend(mate: FixMate, data: dict[str, Any]) -> None:
    mate.book.spend(data["id"], data.get("cost"))
    await mate.changed()


async def _car(mate: FixMate, data: dict[str, Any]) -> Any:
    key = mate.book.save_car(data["car"])
    await mate.changed()
    return {"id": key}


async def _remove_car(mate: FixMate, data: dict[str, Any]) -> None:
    mate.book.remove_car(data["id"])
    await mate.changed()


async def _checked(mate: FixMate, data: dict[str, Any]) -> None:
    await mate.checked(data["id"])


async def _swap(mate: FixMate, data: dict[str, Any]) -> None:
    await mate.swap(data["id"], data.get("swap") or {})


async def _fuel(mate: FixMate, data: dict[str, Any]) -> Any:
    key = mate.book.add_fuel(data["car"], data["fuel"], mate.today)
    await mate.changed()
    return {"id": key}


async def _remove_fuel(mate: FixMate, data: dict[str, Any]) -> None:
    mate.book.remove_fuel(data["car"], data["id"])
    await mate.changed()


async def _paint(mate: FixMate, data: dict[str, Any]) -> Any:
    key = mate.book.save_paint(data["paint"])
    await mate.changed()
    return {"id": key}


async def _remove_paint(mate: FixMate, data: dict[str, Any]) -> None:
    mate.book.remove_paint(data["id"])
    await mate.changed()


async def _shop_paint(mate: FixMate, data: dict[str, Any]) -> None:
    paint = mate.book.paint(data["id"])
    if not mate.can_shop:
        raise BookError("list")
    await mate.shop(mate.say("paint", text=paint_text(paint) or paint["room"]))


ACTIONS: dict[str, Action] = {
    "car": _car,
    "remove_car": _remove_car,
    "checked": _checked,
    "swap": _swap,
    "fuel": _fuel,
    "remove_fuel": _remove_fuel,
    "paint": _paint,
    "remove_paint": _remove_paint,
    "shop_paint": _shop_paint,
    "thing": _thing,
    "remove_thing": _remove_thing,
    "task": _task,
    "remove_task": _remove_task,
    "done": _done,
    "undo": _undo,
    "later": _later,
    "remove_file": _remove_file,
    "remove_pic": _remove_pic,
    "things": _things,
    "estimate": _estimate,
    "read": _read,
    "receipt": _receipt,
    "drop": _drop,
    "device": _device,
    "ask": _ask,
    "tag": _tag,
    "import": _import,
    "settings": _settings,
    "test": _test,
    "shop": _shop,
    "lend": _lend,
    "home": _home,
    "craft": _craft,
    "remove_craft": _remove_craft,
    "contract": _contract,
    "remove_contract": _remove_contract,
    "keep": _keep,
    "card": _card,
    "remove_card": _remove_card,
    "spend": _spend,
    "part": _part,
    "remove_part": _remove_part,
    "shop_part": _shop_part,
}


@websocket_api.websocket_command(
    {
        vol.Required("type"): "fixmate/do",
        vol.Required("action"): vol.In(list(ACTIONS)),
        vol.Optional("data", default={}): dict,
    }
)
@websocket_api.async_response
async def ws_do(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    if (mate := _mate(hass)) is None:
        connection.send_error(msg["id"], "not_loaded", "FixMate is not set up")
        return
    if msg["action"] == "import" and not connection.user.is_admin:
        connection.send_error(msg["id"], "admin", "Only administrators can do this")
        return
    try:
        record = hass.data.get("homemate_record")
        activity = None
        if record and msg["action"] in ("done", "undo"):
            key = msg["data"]["id"]
            history = mate.book.tasks.get(key, {}).get("history", [])
            if msg["action"] == "done":
                activity = (msg["data"].get("day") or mate.today.isoformat(), key, True)
            elif history:
                activity = (history[-1]["day"], key, False)
        work = ACTIONS[msg["action"]](mate, msg["data"])
        gone = msg["action"] == "spend" or msg["action"].startswith("remove_")
        result = await (mate.regrets.run(work) if gone else work)
        if activity:
            await record("fix", connection.user.id, *activity)
    except BookError as err:
        connection.send_error(msg["id"], str(err), str(err))
    except (KeyError, TypeError, ValueError, AttributeError):
        connection.send_error(msg["id"], "invalid", "invalid")
    except HomeAssistantError as err:
        connection.send_error(msg["id"], "failed", str(err))
    else:
        connection.send_result(msg["id"], result)


# ---- kvitteringer og manualer ----


class UploadView(HomeAssistantView):
    """Tag imod et billede eller en PDF til en ting."""

    url = "/api/fixmate/upload/{thing}"
    name = "api:fixmate:upload"

    async def post(self, request: web.Request, thing: str) -> web.Response:
        if (mate := _mate(request.app[KEY_HASS])) is None:
            return self.json_message("not_loaded", 404)
        if (request.content_length or 0) > MAX_FILE:
            return self.json_message("size", 413)
        data = bytearray()
        async for chunk in request.content.iter_chunked(65536):
            data += chunk
            if len(data) > MAX_FILE:
                return self.json_message("size", 413)
        if (mime := file_type(bytes(data))) is None:
            return self.json_message("type", 415)
        try:
            thing = "" if thing == "receipt" else thing  # endnu ikke sat på en ting
            name = request.query.get("name", "")
            if (when := request.query.get("when")) is None:
                file_id = await mate.add_file(thing, name, bytes(data), mime)
            else:  # et billede fra før eller efter, og så er det en opgave
                file_id = await mate.add_pic(thing, name, bytes(data), mime, when == "after")
        except BookError as err:
            return self.json_message(str(err), 400)
        except OSError:
            return self.json_message("failed", 500)
        return self.json({"id": file_id})


class FileView(HomeAssistantView):
    """Vis en fil. Skærmen åbner den med et underskrevet link, der kun virker kort."""

    url = "/api/fixmate/file/{file_id}"
    name = "api:fixmate:file"

    async def get(self, request: web.Request, file_id: str) -> web.StreamResponse:
        mate = _mate(request.app[KEY_HASS])
        file = mate.book.file(file_id) if mate and FILE_ID.match(file_id) else None
        if mate is None or file is None:
            return self.json_message("gone", 404)
        path = mate.folder / file_id
        how = "attachment" if "download" in request.query else "inline"
        if not await mate.hass.async_add_executor_job(path.is_file):
            return self.json_message("gone", 404)
        return web.FileResponse(
            path,
            headers={
                "Content-Type": file["type"],
                "Content-Disposition": f"{how}; filename*=UTF-8''{quote(_filename(file))}",
                "X-Content-Type-Options": "nosniff",
                "Cache-Control": "private, max-age=3600",
            },
        )


def _filename(file: dict[str, Any]) -> str:
    """Navnet med den rigtige endelse, så telefonen kan åbne den bagefter."""
    ending = scan.ENDINGS[file["type"]]
    stem = file["name"].replace("/", "-")
    known = (f".{ending}", ".jpeg") if ending == "jpg" else (f".{ending}",)
    return stem if stem.casefold().endswith(known) else f"{stem}.{ending}"


class BackupView(HomeAssistantView):
    """Hent hele servicebogen som en fil, eller se, hvad der er i en."""

    url = "/api/fixmate/backup"
    name = "api:fixmate:backup"

    async def get(self, request: web.Request) -> web.StreamResponse:
        hass = request.app[KEY_HASS]
        if not request[KEY_HASS_USER].is_admin:
            raise Unauthorized
        if (mate := _mate(hass)) is None:
            return self.json_message("not_loaded", 404)
        try:
            path = await mate.export()
        except OSError:
            return self.json_message("disk", 500)
        try:
            size = (await hass.async_add_executor_job(path.stat)).st_size
            name = f"fixmate-{mate.today.isoformat()}.zip"
            answer = web.StreamResponse(
                headers={
                    "Content-Type": "application/zip",
                    "Content-Length": str(size),
                    "Content-Disposition": f'attachment; filename="{name}"',
                    "Cache-Control": "no-store",
                }
            )
            await answer.prepare(request)
            file = await hass.async_add_executor_job(path.open, "rb")
            try:
                while chunk := await hass.async_add_executor_job(file.read, 262144):
                    await answer.write(chunk)
            finally:
                await hass.async_add_executor_job(file.close)
            await answer.write_eof()
            return answer
        finally:
            await hass.async_add_executor_job(backup.clean, path.parent)

    async def post(self, request: web.Request) -> web.Response:
        """Tag imod en backup, og svar med, hvad der er i den. Intet bliver ændret endnu."""
        hass = request.app[KEY_HASS]
        if not request[KEY_HASS_USER].is_admin:
            raise Unauthorized
        if (mate := _mate(hass)) is None:
            return self.json_message("not_loaded", 404)
        run = hass.async_add_executor_job
        folder = Path(await run(tempfile.mkdtemp, "", "fixmate-"))
        kept = False
        try:
            path, size = folder / "import.zip", 0
            file = await run(path.open, "wb")
            try:
                async for chunk in request.content.iter_chunked(262144):
                    size += len(chunk)
                    if size > backup.MAX_BACKUP:
                        return self.json_message("backup_size", 413)
                    await run(file.write, chunk)
            finally:
                await run(file.close)
            found = await mate.look(path)
            kept = True
            return self.json(found)
        except BookError as err:
            return self.json_message(str(err), 400)
        except OSError:
            return self.json_message("disk", 500)
        finally:
            if not kept:
                await run(backup.clean, folder)


# ---- handlinger ----


def _register_services(hass: HomeAssistant) -> None:
    def mate() -> FixMate:
        if (found := _mate(hass)) is None:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="not_loaded")
        return found

    def find(name: str) -> str:
        """Opgavens id, eller dens navn som på skærmen: "Emhætte: Rens filter"."""
        book = mate().book
        if name in book.tasks:
            return name
        wanted = name.casefold().strip()
        open_tasks = [k for k, t in book.tasks.items() if not t["closed"]]
        found = [k for k in open_tasks if book.title(k).casefold() == wanted] or [
            k for k in open_tasks if book.tasks[k]["name"].casefold() == wanted
        ]
        if len(found) != 1:
            key = "many" if found else "gone"
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key=key)
        return found[0]

    async def run(work: Awaitable[None]) -> None:
        try:
            await work
        except BookError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key=str(err)
            ) from err

    async def mark_done(call: ServiceCall) -> None:
        data = call.data
        key = find(data["task"])
        await run(mate().done(key, data.get("cost"), data.get("note")))
        if record := hass.data.get("homemate_record"):
            await record("fix", call.context.user_id, mate().today.isoformat(), key, True)

    async def postpone(call: ServiceCall) -> None:
        await run(mate().later(find(call.data["task"]), call.data["days"]))

    async def get_tasks(call: ServiceCall) -> ServiceResponse:
        today = mate().today
        rows = mate().book.public(today)["tasks"]
        keep = ("id", "title", "due", "days", "needs", "note")
        return {
            "tasks": [
                {k: r[k] for k in keep}
                for r in rows
                if r["days"] is not None and r["days"] <= call.data["days"]
            ]
        }

    task = {vol.Required("task"): cv.string}
    days = vol.All(vol.Coerce(int), vol.Range(1, 365))
    hass.services.async_register(
        DOMAIN,
        "mark_done",
        mark_done,
        vol.Schema(
            {
                **task,
                vol.Optional("cost"): vol.All(vol.Coerce(float), vol.Range(0, 10_000_000)),
                vol.Optional("note"): cv.string,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN, "postpone", postpone, vol.Schema({**task, vol.Optional("days", default=7): days})
    )
    hass.services.async_register(
        DOMAIN,
        "get_tasks",
        get_tasks,
        vol.Schema(
            {
                vol.Optional("days", default=0): vol.All(vol.Coerce(int), vol.Range(0, 3650)),
            }
        ),
        supports_response=SupportsResponse.ONLY,
    )
