"""Hylder, vin, den indbyggede database og fotolæsningen, der kontrolleres."""

import json

import pytest

from custom_components.barmate import barcode, library, scan
from custom_components.barmate.bar import Bar, BarError, from_menumate, load_catalog

CATALOG = load_catalog()
KINDS = CATALOG["kinds"]


def bottle(name="Gin", kind="gin", **more):
    return {"name": name, "kind": kind, "size": 70, "left": 70, **more}


def test_catalog_hangs_together():
    """Hver slags har en kategori, hver kategori en hylde, og alle henvisninger findes."""
    assert len(KINDS) > 200
    for key, kind in KINDS.items():
        assert kind["c"] in CATALOG["cats"], key
        assert all(other in KINDS and other != key for other in kind.get("alt", [])), key
        assert kind["syn"] and kind["da"] and kind["en"], key
    assert {cat["s"] for cat in CATALOG["cats"].values()} == set(CATALOG["shelves"])
    for recipe in CATALOG["recipes"]:
        assert all(row[0] in KINDS or row[0] == "water" for row in recipe["ing"]), recipe["id"]
    for food in CATALOG["food"]:
        assert all(kind in KINDS for kind in food["kinds"])
    for wine in CATALOG["wines"]:
        assert wine["keep"][0] <= wine["keep"][1] and len(wine["food"]) == 2
        assert all(cat in CATALOG["wine"] for cat in wine["c"])


def test_shelves_keep_their_order_and_lose_nothing():
    bar = Bar(CATALOG)
    a, b = bar.save_items([bottle("A"), bottle("B")])
    assert [s["id"] for s in bar.data["shelves"]] == list(CATALOG["shelves"])
    bar.save_shelves(
        [{"id": "own-1", "name": " Gaver ", "items": [b, a, b, "væk", "mm-lime", 7]}, {"id": "x"}]
    )
    first, *rest = bar.data["shelves"]
    assert first == {"id": "own-1", "name": "Gaver", "items": [b, a, "mm-lime"]}
    assert [s["id"] for s in rest] == list(CATALOG["shelves"])  # x har intet navn
    assert Bar(CATALOG, bar.data).data["shelves"] == bar.data["shelves"]
    with pytest.raises(BarError):
        bar.save_shelves("x")
    other = Bar(CATALOG)
    other.save_items([bottle("C", id=a)])
    other.add_missing(bar.data)
    mine = next(s for s in other.data["shelves"] if s["id"] == "own-1")
    names = {i["id"]: i["name"] for i in other.data["items"]}
    assert [names[i] for i in mine["items"]] == ["B", "A"]


def test_the_barcode_remembers_everything():
    bar = Bar(CATALOG)
    code = "5000281005409"
    facts = {"from": "Italien", "year": 2019, "grape": "Nebbiolo", "about": "Rød", "note": "God"}
    row = bottle("Barolo", "red_wine", code=code, price=199, abv=14, stars=4, **facts)
    [key] = bar.save_items([row])
    assert bar.data["items"][0]["stars"] == 4
    bar.remove("items", key)
    known = bar.by_code(code)
    assert {k: known[k] for k in facts} == facts and known["price"] == 199
    assert "stars" not in known
    text = {k: v for k, v in bar.data.items() if k != "codes"}
    bar.restore(text)  # en kopieret tekst uden stregkoder glemmer dem ikke
    assert bar.by_code(code)["name"] == "Barolo"


def test_numbers_must_be_on_the_label():
    """AI'en må ikke finde på en størrelse, en procent eller en årgang."""
    row = {
        **{"text": "TANQUERAY London Dry Gin 43,1% vol 0,7 L", "name": "Tanqueray London Dry Gin"},
        **{"kind": "gin", "size_cl": 70, "abv": 43.1, "year": 1830, "code": "5000281005408"},
    }
    [item] = scan.parse(CATALOG, {"bottles": [row]})
    assert (item["size"], item["abv"]) == (70, 43.1)
    assert "check" not in item and "year" not in item and "code" not in item
    [item] = scan.parse(CATALOG, {"bottles": [{**row, "size_cl": 100, "abv": 40}]})
    assert item["size"] == 70 and "abv" not in item and item["check"] == ["size", "abv"]
    wrong = {**row, "name": "Bombay Sapphire", "kind": "vodka"}
    [item] = scan.parse(CATALOG, {"bottles": [wrong]})
    assert item["kind"] == "gin" and item["check"][:2] == ["name", "kind"]
    wine = {"text": "Barolo 2019", "name": "Barolo", "kind": "red_wine", "year": 2019}
    [item] = scan.parse(CATALOG, {"bottles": [{**wine, "from": "Italien", "grape": "null"}]})
    assert (item["year"], item["from"]) == (2019, "Italien") and "grape" not in item


