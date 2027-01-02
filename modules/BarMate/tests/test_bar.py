"""Baren uden Home Assistant."""

import json
from datetime import date
from pathlib import Path

import pytest

from custom_components.barmate import scan
from custom_components.barmate.bar import (
    Bar,
    BarError,
    from_menumate,
    guess,
    load_catalog,
    match_offers,
    menumate_change,
)

CASES = json.loads((Path(__file__).parent / "cases.json").read_text(encoding="utf-8"))
CATALOG = load_catalog()


def bottle(kind, left=70, **more):
    return {"id": kind, "name": kind, "kind": kind, "size": 70, "left": left, **more}


def test_same_answers_as_the_screen():
    for name, kind in CASES["guess"]:
        assert guess(CATALOG, name) == kind, name
    for case in CASES["plan"]:
        plan = Bar(CATALOG, {"items": case["items"]}).plan(
            next(r for r in CATALOG["recipes"] if r["id"] == case["recipe"]), case["servings"]
        )
        assert plan == {key: case[key] for key in ("ok", "missing", "used")}


def test_make_and_undo():
    bar = Bar(CATALOG, {"items": [bottle("gin", 70), bottle("tonic", 100)]})
    plan = bar.plan(bar.recipe("gin_tonic"), 2)
    assert plan["ok"]
    assert bar.made("gin_tonic", 2, plan["used"], "nu") == []
    assert [i["left"] for i in bar.data["items"]] == [60, 70]
    bar.undo()
    assert [i["left"] for i in bar.data["items"]] == [70, 100]
    with pytest.raises(BarError):
        bar.undo()


def test_never_below_zero_and_undo_gives_only_back_what_was_taken():
    bar = Bar(CATALOG, {"items": [bottle("gin", 3)]})
    bar.made("gin_tonic", 1, [{"id": "gin", "amt": 5}, {"id": "gone", "amt": 5}], "nu")
    assert bar.data["items"][0]["left"] == 0
    bar.undo()
    assert bar.data["items"][0]["left"] == 3


def test_open_bottle_first_then_the_cheapest():
    bar = Bar(
        CATALOG,
        {
            "items": [
                bottle("gin", 70, id="dyr", price=400),
                bottle("gin", 70, id="billig", price=100),
                bottle("gin", 20, id="aaben", price=900),
                bottle("tonic", 100),
            ]
        },
    )
    assert bar.plan(bar.recipe("gin_tonic"))["used"][0]["id"] == "aaben"
    bar.data["items"].pop(2)
    assert bar.plan(bar.recipe("gin_tonic"))["used"][0]["id"] == "billig"


@pytest.mark.parametrize(
    "row",
    [
        {},
        {"name": "x", "kind": "findes_ikke"},
        {"name": "", "kind": "gin"},
        {"name": "x", "kind": "gin", "left": -1},
        {"name": "x", "kind": "gin", "left": "10"},
        {"name": "x", "kind": "gin", "left": float("nan")},
        {"name": "x", "kind": "gin", "size": 0},
        {"name": "x", "kind": "gin", "id": "../../x"},
        {"name": "x", "kind": "gin", "abv": 200},
        {"name": "x", "kind": "gin", "price": True},
    ],
)
def test_bad_bottles_are_refused_and_nothing_is_saved(row):
    bar = Bar(CATALOG)
    with pytest.raises(BarError):
        bar.save_items([bottle("vodka"), row])
    assert bar.data["items"] == []


def test_own_recipe():
    bar = Bar(CATALOG, {"items": [bottle("gin")]})
    key = bar.save_recipe({"name": "Min", "ing": [["gin", 5], ["mint", 3, "", "leaf"]]})
    bar.rate(key, {"stars": 4})
    assert bar.find_recipe("min")["own"]
    assert Bar(CATALOG, json.loads(json.dumps(bar.data))).data == bar.data
    for bad in ([], [["gin", 0]], [["water", 5]], [["gin", 5, "hack"]], ["gin"], [["gin"]]):
        with pytest.raises((BarError, ValueError, TypeError)):
            bar.save_recipe({"name": "x", "ing": bad})
    with pytest.raises(BarError):
        bar.save_recipe({"id": "mojito", "name": "x", "ing": [["gin", 5]]})
    bar.remove("recipes", key)
    assert key not in bar.data["ratings"]


