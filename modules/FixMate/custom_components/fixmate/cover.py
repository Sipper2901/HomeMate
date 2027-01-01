"""Skøn over reklamationsret og garanti ud fra butik, land og mærke.

Reklamationsretten er loven i det land, der er handlet i. En garanti er noget ekstra, butikken eller
producenten selv giver. Skønnet på garantien er derfor tomt, når butikken ikke har en fast.

Kilder: Forbrugerrådet Tænk, ECC-Net (de europæiske forbrugercentre) og butikkernes egne sider,
december 2026. Regler kan ændre sig, så skærmen kalder det altid et skøn."""

from __future__ import annotations

import re
from typing import Any

# land -> (måneder, hvorfor). None = der er ingen fast frist, man kan regne med.
# "law": fast frist. "life": 5 år for det, der skal holde længe, ellers 2. "expect": afhænger af,
# hvor længe varen bør holde. "court": så længe kan sagen føres. "outside": uden for Europa.
CLAIMS: dict[str, tuple[int | None, str]] = {
    **dict.fromkeys(
        ("DK", "DE", "AT", "BE", "BG", "HR", "CY", "CZ", "EE", "FR", "GR", "HU", "IT", "LV", "LT",
         "LU", "MT", "PL", "RO", "SK", "SI", "CH"),
        (24, "law"),
    ),
    **dict.fromkeys(("SE", "ES", "PT"), (36, "law")),
    **dict.fromkeys(("NO", "IS"), (60, "life")),
    **dict.fromkeys(("NL", "FI"), (24, "expect")),
    **dict.fromkeys(("GB", "IE"), (72, "court")),
    **dict.fromkeys(("US", "CN", "HK", "JP", "KR", "CA", "AU", "XX"), (None, "outside")),
}  # fmt: skip
PRIVATE = "PRIVATE"

# land -> butikker. "" er kæder, der findes i mange lande: der gælder det land, man bor i.
SHOPS: dict[str, str] = {
    "DK": """elgiganten, power, proshop, komplett dk, coolshop, computersalg, av-cables, avxperten,
        føniks computer, fcomputer, shg, happii, expert dk, punkt1, punkt 1, el-salg, elsalg,
        skousen, whiteaway, tretti dk, hifi klubben, hi-fi klubben, l'easy, bilka, føtex, netto,
        salling, magasin, coop, superbrugsen, kvickly, brugsen, irma, 365discount, rema 1000,
        rema1000, meny, spar, min købmand, dagli'brugsen, matas, normal, tiger, flying tiger,
        imerco, kop & kande, kop og kande, inspiration, h. skjalm p, bahne, illums bolighus,
        jysk, ilva, idemøbler, ide møbler, bolia, my home, møblér, daells bolighus, sinnerup,
        silvan, stark, xl-byg, xl byg, bygma, 10-4, davidsen, jem & fix, jem og fix, jemogfix,
        harald nyborg, thansen, t. hansen, lavprisvvs, lavpris vvs, billigvvs, vvs-eksperten,
        vvs eksperten, bygxtra, lampeguru, lampemesteren, fri bikeshop, fribikeshop,
        cykelexperten, cykelgear, sport 24, sportmaster, intersport dk, eventyrsport, spejder
        sport, friluftsland, br, legekæden, legebyen, bog & ide, bog og ide, arnold busck, saxo,
        telia dk, telenor dk, yousee, tdc, 3 dk, oister, cbb, greentel, humac, eplehuset dk,
        lomax, stof & stil, stof og stil, plantorama, bilka to go, wupti, kitchenone, kitchn,
        homeshop, luksusbaby, babysam, ønskebørn, apopro, webapoteket, louis nielsen, synoptik,
        3deksperten, 3d eksperten, zaptec dk, clever, ok a.m.b.a, norlys""",
    "SE": """clas ohlson, netonnet, webhallen, inet, cdon, jula, biltema se, kjell, kjell & company,
        byggmax, dustin, mio, stadium, elon, tretti, åhléns, ahlens, k-rauta se, rusta se,
        bokus, adlibris, hornbach se, xxl se""",
    "NO": """komplett, komplett.no, elkjøp, elkjop, power.no, jernia, obs bygg, maxbo, byggmakker,
        europris, xxl, finn.no, multicom, megaflis, clas ohlson no, biltema no,
        elektroimportøren""",
    "FI": "verkkokauppa, gigantti, tokmanni, k-rauta, motonet, stockmann, jimms",
    "DE": """saturn, mediamarkt, media markt, otto, notebooksbilliger, alternate, cyberport, conrad,
        reichelt, mindfactory, caseking, computeruniverse, galaxus de, obi, hornbach, toom,
        hagebau, thomann, bergfreunde, fahrrad.de, bike24, bike-discount, rose bikes, canyon,
        zalando, about you, expondo, manomano de, kaufland, real.de, tchibo, müller, dm
        drogerie, rossmann, voelkner, fleggaard, calle, poetzsch, bordershop, 3djake,
        filamentworld, extrudr, geekbuying de""",
    "NL": "coolblue, bol.com, bol, mediamarkt nl, wehkamp, gamma nl, praxis, blokker, hema, action",
    "BE": "vanden borre, krefel, krëfel, fnac be, brico",
    "FR": """fnac, darty, cdiscount, boulanger, ldlc, leroy merlin, castorama, carrefour, auchan, la
        redoute, rue du commerce, manomano""",
    "ES": "pccomponentes, el corte ingles, el corte inglés, worten es, leroy merlin es",
    "PT": "worten, radio popular, fnac pt",
    "IT": "unieuro, euronics it, eprice, bricoman, mediaworld",
    "PL": "x-kom, morele, allegro, media expert, rtv euro agd, komputronik",
    "CZ": "alza, prusa, prusa research, prusa3d, datart, czc, mall.cz",
    "AT": "e-tec, geizhals at, hofer, xxxlutz",
    "CH": "digitec, galaxus, brack, interdiscount, microspot, fust",
    "GB": """currys, argos, john lewis, screwfix, toolstation, b&q, halfords, scan computers,
        overclockers, ebuyer, box.co.uk, wiggle, chain reaction, very.co.uk, ao.com, richer
        sounds, pimoroni, the pi hut""",
    "IE": "harvey norman ie, did electrical, currys ie, power city",
    "IS": "elko, tölvutek, tolvutek",
    "US": """best buy, walmart, target, home depot, lowe's, lowes, newegg, b&h, bhphotovideo,
        costco, micro center, adafruit, sparkfun""",
    "CN": """aliexpress, ali express, alibaba, temu, shein, banggood, gearbest, geekbuying, wish,
        dhgate, tomtop, joom, taobao, lightinthebox""",
    PRIVATE: """dba, den blå avis, gul og gratis, guloggratis, facebook marketplace, marketplace,
        vinted, blocket, reshopper, trendsales, privat, loppemarked, genbrug""",
    "": """ikea, lidl, aldi, bauhaus, biltema, amazon, apple, google, samsung, h&m, søstrene grene,
        decathlon, lego, dell, hp, lenovo, microsoft, sony, bose, sonos, philips, dyson, miele,
        bosch, siemens, tesla, ubiquiti, ui store, ring, aqara, shelly, bambu lab, creality,
        anycubic, elegoo, costway, vidaxl, trekantens, gamestop, rusta, xiaomi, dji,
        garmin, logitech""",
}  # fmt: skip

