"""Servicebogen uden Home Assistant."""

import os
import zipfile
from datetime import UTC, date, datetime, timedelta

import pytest

from custom_components.fixmate import backup
from custom_components.fixmate.book import Book, BookError, add

DAY = date(2026, 1, 31)


def test_datoer() -> None:
    assert add(DAY, 1, "months") == date(2026, 2, 28)
    assert add(date(2024, 2, 29), 1, "years") == date(2025, 2, 28)
    assert add(DAY, 14, "months") == date(2027, 3, 31)
    assert add(DAY, 2, "weeks") == date(2026, 2, 14)


def test_lavet_regner_fra_dagen_og_kan_fortrydes() -> None:
    book = Book()
    key = book.save_task({"name": "Rens filter", "every": 2}, DAY)
    assert book.due(key) == date(2026, 3, 31)
    late = date(2026, 4, 10)
    assert book.waiting(late) == [key]
    book.done(key, late, "125,50", "mig", "2026-04-08")
    assert book.due(key) == date(2026, 6, 8) and book.spent(2026) == 125.5
    with pytest.raises(BookError, match="date"):
        book.done(key, late, day="2026-04-11")
    book.undo(key)
    assert book.due(key) == date(2026, 3, 31) and book.spent(2026) == 0
    with pytest.raises(BookError, match="history"):
        book.undo(key)


def test_en_gang_er_faerdig_bagefter() -> None:
    book = Book()
    key = book.save_task({"name": "Mal hegn", "next": "2026-02-01"}, DAY)
    book.done(key, DAY)
    assert book.due(key) is None and book.tasks[key]["closed"]
    with pytest.raises(BookError, match="closed"):
        book.done(key, DAY)
    book.undo(key)
    assert book.due(key) == date(2026, 2, 1)
    book.done(key, DAY)
    # En ny dato åbner den igen
    book.save_task({"id": key, "name": "Mal hegn", "next": "2027-02-01"}, DAY)
    assert book.due(key) == date(2027, 2, 1)


def test_foeler_siger_til_en_gang_og_skal_ned_igen() -> None:
    book = Book()
    key = book.save_task({"name": "Filter", "entity": "sensor.f", "limit": 10}, DAY)
    assert book.due(key) is None and not book.feel(key, 50, DAY)
    assert book.feel(key, 10, DAY) and book.due(key) == DAY
    assert not book.feel(key, None, DAY)
    book.done(key, DAY)
    assert not book.feel(key, 9, DAY) and book.due(key) is None  # måleren er ikke nulstillet endnu
    assert book.feel(key, 100, DAY) and book.feel(key, 5, DAY) and book.due(key) == DAY


def test_udsat_foeler_der_loeser_sig_selv() -> None:
    book = Book()
    raw = {"name": "Filter", "entity": "sensor.f", "limit": 80, "above": True, "every": 6}
    key = book.save_task(raw, DAY)
    usual = book.due(key)
    book.feel(key, 90, DAY)
    book.later(key, DAY)
    assert book.due(key) == DAY + timedelta(days=7) and not book.feel(key, 90, DAY)
    assert book.feel(key, 20, DAY) and book.due(key) == usual


def test_beskeder_kommer_igen_efter_en_uge() -> None:
    book = Book()
    thing = book.save_thing({"name": "Ovn", "bought": "2024-02-20", "warranty": "24", "claims": 0})
    key = book.save_task({"name": "Rens", "every": 1, "thing": thing, "next": "2026-01-31"}, DAY)
    assert book.news(DAY) == ([key], [(thing, "warranty")])
    assert book.news(DAY + timedelta(days=6)) == ([], [])
    assert book.news(DAY + timedelta(days=7)) == ([key], [])
    # En ny garanti giver en ny besked, men en rettet note gør ikke
    book.save_thing({**book.things[thing], "id": thing, "note": "x"})
    assert book.things[thing]["warned"] == ["warranty"]
    book.save_thing({**book.things[thing], "id": thing, "warranty": 60})
    assert not book.things[thing]["warned"]


@pytest.mark.parametrize(
    ("raw", "code"),
    [
        ({"name": " "}, "when"),
        ({"name": "", "every": 1}, "name"),
        ({"name": "x"}, "when"),
        ({"name": "x", "every": "1.5"}, "number"),
        ({"name": "x", "every": "nan"}, "number"),
        ({"name": "x", "every": 1, "thing": "nej"}, "gone"),
        ({"name": "x", "next": "i morgen"}, "date"),
        ({"name": "x", "entity": "sensor.x"}, "limit"),
        ({"name": "x", "every": 9999, "unit": "years"}, "number"),
    ],
)
def test_forkert_opgave(raw, code) -> None:
    book = Book()
    with pytest.raises(BookError, match=code):
        book.save_task(raw, DAY)
    assert not book.tasks


