"""Exercise the actual bundled PostMate ledger without starting HA or HTTP."""
from datetime import date
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
package = ModuleType("reward_test")
package.__path__ = [str(root/"modules/PostMate/custom_components/postmate")]
with patch.dict(sys.modules, {"reward_test": package}):
    sys.modules["reward_test.sitter"] = SimpleNamespace(Sitter=type("Sitter", (), {
        "open_sitter": lambda *_: None, "sitter": {}, "sitter_link": {}}))
    from reward_test.book import Book, BookError
    from reward_test.trophies import GROUPS, TROPHIES

PERSON = "person.liv"
TODAY = date(2026, 12, 28)


def fixture():
    book = Book()
    book.set_settings({"players": [PERSON], "owner_check": ""})
    [key] = book.save_task({"text": "Støvsug", "who": [PERSON], "stars": 25,
                            "xp": 60, "day": TODAY.isoformat()}, PERSON, TODAY)
    return book, key


def test_rewards():
    book, key = fixture()
    book.move_task(key, "done", PERSON, TODAY, 12)
    won = book.check_won(PERSON, TODAY)
    assert {"xp50", "level2", "done1", "vacuum1"} <= set(won)
    restored = Book(book.dump())
    assert not restored.check_won(PERSON, TODAY)
    restored.move_task(key, "done", PERSON, TODAY, 12)
    score = restored.standing(TODAY)[PERSON]
    assert (score["xp"], score["points"], score["level"]) == (60, 25, 2)
    restored.move_task(key, "open", PERSON, TODAY)
    assert restored.tally[PERSON]["xp"] == restored.balance(PERSON) == 0
    print("XP, point, trofæer, genstart og genåbning OK")

    book, key = fixture()
    book.set_settings({"kids": [PERSON], "star_check": True})
    book.move_task(key, "done", PERSON, TODAY, 12)
    star = book.task(key)["last"]["star"]
    assert book.balance(PERSON) == 0 and not book.check_won(PERSON, TODAY)
    try:
        book.approve(star, True, PERSON)
    except BookError:
        pass
    else:
        raise AssertionError("Et barn kunne godkende sine egne point")
    book.approve(star, True, "person.voksen")
    assert book.balance(PERSON) == 25 and book.tally[PERSON]["xp"] == 60
    assert "xp50" in book.check_won(PERSON, TODAY)
    print("Voksengodkendelse OK")


if __name__ == "__main__":
    test_rewards()
