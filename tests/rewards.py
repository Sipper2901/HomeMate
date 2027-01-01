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




def test_review():
    owner = "person.ejer"
    other = "person.andre"
    book = Book()
    book.set_settings({"players":[PERSON, other], "daily_count":1, "daily_xp":20})
    raw = {"text":"Vask", "review":"photo", "who":[PERSON,other], "every":"day",
           "turn":True, "stars":10, "xp":30}
    [key] = book.save_task(raw, owner, TODAY)

    def blocked(fn):
        try:
            fn()
        except BookError:
            return
        raise AssertionError("Godkendelsen kunne omgås")

    blocked(lambda: book.save_task(dict(raw,id=key,review=""),PERSON,TODAY))
    blocked(lambda: book.move_task(key,"done",PERSON,TODAY))
    book.move_task(key,"done",PERSON,TODAY,photo="a"*32)
    book = Book(book.dump())
    row = book.stars[-1]
    assert row["wait"] and row["owner"] == owner and row["photo"]
    assert book.task(key)["who"][0] == PERSON and book.balance(PERSON)==0
    blocked(lambda: book.move_task(key,"done",PERSON,TODAY,photo="b"*32))
    blocked(lambda: book.show(row["id"],"c"*32,other))
    book.set_settings({"owner_check":""})
    for who in [PERSON,other,""]:
        blocked(lambda: book.approve(row["id"],True,who))
    book.approve(row["id"],False,owner)
    assert not book.stars and book.task(key)["status"]=="open"
    book.move_task(key,"done",PERSON,TODAY,photo="d"*32)
    row=book.stars[-1]
    book.approve(row["id"],True,owner)
    blocked(lambda: book.approve(row["id"],True,owner))
    assert not row["photo"] and book.task(key)["who"][0]==other
    assert book.balance(PERSON)==10 and book.tally[PERSON]["xp"]==50
    book.undo_task(key)
    assert not book.stars and book.tally[PERSON]["xp"]==0
    [key]=book.save_task(dict(raw,every="",review="yes",stars=0,xp=0),owner,TODAY)
    book.move_task(key,"done",PERSON,TODAY)
    assert not book.task(key)["done"]
    book.approve(book.stars[-1]["id"],True,owner)
    assert book.task(key)["done"] and book.tally[PERSON]["xp"]==0
    [key]=book.save_task(dict(raw,every="",review=""),owner,TODAY)
    book.move_task(key,"done",PERSON,TODAY)
    assert book.balance(PERSON)==10 and book.task(key)["done"]
    print("Ejergodkendelse, billedkrav, afvisning, turnus og daglig bonus OK")


if __name__ == "__main__":
    test_rewards()
    test_review()
    book = Book()
    book.set_settings({"players":[PERSON], "daily_count":0, "daily_xp":40})
    a,b=book.save_task({"text":"Gulv\nBord","day":TODAY.isoformat(),"who":[PERSON]}, "person.ejer", TODAY)
    for i, key in enumerate([a,b]):
        book.move_task(key,"done",PERSON,TODAY)
        assert not book.daily(PERSON,TODAY.isoformat())[1]
        book.approve(book.stars[-1]["id"],True,"person.ejer")
        assert book.tally[PERSON]["xp"] == (10 if i==0 else 60)
    book=Book(book.dump())
    assert book.daily(PERSON,TODAY.isoformat())[1]["xp"]==40
    book.move_task(a,"open",PERSON,TODAY)
    assert book.tally[PERSON]["xp"]==10
    print("Alle dagens opgaver skal godkendes før bonus OK")
