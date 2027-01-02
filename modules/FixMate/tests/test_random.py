"""Mange tilfældige ændringer, sletninger og fortrydelser. Bogen skal altid kunne læses igen."""

import random
from datetime import date

import pytest

from custom_components.fixmate.book import Book, BookError
from custom_components.fixmate.undo import Undo

TODAY = date(2026, 12, 28)


def test_en_opgave_uden_sin_ting() -> None:
    book = Book()
    thing = book.save_thing({"name": "Ovn"})
    task = book.save_task({"name": "Rens", "thing": thing, "every": 1}, TODAY)
    del book.things[thing]  # som når tingen blev slettet, før opgaven blev fortrudt
    assert Book.restore(book.dump(), "DK", TODAY).tasks[task]["thing"] == ""


@pytest.mark.parametrize("seed", range(6))
async def test_bogen_kan_altid_laeses_igen(seed) -> None:
    luck, book, keys = random.Random(seed), Book(), []
    regrets = Undo(
        lambda: book, ("things", "tasks", "crafts", "contracts", "cards", "cars", "paints")
    )

    def one() -> None:
        thing, task = luck.choice([*book.things, ""]), luck.choice([*book.tasks, ""])
        craft = luck.choice([*book.crafts, ""])
        match luck.randrange(15):
            case 0:
                book.save_thing({"name": "Ovn", "bought": "2025-05-01"})
            case 1 | 2:
                every = luck.choice((1, 3, None))
                raw = {"name": "Rens", "thing": thing, "every": every, "next": "2027-01-01",
                       "craft": craft}  # fmt: skip
                book.save_task(raw, TODAY)
            case 3:
                book.remove_thing(thing)
            case 4:
                book.remove_task(task)
            case 5:
                book.done(task, TODAY, luck.choice((None, 5)))
            case 6:
                book.undo(task)
            case 7:
                book.later(task, TODAY)
            case 8:
                book.lend(thing, "Ida", luck.choice((None, "2027-01-05")), TODAY)
            case 9:
                book.home_again(thing)
            case 10:
                book.save_craft({"name": "Bo", "phone": "12 34 56 78"})
            case 11:
                book.remove_craft(craft)
            case 12:
                book.save_contract({"name": "Mobil", "until": "2027-01-31", "renew": "year"})
            case 13:
                book.spend(book.save_card({"name": "Imerco", "left": 100}), 40)
            case 14:
                luck.choice((book.remove_contract, book.keep))(luck.choice([*book.contracts, ""]))

    async def work() -> None:
        one()

    for _ in range(400):
        try:
            answer = await regrets.run(work())
        except (BookError, KeyError):
            continue
        keys = [*keys[-4:], answer["undo"]] if answer else keys
        if keys and luck.random() < 0.4 and regrets.use(luck.choice(keys)):
            book.let_go()
        assert Book.restore(book.dump(), "DK", TODAY).dump() == book.dump()
