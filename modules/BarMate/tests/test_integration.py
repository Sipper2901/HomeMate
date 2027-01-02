"""BarMate i en rigtig Home Assistant."""

import json
from pathlib import Path

import pytest
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_mock_service,
)

from custom_components.barmate.const import DOMAIN

ROOT = Path(__file__).parent.parent / "custom_components" / DOMAIN
BOTTLES = [
    {"name": "Gin", "kind": "gin", "size": 70, "left": 70, "price": 100},
    {"name": "Tonic", "kind": "tonic", "size": 100, "left": 100},
]


async def open_bar(hass):
    entry = MockConfigEntry(domain=DOMAIN, title="BarMate", data={"name": "Testbaren"})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def talk(hass, hass_ws_client):
    client = await hass_ws_client(hass)
    number = iter(range(1, 1000))

    async def ask(kind, **data):
        await client.send_json({"id": next(number), "type": f"barmate/{kind}", **data})
        while True:
            msg = await client.receive_json()
            if msg["type"] == "result":
                return msg

    async def do(action, **data):
        return await ask("do", action=action, data=data)

    ask.do, ask.client = do, client
    return ask


@pytest.fixture
async def entry(hass):
    return await open_bar(hass)


@pytest.fixture
async def ws(hass, entry, hass_ws_client):
    return await talk(hass, hass_ws_client)


def pantry(hass, items):
    """MenuMates lager, som MenuMate selv viser det."""
    registry = er.async_get(hass)
    entity = registry.async_get_or_create(
        "sensor", "menumate", "abc_pantry", suggested_object_id="mit_lager"
    )
    hass.states.async_set(entity.entity_id, len(items), {"items": items})
    return entity.entity_id


async def test_config_flow(hass):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] == "form"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"name": "Min bar"})
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    assert result["result"].runtime_data.settings["name"] == "Min bar"
    again = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert again["reason"] == "single_instance_allowed"


async def test_setup_and_files(hass, entry, hass_client):
    assert "barmate" in hass.data["frontend_panels"]
    client = await hass_client()
    url = hass.data[DOMAIN]["url"]
    for name in ("barmate", "logic", "art", "steps", "text", "style"):
        response = await client.get(url.replace("barmate.js", f"{name}.js"))
        assert response.status == 200, name
    assert (await client.get(url.replace("barmate.js", "catalog.json"))).status == 200


async def test_reload_and_unload(hass, entry, ws):
    await ws.do("items", items=BOTTLES)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.barmate_bottles").state == "1"
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert "barmate" not in hass.data["frontend_panels"]
    assert (await ws.do("undo"))["error"]["code"] == "not_found"


async def test_make_a_drink_updates_everything(hass, entry, ws):
    events = async_capture_events(hass, "barmate_drink_made")
    assert (await ws.do("items", items=BOTTLES))["success"]
    await hass.async_block_till_done()
    assert hass.states.get("sensor.barmate_drinks_you_can_make_now").state == "1"
    assert hass.states.get("sensor.barmate_bar_value").state == "100"
    items = entry.runtime_data.bar.data["items"]
    used = [{"id": items[0]["id"], "amt": 5}, {"id": items[1]["id"], "amt": 15}]
    assert (await ws.do("make", recipe="gin_tonic", servings=1, used=used))["success"]
    assert [i["left"] for i in items] == [65, 85]
    await hass.async_block_till_done()
    assert events[0].data["name"] == "Gin & Tonic"
    assert (await ws.do("undo"))["success"]
    assert [i["left"] for i in items] == [70, 100]


async def test_subscription(hass, entry, hass_ws_client):
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "barmate/subscribe"})
    assert (await client.receive_json())["success"]
    first = (await client.receive_json())["event"]
    assert first["bar"]["settings"]["name"] == "Testbaren"
    assert not first["links"]["shopping"]
    await entry.runtime_data.add_wish({"who": "Anna", "text": "noget friskt"})
    assert (await client.receive_json())["event"]["bar"]["wishes"][0]["who"] == "Anna"


