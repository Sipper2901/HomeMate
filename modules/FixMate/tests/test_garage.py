"""Bilen og malingen."""

import json
from datetime import date, timedelta

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service

from custom_components.fixmate.book import Book, BookError
from custom_components.fixmate.const import DOMAIN
from custom_components.fixmate.fields import add, plain
from custom_components.fixmate.garage import tyres_due

DAY = date(2026, 12, 30)


def _fill(book: Book, car: str, day: str, km: float, amount=None, cost=None) -> str:
    return book.add_fuel(car, {"day": day, "km": km, "amount": amount, "cost": cost}, DAY)


def test_prisen_pr_kilometer() -> None:
    book = Book()
    thing = book.save_thing({"name": "Skoda", "kind": "car"})
    task = book.save_task({"name": "Service", "thing": thing, "next": "2026-06-01"}, DAY)
    car = book.save_car({"name": "Skoda", "plate": "ab 12 345", "thing": thing})
    assert book.cars[car]["plate"] == "AB 12 345" and book.drive(car)["km"] is None
    _fill(book, car, "2026-05-01", 10_000, 50, 700)  # kun begyndelsen
    assert book.drive(car)["per_km"] is None
    last = _fill(book, car, "2026-07-01", 11_000, "45,0", 600)
    _fill(book, car, "2026-06-01", "10500", 20, 250)
    book.done(task, date(2026, 6, 1), cost=150)
    seen = book.drive(car)
    assert (seen["driven"], seen["per_km"], seen["per_100"]) == (1000, 1.0, 6.5)
    for bad in (("2026-06-15", 12_000), ("2027-01-01", 12_000), ("2026-08-01", 9), ("", 1)):
        with pytest.raises(BookError):
            _fill(book, car, *bad)
    with pytest.raises(BookError, match="km"):
        _fill(book, car, "2026-08-01", "")
    book.remove_fuel(car, last)
    assert book.drive(car)["km"] == 10_500
    book.remove_thing(thing)
    assert book.cars[car]["thing"] == ""
    assert Book.restore(json.loads(json.dumps(book.dump())), "DK", DAY).cars == book.cars


def test_synet_siges_to_gange() -> None:
    book = Book()
    car = book.save_car({"name": "Skoda", "check": (DAY + timedelta(days=31)).isoformat()})
    told = [n for n in range(40) if book.car_news(DAY + timedelta(days=n))]
    assert told == [1, 24]
    book.checked(car, date(2028, 2, 29))
    assert book.cars[car]["check"] == "2030-02-28" and book.cars[car]["told"] is None


def test_kun_det_rigtige_og_backup() -> None:
    book = Book()
    book.save_paint({"room": "Stue", "code": "S 0502-Y", "color": "#FFEEDD", "left": "1,5"})
    book.save_car({"name": "Skoda", "fuel": "damp"})
    assert next(iter(book.cars.values()))["fuel"] == "petrol"
    for call, bad in (
        (book.save_paint, {}),
        (book.save_paint, {"room": "x", "id": "y"}),
        (book.save_car, {"name": "x", "every": 0}),
        (book.save_car, {"name": "x", "check": "snart"}),
    ):
        with pytest.raises(BookError):
            call(bad)
    other = Book()
    other.add_missing(book)
    assert other.paints == book.paints and other.cars == book.cars
    data = json.loads(json.dumps(book.dump()))
    data["cars"][next(iter(data["cars"]))]["fuels"] = [{"id": "x", "day": "2026-01-01", "km": 1}]
    with pytest.raises(BookError, match="backup"):
        Book.restore(data, "DK", DAY)