@pytest.mark.parametrize(
    "data",
    [
        {"items": "x", "log": 3, "ratings": [], "settings": {"low": "x"}, "wishes": {}},
        {"items": [None, 4, {"kind": "gin"}], "recipes": [{}], "ratings": {"a": None}},
        {"settings": None},
    ],
)
def test_a_broken_file_still_opens_the_bar(data):
    bar = Bar(CATALOG, data)
    assert bar.data["items"] == []
    assert bar.data["settings"]["name"] == "BarMate"


def test_restore_refuses_other_files():
    bar = Bar(CATALOG, {"items": [bottle("gin")]})
    for bad in ({}, {"items": 1}, {"rum": []}):
        with pytest.raises(BarError):
            bar.restore(bad)
    assert len(bar.data["items"]) == 1


def test_settings_only_take_the_right_entities():
    bar = Bar(CATALOG)
    for bad in ({"scene": "lock.door"}, {"todo": "light.x"}, {"ai": "sensor.x"}, {"low": 0}):
        with pytest.raises(BarError):
            bar.settings(bad)
    bar.settings({"scene": "scene.bar", "name": "  "})
    assert bar.data["settings"]["name"] == "BarMate"


def test_numbers():
    items = [bottle("gin", 105, price=100), bottle("vodka", 10), bottle("tonic")]
    bar = Bar(CATALOG, {"items": items})
    assert (bar.count(), bar.value(), [i["id"] for i in bar.low()]) == (3, 150, ["vodka"])


def test_menumate_stock():
    rows = [
        {"name": "limefrugt", "amount": 4, "unit": "stk", "text": "4 limefrugt"},
        {"name": "appelsinjuice", "amount": 1, "unit": "l"},
        {"name": "piskefløde", "amount": 500, "unit": "ml"},
        {"name": "sukker", "amount": 1, "unit": "kg"},
        {"name": "sukkerærter", "amount": 200, "unit": "g"},
        {"name": "hakket oksekød", "amount": 450, "unit": "g"},
        {"name": "appelsinmarmelade", "amount": 1, "unit": "stk"},
        {"name": "citron", "amount": 0, "unit": "stk"},
        {"name": "rødvin", "amount": 1, "unit": "stk"},
        {"name": "cola", "amount": None, "unit": None},
        "rod",
        {"amount": 1},
    ]
    found = from_menumate(CATALOG, rows)
    assert [(i["kind"], i["left"]) for i in found] == [
        ("lime", 4),
        ("orange_juice", 100),
        ("cream", 50),
        ("sugar", 1),
        ("red_wine", 75),
        ("cola", 150),
    ]
    assert menumate_change(found[0], 0.67) == {"name": "limefrugt", "unit": "stk", "change": -1}
    assert menumate_change(found[0], 0.25) is None
    assert menumate_change(found[1], 9) == {"name": "appelsinjuice", "unit": "l", "change": -0.09}
    assert menumate_change(found[3], 1) is None
    assert from_menumate(CATALOG, None) == []


def test_do_not_touch():
    bar = Bar(CATALOG, {"items": [bottle("gin", 70, keep=True), bottle("tonic", 100)]})
    assert bar.plan(bar.recipe("gin_tonic"))["missing"] == ["gin"]
    assert (bar.count(), bar.data["items"][0]["keep"]) == (1, True)
    bar.save_items([bottle("gin", 70, id="ny")])
    assert bar.plan(bar.recipe("gin_tonic"))["used"][0]["id"] == "ny"


def test_food_comes_only_from_the_shelf():
    bar = Bar(CATALOG, {"items": [bottle("red_wine", 75, name="Rioja"), bottle("gin")]})
    assert bar.pair_food("Bøf med bearnaise")["bottle"]["name"] == "Rioja"
    assert bar.pair_food("Dampet laks") is None
    assert bar.pair_food("Noget helt andet") is None
    assert bar.pair_food("") is None
    bar.data["items"][0]["keep"] = True
    assert bar.pair_food("Bøf") is None
    assert bar.data["settings"]["pair"] is False


def test_prices_never_overwrite_your_own():
    bar = Bar(CATALOG, {"items": [bottle("gin", price=300), bottle("vodka")]})
    answer = scan.parse_prices(bar.data["items"], 'ok {"1": 99, "2": 130.4, "3": 5}')
    assert answer == {"gin": 99, "vodka": 130}
    assert bar.set_prices(answer) == 1
    assert [(i["price"], i.get("est")) for i in bar.data["items"]] == [(300, None), (130, True)]
    assert Bar(CATALOG, bar.data).data["items"] == bar.data["items"]
    assert scan.parse_prices(bar.data["items"], {"1": None, "2": -3}) == {}


