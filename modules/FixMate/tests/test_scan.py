"""Kvitteringer læst af en AI."""

import json
from datetime import date
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.fixmate import scan
from custom_components.fixmate.book import BookError

DAY = date(2026, 12, 28)
GOOD = {
    "shop": " Elgiganten ",
    "country": "dk",
    "date": "2026-12-24",
    "items": [
        {"name": "Bosch vaskemaskine", "brand": "Bosch", "price": 4999, "warranty_months": 60},
        {"name": ""},
        "pose",
        {"name": "Kabel", "price": "gratis", "warranty_months": True, "model": 7},
    ],
}


def test_svaret_bliver_renset() -> None:
    found = scan.parse(f"<think>{{}}</think>Her: ```json\n{json.dumps(GOOD)}\n```", DAY)
    assert (found["shop"], found["country"], found["bought"]) == ("Elgiganten", "DK", "2026-12-24")
    washer, cable = found["items"]
    assert washer["price"] == 4999 and washer["warranty"] == 60
    assert cable["price"] is None and cable["warranty"] is None and cable["model"] == ""


@pytest.mark.parametrize("answer", ["", "nej", "[]", "{}", None, {"date": "2027-01-01"}])
def test_uden_noget_brugbart(answer) -> None:
    with pytest.raises(BookError, match="read"):
        scan.parse(answer, DAY)


async def test_filen_laegges_og_fjernes_igen(hass, tmp_path) -> None:
    source = tmp_path / "bon"
    source.write_bytes(b"%PDF-1")
    media = tmp_path / "media"
    hass.config.media_dirs = {"local": str(media)}
    with pytest.raises(BookError, match="no_ai"):
        await scan.read(hass, "ai_task.x", source, "application/pdf", DAY)
    hass.config.components.add("ai_task")
    seen = []

    async def generate(hass, **data):
        seen.extend(p.suffix for p in media.iterdir())
        assert data["attachments"][0]["media_content_id"].startswith("media-source://media_source/")
        if len(seen) > 1:
            raise HomeAssistantError
        return SimpleNamespace(data=json.dumps(GOOD))

    with patch("homeassistant.components.ai_task.async_generate_data", generate):
        found = await scan.read(hass, "ai_task.x", source, "application/pdf", DAY)
        assert found["shop"] == "Elgiganten"
        with pytest.raises(BookError, match="ai"):
            await scan.read(hass, "ai_task.x", source, "application/pdf", DAY)
    assert seen == [".pdf", ".pdf"] and not list(media.iterdir())
