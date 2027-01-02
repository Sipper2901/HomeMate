"""Egne opskrifter, åben bar efter genstart, gæstekort, besked om næsten tomme flasker og koder."""

import json

import pytest
from homeassistant.core import SupportsResponse
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    async_capture_events,
    async_mock_service,
)
from test_guest_and_voice import page  # noqa: F401
from test_integration import entry, open_bar, talk, ws  # noqa: F401

from custom_components.barmate import barcode
from custom_components.barmate.bar import Bar, BarError, clean_code, load_catalog

CATALOG = load_catalog()
GIN = {"id": "gin", "name": "Gin", "kind": "gin", "size": 70, "left": 70}
CODE = "5010103800457"


def own(**more):
    return {"name": "Husets", "ing": [["gin", 4], ["water", 2, "hot"]], **more}


# ---- opskrifter ----


def test_own_recipe_can_be_corrected_and_the_mark_is_always_right():
    bar = Bar(CATALOG, {"items": [GIN]})
    key = bar.save_recipe(own(tags=["zero", "fresh"]))
    assert bar.recipe(key)["tags"] == ["fresh"]  # gin er ikke uden alkohol
    bar.rate(key, {"stars": 5})
    assert bar.save_recipe(own(id=key, name="Ny", ing=[["cola", 10]])) == key
    assert bar.recipe(key)["name"] == "Ny" and bar.recipe(key)["tags"] == ["zero"]
    assert bar.data["ratings"][key]["stars"] == 5 and len(bar.data["recipes"]) == 1
    with pytest.raises(BarError):
        bar.save_recipe(own(id="mojito"))
    with pytest.raises(BarError):
        bar.save_recipe(own(ing=[["water", 2]]))


async def test_a_party_with_water_in_an_own_drink(hass, entry, ws):  # noqa: F811
    await ws.do("items", items=[GIN])
    saved = await ws.do("recipe", recipe=own())
    await ws.do("rate", recipe=saved["result"]["id"], rating={"stars": 5})
    answer = await hass.services.async_call(
        "barmate", "plan_party", {"guests": 2}, blocking=True, return_response=True
    )
    assert answer["drinks"][0]["ingredients"] == ["Gin"]
    made = await ws.do("make", recipe=saved["result"]["id"], servings=1, used=[])
    assert made["success"]


# ---- åben efter genstart ----


async def test_the_bar_stays_open(hass, entry, ws):  # noqa: F811
    scenes = async_mock_service(hass, "scene", "turn_on")
    hass.states.async_set("scene.bar", "x")
    await ws.do("settings", settings={"scene": "scene.bar"})
    await ws.do("open", open=True)
    assert len(scenes) == 1
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("switch.barmate_bar").state == "on" and len(scenes) == 1
    await ws.do("open", open=False)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("switch.barmate_bar").state == "off"


# ---- gæstekort ----


async def test_only_what_is_on_the_menu(entry, ws, page):  # noqa: F811
    await ws.do("open", open=True)
    extra = (await ws.do("recipe", recipe=own()))["result"]["id"]
    assert {d["id"] for d in (await page.menu())["drinks"]} >= {"gin_tonic", extra}
    await ws.do("settings", settings={"guest_menu": [extra, extra, "mojito"]})
    assert [d["id"] for d in (await page.menu())["drinks"]] == [extra]
    assert await page.order(who="A", recipe="gin_tonic") == (400, {"message": "recipe"})
    # Er kun slettede drinks tilbage på kortet, vises alt igen i stedet for ingenting
    await ws.do("settings", settings={"guest_menu": [extra]})
    await ws.do("remove", what="recipes", id=extra)
    assert "gin_tonic" in {d["id"] for d in (await page.menu())["drinks"]}