def test_scan_answers():
    one = {"name": "Aperol", "kind": "aperol", "size_cl": 70, "abv": 11, "fill": 0.5}
    text = "Her: " + json.dumps({"bottles": [{**one, "count": 2, "price": 109.6}]}) + " ok"
    good = {"name": "Aperol", "kind": "aperol", "size": 70, "left": 105, "abv": 11}
    assert scan.parse(CATALOG, text) == [{**good, "price": 110, "est": True}]
    twice = scan.parse(CATALOG, {"bottles": [one, one, {"name": None}, 4]})
    assert [(b["name"], b["left"]) for b in twice] == [("Aperol", 70)]
    odd = {"name": "Gordon's Gin", "kind": "x", "size_cl": -4, "fill": "?", "count": True}
    odd = scan.parse(CATALOG, odd)[0]
    assert (odd["kind"], odd["size"], odd["left"]) == ("gin", 70, 70)
    for bad in ("nej", "{", '{"name":null}', "[1]", None, {"bottles": []}, {"bottles": "x"}):
        with pytest.raises(scan.ScanError):
            scan.parse(CATALOG, bad)
    for bad in ("", "data:image/png;base64,AAAA", "data:image/jpeg;base64,AAAA"):
        with pytest.raises(scan.ScanError):
            scan.picture(bad)


def test_a_bad_line_changes_nothing():
    bar = Bar(CATALOG, {"items": [bottle("gin")]})
    with pytest.raises(BarError):
        bar.made("gin_tonic", 1, [{"id": "gin", "amt": 5}, {"id": "gin", "amt": "x"}], "nu")
    assert (bar.data["items"][0]["left"], bar.data["log"]) == (70, [])


def test_undo_takes_the_right_drink():
    bar = Bar(CATALOG, {"items": [bottle("gin"), bottle("vodka")]})
    bar.made("gin_tonic", 1, [{"id": "gin", "amt": 5}], "nu")
    mine = bar.data["log"][-1]["id"]
    bar.made("screwdriver", 1, [{"id": "vodka", "amt": 5}], "nu")
    bar.undo(mine)
    assert [i["left"] for i in bar.data["items"]] == [70, 65]
    with pytest.raises(BarError):
        bar.undo(mine)


def test_broken_log_and_double_ids_from_a_file():
    log = [{"recipe": "mojito", "used": [{"id": "gin"}]}, {"recipe": 4}, {"recipe": "mojito"}, 7]
    good = {"id": "ok", "recipe": "mojito", "used": [{"id": "gin", "amt": 5}]}
    data = {"items": [bottle("gin"), bottle("gin", 10)], "log": [*log, good]}
    bar = Bar(CATALOG, data)
    assert len(bar.data["items"]) == 1
    assert [len(row["used"]) for row in bar.data["log"]] == [0, 1]
    bar.undo()


def test_add_missing_is_all_or_nothing_and_keeps_your_own():
    bar = Bar(CATALOG, {"items": [bottle("gin", 12)], "ratings": {"mojito": {"stars": 5}}})
    own = {"id": "own-1", "name": "Min", "ing": [["gin", 5]]}
    file = {
        "items": [bottle("gin"), bottle("vodka", id="gin")],
        "recipes": [own],
        "wishes": [{"who": "Bo", "text": "rom"}],
        "ratings": {"mojito": {"stars": 1}, "daiquiri": {"stars": 4}, "own-1": {"stars": 3}},
    }
    assert bar.add_missing(file) == 3
    assert [(i["name"], i["left"]) for i in bar.data["items"]] == [("gin", 12), ("vodka", 70)]
    assert len({i["id"] for i in bar.data["items"]}) == 2
    stars = {key: r["stars"] for key, r in bar.data["ratings"].items()}
    assert stars == {"mojito": 5, "daiquiri": 4, "own-1": 3}
    assert bar.add_missing(file) == 0
    many = {"items": [], "wishes": [{"text": f"nr {n}"} for n in range(200)]}
    before = json.dumps(bar.data)
    with pytest.raises(BarError):
        bar.add_missing({**many, "items": [bottle("dark_rum")]})
    assert json.dumps(bar.data) == before