DOMAINS = {
    "dk": "DK", "se": "SE", "no": "NO", "fi": "FI", "de": "DE", "nl": "NL", "be": "BE", "fr": "FR",
    "es": "ES", "pt": "PT", "it": "IT", "pl": "PL", "cz": "CZ", "at": "AT", "ch": "CH", "uk": "GB",
    "ie": "IE", "is": "IS", "ee": "EE", "lv": "LV", "lt": "LT", "hu": "HU", "gr": "GR", "ro": "RO",
    "sk": "SK", "si": "SI", "hr": "HR", "bg": "BG", "lu": "LU", "cn": "CN", "us": "US", "eu": "",
}  # fmt: skip


def _words(text: str) -> str:
    """ " jem fix ": små bogstaver og kun ord, så "Jem & Fix A/S" stadig findes."""
    return f" {' '.join(re.findall(r'[^\W_]+', text.casefold()))} "


_KNOWN: list[tuple[str, str]] = sorted(
    ((_words(name), land) for land, names in SHOPS.items() for name in names.split(",")),
    key=lambda row: -len(row[0]),
)
MOTOR = ("tool", "garden")  # det, Bauhaus' garanti på el-værktøj og havemaskiner gælder


def shop_country(shop: str, home: str) -> tuple[str, str]:
    """(land, hvordan vi ved det): "domain", "shop", "home" eller "guess"."""
    domain = re.search(r"\.([a-z]{2})(?:$|[/\s])", shop.casefold().strip())
    if domain and DOMAINS.get(domain[1]):
        return DOMAINS[domain[1]], "domain"
    text = _words(shop)
    found = next(((name, land) for name, land in _KNOWN if name in text), None)
    if found:
        return (found[1], "shop") if found[1] else (home, "home")
    return home, "guess" if shop.strip() else "home"


def estimate(shop: str, country: str, brand: str, kind: str, home: str) -> dict[str, Any]:
    """Skøn i måneder med en grund, som skærmen kan forklare."""
    home = home if home in CLAIMS else "DK"
    if country and (country in CLAIMS or country == PRIVATE):
        land, how = country, "chosen"
    else:
        land, how = shop_country(shop, home)
    claims, why = (None, "private") if land == PRIVATE else CLAIMS.get(land, (None, "outside"))
    name, made = _words(shop), _words(brand)
    warranty, gives = None, ""
    if " bauhaus " in name and kind in MOTOR and land in ("DK", "SE"):
        warranty, gives = 60, "bauhaus"
    elif " lidl " in name and (" parkside " in made or " silvercrest " in made):
        warranty, gives = 36, "lidl"
    elif " biltema " in name:
        gives = "biltema"  # 3-10 år på varer med et mærke, så det må man selv vælge
    return {
        "country": land, "how": how, "claims": claims, "why": why, "warranty": warranty,
        "gives": gives,
    }  # fmt: skip
