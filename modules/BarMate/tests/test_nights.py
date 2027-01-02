"""Aftenens regnskab."""

from datetime import UTC, datetime, timedelta

import pytest
from test_integration import entry, open_bar, talk, ws  # noqa: F401

from custom_components.barmate.bar import Bar, load_catalog

CATALOG = load_catalog()
NOW = datetime(2026, 12, 30, 20, tzinfo=UTC)
GIN = {"id": "gin", "name": "Gin", "kind": "gin", "size": 70, "left": 70, "price": 140}


def _bar() -> Bar:
    bar = Bar(CATALOG, {"items": [GIN]})
    bar.sync_night(True, NOW, "a")
    return bar


def _make(bar: Bar, names: list[str], servings: int = 1) -> dict:
    used = [{"id": "gin", "amt": 4 * servings}]
    bar.made("gin_tonic", servings, used, NOW.isoformat())
    row = bar.data["log"][-1]
    bar.give(row, names)
    return row


def test_hvem_fik_hvad() -> None:
    bar = _bar()
    _make(bar, ["Anna", "Bo"], 3)  # den tredje er uden navn
    last = _make(bar, [" anna"])
    night = bar.night()
    assert (night["worth"], night["drinks"]) == (32, {"gin_tonic": 4})
    assert night["who"] == [
        {"name": "Anna", "n": 2, "worth": 16},
        {"name": "Bo", "n": 1, "worth": 8},
    ]
    bar.undo(last["id"])
    assert (night["worth"], night["who"][0]["n"]) == (24, 1)
    assert night["poured"] == {"gin": 12}
    assert Bar(CATALOG, bar.data).data == bar.data
    bar.undo()
    assert not night["who"] and not night["drinks"] and not night["worth"]
    assert not night["poured"]


def test_en_aften_fra_foer_flaskerne_blev_talt() -> None:
    bar = _bar()
    _make(bar, [])
    old = {k: v for k, v in bar.night().items() if k != "poured"}
    again = Bar(CATALOG, {**bar.data, "nights": [old]})
    assert (again.night()["drinks"], again.night()["poured"]) == ({"gin_tonic": 1}, {})
    again.undo()
    assert not again.night()["poured"]


def test_aftenen_begynder_og_slutter_med_baren() -> None:
    bar = _bar()
    bar.sync_night(False, NOW, "b")
    assert not bar.data["nights"]  # der skete ikke noget
    _make(bar, ["Anna"])
    assert not bar.data["nights"]  # baren var lukket
    bar.sync_night(True, NOW, "c")
    row = _make(bar, ["Anna"])
    bar.sync_night(False, NOW + timedelta(hours=1), "d")
    bar.sync_night(True, NOW + timedelta(hours=2), "e")
    assert bar.night()["id"] == "c"  # lukket ved en fejl
    bar.sync_night(False, NOW + timedelta(hours=3), "f")
    bar.sync_night(True, NOW + timedelta(hours=9), "g")
    assert [n["id"] for n in bar.data["nights"]] == ["c", "g"]
    bar.undo(row["id"])  # også når aftenen er slut
    assert not bar.data["nights"][0]["drinks"]


def test_del_regningen_og_backup() -> None:
    bar = _bar()
    _make(bar, [])
    bar.split("a", "4", "50.5")
    assert (bar.night()["people"], bar.night()["extra"]) == (4, 50.5)
    bar.split("a", people=3)  # to skærme må gerne ændre hver sit
    bar.split("a", extra=20)
    assert (bar.night()["people"], bar.night()["extra"]) == (3, 20)
    for bad in (("x", 1, 1), ("a", -1, 0), ("a", 1, "nan")):
        with pytest.raises((KeyError, ValueError)):
            bar.split(*bad)
    other = Bar(CATALOG, {"items": []})
    other.add_missing(bar.data)
    other.add_missing(bar.data)
    assert [n["id"] for n in other.data["nights"]] == ["a"]
    broken = [{**bar.night(), "to": "2026-01-01T10:00:00"}, {"id": "x"}, "nej"]
    assert not Bar(CATALOG, {"nights": broken}).data["nights"]


async def test_gennem_home_assistant(hass, entry, ws) -> None:  # noqa: F811
    mate = entry.runtime_data
    await mate.set_open(True)
    await ws("do", action="items", data=dict(items=[GIN]))
    await mate.make("gin_tonic", 1, [{"id": "gin", "amt": 7}])
    night = mate.bar.night()
    assert night["worth"] == 14
    await ws("do", action="split", data=dict(id=night["id"], people=2, extra=10))
    assert mate.public()["bar"]["nights"][0]["people"] == 2
    await mate.set_open(False)
    assert mate.bar.night() is None
    answer = await ws("do", action="remove", data=dict(what="nights", id=night["id"]))
    assert not mate.bar.data["nights"]
    assert await mate.undo(answer["result"]["undo"]) and mate.bar.data["nights"]