async def test_menumate_stock_and_shopping(hass, entry, ws):
    change = async_mock_service(hass, "menumate", "update_pantry_item")
    shop = async_mock_service(hass, "menumate", "add_shopping_item")
    limes = {"name": "lime", "amount": 3.0, "unit": "stk", "text": "3 lime"}
    entity = pantry(hass, [limes, {"name": "hakket oksekød", "amount": 450.0, "unit": "g"}])
    await hass.async_block_till_done()
    mate = entry.runtime_data
    # Køkkenet blev fundet, da MenuMate kom til. Tilstanden læses, når den ændrer sig.
    hass.states.async_set(entity, 1, {"items": [limes]})
    await hass.async_block_till_done()
    assert [i["name"] for i in mate.extra] == ["lime"]
    await ws.do("items", items=[{"name": "Vodka", "kind": "vodka", "size": 70, "left": 70}])
    await ws.do("items", items=[{"name": "Sukker", "kind": "sugar", "size": 1, "left": 1}])
    assert [r["id"] for r in mate.bar.can_make(mate.extra)] == ["caipiroska"]
    await hass.services.async_call(
        DOMAIN, "make_drink", {"drink": "caipiroska", "servings": 2}, blocking=True
    )
    assert change[0].data == {"name": "lime", "unit": "stk", "change": -2}
    assert mate.bar.data["items"][0]["left"] == 58
    assert (await ws.do("shop", items=["Tonic", "Mynte"]))["result"] == {"added": 2}
    assert [c.data["item"] for c in shop] == ["Tonic", "Mynte"]
    await ws.do("settings", settings={"menumate": False})
    assert mate.extra == []
    assert (await ws.do("shop", items=["Tonic"]))["error"]["message"] == "no_list"


async def test_screen_hears_when_menumate_starts(hass, entry, hass_ws_client):
    client = await hass_ws_client(hass)
    await client.send_json({"id": 1, "type": "barmate/subscribe"})
    await client.receive_json()
    assert not (await client.receive_json())["event"]["links"]["menumate"]
    async_mock_service(hass, "menumate", "add_shopping_item")
    await hass.async_block_till_done()
    assert (await client.receive_json())["event"]["links"]["menumate"]


async def test_undo_by_id(hass, entry, ws):
    await ws.do("items", items=BOTTLES)
    gin = entry.runtime_data.bar.data["items"][0]
    use = [{"id": gin["id"], "amt": 5}]
    first = (await ws.do("make", recipe="gin_tonic", used=use))["result"]["log"]
    await ws.do("make", recipe="gin_tonic", used=[{"id": gin["id"], "amt": 7}])
    assert (await ws.do("undo", id=first))["success"]
    assert gin["left"] == 63


async def test_bottle_for_dinner(hass, entry, ws):
    wine = {"name": "Chianti", "kind": "red_wine", "size": 75, "left": 75}
    await ws.do("items", items=[wine])

    async def call(name, **data):
        return await hass.services.async_call(
            "barmate", name, data, blocking=True, return_response=True
        )

    fit = await call("pair_food", dish="Hakkebøf med løg")
    assert fit["bottle"] == "Chianti"
    (row,) = fit["bottles"]
    assert (row["open"], row["glass"]) == (75, 15)
    used = await call("use_bottle", bottle=row["id"], cl=30)
    assert used["left"] == 45
    assert await call("put_back", log=used["log"]) == {"done": True}
    assert await call("put_back", log=used["log"]) == {"done": False}
    assert entry.runtime_data.bar.data["items"][0]["left"] == 75
    with pytest.raises(ServiceValidationError):
        await call("use_bottle", bottle="Ukendt")


async def test_other_shopping_list(hass, entry, ws):
    calls = async_mock_service(hass, "todo", "add_item")
    assert (await ws.do("settings", settings={"todo": "todo.indkoeb"}))["success"]
    assert (await ws.do("shop", items=["Tonic"]))["success"]
    assert calls[0].data == {"item": "Tonic", "entity_id": "todo.indkoeb"}


async def test_switch_starts_the_scene_once(hass, entry, ws):
    calls = async_mock_service(hass, "scene", "turn_on")
    hass.states.async_set("scene.bar", "unknown")
    await ws.do("settings", settings={"scene": "scene.bar"})
    for _ in range(2):
        await hass.services.async_call(
            "switch", "turn_on", {"entity_id": "switch.barmate_bar"}, blocking=True
        )
    await hass.async_block_till_done()
    assert len(calls) == 1
    assert hass.states.get("switch.barmate_bar").state == "on"
    await ws.do("open", open=False)
    assert hass.states.get("switch.barmate_bar").state == "off"


async def test_only_admins_change_settings(
    hass, entry, hass_ws_client, hass_read_only_access_token
):
    client = await hass_ws_client(hass, hass_read_only_access_token)
    for number, action in enumerate(("settings", "restore", "clear"), 1):
        await client.send_json({"id": number, "type": "barmate/do", "action": action, "data": {}})
        assert (await client.receive_json())["error"]["code"] == "unauthorized"
    wish = {"wish": {"text": "en øl"}}
    await client.send_json({"id": 9, "type": "barmate/do", "action": "wish", "data": wish})
    assert (await client.receive_json())["success"]


