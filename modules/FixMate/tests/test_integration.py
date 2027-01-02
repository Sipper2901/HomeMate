"""FixMate i Home Assistant."""

import io
import json
import zipfile
from datetime import timedelta

import pytest
from homeassistant.core import Context
from homeassistant.exceptions import ServiceValidationError
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.fixmate.book import Book
from custom_components.fixmate.const import DOMAIN

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 50


@pytest.fixture
async def entry(hass, hass_storage):
    await async_setup_component(hass, "homeassistant", {})
    row = MockConfigEntry(domain=DOMAIN, title="FixMate")
    row.add_to_hass(hass)
    assert await hass.config_entries.async_setup(row.entry_id)
    await hass.async_block_till_done()
    return row


async def test_opsaetning(hass) -> None:
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    done = await hass.config_entries.flow.async_configure(flow["flow_id"], {})
    assert done["type"] == "create_entry"


async def ask(client, action, data=None):
    await client.send_json_auto_id({"type": "fixmate/do", "action": action, "data": data or {}})
    while (answer := await client.receive_json())["type"] == "event":
        pass
    return answer


async def test_skaermen_og_enhederne(hass, entry, hass_ws_client) -> None:
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "fixmate/subscribe"})
    assert (await client.receive_json())["success"]
    assert (await client.receive_json())["event"]["things"] == []
    today = dt_util.now().date()
    tasks = [{"name": "Vask filter", "every": 2, "unit": "months", "next": today.isoformat()}]
    answer = await ask(client, "thing", {"thing": {"name": "Emhætte"}, "tasks": tasks})
    assert answer["success"]
    assert hass.states.get("sensor.fixmate_waiting_tasks").state == "1"
    assert hass.states.get("sensor.fixmate_next_task").attributes["task"] == "Emhætte: Vask filter"
    assert hass.states.get("todo.fixmate_tasks").state == "1"
    assert hass.states.get("calendar.fixmate_plan").state == "on"
    # En forkert opgave tager ikke en halv ting med
    bad = await ask(
        client, "thing", {"thing": {"name": "Ovn"}, "tasks": [{"name": "", "every": 1}]}
    )
    assert bad["error"]["code"] == "name" and len(entry.runtime_data.book.things) == 1
    assert (await ask(client, "thing", {"thing": 3}))["error"]["code"] == "invalid"
    assert (await ask(client, "shop", {"id": "x"}))["error"]["code"] == "list"

    found = await hass.services.async_call(
        DOMAIN, "get_tasks", {}, blocking=True, return_response=True
    )
    assert [t["title"] for t in found["tasks"]] == ["Emhætte: Vask filter"]
    data = {"task": "vask filter", "cost": 20}
    await hass.services.async_call(DOMAIN, "mark_done", data, blocking=True)
    assert hass.states.get("sensor.fixmate_waiting_tasks").state == "0"
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "mark_done", {"task": "nej"}, blocking=True)

    # Overlever en genstart
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.book.spent(today.year) == 20


async def test_huskelisten(hass, entry) -> None:
    async def call(service, **data):
        data["entity_id"] = "todo.fixmate_tasks"
        await hass.services.async_call("todo", service, data, blocking=True)

    await call("add_item", item="Køb pære")
    book = entry.runtime_data.book
    (key,) = book.tasks
    await call("update_item", item="Køb pære", due_date="2030-05-01")
    assert book.due(key).isoformat() == "2030-05-01"
    await call("update_item", item="Køb pære", status="completed")
    assert book.tasks[key]["closed"]
    events = await hass.services.async_call(
        "calendar",
        "get_events",
        {"entity_id": "calendar.fixmate_plan", "duration": {"days": 5000}},
        blocking=True,
        return_response=True,
    )
    assert events["calendar.fixmate_plan"]["events"] == []


