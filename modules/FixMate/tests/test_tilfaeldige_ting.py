"""Tilfældige handlinger i servicebogen. Alt skal være der igen, når en backup hentes."""

from __future__ import annotations

import json
import random
from datetime import date, timedelta
from typing import Any

import pytest

from custom_components.fixmate.book import Book, BookError

START = date(2026, 12, 30)
LONG = "x" * 79 + " y"
JPG = "image/jpeg"


def _step(rnd: random.Random, book: Book, today: date) -> None:
    what = rnd.randint(0, 15)
    thing, task = rnd.choice([*book.things, "nej"]), rnd.choice([*book.tasks, "nej"])
    if what <= 1:
        raw: dict[str, Any] = {
            "id": rnd.choice(["", "", thing]), "name": LONG, "kind": rnd.choice(["oven", "x"]),
            "bought": rnd.choice([None, str(today), "1950-01-31"]), "price": "10000000",
            "claims": rnd.choice([None, 0, 600]), "note": "x" * 999 + " y", "shop": "Lidl",
            "back": rnd.choice([None, str(today + timedelta(days=2))]), "brand": "Parkside",
        }  # fmt: skip
        book.save_thing(raw)
    elif what <= 4:
        sensor = {"entity": "sensor.x", "limit": -5.5, "above": rnd.random() < 0.5}
        count = {"count": "wattmate:a:runs", "per": 10}
        when = {"every": rnd.randint(1, 50), "unit": rnd.choice(["days", "months", "years"])}
        kind = rnd.choice([sensor, count, when, {"next": str(today)}])
        craft = rnd.choice([*book.crafts, ""])
        same = {"id": rnd.choice(["", "", task]), "thing": rnd.choice([*book.things, ""])}
        book.save_task({**same, "name": LONG, "needs": "Filter", "craft": craft, **kind}, today)
    elif what <= 7:
        for _ in range(rnd.choice([1, 1, 30])):
            book.done(
                task, today, rnd.choice([None, 10_000_000]), LONG, None, rnd.choice([None, 5])
            )
    elif what == 8:
        rnd.choice([lambda: book.undo(task), lambda: book.later(task, today)])()
    elif what == 9:
        for key in book.tasks:
            book.feel(key, rnd.choice([None, -10.0, 10.0]), today)
            book.counted(key, rnd.choice([None, 0, 5.55, 1e8]), today)
    elif what == 10:
        rnd.choice([lambda: book.remove_task(task), lambda: book.remove_thing(thing)])()
    elif what == 11:
        book.lend(thing, "Bo", rnd.choice([None, str(today)]), today)
        book.ask_back(today)
    elif what == 12:
        book.save_part(thing, {"name": LONG, "url": "https://a.dk/x"})
        book.add_file(thing, "manual.pdf", "application/pdf")
    elif what == 13:
        book.add_pic(task, "før.jpg", JPG, rnd.random() < 0.5)
    elif what == 14:
        book.remove_craft(book.save_craft({"name": "Vvs", "phone": "+45 12 34"}))
        book.save_craft({"name": LONG, "mail": "a@b.dk"})
    else:
        file = book.add_loose("k.jpg", JPG, today)
        lines = [{"thing": "", "name": "Ovn"}, {"thing": thing, "price": 5}]
        book.use_receipt({"file": file, "lines": lines, "shop": "Power"})
    book.news(today)
    book.going_back(today)


@pytest.mark.parametrize("seed", range(25))
def test_alt_er_der_efter_en_backup(seed: int) -> None:
    rnd, book, today = random.Random(seed), Book(), START
    for n in range(300):
        today += timedelta(days=rnd.choice([0, 1, 40]))
        try:
            _step(rnd, book, today)
        except BookError:
            continue
        if n % 5 == 0:
            saved = json.loads(json.dumps(book.dump()))
            back = Book.restore(saved, "DK", today).dump()
            for part in ("things", "tasks", "crafts", "contracts", "cards", "settings"):
                assert back[part] == saved[part]
            book.public(today)