@pytest.mark.parametrize(
    ("action", "data"),
    [
        ("items", {}),
        ("items", {"items": [4]}),
        ("items", {"items": [{"name": "x", "kind": "nej"}]}),
        ("make", {"recipe": "mojito"}),
        ("make", {"recipe": "nej", "used": []}),
        ("make", {"recipe": "mojito", "used": [], "servings": 900}),
        ("make", {"recipe": "mojito", "used": [{"id": "x", "amt": "y"}]}),
        ("remove", {"what": "settings", "id": "x"}),
        ("remove", {"what": "items", "id": "x"}),
        ("rate", {"recipe": "nej", "rating": {"stars": 3}}),
        ("rate", {"recipe": "mojito", "rating": {"stars": 9}}),
        ("restore", {"bar": []}),
        ("wish", {"wish": {"text": "  "}}),
        ("shop", {"items": []}),
        ("undo", {}),
    ],
)
async def test_nonsense_is_refused(hass, entry, ws, action, data, caplog):
    before = json.dumps(entry.runtime_data.bar.data)
    assert not (await ws.do(action, **data))["success"]
    assert json.dumps(entry.runtime_data.bar.data) == before
    assert "Traceback" not in caplog.text


async def test_backup_file_and_import(hass, entry, ws, hass_client, hass_client_no_auth):
    photo = "data:image/jpeg;base64,/9j/4AAQ"
    key = (await ws("photo", save=photo))["result"]["photo"]
    await ws.do("items", items=[{**BOTTLES[0], "photo": key, "keep": True}])
    assert (await (await hass_client_no_auth()).get("/api/barmate/backup")).status == 401
    response = await (await hass_client()).get("/api/barmate/backup")
    assert "attachment" in response.headers["Content-Disposition"]
    saved = await response.json()
    assert saved["photos"] == {key: photo}
    # Tilføj: gin er her i forvejen, tonic mangler
    more = {**saved["bar"], "items": [*saved["bar"]["items"], BOTTLES[1]]}
    entry.runtime_data.bar.data["items"][0]["left"] = 12
    assert (await ws.do("restore", bar=more, add=True))["result"] == {"added": 1}
    items = entry.runtime_data.bar.data["items"]
    assert [(i["name"], i["left"]) for i in items] == [("Gin", 12), ("Tonic", 100)]
    # Erstat alt, efter at baren er tømt
    await ws.do("clear")
    entry.runtime_data.photos.clear()
    assert (await ws.do("restore", bar=saved["bar"]))["success"]
    assert (await ws("photo", save=photo, key=key))["result"]["photo"] == key
    assert entry.runtime_data.backup()["bar"] == saved["bar"]
    assert entry.runtime_data.backup()["photos"] == {key: photo}
    assert not (await ws("photo", save=photo, key="../x"))["success"]


async def test_photos(hass, entry, ws):
    photo = "data:image/jpeg;base64,/9j/4AAQ"
    key = (await ws("photo", save=photo))["result"]["photo"]
    assert (await ws("photo", get=[key, "x"]))["result"]["photos"] == {key: photo}
    for bad in ("data:text/html;base64,/9j/", "data:image/jpeg;base64,/9j/" + "A" * 200_000):
        assert not (await ws("photo", save=bad))["success"]


async def test_services(hass, entry, ws):
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            DOMAIN, "spin_wheel", {}, blocking=True, return_response=True
        )
    await ws.do("items", items=BOTTLES)
    spin = await hass.services.async_call(
        DOMAIN, "spin_wheel", {}, blocking=True, return_response=True
    )
    assert spin == {"id": "gin_tonic", "name": "Gin & Tonic"}
    drinks = await hass.services.async_call(
        DOMAIN, "get_drinks", {}, blocking=True, return_response=True
    )
    assert [d["id"] for d in drinks["drinks"]] == ["gin_tonic"]
    assert hass.services.supports_response(DOMAIN, "get_drinks") == SupportsResponse.ONLY
    for wrong in ("Findes ikke", "Mojito"):
        with pytest.raises(ServiceValidationError):
            await hass.services.async_call(DOMAIN, "make_drink", {"drink": wrong}, blocking=True)
    await hass.services.async_call(DOMAIN, "add_wish", {"wish": "rom", "who": "Bo"}, blocking=True)
    assert entry.runtime_data.bar.data["wishes"][0]["text"] == "rom"


