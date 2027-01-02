"""Skønnet over reklamationsret og garanti."""

import pytest

from custom_components.fixmate.cover import CLAIMS, DOMAINS, PRIVATE, SHOPS, estimate


@pytest.mark.parametrize(
    ("shop", "country", "months"),
    [
        ("Elgiganten A/S, Aarhus", "DK", 24),
        ("jem & fix", "DK", 24),
        ("www.amazon.se/ordre", "SE", 36),
        ("Komplett.dk", "DK", 24),
        ("Komplett.no", "NO", 60),
        ("coolblue", "NL", 24),
        ("Currys", "GB", 72),
        ("AliExpress", "CN", None),
        ("DBA", PRIVATE, None),
        ("Den lille butik", "DK", 24),
        ("", "DK", 24),
        ("Superpowerful", "DK", 24),
    ],
)
def test_butikker(shop, country, months) -> None:
    guess = estimate(shop, "", "", "other", "DK")
    assert (guess["country"], guess["claims"]) == (country, months)


def test_eget_valg_og_hjemland() -> None:
    assert estimate("Elgiganten", "SE", "", "", "DK")["claims"] == 36
    assert estimate("Elgiganten", "nej", "", "", "DK")["country"] == "DK"
    assert estimate("IKEA", "", "", "", "SE")["claims"] == 36
    assert estimate("Ukendt", "", "", "", "SE")["how"] == "guess"
    assert estimate("", "", "", "", "ZZ")["country"] == "DK"
    assert estimate("x", PRIVATE, "", "", "DK")["why"] == "private"


def test_faste_garantier() -> None:
    assert estimate("Bauhaus", "", "", "tool", "DK")["warranty"] == 60
    assert estimate("Bauhaus", "", "", "bathroom", "DK")["warranty"] is None
    assert estimate("Bauhaus", "DE", "", "tool", "DK")["warranty"] is None
    assert estimate("Lidl", "", "Parkside", "", "DK")["warranty"] == 36
    assert estimate("Biltema", "", "", "", "DK")["gives"] == "biltema"


def test_tabellerne_haenger_sammen() -> None:
    assert set(SHOPS) - {"", PRIVATE} <= set(CLAIMS)
    assert set(DOMAINS.values()) - {""} <= set(CLAIMS)
    names = [n.strip() for row in SHOPS.values() for n in row.split(",")]
    assert all(names) and len(names) == len(set(names))