def test_ting_tager_opgaver_og_filer_med() -> None:
    book = Book()
    thing = book.save_thing({"name": "Ovn"})
    book.save_task({"name": "Rens", "every": 1, "thing": thing}, DAY)
    keep = book.save_task({"name": "Andet", "every": 1}, DAY)
    file = book.add_file(thing, "bon.jpg", "image/jpeg")
    copy = Book(book.dump())
    assert copy.remove_thing(thing) == [file] and list(copy.tasks) == [keep]
    assert book.file(file) and len(book.tasks) == 2  # kopien deler ikke data
    for n in range(9):
        book.add_file(thing, str(n), "image/png")
    with pytest.raises(BookError, match="files"):
        book.add_file(thing, "for mange", "image/png")


def test_kvittering_til_flere_ting() -> None:
    book = Book()
    oven, lamp = (book.save_thing({"name": n}) for n in ("Ovn", "Lampe"))
    file = book.add_loose("bon.pdf", "application/pdf", DAY)
    raw = {"file": file, "shop": "Elgiganten", "bought": "2026-01-10", "country": "", "price": 5}
    with pytest.raises(BookError, match="pick"):
        book.use_receipt(raw)
    # Går det galt med den sidste, bliver intet ændret
    with pytest.raises(BookError, match="name"):
        book.use_receipt({**raw, "things": [oven], "lines": [{"name": ""}]})
    with pytest.raises(BookError, match="gone"):
        book.use_receipt({**raw, "things": [oven, "nej"]})
    assert not book.things[oven]["bought"] and len(book.things) == 2 and file in book.loose
    keys = book.use_receipt({**raw, "things": [oven, lamp, oven], "lines": [{"name": "Tv"}]})
    assert len(keys) == 3 and not book.loose
    keys = [oven, lamp, next(k for k in keys if k not in (oven, lamp))]
    for key in keys:
        assert [f["id"] for f in book.things[key]["files"]] == [file]
        assert book.things[key]["shop"] == "Elgiganten" and not book.things[key]["price"]
        assert book.ends(key) == {"claims": date(2028, 1, 10), "warranty": None}
    # Filen slettes først, når den sidste ting slipper den
    assert not book.remove_file(file, oven) and book.remove_thing(lamp) == []
    with pytest.raises(BookError, match="gone"):
        book.remove_file(file, oven)
    assert book.remove_thing(keys[2]) == [file]


def test_en_vare_udfylder_tingen() -> None:
    book = Book()
    key = book.save_thing({"name": "Ovn", "price": 1, "model": "HB1", "serial": "Gammel"})
    file = book.add_loose("a", "image/png", DAY)
    line = {
        "thing": key,
        "name": "BOSCH OVN",
        "price": 4999,
        "warranty": 60,
        "model": "",
        "serial": "FD12",
    }
    raw = {"file": file, "bought": "2026-01-01", "lines": [line]}
    assert book.use_receipt(raw) == [key]
    thing = book.things[key]
    assert (thing["price"], thing["warranty"], thing["serial"]) == (4999, 60, "FD12")
    assert thing["name"] == "Ovn" and thing["model"] == "HB1"  # det tomme sletter ikke noget
    # En kvittering, der allerede ligger på tingen, kan læses igen uden at komme på to gange
    assert book.use_receipt({**raw, "lines": [{**line, "model": "HB2"}]}) == [key]
    assert thing is not book.things[key] and book.things[key]["model"] == "HB2"
    assert len(book.things[key]["files"]) == 1


def full_book() -> Book:
    book = Book()
    oven = book.save_thing({"name": "Ovn", "bought": "2024-02-10", "serial": "S1", "country": "SE"})
    book.add_file(oven, "bon.pdf", "application/pdf")
    raw = {"name": "Rens", "every": 2, "thing": oven, "entity": "sensor.x", "limit": 5}
    task = book.save_task(raw, DAY)
    book.feel(task, 1, DAY)
    book.done(task, DAY, 50, "mig")
    once = book.save_task({"name": "Mal", "next": "2026-01-01"}, DAY)
    book.done(once, DAY)
    book.save_task({"name": "Kun føler", "entity": "sensor.y", "limit": 1}, DAY)
    book.set_settings({"phones": ["mobile_app_a"], "hour": 9})
    book.news(DAY)
    return book


