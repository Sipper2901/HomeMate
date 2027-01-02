"""Mærker på tingene, spørg manualen, garantien, kom i gang, scanneren og stemmen."""

from datetime import date
from unittest.mock import patch

import pytest
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_mock_service
from test_integration import PNG, ask, entry  # noqa: F401

from custom_components.fixmate.book import Book, BookError

TODAY = date(2026, 12, 28)
PDF = b"%PDF-1.7 manual"


def test_garantien_betalte() -> None:
    book = Book()
    key = book.save_task({"name": "Reparér", "next": "2026-12-28"}, TODAY)
    book.done(key, TODAY, saved="1.200,5".replace(".", ""))
    assert book.saved("2026-12") == book.saved("2026") == 1200.5 and not book.saved("2026-11")
    again = Book.restore(book.dump(), "DK", TODAY)
    assert again.saved("2026") == 1200.5
    old = book.dump()  # fra før feltet fandtes
    del old["tasks"][key]["history"][0]["saved"]
    assert Book.restore(old, "DK", TODAY).saved("2026") == 0


def test_stemmen_finder_opgaven() -> None:
    book = Book()
    hood = book.save_thing({"name": "Emhætte"})
    fan = book.save_thing({"name": "Ventilation"})
    one = book.save_task({"name": "Skift filter", "thing": hood, "next": "2026-12-01"}, TODAY)
    two = book.save_task({"name": "Skift filtre", "thing": fan, "next": "2027-05-01"}, TODAY)
    assert book.hear("filteret", TODAY) == [one]  # den, der venter, er den, man mener
    assert book.hear("filteret i ventilationen", TODAY) == []
    assert book.hear("ventilation", TODAY) == [two]
    assert book.hear("i", TODAY) == []


async def phone(hass, os_name):
    row = MockConfigEntry(domain="mobile_app", data={"device_name": "Min", "os_name": os_name})
    row.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=row.entry_id, identifiers={("mobile_app", "x")}
    )
    return device.id


@pytest.mark.parametrize("system", ["Android", "iOS"])
async def test_maerket(hass, entry, system) -> None:  # noqa: F811
    mate = entry.runtime_data
    sent = async_mock_service(hass, "notify", "mobile_app_min")
    device = await phone(hass, system)
    key = mate.book.save_thing({"name": "Emhætte"})
    task = mate.book.save_task(
        {"name": "Filter", "thing": key, "next": mate.today.isoformat()}, mate.today
    )

    async def scan(tag):
        hass.bus.async_fire("tag_scanned", {"tag_id": tag, "device_id": device})
        await hass.async_block_till_done()

    await scan("en-anden")
    await scan("fixmate-findesikke")
    assert not sent
    await scan(f"fixmate-{key}")
    url = f"/fixmate?thing={key}"
    if system == "Android":
        assert sent[0].data["message"] == "command_webview"
        assert sent[0].data["data"]["command"] == url
    else:
        assert "Filter" in sent[0].data["message"] and sent[0].data["data"]["url"] == url
        assert sent[0].data["data"]["actions"][1]["action"].endswith(task)
    mate.book.save_thing({**mate.book.things[key], "id": key, "tag": "en-anden"})
    await scan("en-anden")
    assert len(sent) == 2


async def test_spoerg_manualen(hass, entry, hass_ws_client, tmp_path) -> None:  # noqa: F811
    mate, client = entry.runtime_data, await hass_ws_client(hass)
    hass.config.media_dirs = {"local": str(tmp_path)}
    hass.config.language = "da"
    key = mate.book.save_thing({"name": "Opvasker", "brand": "Bosch", "model": "X1"})
    await mate.add_file(key, "Kvittering.png", PNG, "image/png")
    await mate.add_file(key, "Recorder.pdf", PDF, "application/pdf")
    question = {"id": key, "question": "Hvad betyder E24?"}
    assert (await ask(client, "ask", question))["error"]["code"] == "no_ai"
    hass.config.components.add("ai_task")
    mate.book.set_settings({"ai": "ai_task.x"})
    asked = {}

    async def generate(_hass, **data):
        asked.update(data)
        # Kun manualen er lagt frem, og kvitteringen er ikke
        assert [p.read_bytes() for p in tmp_path.iterdir()] == [PDF]
        return type("R", (), {"data": "<think>hm</think>Tøm filteret."})()

    with patch("homeassistant.components.ai_task.async_generate_data", generate):
        found = (await ask(client, "ask", question))["result"]
        assert (await ask(client, "ask", {"id": key, "question": " "}))["error"]["code"]
    slow = patch("homeassistant.components.ai_task.async_generate_data", side_effect=TimeoutError)
    with slow:  # det er AI'en, der ikke svarer, og ikke mediemappen, der mangler
        assert (await ask(client, "ask", question))["error"]["code"] == "ai"
    assert found == {"text": "Tøm filteret.", "files": ["Recorder.pdf"]}
    assert "Bosch X1" in asked["instructions"] and "Danish" in asked["instructions"]
    assert not list(tmp_path.iterdir())