def small(tmp_path):
    import gzip  # noqa: PLC0415

    file = tmp_path / "x.gz"
    rows = ("5000281005409\tTanqueray London Dry Gin\tgin\t\t43.1", "57099165\tNy\tukendt\t33\t")
    file.write_bytes(gzip.compress("\n".join(rows).encode()))
    return file


def test_library(tmp_path):
    file = small(tmp_path)
    found = library.find(CATALOG, "5000281005409", file)
    assert (found["kind"], found["size"], found["abv"]) == ("gin", 70, 43.1)
    assert library.find(CATALOG, "57099165", file)["kind"] == "other"  # en slags, der er væk
    assert library.find(CATALOG, "4006381333931", file) is None
    assert library.find(CATALOG, "1", tmp_path / "mangler") is None
    assert library.search(CATALOG, "tanq dry", file=file)[0]["name"] == "Tanqueray London Dry Gin"
    assert library.search(CATALOG, "x", file=file) == library.search(CATALOG, "", file=file) == []
    assert library.match(CATALOG, "Dry Gin Tanqueray London", file)["abv"] == 43.1
    assert library.match(CATALOG, "Tanqueray Ten Batch Distilled", file) is None


def test_the_built_in_library():
    """Filen, der følger med, passer til kataloget og har de kendte flasker."""
    kinds = set()
    with library._open(library.FILE) as lines:
        for line in lines:
            code, name, kind, _size, _abv = line.rstrip("\n").split("\t")
            assert code.isdigit() and name
            kinds.add(kind)
    assert kinds <= set(KINDS) and len(kinds) > 120
    names = [i["name"].lower() for i in library.search(CATALOG, "aperol")]
    assert any("aperol" in name for name in names)


@pytest.mark.parametrize(
    ("name", "groups", "kind"),
    [
        ("Fanta Peach", ["en:beverages", "en:sodas"], "orange_soda"),
        ("Nectar de pêche", ["en:beverages", "en:fruit-juices"], "juice"),
        ("Brasserie Bourbon", ["en:alcoholic-beverages", "en:beers"], "beer"),
        ("Mumm Extra Dry", ["en:wines", "en:champagnes"], "champagne"),
        ("Domaine X", ["en:wines", "en:white-wines"], "white_wine"),
        ("Bowmore 12", ["en:alcoholic-beverages", "en:hard-liquors"], "peated_whisky"),
        ("Mango Rum Punch", ["en:alcoholic-beverages", "en:fruit-juices"], "dark_rum"),
        ("Tanqueray", None, "gin"),
    ],
)
def test_the_group_sets_the_frame(name, groups, kind):
    assert barcode.parse(CATALOG, {"product_name": name, "categories_tags": groups})["kind"] == kind


def test_impossible_strength_is_left_out():
    def abv(name, value):
        item = barcode.parse(CATALOG, {"product_name": name, "nutriments": {"alcohol": value}})
        return item.get("abv")

    assert abv("Gordons Gin", 94.3) is None and abv("Gordons Gin 37,5%", 94.3) == 37.5
    assert abv("Tuborg Pilsner", 46) is None and abv("Stroh Rum 80", 80) == 80


def test_the_kitchen_lends_drinks_but_not_food():
    names = ("Cola", "Appelsinjuice", "Rødvin", "Rødvinseddike", "Vingummi vin", "Tuborg øl")
    found = from_menumate(CATALOG, [{"name": name} for name in names])
    assert [i["name"] for i in found] == ["Cola", "Appelsinjuice", "Rødvin", "Tuborg øl"]


def test_front_and_back_are_one_bottle(monkeypatch):
    """Et svar med to poster for den samme flaske samles."""
    front = {"text": "Rioja 2020", "name": "Rioja", "kind": "red_wine", "year": 2020}
    back = {"text": "13,5% 75 cl", "name": "Rioja", "kind": "red_wine", "abv": 13.5, "size_cl": 75}
    found = scan.parse(CATALOG, json.dumps({"bottles": [front, back]}))
    assert len(found) == 1


def test_vroevl_paa_en_hylde() -> None:
    """Noget, der ikke er et id, må ikke vælte hele sikkerhedskopien."""
    bar = Bar(CATALOG)
    shelf = {"id": "top", "name": "Top", "items": [["a"], {"b": 1}, None, "gin"]}
    bar.restore({"items": [], "shelves": [shelf]})
    assert next(s for s in bar.data["shelves"] if s["id"] == "top")["items"] == ["gin"]
