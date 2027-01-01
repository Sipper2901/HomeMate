"""Slå en stregkode op. Kun tallene i koden sendes ud af huset.

Først i den indbyggede database, som ikke bruger nettet. Så i den åbne Open Food Facts og dens
søstre med andre varer. Kender de den ikke, spørges
UPCitemdb, som har mange amerikanske og internationale flasker og er gratis i små mængder.
"""

from __future__ import annotations

import asyncio
import logging
import re
from html import unescape
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import library
from .bar import BarError, clean_code, guess

URL = "https://world.openfoodfacts.org/api/v2/product/{code}.json"
OTHER = "https://api.upcitemdb.com/prod/trial/lookup"
FIELDS = (
    "product_name,product_name_da,product_name_en,generic_name,brands,quantity,"
    "categories_tags,nutriments"
)
HEADERS = {"User-Agent": "BarMate (Home Assistant integration)"}
TIMEOUT = aiohttp.ClientTimeout(total=12)
PAUSE = 1.5  # sekunder, før der spørges igen. Databasen er tit kort overbelastet
_LOGGER = logging.getLogger(__name__)
SIZE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(cl|ml|dl|liter|litre|lt|l|fl\.? ?oz)\b", re.IGNORECASE)
PERCENT = re.compile(r"(\d{1,2}(?:[.,]\d)?)\s*(?:%|°|º)")
TO_CL = {"ml": 0.1, "cl": 1, "dl": 10, "l": 100, "liter": 100, "litre": 100, "lt": 100}


# Varens gruppe hos Open Food Facts: hvilke kategorier den kan være, og hvad den ellers er
SPIRITS = ("gin", "vodka", "rum", "whisky", "tequila", "brandy", "snaps", "asia")
LIQUEURS = ("liqueur", "bitter", "shots", "aperitif")
WINES = ("red", "white", "rose", "bubbles", "sweetwine")
SOFT = ("soda", "juice", "syrup", "mix", "dairy", "zero")
FAMILIES: tuple[tuple[tuple[str, ...], tuple[str, ...], str], ...] = (
    (("non-alcoholic-beers", "alcohol-free-beers"), (), "zero_beer"),
    (("non-alcoholic-wines", "alcohol-free-wines"), (), "zero_wine"),
    (("beers",), ("beer",), "beer"),
    (("ciders",), ("rtd",), "cider"),
    (("champagnes",), (), "champagne"),
    (("sparkling-wines",), ("bubbles",), "sparkling"),
    (("rose-wines",), ("rose", "bubbles", "sweetwine"), "rose_wine"),
    (("white-wines",), ("white", "bubbles", "sweetwine", "rose"), "white_wine"),
    (("red-wines",), ("red", "sweetwine", "bubbles"), "red_wine"),
    (("wines",), (*WINES, "aperitif", "asia"), "red_wine"),
    (("syrups", "flavoured-syrups"), ("syrup", "mix"), "syrup"),
    (("iced-teas",), ("soda",), "iced_tea"),
    (("energy-drinks",), ("soda",), "energy"),
    (("fruit-juices", "fruit-nectars", "juices-and-nectars"), ("juice", "zero"), "juice"),
    (("sodas", "carbonated-drinks", "soft-drinks", "lemonades", "waters"), SOFT, "soft_drink"),
)
STRONG = ("alcoholic-beverages", "hard-liquors", "liqueurs", "spirits", "cocktails")


def family(groups: list[str]) -> tuple[tuple[str, ...], str]:
    """De kategorier, varen kan høre til i, og det den er, når navnet ikke siger mere."""
    names = {str(g).split(":")[-1] for g in groups}
    for keys, allowed, other in FAMILIES:
        if names.intersection(keys):
            if keys[0] in ("fruit-juices", "sodas", "syrups") and names.intersection(STRONG):
                break  # en færdig drink med juice er ikke juice
            return allowed, other
    if "hard-liquors" in names or "liqueurs" in names:
        return (*SPIRITS, *LIQUEURS, "rtd", "mix"), ""
    if "beverages" in names and not names.intersection(STRONG):
        return (*SOFT, "beer") if "non-alcoholic-beverages" not in names else SOFT, "soft_drink"
    return (), ""


def strength(info: dict[str, Any], category: str, abv: float) -> bool:
    """Er styrken mulig? Folk skriver tit proof, gram eller en decimal forkert."""
    if not info.get("abv"):
        return False
    if category in SPIRITS or info["abv"] >= 35:
        return 14 <= abv <= (96 if info["abv"] > 55 else 78)
    if category in LIQUEURS:
        return 5 <= abv <= 60
    return 0 < abv <= (24 if category in WINES else 20)


