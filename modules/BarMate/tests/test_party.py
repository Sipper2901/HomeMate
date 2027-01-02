"""Festskærmen, smagningen og det, BarMate giver videre til de andre apps."""

from datetime import date

import pytest
from test_guest_and_voice import page  # noqa: F401
from test_integration import entry, ws  # noqa: F401

from custom_components.barmate import guest, mates
from custom_components.barmate.bar import BarError
from custom_components.barmate.tasting import MAX_VOTERS, Tasting


async def _json(page, path):  # noqa: F811
    answer = await page.client.get(f"{page.path}/{path}")
    return await answer.json() if answer.status == 200 else answer.status


async def test_festskaermen(hass, entry, ws, page, monkeypatch):  # noqa: F811
    html = await page.client.get(f"{page.path}/screen")
    assert html.status == 200 and "screen.js" in await html.text()
    assert "script-src 'self'" in html.headers["Content-Security-Policy"]
    assert not (await _json(page, "screen/data"))["open"]
    await ws.do("open", open=True)
    drink = (await page.menu())["drinks"][0]
    first = (await page.order(who="Anna", recipe=drink["id"]))[1]["id"]
    await page.order(who="Bo", text="noget friskt")
    data = await _json(page, "screen/data")
    assert [(q["who"], bool(q["text"])) for q in data["queue"]] == [("Anna", True), ("Bo", True)]
    assert data["ready"] == [] and data["drinks"]
    await ws.do("served", ids=[first])
    data = await _json(page, "screen/data")
    assert [q["who"] for q in data["queue"]] == ["Bo"]
    assert data["ready"][0]["who"] == "Anna" and data["ready"][0]["new"]
    monkeypatch.setattr(guest, "SHOWN", 0)
    assert (await _json(page, "screen/data"))["ready"] == []
    await ws.do("guest", on=False)
    assert await _json(page, "screen/data") == 404
    assert (await page.client.get(f"{page.path}/screen")).status == 404


async def test_en_drink_lavet_i_guiden_kommer_ogsaa_paa_skaermen(entry, ws, page):  # noqa: F811
    await ws.do("open", open=True)
    drink = (await page.menu())["drinks"][0]
    await page.order(who="Anna", recipe=drink["id"])
    await ws.do("make", recipe=drink["id"], servings=1, used=[])
    assert [c["who"] for c in (await _json(page, "screen/data"))["ready"]] == ["Anna"]


async def test_smagning(hass, entry, ws, page):  # noqa: F811
    answer = await ws.do("tasting", do="start", samples=["Kun én"])
    assert answer["error"]["message"] == "samples"
    await ws.do("tasting", do="start", name="Rødvin", samples=["Rioja", "Chianti"], blind=True)
    game = (await page.menu())["tasting"]  # også når baren er lukket
    assert [s["name"] for s in game["samples"]] == ["", ""] and "stars" not in game["samples"][0]
    a, b = (s["id"] for s in game["samples"])
    for key, x, y in (("a" * 10, 3, 5), ("b" * 10, 4, 4)):
        assert (await page.order(vote=a, stars=x, key=key))[0] == 200
        assert (await page.order(vote=b, stars=y, key=key))[0] == 200
    assert (await page.order(vote=a, stars=2, key="a" * 10))[0] == 200  # ændret, ikke talt to gange
    for wrong in ({"stars": 6}, {"stars": True}, {"key": "x"}, {"vote": "nej"}):
        assert (await page.order(**{"vote": a, "stars": 3, "key": "c" * 10, **wrong}))[0] == 400
    assert (await page.menu())["tasting"]["voters"] == 2
    await ws.do("tasting", do="stop")
    done = (await _json(page, "screen/data"))["tasting"]
    assert [(s["name"], s["stars"], s["won"]) for s in done["samples"]] == [
        ("Chianti", 4.5, True),
        ("Rioja", 3.0, False),
    ]
    assert (await page.order(vote=a, stars=5, key="a" * 10))[1]["message"] == "no_tasting"
    await ws.do("open", open=True)  # en ny aften
    assert (await page.menu())["tasting"] is None
    guests = entry.runtime_data.guests  # resultatet bliver husket
    (old,) = guests.tasting.old
    assert old["name"] == "Rødvin" and [s["won"] for s in old["samples"]] == [True, False]
    assert guests.save()["tastings"] == [old] and "tastings" not in await page.menu()
    assert (await ws.do("tasting", do="forget", id="x"))["error"]["message"] == "no_tasting"
    await ws.do("tasting", do="forget", id=old["id"])
    assert guests.tasting.old == []


def test_smagningen_kan_gemmes_og_deles() -> None:
    game = Tasting()
    game.start("", ["A", "B", "A"], False)
    a, b = (s["id"] for s in game.data["samples"])
    game.vote("k" * 10, a, 4)
    game.vote("k" * 10, b, 4)
    again = Tasting()
    again.load(game.data)
    assert again.data == game.data
    again.stop(date(2027, 1, 2))
    with pytest.raises(BarError, match="no_tasting"):
        again.stop(date(2027, 1, 3))
    (old,) = again.old
    assert old["day"] == "2027-01-02" and [s["stars"] for s in old["samples"]] == [4, 4]
    third = Tasting()
    third.load_old([old, {"id": "x"}, None, {**old, "day": "i går"}])
    assert third.old == [old]
    third.load_old("nej")
    assert third.old == []
    empty = Tasting()
    empty.start("", ["A", "B"], False)
    empty.stop(date(2027, 1, 2))
    assert empty.old == []  # ingen gav stjerner
    assert [s["won"] for s in again.public()["samples"]] == [True, True]
    for wrong in (None, {}, {"id": "x"}, []):
        again.load(wrong)
        assert again.public() is None
    for n in range(MAX_VOTERS - 1):
        game.vote(f"voter{n:05}", a, 1)
    with pytest.raises(BarError, match="busy"):
        game.vote("z" * 10, a, 1)


async def test_til_de_andre_apps(hass, entry, ws, page):  # noqa: F811
    hass.states.async_set("ai_task.min", "unknown", {"supported_features": 3})
    await ws.do("open", open=True)
    mate = entry.runtime_data
    lines = await mates.call(hass, "barmate", "party", {"adults": 4, "children": 0})
    assert lines[0].startswith("The bar suggests")
    assert await mates.call(hass, "barmate", "trip", True, None) == ["The bar is closed"]
    assert not mate.open and await mates.call(hass, "barmate", "trip", False, None) == []
    (row,) = mates.ask(hass, "setup")["barmate"]
    await mates.call(hass, "barmate", "use_setup", [row["id"]])
    assert mate.settings["ai"] == "ai_task.min"
    assert mates.ask(hass, "setup")["barmate"][0]["done"]