def test_backup_er_praecis_den_samme_bog() -> None:
    book = full_book()
    copy = Book.restore(book.dump(), "DK", DAY + timedelta(days=99))
    assert copy.dump() == book.dump()
    # Tilføj er uden virkning på det, der er der, men henter det slettede
    task = next(k for k, t in book.tasks.items() if t["name"] == "Rens")
    book.remove_task(task)
    (oven,) = book.things
    book.save_thing({**book.things[oven], "id": oven, "name": "Min ovn"})
    book.add_missing(copy)
    assert book.things[oven]["name"] == "Min ovn" and task in book.tasks


@pytest.mark.parametrize(
    "change",
    [
        lambda d: d.update(things=[]) or d.update(things=3),
        lambda d: d["things"].update({"../x": next(iter(d["things"].values()))}),
        lambda d: next(iter(d["things"].values())).update(name=""),
        lambda d: next(iter(d["things"].values()))["files"][0].update(id="../../secrets.yaml"),
        lambda d: next(iter(d["things"].values()))["files"][0].update(type="text/html"),
        lambda d: next(iter(d["tasks"].values()))["history"][0].update(day="i går"),
        lambda d: d["settings"].update(hour=99),
    ],
)
def test_en_forkert_backup_bliver_afvist(change) -> None:
    data = full_book().dump()
    change(data)
    with pytest.raises(BookError, match="backup"):
        Book.restore(data, "DK", DAY)


def test_glemte_kvitteringer_bliver_ryddet() -> None:
    book = Book()
    old = book.add_loose("a", "image/png", DAY - timedelta(days=2))
    new = book.add_loose("b", "image/png", DAY)
    assert book.drop_loose(DAY) == [old] and book.drop_loose(file_id="") == []
    assert book.file(new) and book.drop_loose(file_id=new) == [new]


def test_mange_enheder() -> None:
    book = Book()
    assert len(book.add_many([{"name": "A", "device": "1"}, {"name": "B"}])) == 2
    with pytest.raises(BookError, match="name"):
        book.add_many([{"name": "C"}, {"name": ""}])
    assert len(book.things) == 2
    with pytest.raises(BookError, match="pick"):
        book.add_many([])


def test_egne_valg_vinder_over_skoennet() -> None:
    book = Book()
    raw = {"name": "Boremaskine", "kind": "tool", "shop": "Bauhaus", "bought": "2026-01-31"}
    key = book.save_thing(raw)
    assert book.ends(key) == {"claims": date(2028, 1, 31), "warranty": date(2031, 1, 31)}
    book.save_thing({**raw, "id": key, "claims": "36", "warranty": "0"})
    assert book.ends(key) == {"claims": date(2029, 1, 31), "warranty": None}
    row = book.public(date(2026, 1, 31))["things"][0]
    assert row["ends"]["claims"] == "2029-01-31" and row["guess"]["warranty"] == 60
    assert "warned" not in row


def test_data_fra_foerste_udgave() -> None:
    old = Book()
    a, b = (old.save_thing({"name": n, "bought": "2026-01-01"}) for n in "AB")
    data = old.dump()
    del data["loose"]
    for key, months in ((a, 24), (b, 60)):
        for field in ("claims", "country"):
            del data["things"][key][field]
        data["things"][key].update(warranty=months, warned=False)
    book = Book(data)
    assert book.ends(a) == {"claims": date(2028, 1, 1), "warranty": None}
    assert book.ends(b)["warranty"] == date(2031, 1, 1)
    assert Book(book.dump()).dump() == book.dump()


def test_udsat_foeler_husker_sin_dato_naar_navnet_rettes() -> None:
    book = Book()
    raw = {"name": "Filter", "entity": "sensor.f", "limit": 80, "above": True, "every": 6}
    key = book.save_task(raw, DAY)
    usual = book.due(key)
    book.feel(key, 90, DAY)
    book.later(key, DAY)
    book.save_task({**book.tasks[key], "id": key, "name": "Nyt filter"}, DAY)
    assert book.feel(key, 20, DAY) and book.due(key) == usual


def test_saa_mange_maaneder_at_backuppen_ikke_kunne_laeses() -> None:
    book = Book()
    with pytest.raises(BookError, match="number"):
        book.save_task({"name": "x", "every": 601, "unit": "months"}, DAY)