async def test_kom_i_gang_og_scanneren(hass, entry) -> None:  # noqa: F811
    mate = entry.runtime_data
    row = MockConfigEntry(domain="miele")
    row.add_to_hass(hass)
    dr.async_get(hass).async_get_or_create(
        config_entry_id=row.entry_id, identifiers={("m", "1")}, name="Vaskemaskine", model="W1"
    )
    (machine,) = mate.setup()
    await mate.use_setup([machine["id"]])
    (thing,) = mate.book.things.values()
    assert mate.insurance()[0]["name"] == "Vaskemaskine"
    assert thing["kind"] == "washer" and thing["model"] == "W1" and not mate.setup()
    found = await mate.mate_receipt(PNG, "png")
    file_id = found["url"].removeprefix("/fixmate?receipt=")
    assert file_id in mate.book.loose and (mate.folder / file_id).is_file()
    assert await mate.mate_receipt(b"nej", "png") is None


async def test_stemmen(hass, entry) -> None:  # noqa: F811
    mate = entry.runtime_data
    hass.config.language = "da"
    key = mate.book.save_thing({"name": "Vaskemaskine", "bought": mate.today.isoformat()})
    raw = {"name": "Rens filter", "thing": key, "next": mate.today.isoformat()}
    mate.book.save_task(raw, mate.today)
    assert "Rens filter" in await mate.spoken("due", {})
    assert "er lavet" in await mate.spoken("did", {"task": "filteret"})
    assert "intet" in await mate.spoken("due", {})
    assert "reklamere" in await mate.spoken("cover", {"thing": "vaskemaskinen"})
    assert "ikke finde" in await mate.spoken("cover", {"thing": "bilen"})


async def test_saetningerne_kan_hoeres(hass, entry) -> None:  # noqa: F811
    """Assist skal kunne læse alle sætningerne, og en sætning skal give et svar."""
    mate = entry.runtime_data
    assert await async_setup_component(hass, "conversation", {})
    await hass.async_block_till_done()
    mate.speak.stop()
    mate.speak.listen()
    await hass.async_block_till_done()
    data = {"text": "is the washer still under warranty", "language": "en"}
    answer = await hass.services.async_call(
        "conversation", "process", data, blocking=True, return_response=True
    )
    assert "can't find that thing" in answer["response"]["speech"]["plain"]["speech"]


async def test_rettet_mens_der_bliver_sendt(hass, entry) -> None:  # noqa: F811
    mate, sent = entry.runtime_data, []
    ends = {"name": "Ovn", "bought": "2024-12-30", "warranty": 24}
    one, two = mate.book.save_thing(ends), mate.book.save_thing({**ends, "name": "Vask"})

    async def notify(call):
        sent.append(call.data["message"])
        mate.book.things.pop(two, None)
        mate.book.things[one].update(warranty=None, bought=None)

    hass.services.async_register("notify", "mobile_app_a", notify)
    mate.book.set_settings({"phones": ["mobile_app_a"]})
    # Hold begge garantier inden for varslet uanset datoen på testmaskinen.
    with patch.object(type(mate), "today", TODAY):
        await mate.remind()  # må ikke gå i stykker, for så bliver det hele sendt igen
    assert any("Ovn" in x for x in sent) and any("Vask" in x for x in sent)


async def test_en_liste_der_ikke_svarer(hass, entry) -> None:  # noqa: F811
    async def slow(_call):
        raise TimeoutError

    mate = entry.runtime_data
    mate.book.settings["list"] = "todo.sky"
    hass.services.async_register("todo", "add_item", slow)
    hass.services.async_register("todo", "get_items", slow, supports_response="only")
    assert await mate._on_list() == set()
    assert not await mate.shop("Filter", quiet=True)
    with pytest.raises(TimeoutError):
        await mate.shop("Filter")