def test_answer_with_braces_before_the_json():
    text = 'Jeg ser {to flasker}: {"bottles":[{"name":"Aperol","kind":"aperol"}]}'
    assert scan.parse(CATALOG, text)[0]["kind"] == "aperol"


def test_frozen_ice_counts_but_frozen_lime_does_not():
    rows = [{"name": "isterninger", "frozen": True}, {"name": "lime", "frozen": True}]
    assert [i["kind"] for i in from_menumate(CATALOG, rows)] == ["ice"]


def test_use_a_bottle_and_put_it_back():
    bar = Bar(CATALOG, {"items": [bottle("red_wine", 105, size=75)]})
    item = bar.data["items"][0]
    assert (bar.open_left(item), bar.glass(item)) == (30, 15)
    used = bar.use_bottle(item["id"], None, "nu")  # resten af den åbne, ikke den nye
    assert (used["used"], item["left"]) == (30, 75)
    assert bar.open_left(item) == 75
    glass = bar.use_bottle("RED_WINE", 15, "nu")
    assert item["left"] == 60
    bar.undo(used["log"])
    assert item["left"] == 90
    assert bar.use_bottle(item["id"], 500, "nu")["used"] == 90
    with pytest.raises(BarError, match="empty"):
        bar.use_bottle(item["id"], None, "nu")
    with pytest.raises(BarError, match="bottle"):
        bar.use_bottle("findes ikke", None, "nu")
    bar.undo(glass["log"])
    item["keep"] = True
    with pytest.raises(BarError, match="locked"):
        bar.use_bottle(item["id"], None, "nu")
    assert Bar(CATALOG, json.loads(json.dumps(bar.data))).data["log"] == bar.data["log"]


def test_bottles_for_dinner_leaves_the_locked_ones():
    items = [bottle("red_wine", size=75), bottle("white_wine", size=75, keep=True)]
    bar = Bar(CATALOG, {"items": items})
    assert [i["id"] for i in bar.bottles_for("Hakkebøf")] == ["red_wine"]
    assert bar.bottles_for("Laks") == [] and bar.bottles_for("Xyz") == []


def test_the_day_a_bottle_was_opened():
    bar = Bar(CATALOG, {"items": [bottle("gin", 140)]})
    gin = bar.data["items"][0]
    bar.made("gin_tonic", 1, [{"id": "gin", "amt": 5}], "2026-12-01T20:00:00")
    assert gin["opened"] == "2026-12-01"
    bar.use_bottle("gin", 5, "2026-12-05T20:00:00")
    assert gin["opened"] == "2026-12-01"  # stadig den samme flaske
    bar.use_bottle("gin", 70, "2026-12-06T20:00:00")
    assert gin["opened"] == "2026-12-06"  # nu er den næste åbnet
    bar.use_bottle("gin", None, "2026-12-07T20:00:00")
    assert gin["left"] == 0 and "opened" not in gin
    bar.undo()
    assert gin["left"] == 60
    bar.save_items([bottle("gin", 70)], "2026-12-10")
    assert "opened" not in bar.data["items"][0]
    bar.save_items([bottle("gin", 30)], "2026-12-10")
    assert bar.data["items"][0]["opened"] == "2026-12-10"
    bar.save_items([bottle("gin", 30, opened="2026-11-01")], "2026-12-11")
    assert bar.data["items"][0]["opened"] == "2026-11-01"  # skrevet af et menneske
    bar.save_items([bottle("gin", 30)], "2026-12-11")
    assert "opened" not in bar.data["items"][0]  # datoen er slettet igen
    for bad in ("2026-13-01", "i går", 5, "2026-1-1"):
        with pytest.raises(BarError):
            bar.save_items([bottle("gin", 30, opened=bad)])


def test_drink_first_answers_like_the_screen():
    items = [
        bottle("gin", 40, opened="2026-01-01"),
        bottle("red_wine", 40, opened="2026-12-26"),
        bottle("orange_juice", 40, opened="2026-12-27"),
        bottle("port", 40, opened="2026-12-27", keep=True),
        bottle("vodka", 40),
    ]
    out = Bar(CATALOG, {"items": items}).drink_first(date(2026, 12, 28))
    assert [(i["id"], d) for i, d in out] == [("gin", 361), ("red_wine", 2), ("orange_juice", 1)]