def test_en_backup_med_oedelagt_indhold(tmp_path) -> None:
    path = tmp_path / "a.zip"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as box:
        box.writestr("fixmate.json", "x" * 500)
        box.writestr("files/a", "y" * 500)
    raw = bytearray(path.read_bytes())
    for name in (b"fixmate.json", b"files/a"):  # det pakkede indhold ligger lige efter navnet
        at = raw.index(name) + len(name)
        raw[at : at + 4] = b"\xff" * 4
    path.write_bytes(raw)
    with pytest.raises(BookError, match="backup"):
        backup.look(path, "DK", DAY)
    with pytest.raises(BookError, match="backup"):
        backup.unpack(path, tmp_path / "ud", {"a"}, lambda raw: "x")


def test_en_fil_fra_foer_1980_stopper_ikke_backuppen(tmp_path) -> None:
    """En computer uden ur skriver 1970 på filerne, og det kan en zip-fil ikke rumme."""
    book = Book()
    key = book.save_thing({"name": "Ovn"})
    file = book.add_file(key, "Manual", "application/pdf")
    (tmp_path / file).write_bytes(b"%PDF-1.7")
    os.utime(tmp_path / file, (0, 0))
    backup.write(tmp_path / "ud.zip", book.dump(), tmp_path, datetime(2026, 12, 29, tzinfo=UTC))
    assert backup.look(tmp_path / "ud.zip", "DK", DAY)[1]["missing"] == 0


def test_foer_og_efter_foelger_opgaven(tmp_path) -> None:
    book = Book()
    thing = book.save_thing({"name": "Cykel"})
    key = book.save_task({"name": "Smør kæden", "every": 1, "thing": thing}, DAY)
    with pytest.raises(BookError, match="type"):
        book.add_pic(key, "manual.pdf", "application/pdf", False)
    first = book.add_pic(key, "a.jpg", "image/jpeg", False)
    last = book.add_pic(key, "b.jpg", "image/jpeg", True)
    assert book.done(key, DAY) == [] and book.tasks[key]["pics"] == []
    assert [p["when"] for p in book.tasks[key]["history"][0]["pics"]] == ["before", "after"]
    assert book.files() == {first, last} and book.file(last)["name"] == "b.jpg"
    # Med i backuppen, og den samme efter den er hentet ind
    for name in (first, last):
        (tmp_path / name).write_bytes(b"x")
    zipped = tmp_path / "backup.zip"
    backup.write(zipped, book.dump(), tmp_path, datetime(2026, 1, 31, tzinfo=UTC))
    again, found = backup.look(zipped, "DK", DAY)
    assert found["files"] == 2 and found["missing"] == 0
    assert again.tasks[key]["history"][0]["pics"] == book.tasks[key]["history"][0]["pics"]
    book.undo(key)
    assert [p["id"] for p in book.tasks[key]["pics"]] == [first, last]
    book.remove_pic(key, first)
    with pytest.raises(BookError, match="gone"):
        book.remove_pic(key, first)
    assert book.remove_thing(thing) == [last] and book.files() == set()


def test_gamle_billeder_bliver_smidt_ud() -> None:
    book = Book()
    key = book.save_task({"name": "Rens", "every": 1}, DAY)
    names = []
    gone: list[str] = []
    for n in range(22):
        names.append(book.add_pic(key, "a.jpg", "image/jpeg", False))
        gone += book.done(key, DAY + timedelta(days=n))
    assert gone == names[:2] and book.files() == set(names[2:])
    for _ in range(8):
        book.add_pic(key, "a.jpg", "image/jpeg", True)
    with pytest.raises(BookError, match="files"):
        book.add_pic(key, "a.jpg", "image/jpeg", True)


def test_hvad_en_ting_har_kostet_i_hele_sin_tid() -> None:
    book = Book()
    thing = book.save_thing({"name": "Bil", "price": 100000})
    key = book.save_task({"name": "Service", "every": 12, "thing": thing}, DAY)
    for n in range(101):  # kun de seneste 100 gange bliver husket, men prisen tæller stadig
        book.done(key, DAY + timedelta(days=n), 10)
    assert len(book.tasks[key]["history"]) == 100 and book.upkeep(thing) == 1010
    other = book.save_task({"name": "Dæk", "next": "2026-03-01", "thing": thing}, DAY)
    book.done(other, DAY, "500,50")
    book.remove_task(other)
    assert book.upkeep(thing) == 1510.5
    assert book.public(DAY)["things"][0]["upkeep"] == 1510.5
    assert Book.restore(book.dump(), "DK", DAY).upkeep(thing) == 1510.5