def test_udlaan() -> None:
    book = Book()
    drill = book.save_thing({"name": "Boremaskine"})
    book.lend(drill, " Ida  Holm ", "2026-12-30", TODAY)
    assert book.things[drill]["lent"]["to"] == "Ida Holm" and book.overdue(TODAY) == []
    late = date(2026, 12, 30)
    assert book.ask_back(late) == [drill] and book.ask_back(late) == []
    assert book.ask_back(date(2027, 1, 6)) == [drill]
    book.lend(drill, "Bo", "2026-12-30", late)  # kun navnet er nyt
    lent = book.things[drill]["lent"]
    assert lent["since"] == "2026-12-28" and lent["told"] == "2027-01-06"
    book.lend(drill, "Bo", "2027-02-01", late)
    assert book.things[drill]["lent"]["told"] is None
    book.save_thing({**book.things[drill], "id": drill, "name": "Bor"})  # rettes tingen, bliver det
    assert book.things[drill]["lent"]["to"] == "Bo"
    assert Book.restore(book.dump(), "DK", TODAY).dump() == book.dump()
    for to, back in (("", None), ("Bo", "2026-12-01"), ("Bo", "i morgen")):
        with pytest.raises(BookError):
            book.lend(drill, to, back, TODAY)
    book.home_again(drill)
    with pytest.raises(BookError):
        book.home_again(drill)
    old = book.dump()
    del old["things"][drill]["lent"], old["crafts"]  # fra før det fandtes
    assert Book(old).things[drill]["lent"] is None


def test_haandvaerkere() -> None:
    book = Book()
    key = book.save_craft({"name": "Bo VVS", "trade": "VVS", "phone": "+45 12 34 56 78"})
    task = book.save_task({"name": "Tjek vand", "next": "2027-01-01", "craft": key}, TODAY)
    assert Book.restore(book.dump(), "DK", TODAY).dump() == book.dump()
    empty = Book()
    empty.add_missing(Book(book.dump()))
    assert empty.crafts == book.crafts and empty.tasks[task]["craft"] == key
    for row in ({"name": "x"}, {"name": "", "phone": "12345678"}, {"name": "x", "phone": "ring"},
                {"name": "x", "phone": "()--"}, {"name": "x", "mail": "a@b?bcc=c@d"}):  # fmt: skip
        with pytest.raises(BookError):
            book.save_craft(row)
    with pytest.raises(BookError):
        book.save_task({"name": "x", "next": "2027-01-01", "craft": "0" * 12}, TODAY)
    book.remove_craft(key)
    assert book.tasks[task]["craft"] == ""


async def test_udlaan_og_opkald_i_beskeder(hass, entry, hass_ws_client) -> None:  # noqa: F811
    mate, client = entry.runtime_data, await hass_ws_client(hass)
    sent = async_mock_service(hass, "notify", "mobile_app_min")
    mate.book.set_settings({"phones": ["mobile_app_min"]})
    today = mate.today.isoformat()
    thing = mate.book.save_thing({"name": "Boremaskine"})
    answer = await ask(client, "lend", {"id": thing, "to": "Ida", "back": today})
    assert answer["success"]
    answer = await ask(client, "craft", {"craft": {"name": "Bo", "phone": "+45 12-34"}})
    craft = answer["result"]["id"]
    mate.book.save_task({"name": "Kig på røret", "next": today, "craft": craft}, mate.today)
    assert [r["icon"] for r in mate.for_today()] == ["🔧", "🤝"]
    assert "🤝" in [r["icon"] for r in mate.week()] and "👷" in [r["icon"] for r in mate.find()]
    assert "Ida" in await mate.spoken("lent", {"thing": "boremaskine"})
    await mate.remind()
    await hass.async_block_till_done()
    call = sent[0].data["data"]["actions"][-1]
    assert call["action"] == "URI" and call["uri"] == "tel:+451234"
    home = sent[1].data["data"]["actions"][0]["action"]
    hass.bus.async_fire("mobile_app_notification_action", {"action": home})
    await hass.async_block_till_done()
    assert mate.book.things[thing]["lent"] is None and sent[-1].data["message"].startswith("clear")
    hass.bus.async_fire("mobile_app_notification_action", {"action": home})  # en gammel besked
    await hass.async_block_till_done()
    answer = await ask(client, "remove_craft", {"id": craft})
    assert await mate.undo(answer["result"]["undo"])
    assert craft in mate.book.crafts and mate.book.tasks[next(iter(mate.book.tasks))]["craft"]
