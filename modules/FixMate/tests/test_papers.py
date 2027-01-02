"""Abonnementer, der skal siges op i tide, og gavekort, der skal bruges."""

import json
from datetime import date, timedelta

import pytest
from pytest_homeassistant_custom_component.common import async_mock_service
from test_integration import ask, entry  # noqa: F401

from custom_components.fixmate.book import Book, BookError

TODAY = date(2026, 12, 28)


def test_opsigelse() -> None:
    book = Book()
    raw = {"name": "Mobil", "price": "199,50", "until": "2027-01-31", "notice": 30}
    key = book.save_contract(raw)  # skal siges op senest den 1. januar
    assert book.deciding(TODAY) == [key] and book.deciding(date(2026, 12, 17)) == []
    assert book.deciding(date(2027, 1, 1)) == [key] and book.deciding(date(2027, 1, 2)) == []
    assert book.paper_news(TODAY) == ([key], []) and book.paper_news(TODAY) == ([], [])
    book.save_contract({**raw, "id": key, "price": 210})  # kun prisen er ny
    assert book.paper_news(TODAY) == ([], [])
    book.keep(key)
    assert book.deciding(TODAY) == [] and not book.roll(date(2028, 1, 1))
    book.save_contract({"name": "Avis", "price": 1200, "per": "year"})
    assert book.monthly() == 310
    for bad, code in (
        ({"name": ""}, "name"), ({"name": "x", "renew": "year"}, "until"),
        ({"name": "x", "phone": "ring"}, "phone"), ({"name": "x", "price": -1}, "number"),
        ({"name": "x", "renew": "quarter", "until": "2027-01-01", "notice": 90}, "notice"),
    ):  # fmt: skip
        with pytest.raises(BookError, match=code):
            book.save_contract(bad)
    book.remove_contract(key)
    for call in (book.keep, book.remove_contract, book.remove_card, book.contract):
        for gone in (key, None, []):
            with pytest.raises(BookError, match="gone"):
                call(gone)


def test_det_fornyer_sig_selv() -> None:
    book = Book()
    raw = {"name": "Fitness", "until": "2026-08-31", "renew": "quarter", "notice": 14}
    key = book.save_contract(raw)
    book.keep(key)
    assert book.roll(TODAY) and book.contracts[key]["until"] == "2027-02-28"
    assert book.contracts[key]["kept"] == "2026-08-31"  # der bliver spurgt igen
    assert book.roll(date(2027, 3, 1)) and book.contracts[key]["until"] == "2027-05-31"
    assert not book.roll(date(2027, 5, 31))
    assert Book.restore(json.loads(json.dumps(book.dump())), "DK", TODAY).dump() == book.dump()


def test_gavekort() -> None:
    book = Book()
    key = book.save_card({"name": "Imerco", "left": 500, "until": "2027-01-20", "code": "A-1"})
    assert book.paper_news(TODAY) == ([], [key]) and book.paper_news(TODAY) == ([], [])
    late = date(2027, 1, 13)
    assert book.paper_news(late) == ([], [key]) and book.paper_news(late) == ([], [])
    book.spend(key, "120,50")
    assert book.cards[key]["left"] == 379.5 and book.cards[key]["amount"] == 500
    with pytest.raises(BookError, match="left"):
        book.spend(key, 400)
    book.save_card({**book.cards[key], "id": key, "until": "2027-02-20"})
    assert book.cards[key]["told"] is None and book.cards[key]["amount"] == 500
    assert Book.restore(json.loads(json.dumps(book.dump())), "DK", TODAY).dump() == book.dump()
    book.spend(key, "")
    assert book.expiring(date(2027, 2, 19)) == []
    # Uden et beløb kan det kun være brugt eller ikke
    key = book.save_card({"name": "Massage"})
    with pytest.raises(BookError, match="left"):
        book.spend(key, 10)
    book.spend(key, None)
    assert [c["name"] for c in book.public(TODAY)["cards"]] == ["Imerco", "Massage"]
    other = Book()
    other.add_missing(book)
    assert other.cards == book.cards and "cards" not in Book({}).dump()["settings"]


async def test_beskeder_og_overblik(hass, entry, hass_ws_client) -> None:  # noqa: F811
    mate, client = entry.runtime_data, await hass_ws_client(hass)
    hass.config.language = "da"
    sent = async_mock_service(hass, "notify", "mobile_app_min")
    mate.book.set_settings({"phones": ["mobile_app_min"]})
    soon = (mate.today + timedelta(days=5)).isoformat()
    raw = {"name": "Mobil", "until": soon, "notice": 2, "renew": "year", "phone": "12 34 56 78"}
    key = (await ask(client, "contract", {"contract": raw}))["result"]["id"]
    row = {"name": "Imerco", "left": 250, "until": soon, "code": "hemmelig"}
    card = (await ask(client, "card", {"card": row}))["result"]["id"]
    assert [r["icon"] for r in mate.for_today()] == ["📑", "🎁"]
    assert {"📑", "🎁"} <= {r["icon"] for r in mate.week()}
    assert "hemmelig" not in json.dumps([mate.find(), mate.for_today(), mate.week()])
    await mate.remind()
    await hass.async_block_till_done()
    texts = {s.data["title"]: s.data for s in sent}
    assert "250" in texts["Husk gavekortet til Imerco"]["message"]
    keep, call = texts["Vil I beholde Mobil?"]["data"]["actions"]
    assert call["uri"] == "tel:12345678" and "fornyet" in texts["Vil I beholde Mobil?"]["message"]
    data = {"entity_id": "calendar.fixmate_plan", "duration": {"days": 9}}
    if hass.states.get("calendar.fixmate_plan"):
        found = await hass.services.async_call(
            "calendar", "get_events", data, blocking=True, return_response=True
        )
        assert len(found["calendar.fixmate_plan"]["events"]) == 2
    hass.bus.async_fire("mobile_app_notification_action", {"action": keep["action"]})
    await hass.async_block_till_done()
    assert mate.book.contracts[key]["kept"] == soon
    assert sent[-1].data["message"].startswith("clear")
    answer = await ask(client, "spend", {"id": card, "cost": "50"})
    assert mate.book.cards[card]["left"] == 200
    assert await mate.undo(answer["result"]["undo"]) and mate.book.cards[card]["left"] == 250
    answer = await ask(client, "remove_contract", {"id": key})
    assert await mate.undo(answer["result"]["undo"]) and key in mate.book.contracts
    assert (await ask(client, "keep", {"id": "x"}))["error"]["code"] == "gone"
    # En dag, der er gået, er fornyet med det samme
    old = {**raw, "until": (mate.today - timedelta(days=3)).isoformat()}
    key = (await ask(client, "contract", {"contract": old}))["result"]["id"]
    assert mate.book.contracts[key]["until"] > mate.today.isoformat()