async def test_a_limit_for_each_guest(hass, entry, ws, page):  # noqa: F811
    mate = entry.runtime_data
    zero = (await ws.do("recipe", recipe=own(ing=[["tonic", 10]])))["result"]["id"]
    await ws.do("settings", settings={"guest_max": 2})
    await ws.do("open", open=True)
    assert (await page.menu())["max"] == 2
    _, first = await page.order(who="Anna", recipe="gin_tonic")
    assert (await page.order(who=" ANNA ", text="noget stærkt"))[0] == 200
    assert await page.order(who="anna", recipe="gin_tonic") == (400, {"message": "limit"})
    assert (await page.order(who="Anna", recipe=zero))[0] == 200
    assert (await page.order(who="Bo", recipe="gin_tonic"))[0] == 200
    # En, baren sletter, tæller ikke. En, der er serveret, gør.
    await ws.do("remove", what="wishes", id=first["id"])
    _, again = await page.order(who="Anna", recipe="gin_tonic")
    await ws.do("served", ids=[again["id"]])
    assert (await page.order(who="Anna", recipe="gin_tonic"))[0] == 400
    # Det huskes efter en genstart, men ikke til næste aften, og kommer aldrig med i en kopi
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert (await page.order(who="Anna", recipe="gin_tonic"))[0] == 400
    assert "had" not in entry.runtime_data.backup()["bar"]
    assert mate is not entry.runtime_data
    await ws.do("open", open=False)
    await ws.do("open", open=True)
    assert (await page.order(who="Anna", recipe="gin_tonic"))[0] == 200


async def test_a_glass_of_water_now_and_then(hass, entry, ws, page):  # noqa: F811
    zero = (await ws.do("recipe", recipe=own(ing=[["tonic", 10]])))["result"]["id"]
    await ws.do("settings", settings={"guest_max": 3, "language": "da"})
    await ws.do("open", open=True)

    async def asked(**order) -> bool:
        status, answer = await page.order(**order)
        assert status == 200
        return answer["water"]

    assert not await asked(who="Anna", recipe="gin_tonic")
    assert not await asked(who="Bo", recipe="gin_tonic")
    assert not await asked(who="Anna", recipe=zero)
    assert await asked(who=" anna", text="noget stærkt")
    assert not await asked(who="Anna", recipe=zero)  # kun lige efter en med alkohol
    # Vandet er en bestilling som de andre, men tæller ikke med i loftet
    assert not await asked(who="Anna", water=True, recipe="findes_ikke")
    order = entry.runtime_data.bar.orders()
    assert [w["who"] for w in order if w["text"] == "Et glas vand"] == ["Anna"]
    assert not await asked(who="Anna", recipe="gin_tonic")
    assert (await page.order(who="Anna", recipe="gin_tonic"))[0] == 400
    assert not await asked(who="Anna", water=True)
    assert (await page.order(who=" ", water=True))[1] == {"message": "who"}
    await ws.do("settings", settings={"guest_max": 0, "guest_water": 0})
    assert not await asked(who="Bo", recipe="gin_tonic")
    bad = await ws.do("settings", settings={"guest_water": 11})
    assert bad["error"]["message"] == "guest_water"


# ---- næsten tom ----


async def test_told_once_when_it_runs_out(hass, entry, ws):  # noqa: F811
    sent = async_mock_service(hass, "notify", "mobile_app_min")
    listed = async_mock_service(hass, "menumate", "add_shopping_item")
    events = async_capture_events(hass, "barmate_running_low")
    chosen = {"phones": ["mobile_app_min"], "low_tell": True, "low_shop": True, "language": "da"}
    await ws.do("settings", settings=chosen)
    rom = {"id": "rom", "name": "Rom", "kind": "white_rum", "size": 70, "left": 5}
    locked = {"id": "x", "name": "Fin", "kind": "scotch", "size": 70, "left": 70, "keep": True}
    await ws.do("items", items=[GIN, rom, locked])
    await hass.async_block_till_done()
    assert not events  # en næsten tom flaske, der lige er sat op, er ikke en nyhed

    async def use(name, cl):
        answer = await hass.services.async_call(
            "barmate", "use_bottle", {"bottle": name, "cl": cl}, blocking=True, return_response=True
        )
        await hass.async_block_till_done()
        return answer["log"]

    log = await use("Gin", 60)
    assert [e.data["name"] for e in events] == ["Gin"]
    assert sent[0].data["message"] == "Gin er næsten tom."
    assert [c.data["item"] for c in listed] == ["Gin 70 cl"]
    await ws.do("undo", id=log)
    await use("Gin", 60)
    await use("Gin", 5)
    await ws.do("items", items=[{**locked, "left": 1}])
    await ws.do("settings", settings={"low": 90})
    await hass.async_block_till_done()
    assert len(events) == len(sent) == len(listed) == 1