async def test_foeler_og_beskeder(hass, entry) -> None:
    mate, today = entry.runtime_data, dt_util.now().date()
    sent = async_mock_service(hass, "notify", "mobile_app_test")
    hass.states.async_set("sensor.filter", "50")
    key = mate.book.save_task({"name": "Filter", "entity": "sensor.filter", "limit": 10}, today)
    mate.book.set_settings({"phones": ["mobile_app_test", "mobile_app_vaek"]})
    await mate.changed()
    for value in ("unavailable", "nan", "5"):
        assert mate.book.waiting(today) == []
        hass.states.async_set("sensor.filter", value)
        await hass.async_block_till_done()
    assert mate.book.waiting(today) == [key]
    await mate.remind()
    await mate.remind()
    assert len(sent) == 1 and "Filter" in sent[0].data["title"]
    press = {"action": sent[0].data["data"]["actions"][0]["action"]}
    hass.bus.async_fire("mobile_app_notification_action", press, context=Context())
    await hass.async_block_till_done()
    assert len(mate.book.tasks[key]["history"]) == 1
    assert sent[-1].data["message"] == "clear_notification"
    # Et tryk mere på den gamle besked gør ingenting
    hass.bus.async_fire("mobile_app_notification_action", press)
    await hass.async_block_till_done()
    assert len(mate.book.tasks[key]["history"]) == 1

    for n in range(5):
        day = (today - timedelta(days=n)).isoformat()
        mate.book.save_task({"name": f"Nr. {n}", "next": day}, today)
    before = len(sent)
    await mate.remind()
    assert len(sent) == before + 1 and "5" in sent[-1].data["title"]


async def test_filer(hass, entry, hass_client, hass_client_no_auth, tmp_path) -> None:
    mate = entry.runtime_data
    mate.folder = tmp_path / "fixmate"
    thing = mate.book.save_thing({"name": "Ovn"})
    client = await hass_client()
    up = f"/api/fixmate/upload/{thing}?name=b%C3%B8n.png"
    assert (await client.post(up, data=b"<html>")).status == 415
    assert (await client.post("/api/fixmate/upload/nej", data=PNG)).status == 400
    answer = await client.post(up, data=PNG)
    assert answer.status == 200
    file = (await answer.json())["id"]
    page = await client.get(f"/api/fixmate/file/{file}")
    assert page.status == 200 and await page.read() == PNG
    assert page.headers["Content-Type"] == "image/png"
    stranger = await hass_client_no_auth()
    assert (await stranger.get(f"/api/fixmate/file/{file}")).status == 401
    assert (await stranger.post(up, data=PNG)).status == 401
    assert (await client.get("/api/fixmate/file/..%2f..%2fsecrets.yaml")).status in (400, 404)
    await mate.drop_files(mate.book.remove_thing(thing))
    assert not list(mate.folder.iterdir())
    assert (await client.get(f"/api/fixmate/file/{file}")).status == 404


async def test_billeder_foer_og_efter(hass, entry, hass_client, hass_ws_client, tmp_path) -> None:
    mate = entry.runtime_data
    mate.folder = tmp_path / "fixmate"
    ws, http = await hass_ws_client(hass), await hass_client()
    thing = mate.book.save_thing({"name": "Ovn"})
    key = mate.book.save_task({"name": "Rens", "every": 1, "thing": thing}, mate.today)
    up = f"/api/fixmate/upload/{key}?name=a.png&when="
    assert (await http.post(f"{up}before", data=b"%PDF-1.4 x")).status == 400
    ids = [(await (await http.post(up + w, data=PNG)).json())["id"] for w in ("before", "after")]
    assert (await http.get(f"/api/fixmate/file/{ids[0]}")).status == 200
    took = await ask(ws, "remove_pic", {"id": ids[1], "task": key})
    assert (await http.get(f"/api/fixmate/file/{ids[1]}")).status == 404
    assert await mate.undo(took["result"]["undo"])
    assert (await http.get(f"/api/fixmate/file/{ids[1]}")).status == 200
    await ask(ws, "done", {"id": key, "cost": 75})
    gone = await ask(ws, "remove_task", {"id": key})
    assert mate.book.upkeep(thing) == 75 and not mate.book.files()
    assert await mate.undo(gone["result"]["undo"])
    assert mate.book.upkeep(thing) == 75 and mate.book.files() == set(ids)
    assert (await http.get(f"/api/fixmate/file/{ids[0]}")).status == 200