async def test_food_service(hass, entry, ws):
    async def ask():
        return await hass.services.async_call(
            DOMAIN, "pair_food", {"dish": "Lasagne"}, blocking=True, return_response=True
        )

    assert await ask() == {"bottle": None, "drinks": [], "bottles": []}
    await ws.do("items", items=[{"name": "Chianti", "kind": "red_wine", "size": 75, "left": 75}])
    fit = await ask()
    assert (fit["bottle"], fit["drinks"]) == ("Chianti", [])


async def test_scan(hass, hass_ws_client, tmp_path, monkeypatch):
    """Billedet ligger kun i mediemappen, mens AI'en læser det."""
    # Nyere Home Assistant kræver, at alt er sat op, før den første forbindelse åbnes
    assert await async_setup_component(hass, "homeassistant", {})
    assert await async_setup_component(hass, "ai_task", {})
    entry = await open_bar(hass)
    ws = await talk(hass, hass_ws_client)
    photo = "data:image/jpeg;base64,/9j/4AAQ"
    assert (await ws("scan", images=[photo]))["error"]["message"] == "no_ai"
    await ws.do("settings", settings={"ai": "ai_task.test"})
    hass.config.media_dirs = {"local": str(tmp_path)}
    seen = []

    async def answer(hass, **asked):
        seen.append([p.name for p in tmp_path.iterdir()])
        assert asked["entity_id"] == "ai_task.test"
        if "attachments" not in asked:
            return type("R", (), {"data": '{"1": 120}'})()
        text = '{"bottles":[{"name":"Aperol","kind":"aperol","size_cl":70}]}'
        return type("R", (), {"data": text})()

    monkeypatch.setattr("homeassistant.components.ai_task.async_generate_data", answer)
    items = (await ws("scan", images=[photo]))["result"]["items"]
    assert [i["kind"] for i in items] == ["aperol"]
    assert entry.runtime_data.bar.data["items"] == []  # først når listen er godkendt
    assert len(seen[0]) == 1
    assert list(tmp_path.iterdir()) == []
    await ws.do("items", items=items)
    assert (await ws("prices"))["result"] == {"found": 1}
    assert entry.runtime_data.bar.data["items"][0]["price"] == 120
    assert (await ws("prices"))["result"] == {"found": 0}


def test_languages_match():
    def keys(value, path=""):
        if isinstance(value, dict):
            return {k for key, v in value.items() for k in keys(v, f"{path}/{key}")}
        return {path}

    da, en = (
        json.loads((ROOT / "translations" / f"{lang}.json").read_text(encoding="utf-8"))
        for lang in ("da", "en")
    )
    assert keys(da) == keys(en)


async def test_planlaeg_fest(hass) -> None:
    await open_bar(hass)

    async def ask(**data):
        return await hass.services.async_call(
            DOMAIN, "plan_party", data, blocking=True, return_response=True
        )

    plan = await ask(guests=6, children=2)
    assert [d["count"] for d in plan["drinks"]] == [4, 4, 8] and plan["ice_kg"] == 4
    assert "Gin" in plan["drinks"][0]["ingredients"]
    assert any(line.endswith(" cl") for line in plan["shopping"])
    again = await ask(guests=6, without=[plan["drinks"][0]["id"]])
    assert plan["drinks"][0]["id"] not in [d["id"] for d in again["drinks"]]
    assert await ask(guests=0) == {"drinks": [], "shopping": [], "ice_kg": 0}


async def test_med_i_den_samlede_backup(hass, entry, tmp_path) -> None:
    """Gennem ✨-menuen: lav filen, ødelæg alt, og hent det ind igen."""
    hass.config.language = "da"
    mate, menu = entry.runtime_data, hass.data["mates_hub"]
    item = {"name": "Gin", "kind": "gin", "photo": "billede"}
    mate.photos["billede"] = photo = "data:image/jpeg;base64,/9j/abc"
    mate.bar.save_items([item], "2026-12-29")
    before = json.loads(json.dumps(mate.bar.data))
    assert (await menu.backup())["apps"] == ["BarMate"]
    mate.bar.clear()
    mate.photos = {"andet": "data:text/html,<script>"}
    seen = await menu.look(menu.made[0])
    assert seen["apps"][0]["state"] == "ok" and "1 " in seen["apps"][0]["text"]
    assert len(await menu.restore(["barmate"], True, seen["preview"])) == 2
    assert json.loads(json.dumps(mate.bar.data)) == before and before["items"]
    assert mate.photos == {"billede": photo}


async def test_det_der_er_galt_staar_under_reparationer(hass, entry) -> None:
    mate = entry.runtime_data
    assert mate.problems() == {}
    mate.settings.update(phones=["mobile_app_væk"], ai="ai_task.væk")
    assert set(mate.problems()) == {"phone:mobile_app_væk", "ai:ai_task.væk"}