async def test_a_second_bottle_of_the_same_kind_is_enough(hass, entry, ws):  # noqa: F811
    events = async_capture_events(hass, "barmate_running_low")
    other = {**GIN, "id": "gin2", "name": "Anden gin"}
    await ws.do("items", items=[GIN, other])
    await ws.do("items", items=[{**GIN, "left": 0}])
    await hass.async_block_till_done()
    assert not events
    await ws.do("items", items=[{**other, "left": 10}])
    await hass.async_block_till_done()
    assert [e.data["name"] for e in events] == ["Anden gin"]


async def test_a_favourite_is_told_even_with_another_gin(hass, entry, ws):  # noqa: F811
    """En anden gin er ikke den samme, men en til af den samme er."""
    sent = async_mock_service(hass, "notify", "mobile_app_min")
    chosen = {"phones": ["mobile_app_min"], "low_tell": True, "language": "da"}
    await ws.do("settings", settings=chosen)
    loved, other = {**GIN, "stars": 5}, {**GIN, "id": "gin2", "name": "Anden gin"}
    await ws.do("items", items=[loved, other, {**loved, "id": "gin3"}])
    await ws.do("items", items=[{**loved, "left": 5}])
    await hass.async_block_till_done()
    assert not sent  # der står en til af den samme
    await ws.do("items", items=[{**loved, "id": "gin3", "left": 0}])
    await hass.async_block_till_done()
    assert "Det er en af jeres favoritter." in sent[0].data["message"]


async def test_a_shopping_list_that_fails_does_not_stop_the_drink(hass, entry, ws):  # noqa: F811
    async def broken(call):
        raise ValueError if call.data.get("x") else BarError("nej")

    hass.services.async_register(
        "menumate", "add_shopping_item", broken, supports_response=SupportsResponse.NONE
    )
    await ws.do("settings", settings={"low_shop": True})
    await ws.do("items", items=[GIN])
    used = [{"id": "gin", "amt": 65}]
    assert (await ws.do("make", recipe="gin_tonic", servings=1, used=used))["success"]
    await hass.async_block_till_done()


# ---- stregkoder ----


def test_codes():
    assert clean_code(CODE) == CODE and clean_code("080432400432") == "0080432400432"
    for bad in (
        "",
        None,
        "123",
        "5010103800458",
        "../../x",
        "５０１０１０３８００４５７",
        5010103800457,
    ):
        with pytest.raises(BarError):
            clean_code(bad)
    item = Bar(CATALOG, {"items": [{**GIN, "code": CODE}]}).data["items"][0]
    assert item["code"] == CODE


@pytest.mark.parametrize(
    ("product", "want"),
    [
        (
            {
                "product_name": "London Dry",
                "brands": "Gordon's, Diageo",
                "quantity": "70 cl",
                "categories_tags": ["en:alcoholic-beverages", "en:gins"],
                "nutriments": {"alcohol": 37.5},
            },
            {"name": "Gordon's London Dry", "kind": "gin", "size": 70, "left": 70, "abv": 37.5},
        ),
        (
            {
                "product_name": "Coca-Cola",
                "brands": "COCA-COLA SERVICES SA/NV",
                "quantity": "6 x 330 ml",
            },
            {"name": "Coca-Cola", "kind": "cola", "size": 33, "left": 33},
        ),
        ({"product_name": "Ukendt", "quantity": "500 g", "nutriments": []}, "other"),
        ({"product_name": " ", "brands": None}, None),
        ("nej", None),
    ],
)
def test_the_answer_becomes_a_bottle(product, want):
    found = barcode.parse(CATALOG, product)
    assert (found["kind"] if want == "other" else found) == want


