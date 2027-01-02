"""Byg den indbyggede flaskedatabase af Open Food Facts' åbne data.

    python -m tools.make_library en.openfoodfacts.org.products.csv.gz

Filen hentes fra https://openfoodfacts-ds.s3.eu-west-3.amazonaws.com/ og fylder over 1 GB. Det
færdige uddrag er data fra Open Food Facts under Open Database License (se THIRD_PARTY.md).
"""

from __future__ import annotations

import csv
import gzip
import sys
from collections.abc import Iterator
from multiprocessing import Pool
from pathlib import Path

from custom_components.barmate.bar import BarError, clean_code, load_catalog, norm
from custom_components.barmate.barcode import parse
from custom_components.barmate.library import FILE

GROUPS = (
    *("alcoholic-bev", "spirits", "liquors", "liqueur", "wines", "beers", "cider", "whisk"),
    *("vodka", "rums", "gins", "tequila", "cognac", "brand", "aperitif", "champagne", "vermouth"),
    *("cocktail", "syrup", "sodas", "carbonated-drink", "tonic", "colas", "lemonade", "juice"),
    *("nectars", "iced-teas", "energy-drinks", "ginger-beer", "ginger-ale", "soft-drinks"),
    *("cordials", "sparkling-water", "coconut-water"),
)
NOT = ("meal", "sauce", "snack", "dessert", "yogurt", "cheese", "meat", "biscuit", "candies")
NOT = (*NOT, "vinegar", "canned", "breads", "spreads", "chocolates", "ice-creams", "fishes")
NOT = (*NOT, "seeds", "baby", "compote", "seafood", "olives", "pickles", "cereals", "fruits,")
NOT = (*NOT, "supplement", "honeys", "jams", "nuts", "salads", "soups", "powders")
NEAR = ("denmark", "sweden", "norway", "germany", "finland", "united-kingdom", "ireland")
MOST = 200_000


def rows(path: str) -> Iterator[dict[str, str]]:
    csv.field_size_limit(10_000_000)
    with gzip.open(path, "rt", encoding="utf-8", errors="replace", newline="") as file:
        yield from csv.DictReader(file, delimiter="\t", quoting=csv.QUOTE_NONE)


CATALOG = load_catalog()


def one(row: dict[str, str]) -> tuple[str, int, str] | None:
    """Varens kode, vægt og linje. None, når den ikke hører til i en bar."""
    catalog = CATALOG
    groups = row.get("categories_tags") or ""
    if not any(g in groups for g in GROUPS) or any(g in groups for g in NOT):
        return None
    try:
        code = clean_code((row.get("code") or "").strip())
    except BarError:
        return None
    if code.startswith(("2", "02")) and len(code) == 13:
        return None  # butikkens egne koder betyder ikke det samme to steder
    try:
        abv = float(row.get("alcohol_100g") or "")
    except ValueError:
        abv = None
    item = parse(
        catalog,
        {
            "product_name": row.get("product_name"),
            "generic_name": row.get("generic_name"),
            "brands": row.get("brands"),
            "quantity": row.get("quantity"),
            "categories_tags": groups.split(","),
            "nutriments": {"alcohol": abv},
        },
    )
    if item is None or len(norm(item["name"])) < 4 or item["kind"] == "other":
        return None
    kind = catalog["kinds"][item["kind"]]
    if kind["g"] == "fresh" or kind["u"] != "cl":
        return None
    try:
        seen = int(float(row.get("unique_scans_n") or 0))
    except ValueError:
        seen = 0
    lands = row.get("countries_tags") or ""
    # Det folk scanner, flasker og varer fra vores egne lande kommer først
    score = seen + (40 if kind.get("abv") else 0) + (60 if any(n in lands for n in NEAR) else 0)
    # Danmarks varer skal altid med
    score += 1000 if "denmark" in lands or code.startswith("57") else 0
    size = f"{item['size']:g}" if item["size"] != kind["size"] else ""
    strength = f"{item['abv']:g}" if "abv" in item else ""
    text = "\t".join((code, item["name"].replace("\t", " "), item["kind"], size, strength))
    return code, score, text


def main(path: str) -> None:
    with Pool() as pool:
        found = {r[0]: r[1:] for r in pool.imap(one, rows(path), 500) if r}
    best = sorted(sorted(found.values(), key=lambda r: -r[0])[:MOST], key=lambda r: r[1])
    data = "\n".join(text for _, text in best).encode()
    Path(FILE).write_bytes(gzip.compress(data, 9, mtime=0))
    print(len(found), "fundet,", len(best), "gemt,", Path(FILE).stat().st_size // 1024, "kB")


if __name__ == "__main__":
    main(sys.argv[1])
