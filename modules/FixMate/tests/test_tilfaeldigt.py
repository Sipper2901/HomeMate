"""Tilfældige handlinger i servicebogen. Uanset rækkefølgen skal backuppen kunne læses igen."""

from __future__ import annotations

import json
import random
from datetime import date, timedelta

import pytest

from custom_components.fixmate.book import Book, BookError

START = date(2026, 12, 30)
COUNT = "wattmate:vask:runs"


def _raw(rnd: random.Random, book: Book) -> dict:
    kind = rnd.choice(["day", "every", "feel", "count"])
    raw = {
        "name": rnd.choice(["Filter", "Rens", "x" * 79 + " y"]),
        "thing": rnd.choice(["", *book.things]),
        "craft": rnd.choice(["", *book.crafts]),
        "needs": rnd.choice(["", "Pose"]),
    }
    if kind in ("day", "every") or rnd.random() < 0.3:
        raw["next"] = (START + timedelta(days=rnd.randint(-40, 400))).isoformat()
    if kind == "every" or rnd.random() < 0.3:
        raw |= {"every": rnd.randint(1, 50), "unit": rnd.choice(["days", "months", "years"])}
    if kind == "feel":
        raw |= {"entity": rnd.choice(["sensor.a", "sensor.b"]), "limit": 5, "above": True}
    if kind == "count":
        raw |= {"count": COUNT, "per": rnd.choice([1, 20])}
    return raw


def _step(rnd: random.Random, book: Book, today: date) -> None:
    key = rnd.choice([*book.tasks, "findes_ikke"])
    thing = rnd.choice([*book.things, "findes_ikke"])
    what = rnd.randint(0, 15)
    if what <= 1:
        book.save_task(_raw(rnd, book), today)
    elif what <= 3:
        book.save_task({**_raw(rnd, book), "id": key}, today)
    elif what <= 5:
        book.done(key, today, cost=rnd.choice([None, 1e7, 12.5]), saved=rnd.choice([None, 99]))
    elif what <= 7:
        book.undo(key)
    elif what == 8:
        book.later(key, today)
    elif what == 9:
        for one in book.tasks:
            book.feel(one, rnd.choice([1.0, 9.0, None]), today)
            book.counted(one, rnd.choice([0.0, 7.0, 30.0]), today)
    elif what == 10:
        book.remove_task(key)
    elif what == 11:
        shop = {"name": "Vask", "shop": "Elgiganten", "bought": "2025-01-31", "price": 9}
        book.save_thing({**shop, "warranty": rnd.choice([None, 0, 24])})
    elif what == 12:
        rnd.choice([book.remove_thing, book.home_again])(thing)
    else:
        rnd.choice(
            [
                lambda: book.lend(thing, "Ida", rnd.choice([None, "2027-01-05"]), today),
                lambda: book.save_craft({"name": "Bo", "phone": "12345678"}),
                lambda: book.remove_craft(rnd.choice([*book.crafts, ""])),
                lambda: book.save_part(thing, {"name": "Pose"}),
                lambda: book.news(today),
                lambda: book.ask_back(today),
                lambda: book.save_contract(
                    {
                        "id": rnd.choice([*book.contracts, ""]),
                        "name": "Mobil",
                        "until": rnd.choice([None, "2027-01-31", today.isoformat()]),
                        "renew": rnd.choice(["", "quarter", "year"]),
                        "notice": 30,
                        "price": 9.5,
                    }
                ),
                lambda: book.keep(rnd.choice([*book.contracts, ""])),
                lambda: book.remove_contract(rnd.choice([*book.contracts, ""])),
                lambda: book.save_card(
                    {
                        "id": rnd.choice([*book.cards, ""]),
                        "name": "Imerco",
                        "left": rnd.choice([None, 0, 500]),
                        "until": rnd.choice([None, "2027-02-01"]),
                        "code": "a",
                    }
                ),
                lambda: book.spend(rnd.choice([*book.cards, ""]), rnd.choice([None, 99.95])),
                lambda: book.remove_card(rnd.choice([*book.cards, ""])),
                lambda: (book.roll(today), book.paper_news(today)),
                lambda: book.save_car(
                    {
                        "id": rnd.choice([*book.cars, ""]),
                        "name": "Skoda",
                        "thing": thing,
                        "check": rnd.choice([None, "2027-01-20", today.isoformat()]),
                        "tyres": rnd.choice(["", "summer", "winter"]),
                    }
                ),
                lambda: book.add_fuel(
                    rnd.choice([*book.cars, ""]),
                    {
                        "day": (today - timedelta(days=rnd.randint(-1, 9))).isoformat(),
                        "km": rnd.randint(1, 9999),
                        "amount": rnd.choice([None, "40,5"]),
                        "cost": rnd.choice([None, 500]),
                    },
                    today,
                ),
                lambda: book.checked(rnd.choice([*book.cars, ""]), today),
                lambda: book.car_news(today),
                lambda: book.tyre_news(today),
                lambda: book.swap(
                    rnd.choice([*book.cars, ""]), {"tread": rnd.choice(["", "3,5"])}, today
                ),
                lambda: book.remove_car(rnd.choice([*book.cars, ""])),
                lambda: book.save_paint(
                    {
                        "id": rnd.choice([*book.paints, ""]),
                        "room": rnd.choice(["Stue", ""]),
                        "color": rnd.choice(["", "#FFffff", "rød"]),
                    }
                ),
                lambda: book.remove_paint(rnd.choice([*book.paints, ""])),
            ]
        )()


@pytest.mark.parametrize("seed", range(60))
def test_the_backup_can_always_be_read_again(seed: int) -> None:
    rnd, book, today = random.Random(seed), Book(), START
    for _ in range(250):
        today += timedelta(days=rnd.choice([0, 0, 0, 1, 9]))
        try:
            _step(rnd, book, today)
        except BookError:
            continue
        for key, task in book.tasks.items():
            assert task["next"] or task["entity"] or task["count"], (key, task)
        book.public(today)
        data = json.loads(json.dumps(book.dump()))
        assert Book.restore(data, "DK", today).dump() == book.dump()


def test_undo_never_takes_the_only_date() -> None:
    """Føleren er taget af, efter at opgaven blev lavet. Så må fortryd ikke fjerne datoen."""
    book = Book()
    feel = {"name": "Rens", "entity": "sensor.a", "limit": 5, "above": True}
    key = book.save_task(feel, START)
    book.done(key, START)
    book.save_task({"id": key, "name": "Rens", "next": "2027-02-01"}, START)
    book.undo(key)
    assert book.tasks[key]["next"] == "2027-02-01"
    assert Book.restore(book.dump(), "DK", START).dump() == book.dump()


def test_a_task_that_already_lost_its_date_gets_today() -> None:
    book = Book()
    key = book.save_task({"name": "Rens", "next": "2027-02-01"}, START)
    data = book.dump()
    data["tasks"][key]["next"] = None
    assert Book(data).tasks[key]["next"] == date.today().isoformat()