async def test_kvittering_fra_start_til_slut(
    hass, entry, hass_client, hass_ws_client, tmp_path
) -> None:
    mate = entry.runtime_data
    mate.folder = tmp_path / "fixmate"
    ws, http = await hass_ws_client(hass), await hass_client()
    rows = [{"name": "Tv", "device": "1"}, {"name": "Lampe", "device": "2"}]
    ids = (await ask(ws, "things", {"things": rows}))["result"]["ids"]
    up = "/api/fixmate/upload/receipt?name=bon.png"
    file = (await (await http.post(up, data=PNG)).json())["id"]
    assert (await http.get(f"/api/fixmate/file/{file}")).status == 200
    assert (await ask(ws, "read", {"id": file}))["error"]["code"] == "no_ai"
    assert (await ask(ws, "read", {"id": "nej"}))["error"]["code"] == "gone"
    guess = (await ask(ws, "estimate", {"shop": "Proshop"}))["result"]
    assert guess["claims"] == 24 and guess["how"] == "shop"
    data = {"file": file, "things": ids, "shop": "Proshop", "bought": "2026-01-02"}
    assert (await ask(ws, "receipt", data))["result"]["ids"] == ids
    assert (await ask(ws, "remove_file", {"id": file, "thing": ids[0]}))["success"]
    assert (mate.folder / file).exists()  # lampen bruger den stadig
    assert (await ask(ws, "remove_thing", {"id": ids[1]}))["success"]
    assert not (mate.folder / file).exists()

    file = (await (await http.post(up, data=PNG)).json())["id"]
    assert (await ask(ws, "drop", {"id": file}))["success"]
    assert not [f for f in mate.folder.iterdir() if f.suffix != ".gone"] and not mate.book.loose


async def test_besked_om_reklamation(hass, entry) -> None:
    mate, today = entry.runtime_data, dt_util.now().date()
    sent = async_mock_service(hass, "notify", "mobile_app_test")
    mate.book.set_settings({"phones": ["mobile_app_test"]})
    bought = (today - timedelta(days=715)).isoformat()
    mate.book.save_thing({"name": "Tv", "bought": bought, "country": "DK"})
    await mate.remind()
    await mate.remind()
    assert len(sent) == 1 and sent[0].data["message"].endswith("(estimate)")
    assert hass.states.get("calendar.fixmate_plan").attributes["message"].startswith("⚖️ Tv")


async def test_backup_ud_og_ind(hass, entry, hass_client, hass_ws_client, tmp_path) -> None:
    mate = entry.runtime_data
    mate.folder = tmp_path / "fixmate"
    http, ws = await hass_client(), await hass_ws_client(hass)
    tv = mate.book.save_thing({"name": "Tv", "device": "abc", "bought": "2026-01-01"})
    file = await mate.add_file(tv, "bon", PNG, "image/png")
    # Hentes som i browseren: med et underskrevet link
    link = {"type": "auth/sign_path", "path": f"/api/fixmate/file/{file}?download=1"}
    await ws.send_json_auto_id(link)
    path = (await ws.receive_json())["result"]["path"]
    page = await http.get(path, headers={"Authorization": ""})
    assert page.headers["Content-Disposition"] == "attachment; filename*=UTF-8''bon.png"
    found = (await ask(ws, "device", {"device": "abc"}))["result"]["things"]
    assert found[0]["bought"] == "2026-01-01" and found[0]["files"] == 1
    assert (await ask(ws, "device", {"device": ""}))["result"]["things"] == []

    await ws.send_json_auto_id({"type": "auth/sign_path", "path": "/api/fixmate/backup"})
    path = (await ws.receive_json())["result"]["path"]
    answer = await http.get(path, headers={"Authorization": ""})
    assert answer.status == 200 and answer.headers["Content-Disposition"].endswith('.zip"')
    box = await answer.read()

    assert (await ask(ws, "import", {"how": "add"}))["error"]["code"] == "gone"
    await mate.drop_files(mate.book.remove_thing(tv))
    lamp = mate.book.save_thing({"name": "Lampe"})
    other = await mate.add_file(lamp, "x", PNG, "image/png")
    seen = await (await http.post("/api/fixmate/backup", data=box)).json()
    assert (seen["things"], seen["tasks"], seen["files"], seen["missing"]) == (1, 0, 1, 0)
    assert list(mate.book.things) == [lamp]  # intet er ændret endnu
    assert (await ask(ws, "import", {"how": "add"}))["success"]
    assert set(mate.book.things) == {tv, lamp} and (mate.folder / file).read_bytes() == PNG

    await http.post("/api/fixmate/backup", data=box)
    assert (await ask(ws, "import", {"how": "replace"}))["success"]
    assert list(mate.book.things) == [tv] and not (mate.folder / other).exists()
    assert mate._import is None