def parse(catalog: dict[str, Any], product: Any) -> dict[str, Any] | None:
    """Gør varen til en flaske. None, når der ikke er et navn at bruge."""
    if not isinstance(product, dict):
        return None

    def text(key: str) -> str:
        value = product.get(key)
        return re.sub(r"\s+", " ", unescape(value)).strip() if isinstance(value, str) else ""

    name = (
        text("product_name_da")
        or text("product_name")
        or text("product_name_en")
        or text("generic_name")
    )
    brand = text("brands").split(",")[0].strip()
    # "COCA-COLA SERVICES SA/NV" skal ikke stå foran "Coca-Cola Original"
    if brand and brand.lower().split()[0] not in name.lower():
        name = f"{brand} {name}".strip()
    if not name:
        return None
    name = name[:80].strip()
    # Navnet siger mest. Ellers bruges varegruppen, den mest præcise først ("en:gins" er gin)
    kind = guess(catalog, name)
    groups = product.get("categories_tags")
    groups = groups if isinstance(groups, list) else []
    kind = kind or guess(catalog, text("generic_name")) or guess(catalog, text("brands"))
    for group in reversed(groups):
        words = str(group).split(":")[-1].replace("-", " ")
        if kind and catalog["kinds"][kind]["g"] != "fresh":
            break
        if words.startswith("non alcoholic"):
            continue  # vand og sodavand, ikke alkoholfri spiritus
        # "Pulco Citron" i gruppen "syrups" er en flaske og ikke en citron
        found = guess(catalog, words) or guess(catalog, words.removesuffix("s"))
        if kind is None or (found and catalog["kinds"][found]["g"] != "fresh"):
            kind = found
    # Gruppen sætter rammen, så "Fanta Peach" ikke bliver til ferskenlikør
    allowed, usual = family(groups)
    if (kind is None and usual) or (allowed and catalog["kinds"][kind]["c"] not in allowed):
        words = [str(g).split(":")[-1].replace("-", " ") for g in reversed(groups)]
        words = [w for w in words if not w.startswith(("non alcoholic", "alcohol free"))]
        fits = (guess(catalog, w) or guess(catalog, w.removesuffix("s")) for w in words)
        kind = next((k for k in fits if k and catalog["kinds"][k]["c"] in allowed), usual or kind)
    elif usual in ("zero_beer", "zero_wine", "champagne") and kind != "ginger_beer":
        kind = usual
    kind = kind or "other"
    info = catalog["kinds"][kind]
    size = float(info["size"])
    if info["u"] == "cl" and (found := SIZE.findall(text("quantity"))):
        amount, unit = found[-1]  # "6 x 33 cl"
        cl = round(float(amount.replace(",", ".")) * TO_CL.get(unit.lower(), 2.957), 2)
        size = cl if 1 <= cl <= 1000 else size
    out = {"name": name, "kind": kind, "size": size, "left": size}
    facts = product.get("nutriments")
    abv = facts.get("alcohol") if isinstance(facts, dict) else None
    if said := PERCENT.search(name):  # styrken i navnet passer oftere end den i skemaet
        abv = float(said[1].replace(",", "."))
    good = isinstance(abv, int | float) and not isinstance(abv, bool)
    if good and strength(info, info["c"], abv):
        out["abv"] = round(float(abv), 1)
    return out


def parse_other(catalog: dict[str, Any], data: Any) -> dict[str, Any] | None:
    """Svaret fra UPCitemdb: {"items": [{"title", "brand", "size", "category"}]}."""
    rows = data.get("items") if isinstance(data, dict) else None
    row = rows[0] if isinstance(rows, list) and rows else None
    if not isinstance(row, dict):
        return None
    title = row.get("title") if isinstance(row.get("title"), str) else ""
    size = row.get("size") if isinstance(row.get("size"), str) else ""
    return parse(
        catalog,
        {
            "product_name": re.sub(r"[\s,-]+$", "", SIZE.sub("", title)),
            "brands": row.get("brand"),
            "quantity": size if SIZE.search(size) else title,
            "categories_tags": str(row.get("category") or "").lower().split(" > "),
        },
    )


async def _get(hass: HomeAssistant, url: str, params: dict[str, str]) -> Any:
    """Svaret som JSON. None, når koden ikke findes dér."""
    async with async_get_clientsession(hass).get(
        url, params=params, headers=HEADERS, timeout=TIMEOUT
    ) as response:
        if response.status == 404:
            return None
        response.raise_for_status()
        return await response.json(content_type=None)


async def lookup(hass: HomeAssistant, catalog: dict[str, Any], code: Any) -> dict[str, Any] | None:
    """Varen bag koden. None, når ingen kender den."""
    code = clean_code(code)
    if known := await hass.async_add_executor_job(library.find, catalog, code):
        return known
    failed: Exception | None = None
    for again in (True, False):
        try:
            ask = {"fields": FIELDS, "product_type": "all"}
            data = await _get(hass, URL.format(code=code), ask)
        except (TimeoutError, aiohttp.ClientError, ValueError) as err:
            failed = err
            if again:
                await asyncio.sleep(PAUSE)
            continue
        failed = None
        if isinstance(data, dict) and data.get("status"):
            if item := parse(catalog, data.get("product")):
                return {**item, "code": code}
        break
    try:
        if item := parse_other(catalog, await _get(hass, OTHER, {"upc": code})):
            return {**item, "code": code}
    except (TimeoutError, aiohttp.ClientError, ValueError) as err:
        # Den er kun en ekstra chance, og den har et loft over, hvor meget man må spørge
        _LOGGER.debug("Reserven svarede ikke: %s", type(err).__name__)
    if failed:
        raise BarError("lookup") from failed
    return None
