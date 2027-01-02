"""Tilfældige handlinger i baren. Alt, der er gemt, skal være der igen efter en genstart."""

from __future__ import annotations

import json
import random
from datetime import UTC, datetime, timedelta

import pytest

from custom_components.barmate.bar import FACTS, Bar, BarError, load_catalog

CATALOG = load_catalog()
START = datetime(2026, 11, 30, 20, tzinfo=UTC)
CODES = ("5000289925440", "", "012345678905")


def _item(rnd: random.Random, bar: Bar) -> dict:
    kind = rnd.choice(list(bar.kinds))
    size = rnd.choice([70, 33.33, 1, 1000])
    facts = {k: rnd.choice(["", "x" * (n - 1) + " y"]) for k, n in FACTS.items()}
    return {
        "id": rnd.choice([None, *(i["id"] for i in bar.data["items"])]), "kind": kind,
        "name": rnd.choice(["Gin", "x" * 79 + " y"]), "size": size, "code": rnd.choice(CODES),
        "left": rnd.choice([0, size, size * 2.337, 100_000]), "year": rnd.choice([0, 1999]),
        "price": rnd.choice([None, 0, 199.95, 1_000_000]), "stars": rnd.choice([0, 5]),
        "keep": rnd.random() < 0.1, "opened": rnd.choice([None, "2026-01-31"]), **facts,
    }  # fmt: skip


def _step(rnd: random.Random, bar: Bar, when: str) -> None:
    data, what = bar.data, rnd.randint(0, 13)
    recipe = rnd.choice([r["id"] for r in bar.recipes])
    keys = {k: rnd.choice([r["id"] for r in data[k]] or ["nej"]) for k in ("items", "log")}
    if what <= 2:
        bar.save_items([_item(rnd, bar) for _ in range(rnd.randint(1, 3))], when[:10])
    elif what <= 4:
        used = [{"id": keys["items"], "amt": rnd.choice([0, 4.005, 10_000])}]
        bar.made(recipe, rnd.randint(1, 24), used, when)
        names = [rnd.choice(["Bo", " bo ", "Ida", ""]) for _ in range(rnd.randint(0, 30))]
        bar.give(data["log"][-1], names)
    elif what == 5:
        bar.use_bottle(keys["items"], rnd.choice([None, 0.1, 15]), when)
    elif what == 6:
        bar.undo(rnd.choice([None, keys["log"]]))
    elif what == 7:
        rows = rnd.choice(["items", "recipes", "wishes", "people", "nights"])
        bar.remove(rows, rnd.choice([r["id"] for r in data[rows]] or ["nej"]))
    elif what == 8:
        kinds = rnd.sample([*bar.kinds, "water"], 3)
        lines = [[k, rnd.choice([0.01, 4.555, 200]), "", "cl"] for k in kinds]
        bar.save_recipe({"name": "Min", "ing": lines, "tags": ["zero", "sour"]})
    elif what == 9:
        bar.wish({"who": "Bo", "text": "Øl", "recipe": recipe, "order": rnd.random() < 0.7})
        bar.served(recipe, 2)
    elif what == 10:
        bar.had(
            bar.save_person({"name": rnd.choice(["Bo", "Ida"])}),
            recipe,
            stars=rnd.choice([None, 0, 5]),
        )
    elif what == 11:
        bar.rate(recipe, {"stars": rnd.randint(0, 5), "note": "x" * 299 + " y"})
    elif what == 12:
        ids = [i["id"] for i in data["items"]]
        bar.save_shelves([{"id": "min", "name": "Min", "items": rnd.sample(ids, len(ids) // 2)}])
    else:
        bar.settings({"low": rnd.randint(5, 90), "days": [{"day": "02-29", "name": "Os"}]})


@pytest.mark.parametrize("seed", range(25))
def test_alt_er_der_efter_en_genstart(seed: int) -> None:
    rnd, bar, now = random.Random(seed), Bar(CATALOG), START
    for n in range(200):
        now += timedelta(hours=rnd.choice([0, 1, 30]))
        bar.sync_night(rnd.random() < 0.7, now, f"n{n}")
        assert sum(not x["to"] for x in bar.data["nights"]) <= 1
        try:
            _step(rnd, bar, now.isoformat())
        except BarError:
            continue
        if n % 5 == 0:
            saved = json.loads(json.dumps(bar.data))
            assert Bar(CATALOG, saved).data == bar.data
            bar.runs_out()
            bar.value()