async def test_backup_der_ikke_dur(
    hass, entry, hass_client, hass_ws_client, hass_read_only_access_token, tmp_path
) -> None:
    mate = entry.runtime_data
    mate.folder = tmp_path / "fixmate"
    http = await hass_client()

    def box(files: dict, version=1) -> bytes:
        out = io.BytesIO()
        data = Book().dump() | {"things": files}
        head = {"app": "fixmate", "version": version, "made": "2026-01-01T00:00:00", "data": data}
        with zipfile.ZipFile(out, "w") as z:
            z.writestr("fixmate.json", json.dumps(head))
            z.writestr("files/" + "a" * 32, b"<html>")
        return out.getvalue()

    for data, code in ((b"nej", "backup"), (box({}, 2), "newer"), (box([1]), "backup")):
        answer = await http.post("/api/fixmate/backup", data=data)
        assert answer.status == 400 and (await answer.json())["message"] == code
    # En fil, der ikke er et billede eller en PDF, kommer ikke med ind
    source = Book()
    key = source.save_thing({"name": "Tv"})
    source.things[key]["files"] = [{"id": "a" * 32, "name": "x", "type": "image/png"}]
    assert (await http.post("/api/fixmate/backup", data=box(source.things))).status == 200
    ws = await hass_ws_client(hass)
    assert (await ask(ws, "import", {"how": "replace"}))["success"]
    assert mate.book.things[key]["files"] == [] and not list(mate.folder.iterdir())

    guest = await hass_client(hass_read_only_access_token)
    assert (await guest.get("/api/fixmate/backup")).status == 401
    assert (await guest.post("/api/fixmate/backup", data=b"")).status == 401
    ws = await hass_ws_client(hass, hass_read_only_access_token)
    assert (await ask(ws, "import", {"how": "replace"}))["error"]["code"] == "admin"


async def test_nyt_navn_i_huskelisten(hass, entry) -> None:
    mate, today = entry.runtime_data, dt_util.now().date()
    oven = mate.book.save_thing({"name": "Ovn"})
    key = mate.book.save_task({"name": "Rens", "thing": oven, "next": today.isoformat()}, today)
    await mate.changed()
    await hass.async_block_till_done()
    data = {"entity_id": "todo.fixmate_tasks", "item": key, "rename": "Ovn: Rens grundigt"}
    await hass.services.async_call("todo", "update_item", data, blocking=True)
    assert mate.book.title(key) == "Ovn: Rens grundigt"


async def test_med_i_den_samlede_backup(hass, entry, tmp_path) -> None:
    """Gennem ✨-menuen: lav filen, ødelæg alt, og hent det ind igen."""
    hass.config.language = "da"
    mate, menu = entry.runtime_data, hass.data["mates_hub"]
    mate.folder = tmp_path / "fixmate"
    tv = mate.book.save_thing({"name": "Tv"})
    file = await mate.add_file(tv, "bon", PNG, "image/png")
    before = json.loads(json.dumps(mate.book.dump()))
    assert (await menu.backup())["apps"] == ["FixMate"]
    await mate.drop_files(mate.book.remove_thing(tv))
    assert not (mate.folder / file).exists()
    seen = await menu.look(menu.made[0])
    assert seen["apps"][0]["state"] == "ok" and "1 filer" in seen["apps"][0]["text"]
    assert len(await menu.restore(["fixmate"], True, seen["preview"])) == 2
    assert json.loads(json.dumps(mate.book.dump())) == before
    assert (mate.folder / file).read_bytes() == PNG