async def test_look_up(hass, entry, ws, aioclient_mock):  # noqa: F811
    url = barcode.URL.format(code=CODE)
    product = {"product_name": "Aperol", "quantity": "0,7 l"}
    aioclient_mock.get(url, text=json.dumps({"status": 1, "product": product}))
    item = (await ws.do("barcode", code=CODE))["result"]["item"]
    assert item == {"name": "Aperol", "kind": "aperol", "size": 70, "left": 70, "code": CODE}
    assert (await ws.do("items", items=[item]))["success"]
    assert (await ws.do("barcode", code="hej"))["error"]["message"] == "code"
    # Koden er lært, så den kendes uden nettet, også når flasken er væk igen
    aioclient_mock.clear_requests()
    entry.runtime_data.bar.data["items"] = []
    assert (await ws.do("barcode", code=CODE))["result"]["item"] == item
    assert barcode.guess(CATALOG, "Fisk", whole=True) is barcode.guess(CATALOG, "Mango", whole=True)


async def test_the_second_database(hass, entry, ws, aioclient_mock, monkeypatch):  # noqa: F811
    monkeypatch.setattr(barcode, "PAUSE", 0)
    url = barcode.URL.format(code=CODE)
    row = {
        "title": "Finest Call Mojito Mix, 1 L",
        "brand": "Finest Call",
        "size": "",
        "category": 3,
    }
    for first in ({"status": 404}, {"status": 503}, {"text": "<html>"}, {"exc": TimeoutError}):
        aioclient_mock.clear_requests()
        aioclient_mock.get(url, **first)
        aioclient_mock.get(barcode.OTHER, text=json.dumps({"code": "OK", "items": [row]}))
        item = (await ws.do("barcode", code=CODE))["result"]["item"]
        assert item["name"] == "Finest Call Mojito Mix" and item["kind"] == "cocktail_mix"
        assert item["size"] == 100 and item["code"] == CODE
    for other in ({"status": 429}, {"text": '{"items": []}'}, {"text": '{"items": [3]}'}):
        aioclient_mock.clear_requests()
        aioclient_mock.get(url, status=404)
        aioclient_mock.get(barcode.OTHER, **other)
        assert (await ws.do("barcode", code=CODE))["result"] == {"item": None}
    aioclient_mock.clear_requests()
    aioclient_mock.get(url, status=500)
    aioclient_mock.get(barcode.OTHER, status=404)
    assert (await ws.do("barcode", code=CODE))["error"]["message"] == "lookup"


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("Monin Triple Sec Sirup", "syrup"),
        ("Teisseire Sirop de Grenadine", "grenadine"),
        ("Hindbærsirup", "raspberry_syrup"),
        ("Bombay Sapphire Gin & Tonic", "ready"),
        ("Fever-Tree Mojito Mixer", "mojito_mix"),
        ("Captain Morgan Spiced Gold", "spiced_rum"),
        ("Malibu", "coconut_liqueur"),
        ("Fanta Orange", "orange_soda"),
        ("Schweppes Lemon", "lemonade"),
        ("Schweppes Indian Tonic Water", "tonic"),
        ("Rynkeby Hyldeblomst", "elderflower"),
        ("Red Bull Energy Drink", "energy"),
        ("Tanqueray Alcohol Free 0.0%", "zero_spirit"),
        ("Bols Strawberry", "strawberry_liqueur"),
        ("Bols Blue Curaçao", "blue_curacao"),
        ("Tuborg Grøn Pilsner", "beer"),
    ],
)
def test_many_kinds_are_known(name, kind):
    assert barcode.guess(CATALOG, name) == kind


async def test_new_settings_survive_a_backup(entry, ws):  # noqa: F811
    await ws.do("settings", settings={"guest_max": 3, "low_tell": True})
    saved = json.loads(json.dumps(entry.runtime_data.backup()))
    assert dt_util.parse_datetime(saved["saved"])
    await ws.do("settings", settings={"guest_max": 0, "low_tell": False})
    await ws.do("restore", bar=saved["bar"])
    assert entry.runtime_data.settings["guest_max"] == 3
    assert entry.runtime_data.settings["low_tell"] is True
    assert (await ws.do("settings", settings={"guest_max": 99}))["error"]["message"] == "guest_max"