def test_orders_are_served_oldest_first():
    bar = Bar(CATALOG, {})
    rows = [{"who": w, "text": "Mojito", "recipe": "mojito", "order": True} for w in "abc"]
    ids = [bar.wish(row)["id"] for row in rows]
    bar.wish({"text": "Mojito", "recipe": "mojito"})
    assert bar.served("mojito", 2) == ids[:2]
    assert bar.served("daiquiri", 2) == []
    assert [w["who"] for w in bar.data["wishes"]] == ["c", ""]


def test_the_numbers_of_the_year_follow_and_can_be_undone():
    bar = Bar(CATALOG, {"items": [bottle("gin", 140, price=100)]})
    bar.made("gin_tonic", 2, [{"id": "gin", "amt": 10}], "2026-12-24T20:00:00")
    bar.use_bottle("gin", 7, "2026-12-25T20:00:00")
    bar.made("gin_tonic", 1, [{"id": "gin", "amt": 5}], "2027-01-01T01:00:00")
    year = bar.data["stats"]["2026"]
    assert year["drinks"] == {"gin_tonic": 2} and year["months"][11] == 2
    assert year["cl"] == {"gin": 17} and year["worth"] == pytest.approx(24.29, abs=0.01)
    assert bar.data["stats"]["2027"]["months"][0] == 1
    again = Bar(CATALOG, json.loads(json.dumps(bar.data)))
    assert again.data == bar.data
    bar.data["items"].clear()  # også når flasken er slettet siden
    for _ in range(3):
        bar.undo()
    empty = {"drinks": {}, "cl": {}, "worth": 0, "months": [0] * 12}
    assert bar.data["stats"]["2026"] == empty


def test_the_numbers_of_an_older_bar_come_from_its_log():
    used = [{"id": "gin", "amt": 5}]
    log = [
        {"id": "a", "recipe": "gin_tonic", "servings": 1, "at": "2026-11-02T20:00", "used": used}
    ]
    bar = Bar(CATALOG, {"items": [bottle("gin")], "log": [*log, {**log[0], "id": "b", "at": ""}]})
    assert bar.data["stats"]["2026"]["drinks"] == {"gin_tonic": 1}
    assert bar.data["stats"]["2026"]["cl"] == {"gin": 5}
    bad = {"2026": {"drinks": {}}, "x": 1, "2025": {**bar.data["stats"]["2026"], "months": [1]}}
    assert list(Bar(CATALOG, {"items": [], "stats": bad}).data["stats"]) == ["2025"]
    assert len(Bar(CATALOG, {"items": [], "stats": bad}).data["stats"]["2025"]["months"]) == 12


def test_taste_of_a_guest():
    bar = Bar(CATALOG, {})
    key = bar.save_person({"name": " Anna ", "likes": "surt", "had": {"mojito": {"n": 9}}})
    assert bar.data["people"][0]["had"] == {}  # kan ikke skrives udefra
    bar.wish({"who": "anna", "text": "Mojito", "recipe": "mojito", "order": True})
    bar.wish({"who": "Ukendt", "text": "Mojito", "recipe": "mojito", "order": True})
    assert len(bar.served("mojito", 5)) == 2
    bar.had(key, "mojito", 0, 4)
    assert bar.data["people"][0]["had"] == {"mojito": {"n": 1, "stars": 4}}
    bar.save_person({"id": key, "name": "Anna", "likes": "sødt"})
    assert bar.data["people"][0]["had"]["mojito"]["stars"] == 4
    bar.had(key, "daiquiri", 0, 3)
    bar.had(key, "daiquiri", 0, 0)
    assert "daiquiri" not in bar.data["people"][0]["had"]
    assert len(bar.data["people"]) == 1  # ukendte navne gemmes aldrig af sig selv
    for args in ((key, "findes_ikke"), ("nej", "mojito")):
        with pytest.raises(BarError):
            bar.had(*args)
    assert Bar(CATALOG, json.loads(json.dumps(bar.data))).data == bar.data
    bar.remove("people", key)
    assert bar.data["people"] == []