async def test_det_der_er_galt_staar_under_reparationer(hass, entry) -> None:
    mate = entry.runtime_data
    assert mate.problems() == {}
    mate.book.settings.update(phones=["mobile_app_væk"], ai="ai_task.væk")
    assert set(mate.problems()) == {"phone:mobile_app_væk", "ai:ai_task.væk"}


async def test_fortryd_en_sletning(hass, entry, hass_ws_client, tmp_path) -> None:
    mate, ws = entry.runtime_data, await hass_ws_client(hass)
    mate.folder = tmp_path / "fixmate"
    tv = mate.book.save_thing({"name": "Tv"})
    file = await mate.add_file(tv, "bon", PNG, "image/png")
    mate.book.save_task({"name": "Støv af", "thing": tv, "every": 1}, mate.today)
    before = json.loads(json.dumps(mate.book.dump()))

    async def undo(key):
        data = {"app": "fixmate", "key": key}
        await ws.send_json_auto_id({"type": "mates/do", "action": "undo", "data": data})
        return (await ws.receive_json())["success"]

    key = (await ask(ws, "remove_thing", {"id": tv}))["result"]["undo"]
    assert not mate.book.things and not mate.book.tasks and not (mate.folder / file).exists()
    assert await undo(key) and mate.book.dump() == before
    assert (mate.folder / file).read_bytes() == PNG
    # Ti minutter efter er filen helt væk, og så kan det ikke fortrydes
    key = (await ask(ws, "remove_file", {"id": file, "thing": tv}))["result"]["undo"]
    assert len(list(mate.folder.iterdir())) == 1
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=12))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert not list(mate.folder.iterdir())
    # Efter en genstart er der ryddet op
    (mate.folder / f"{file}.gone").write_bytes(PNG)
    mate._sweep()
    assert not list(mate.folder.iterdir())


async def test_reservedele_og_returfrist(hass, entry, hass_ws_client) -> None:
    mate, ws = entry.runtime_data, await hass_ws_client(hass)
    sent = async_mock_service(hass, "notify", "mobile_app_test")
    shopped = async_mock_service(hass, "todo", "add_item")
    mate.book.set_settings({"phones": ["mobile_app_test"], "list": "todo.indkob"})
    back = (mate.today + timedelta(days=3)).isoformat()
    vent = mate.book.save_thing({"name": "Ventilation", "back": back})
    part = {"name": "HEPA-filter", "number": "ABC-1", "url": "https://butik.example/abc"}
    key = (await ask(ws, "part", {"thing": vent, "part": part}))["result"]["id"]
    for bad, why in (("javascript:alert(1)", "url"), ("https://a b", "url"), ("ftp://x", "url")):
        row = {"thing": vent, "part": {**part, "url": bad}}
        assert (await ask(ws, "part", row))["error"]["code"] == why
    assert (await ask(ws, "shop_part", {"thing": vent, "id": key}))["success"]
    task = {"name": "Skift", "thing": vent, "needs": "hepa-filter", "next": back}
    todo = mate.book.save_task(task, mate.today)
    assert (await ask(ws, "shop", {"id": todo}))["success"]
    assert [c.data["item"] for c in shopped] == ["HEPA-filter (ABC-1)"] * 2
    # Rettes tingen, bliver delene, og alt kommer med i en backup
    mate.book.save_thing({**mate.book.things[vent], "id": vent, "name": "Anlæg"})
    again = type(mate.book).restore(mate.book.dump(), "DK", mate.today)
    assert again.things == mate.book.things and again.things[vent]["parts"][0]["number"] == "ABC-1"
    await mate.remind()
    await mate.remind()
    assert [c.data["title"] for c in sent].count("Sending Anlæg back?") == 1
    assert {r["icon"] for r in mate.week()} == {"🔧", "↩️"}
    assert any("ABC-1" in r["text"] for r in mate.find())
    gone = (await ask(ws, "remove_part", {"thing": vent, "id": key}))["result"]
    assert not mate.book.things[vent]["parts"] and await mate.undo(gone["undo"])
    assert mate.book.things[vent]["parts"][0]["id"] == key
