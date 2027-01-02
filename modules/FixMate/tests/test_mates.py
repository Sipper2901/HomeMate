"""Samspillet med de andre Mate-apps, også når de ikke er her."""

from datetime import date, timedelta

import pytest
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fixmate import mates
from custom_components.fixmate.book import Book, BookError
from custom_components.fixmate.const import DOMAIN

TODAY = date(2026, 12, 28)
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 50
COUNT = "wattmate:abc123:runs"


def counter(**more) -> tuple[Book, str]:
    book = Book()
    row = {"name": "Afkalk", "count": COUNT, "per": 50, **more}
    return book, book.save_task(row, TODAY)


def test_opgaven_kommer_efter_50_vaske() -> None:
    book, key = counter()
    assert book.due(key) is None
    assert book.counted(key, 200, TODAY)  # herfra tælles der
    assert not book.counted(key, 200, TODAY)
    assert book.counted(key, 249, TODAY) and book.due(key) is None
    book.counted(key, 250, TODAY)
    assert book.due(key) == TODAY
    book.counted(key, 253, TODAY)  # tre vaske mere, før den bliver afkalket
    book.done(key, TODAY)
    assert book.due(key) is None and book.tasks[key]["used"] == 0
    book.counted(key, 302, TODAY)
    assert book.due(key) is None
    book.counted(key, 303, TODAY)
    assert book.due(key) == TODAY


def test_fortryd_saetter_taelleren_tilbage() -> None:
    book, key = counter()
    book.counted(key, 0, TODAY)
    book.counted(key, 50, TODAY)
    book.done(key, TODAY)
    book.undo(key)
    assert book.due(key) == TODAY and book.tasks[key]["used"] == 50


def test_udsat_taeller_minder_om_det_igen() -> None:
    book, key = counter()
    book.counted(key, 0, TODAY)
    book.counted(key, 50, TODAY)
    book.later(key, TODAY)
    book.counted(key, 51, TODAY)
    assert book.due(key) == TODAY + timedelta(days=7)


def test_en_taeller_der_begynder_forfra() -> None:
    book, key = counter()
    book.counted(key, 500, TODAY)
    book.counted(key, 3, TODAY)  # maskinen er slettet og lavet igen
    book.counted(key, 52, TODAY)
    assert book.due(key) is None
    book.counted(key, 53, TODAY)
    assert book.due(key) == TODAY


def test_dato_og_taeller_sammen() -> None:
    book, key = counter(every=3, unit="months")
    book.counted(key, 0, TODAY)
    assert book.due(key) == date(2027, 3, 28)
    book.counted(key, 50, TODAY)
    assert book.due(key) == TODAY


@pytest.mark.parametrize("bad", [{"per": None}, {"per": 0}, {"count": "x"}, {"count": "a:b:c"}])
def test_forkert_taeller(bad) -> None:
    with pytest.raises(BookError):
        counter(**bad)


def test_en_aeldre_servicebog_og_backup() -> None:
    old = Book()
    key = old.save_task({"name": "Rens", "every": 1, "needs": "Filter"}, TODAY)
    data = old.dump()
    for name in ("count", "count_name", "per", "from", "used", "ref", "shopped"):
        del data["tasks"][key][name]
    del data["settings"]["auto_shop"]
    book = Book(data)
    assert book.tasks[key]["count"] == "" and book.settings["auto_shop"]
    book.public(TODAY)
    assert Book.restore(data, "DK", TODAY).tasks[key]["name"] == "Rens"
    new, key = counter()
    new.counted(key, 10, TODAY)
    new.counted(key, 40, TODAY)
    kept = Book.restore(new.dump(), "DK", TODAY).tasks[key]
    assert (kept["from"], kept["used"], kept["per"]) == (10, 30, 50)


# ---- i Home Assistant ----


@pytest.fixture
async def entry(hass, hass_storage):
    await async_setup_component(hass, "homeassistant", {})
    row = MockConfigEntry(domain=DOMAIN, title="FixMate")
    row.add_to_hass(hass)
    assert await hass.config_entries.async_setup(row.entry_id)
    await hass.async_block_till_done()
    return row