def test_guests_come_along_when_a_backup_is_added():
    bar = Bar(CATALOG, {})
    anna = bar.save_person({"name": "Anna", "likes": "surt"})
    own = {"id": "own-1", "name": "Bos", "ing": [["gin", 5]]}
    bar.save_recipe({**own, "name": "Min egen"})
    had = {"own-1": {"n": 2, "stars": 5}, "mojito": {"n": 1}, "slettet": {"n": 3}}
    file = {
        "items": [],
        "recipes": [own],
        "wishes": [{"who": "Bo", "text": "Mojito", "recipe": "mojito", "order": True}],
        "people": [{"id": "x", "name": "ANNA", "likes": "sødt"}, {"id": anna, "name": "Bo"}],
    }
    file["people"][1]["had"] = had
    assert bar.add_missing(file) == 2  # Bo og hans drink, men ikke den gamle bestilling
    assert bar.data["wishes"] == []
    first, bo = bar.data["people"]
    assert first["likes"] == "surt" and bo["name"] == "Bo" and bo["id"] != anna
    key = bar.data["recipes"][1]["id"]
    assert bo["had"] == {key: {"n": 2, "stars": 5}, "mojito": {"n": 1, "stars": 0}}
    assert bar.add_missing(file) == 0
    many = [{"name": f"nr {n}"} for n in range(60)]
    before = json.dumps(bar.data)
    with pytest.raises(BarError):
        bar.add_missing({"items": [bottle("gin")], "people": many})
    assert json.dumps(bar.data) == before


def test_the_look_of_the_bartender():
    bar = Bar(CATALOG, {})
    first = {key: known[0] for key, known in CATALOG["looks"].items()}
    assert bar.data["settings"]["look"] == first
    bar.settings({"look": {"hair": "bun", "skin": 5, "beard": "<svg>", "andet": "x"}})
    assert bar.data["settings"]["look"] == {**first, "hair": "bun"}
    bar.settings({"low": 10})
    assert bar.data["settings"]["look"]["hair"] == "bun"
    for bad in ("x", None, ["hair"], {"hair": ["bun"]}):
        assert Bar(CATALOG, {"settings": {"look": bad}}).data["settings"]["look"] == first
    assert Bar(CATALOG, {"settings": {"language": "xx"}}).data["settings"]["look"] == first


def test_settings_for_decorations_and_phones():
    bar = Bar(CATALOG, {})
    days = [
        {"day": "05-24", "name": "Anna"},
        {"day": "13-01"},
        {"day": "2-3"},
        "x",
        {"day": "02-29"},
    ]
    phones = ["mobile_app_min", "notify", "mobile_app_x; rm", 5]
    bar.settings({"season": "halloween", "days": days, "phones": phones})
    settings = bar.data["settings"]
    assert settings["season"] == "halloween" and settings["phones"] == ["mobile_app_min"]
    assert [d["day"] for d in settings["days"]] == ["05-24", "02-29"]
    bar.settings({"season": "findes ikke"})
    assert bar.data["settings"]["season"] == "auto"


def test_offers_find_the_bottle_in_a_mixed_leaflet():
    def row(name, text, store, price, link="https://x"):
        return dict(name=name, text=text, store=store, price=price, link=link, until="2026-12-31")

    rows = [
        row("Baileys, Gordons gin eller Bacardi rom", "50-70 cl. 16-40%", "REMA 1000", 79),
        row("Spiritusmarked", "70 cl. Captain Morgan, Gordons gin eller tequila", "Netto", 85),
        row("Tanqueray Gin", "70 cl.", "Netto", 99, link="javascript:alert(1)"),
        row("Whitley Neill Ginger Gin", "70 cl.", "Bilka", 60),
        row("No. 1", "Perfekt til gin. " * 40, "Grænsen", 1),
        {"name": "uden pris", "store": "x"},
        "x",
    ]
    found = match_offers(CATALOG, ["gin", "ginger", "dark_rum", "campari"], rows)
    assert [(o["store"], o["price"]) for o in found["gin"]] == [
        ("Bilka", 60),
        ("REMA 1000", 79),
        ("Netto", 85),
    ]
    assert found["gin"][1]["name"] == "Gordons gin" and found["gin"][1]["size"] == "50-70 cl"
    assert found["dark_rum"][0]["store"] == "Netto"
    assert set(found) == {"gin", "dark_rum"}
    assert all(o["link"] in ("", "https://x") for rows in found.values() for o in rows)