async def test_besked_kalender_og_knap(hass, hass_storage, hass_ws_client) -> None:
    entry = MockConfigEntry(domain=DOMAIN, title="FixMate")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    mate, sent = entry.runtime_data, async_mock_service(hass, "notify", "mobile_app_a")
    mate.book.set_settings({"phones": ["mobile_app_a"]})
    client = await hass_ws_client()
    soon = (mate.today + timedelta(days=5)).isoformat()

    async def do(action, **data):
        await client.send_json_auto_id({"type": "fixmate/do", "action": action, "data": data})
        return (await client.receive_json())["result"]

    key = (await do("car", car={"name": "Skoda", "check": soon}))["id"]
    await do("paint", paint={"room": "Stue", "brand": "Dekso"})
    await mate.remind()
    await hass.async_block_till_done()
    assert "Skoda" in sent[0].data["title"]
    assert [r["icon"] for r in mate.for_today()] == ["🚗"] and mate.week()[0]["day"] == soon
    assert {"🚗", "🎨"} <= {r["icon"] for r in mate.find()}
    action = sent[0].data["data"]["actions"][0]["action"]
    for _ in range(2):  # det andet tryk er på en gammel besked
        hass.bus.async_fire("mobile_app_notification_action", {"action": action})
        await hass.async_block_till_done()
    assert mate.book.cars[key]["check"] == add(mate.today, 2, "years").isoformat()
    fuel = await do("fuel", car=key, fuel={"day": mate.today.isoformat(), "km": 5})
    undo = await do("remove_fuel", car=key, id=fuel["id"])
    assert not mate.book.cars[key]["fuels"]
    assert await mate.undo(undo["undo"]) and mate.book.cars[key]["fuels"]


def test_beløb_med_tusinder() -> None:
    for written, meant in (
        ("1.500", "1500"), ("12.500,75", "12500,75"), ("1,250.50", "1250.50"), ("1 5,5", "15,5"),
        ("1.50", "1.50"), ("0.125", "0.125"), ("1,500", "1500"), ("1500", "1500"), (1.234, 1.234),
        ("", ""), (None, None), ("x", "x"),
    ):  # fmt: skip
        assert plain(written) == meant, written


def test_hjulene() -> None:
    book = Book()
    car = book.save_car({"name": "Skoda", "tyres": "summer", "store": "Kælderen"})
    book.save_car({"name": "Lada", "tyres": "vrøvl"})
    days = [DAY.replace(month=10, day=n) for n in (14, 15, 16)]
    assert [book.tyre_news(d) for d in days] == [[], [car], []]
    assert [c["swap"] for c in book.public_garage(days[2])["cars"]] == [False, True]
    book.swap(car, {"store": "Dækhotel", "tread": "4,5"}, days[2])
    row = book.cars[car]
    assert (row["tyres"], row["store"], row["swapped"]) == ("winter", "Dækhotel", "2026-10-16")
    assert row["tread"] == {"summer": 4.5, "winter": None} and not book.tyres(DAY)
    assert book.tyre_news(date(2027, 4, 1)) == [car]
    book.save_car({**row, "id": car, "name": "Skoda 2"})  # et nyt navn ændrer ikke hjulene
    assert book.cars[car]["swapped"] and book.cars[car]["tyre_told"]
    assert Book.restore(json.loads(json.dumps(book.dump())), "DK", DAY).cars == book.cars
    book.save_car({**row, "id": car, "tyres": ""})
    with pytest.raises(BookError):
        book.swap(car, {}, DAY)
    assert Book(home="AU").south() and tyres_due("winter", date(2026, 12, 1), south=True)
    assert [tyres_due("summer", date(2027, m, 1)) for m in (2, 3, 5)] == [True, False, False]
    # En bil fra før hjulene kom med
    old = {
        k: v for k, v in row.items() if k not in ("tyres", "store", "tread", "swapped", "tyre_told")
    }
    assert Book({"cars": {car: old}}).cars[car]["tread"] == {"summer": None, "winter": None}


async def test_hjulene_på_telefonen(hass, freezer) -> None:
    freezer.move_to("2026-11-02 12:00:00")
    hass.config.language = "da"
    entry = MockConfigEntry(domain=DOMAIN, title="FixMate")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    mate, sent = entry.runtime_data, async_mock_service(hass, "notify", "mobile_app_a")
    mate.book.set_settings({"phones": ["mobile_app_a"]})
    key = mate.book.save_car({"name": "Skoda", "tyres": "summer", "store": "Kælderen"})
    await mate.remind()
    await hass.async_block_till_done()
    assert sent[0].data["title"] == "Skoda: sæt vinterhjul på"
    assert sent[0].data["message"] == "De ligger her: Kælderen"
    assert mate.for_today()[0]["id"] == f"tyres-{key}"
    action = sent[0].data["data"]["actions"][0]["action"]
    for _ in range(2):  # det andet tryk er på en gammel besked
        hass.bus.async_fire("mobile_app_notification_action", {"action": action})
        await hass.async_block_till_done()
    assert mate.book.cars[key]["tyres"] == "winter" and not mate.for_today()
