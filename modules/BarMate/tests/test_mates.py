"""Samspillet med de andre Mate-apps, også når de ikke er her."""

from datetime import timedelta

from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import async_mock_service
from test_integration import open_bar

from custom_components.barmate import mates


async def test_bestillinger_i_dagens_overblik(hass) -> None:
    entry = await open_bar(hass)
    mate = entry.runtime_data
    assert mates.ask(hass, "today") == {"barmate": []}
    mate.bar.data["wishes"].append({"id": "a", "who": "Anna", "order": True, "text": "Gin"})
    assert mates.ask(hass, "today") == {"barmate": []}  # baren er lukket
    assert mates.ask(hass, "night") == {"barmate": []}
    mate.open = True
    assert mates.ask(hass, "night")["barmate"][0]["text"] == "The bar is still open"
    row = mates.ask(hass, "today")["barmate"][0]
    assert row["text"].startswith("1 drink") and row["note"] == "Anna"
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert mates.ask(hass, "today") == {}


async def test_flasken_er_en_vare_i_menumate(hass) -> None:
    entry = await open_bar(hass)
    mate, bought = entry.runtime_data, []
    service = async_mock_service(hass, "menumate", "add_shopping_item")
    assert await mate.shop(["Gin, London 70 cl"]) == 1
    assert len(service) == 1  # en ældre MenuMate
    mates.join(hass, "menumate", "MenuMate", "", shop=lambda app, x: bought.append(x) or True)
    await mate.shop(["Gin, London 70 cl"])
    assert bought == ["Gin, London 70 cl"] and len(service) == 1


async def test_soeg_foedselsdag_og_fortryd(hass, hass_ws_client) -> None:
    entry = await open_bar(hass)
    mate, client = entry.runtime_data, await hass_ws_client(hass)

    async def do(action, data):
        await client.send_json_auto_id({"type": "barmate/do", "action": action, "data": data})
        return (await client.receive_json())["result"]

    born = [
        {"id": who, "name": who, "age": age, "day": "2027-01-01", "days": days, "text": "x"}
        for who, age, days in (("a", 40, 2), ("b", 8, 2), ("c", None, 6))
    ]
    leave = mates.join(hass, "postmate", "PostMate", "/postmate", birthdays=lambda: born)
    assert mates.ask(hass, "today")["barmate"] == []  # en tom bar siger ikke noget
    bottle = {"name": "Gin", "kind": "gin", "size": 70, "left": 70}
    key = (await do("items", {"items": [bottle]}))["ids"][0]
    rows = mates.ask(hass, "today")["barmate"]
    assert [r["id"] for r in rows] == ["birthday-a", "birthday-b"]
    strong = {mate.title(r) for r in mate.bar.recipes if "zero" not in r["tags"]}
    named = set(rows[1]["text"].split(": ")[1].split(", "))
    assert not named & strong  # børn får kun drinks uden alkohol
    leave()
    assert mates.ask(hass, "today")["barmate"] == []

    found = mate.find()
    assert "Gin" in [r["text"] for r in found] and all(r["text"] for r in found)
    before = [dict(i) for i in mate.bar.data["items"]]
    undo = (await do("remove", {"what": "items", "id": key}))["undo"]
    assert mate.bar.data["items"] == []
    assert await mate.undo(undo) and mate.bar.data["items"] == before
    assert not await mate.undo(undo) and not await mate.undo(None)


async def test_den_aabne_flaske_der_snart_er_for_gammel(hass, hass_ws_client) -> None:
    entry = await open_bar(hass)
    mate, today = entry.runtime_data, dt_util.now().date()
    hass.config.language = "da"
    items = mate.bar.data["items"]
    for name, kind, left, days in (
        ("Tør vermouth", "dry_vermouth", 40, 50),
        ("Ny vermouth", "sweet_vermouth", 40, 5),
        ("Gin", "gin", 60, 50),
    ):
        opened = (today - timedelta(days=days)).isoformat()
        items.append({"id": name[:3], "name": name, "kind": kind, "size": 75, "left": left,
                      "opened": opened})  # fmt: skip
    await mate.changed()
    row = mates.ask(hass, "today")["barmate"][0]
    assert row["text"] == "Drik snart: Tør vermouth" and row["level"] == "info"
    assert row["note"].startswith("Åbnet for 50 dage siden. Prøv ")
    assert mates.ask(hass, "week")["barmate"][0]["text"] == row["text"]
    items[0]["opened"] = (today - timedelta(days=400)).isoformat()  # så er det for sent
    assert mate.drink_soon() == []
    items[0].update(opened=(today - timedelta(days=50)).isoformat(), keep=True)
    assert mate.drink_soon() == [] == mate.week()