def test_drinks_til_en_fest() -> None:
    bar = Bar(CATALOG, {"items": []})
    names = lambda rows: [(r["id"], n) for r, n in rows]  # noqa: E731
    drinks = bar.party_drinks(6, 2, 2, [], [])
    assert names(drinks) == [("gin_tonic", 4), ("mojito", 4), ("virgin_mojito", 8)]
    assert all("zero" in r["tags"] for r, _ in bar.party_drinks(0, 3, 2, [], []))
    assert bar.party_drinks(0, 0, 2, [], []) == []
    # Det fravalgte (fx på grund af en allergi) kommer ikke med
    without = bar.party_drinks(6, 2, 2, [], ["gin_tonic", "virgin_mojito"])
    assert names(without) == [("mojito", 6), ("home_lemonade", 10)]


def test_det_bedste_paa_hylden_kommer_foerst_til_festen() -> None:
    bar = Bar(CATALOG, {"items": []})
    ready = [bar.recipe(k) for k in ("negroni", "americano", "espresso_tonic", "shirley_temple")]
    bar.rate("negroni", {"stars": 5})
    drinks = bar.party_drinks(3, 0, 1, ready, [])
    # Kaffedrinken bliver ikke den uden alkohol, for den kan børnene ikke få
    assert [r["id"] for r, _ in drinks] == ["negroni", "americano", "shirley_temple"]


def test_festen_roerer_ikke_hylden() -> None:
    items = [{"id": "g", "name": "Gin", "kind": "gin", "size": 70, "left": 20}]
    bar = Bar(CATALOG, {"items": items})
    plan = bar.party([(bar.recipe("gin_tonic"), 10)])
    assert dict(plan["buy"]) == {"gin": 1, "tonic": 2, "lime": 3} and plan["ice"] == 2
    assert bar.data["items"][0]["left"] == 20


def test_undo_gives_the_old_bottle_its_date_back():
    rows = [bottle("gin", 4, opened="2026-12-01"), bottle("vodka", 72, opened="2026-12-01")]
    bar = Bar(CATALOG, {"items": rows})
    used = [{"id": "gin", "amt": 4}, {"id": "vodka", "amt": 6}]
    bar.made("gin_tonic", 1, used, "2026-12-28T20:00:00")
    gin, vodka = bar.data["items"]
    assert "opened" not in gin and vodka["opened"] == "2026-12-28"
    bar = Bar(CATALOG, bar.data)  # datoen overlever også en genstart
    bar.undo()
    assert [i["opened"] for i in bar.data["items"]] == ["2026-12-01", "2026-12-01"]
    # Det samme gælder en flaske, MenuMate har brugt af
    log = bar.use_bottle("gin", None, "2026-12-28T20:00:00")["log"]
    bar.undo(log)
    assert bar.data["items"][0]["opened"] == "2026-12-01"


def test_the_last_drop_can_be_used():
    bar = Bar(CATALOG, {"items": [bottle("gin", 0.05)]})
    assert bar.use_bottle("gin", None, "2026-12-28T20:00:00")["left"] == 0


def test_an_order_for_a_deleted_drink_can_still_be_served():
    bar = Bar(CATALOG, {"people": [{"id": "anna", "name": "Anna"}]})
    wish = bar.wish({"who": "Anna", "text": "Husets", "recipe": "own-gone", "order": True})
    assert bar.serve([wish["id"]]) == [wish["id"]]
    assert bar.data["people"][0]["had"] == {}


def test_half_a_lime_counts_as_a_whole_one():
    lime = {"name": "lime", "unit": "stk"}
    taken = [menumate_change(lime, n) for n in (0.1, 0.5, 1.5, 2.5)]
    assert [t and t["change"] for t in taken] == [None, -1, -2, -3]


def test_a_wish_follows_its_drink_from_a_backup():
    def own(name):
        return {"id": "own-1", "name": name, "ing": [["gin", 4]]}

    bar = Bar(CATALOG, {"recipes": [own("Min")]})
    wish = {"text": "Din", "recipe": "own-1"}
    bar.add_missing({"items": [], "recipes": [own("Din")], "wishes": [wish]})
    assert bar.recipe(bar.data["wishes"][0]["recipe"])["name"] == "Din"


def test_use_bottle_takes_the_open_one():
    rows = [
        {**bottle("gin", 70, size=70), "id": "a", "name": "Gin"},
        {**bottle("gin", 20, size=70), "id": "b", "name": "Gin"},
    ]
    bar = Bar(CATALOG, {"items": rows})
    assert bar.use_bottle("gin", None, "nu")["id"] == "b"
    assert bar.use_bottle("gin", 5, "nu")["id"] == "a"