async def test_uden_de_andre(hass, entry) -> None:
    data = entry.runtime_data.public()
    assert data["mates"] == {} and data["counters"] == [] and not data["can_shop"]


async def test_app_kommer_og_gaar(hass, entry) -> None:
    mate, value = entry.runtime_data, [10]
    rows = [{"id": "abc123", "name": "Vaskemaskine", "unit": "runs"}]
    leave = mates.join(
        hass, "wattmate", "WattMate", "/wattmate", counts=lambda: [{**rows[0], "value": value[0]}]
    )
    key = mate.book.save_task({"name": "Afkalk", "count": COUNT, "per": 5}, mate.today)
    await mate.changed()
    assert mate.public()["counters"][0]["id"] == COUNT
    value[0] = 15
    mates.news(hass, "wattmate")
    await hass.async_block_till_done()
    assert mate.book.waiting(mate.today) == [key]
    assert mates.ask(hass, "today")["fixmate"][0]["text"] == "Afkalk"
    leave()
    await hass.async_block_till_done()
    assert mate.public()["counters"] == [] and mate.public()["mates"] == {}
    assert mate.book.waiting(mate.today) == [key]  # opgaven bliver


async def test_en_app_der_fejler_vaelter_ikke_noget(hass, entry) -> None:
    def broken():
        raise RuntimeError("av")

    mates.join(hass, "wattmate", "WattMate", "/wattmate", counts=broken, shop=broken)
    assert entry.runtime_data.public()["counters"] == []
    assert await mates.call(hass, "wattmate", "shop") is None


async def test_det_der_mangler_kommer_selv_paa_listen(hass, entry) -> None:
    mate, bought = entry.runtime_data, []

    async def shop(app, text):
        bought.append((app, text))
        return True

    mate.book.save_task(
        {"name": "Skift filter", "needs": "Kulfilter", "next": mate.today.isoformat()}, mate.today
    )
    far = (mate.today + timedelta(days=60)).isoformat()
    mate.book.save_task({"name": "Skift", "needs": "Pose", "next": far}, mate.today)
    await mate.changed()
    mates.join(hass, "menumate", "MenuMate", "/menumate", shop=shop)
    await hass.async_block_till_done(wait_background_tasks=True)
    await mate.changed()
    await hass.async_block_till_done(wait_background_tasks=True)
    assert bought == [("FixMate", "Kulfilter")]  # kun én gang, og kun det, der er brug for snart


async def test_opgave_og_ting_fra_andre_apps(hass, entry, monkeypatch, caplog) -> None:
    mate = entry.runtime_data
    bought = (dt_util.now().date() - timedelta(days=30)).isoformat()
    thing = await mates.call(
        hass,
        "fixmate",
        "thing",
        {"name": "Vaskemaskine", "shop": "Elgiganten", "bought": bought, "price": 3999},
        PNG,
    )
    assert len(mate.book.things[thing["id"]]["files"]) == 1
    ask = {"ref": "wattmate:abc123:power", "name": "Se efter fejl", "thing": "vaskemaskine"}
    first = await mates.call(hass, "fixmate", "task", ask)
    again = await mates.call(hass, "fixmate", "task", ask)
    assert first["new"] and not again["new"] and first["id"] == again["id"]
    assert first["thing"] == thing["id"]
    assert "20" in mate.book.tasks[first["id"]]["note"]  # hvor længe man kan reklamere
    await mate.done(first["id"])
    assert (await mates.call(hass, "fixmate", "task", ask))["new"]
    # En fuld servicebog siger nej uden et fejlspor i loggen
    monkeypatch.setattr("custom_components.fixmate.book.MAX_TASKS", 0)
    monkeypatch.setattr("custom_components.fixmate.book.MAX_THINGS", 0)
    assert await mates.call(hass, "fixmate", "task", {**ask, "ref": "ny"}) is None
    assert await mates.call(hass, "fixmate", "thing", {"name": "Ovn"}) is None
    assert "Traceback" not in caplog.text


async def test_afinstalleret(hass, entry) -> None:
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert mates.apps(hass) == {}
