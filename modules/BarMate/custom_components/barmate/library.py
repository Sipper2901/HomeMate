"""Den indbyggede flaskedatabase: over 100.000 drikkevarer, der virker uden net.

Den er et uddrag af Open Food Facts (Open Database License, se THIRD_PARTY.md) og laves med
tools/make_library.py. Filen læses, når der spørges, så den ikke fylder i hukommelsen imens.
Alle funktioner her skal kaldes uden for Home Assistants tråd.
"""

from __future__ import annotations

import gzip
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from .bar import guess, norm

FILE = Path(__file__).parent / "library.tsv.gz"
WORD = re.compile(r"[^\W_]+")
# Ord, der står på mange etiketter og ikke siger, hvilken flaske det er
COMMON = {
    *("the", "de", "la", "le", "of", "og", "and", "et", "vol", "cl", "ml", "alc", "original"),
    *("premium", "classic", "bottle", "flaske", "product", "since", "company", "co", "by", "no"),
    *("gin", "vodka", "rum", "rom", "whisky", "whiskey", "likør", "liqueur", "vin", "wine", "øl"),
}


def _rows(catalog: dict[str, Any], lines: Iterator[str]) -> Iterator[dict[str, Any]]:
    kinds = catalog["kinds"]
    for line in lines:
        code, name, kind, size, abv = line.rstrip("\n").split("\t")
        if kind not in kinds:  # filen er lavet til et andet katalog
            kind = guess(catalog, name) or "other"
        cl = float(size or kinds[kind]["size"])
        item = {"name": name, "kind": kind, "size": cl, "left": cl, "code": code}
        if abv and kinds[kind].get("abv"):
            item["abv"] = float(abv)
        yield item


def _open(file: Path) -> Any:
    return gzip.open(file, "rt", encoding="utf-8", newline="\n")


def find(catalog: dict[str, Any], code: str, file: Path = FILE) -> dict[str, Any] | None:
    """Varen med præcis den stregkode."""
    try:
        with _open(file) as lines:
            return next(_rows(catalog, (x for x in lines if x.startswith(f"{code}\t"))), None)
    except (OSError, ValueError):
        return None  # uden filen spørges nettet


def words(text: str) -> set[str]:
    return {w for w in WORD.findall(norm(text)) if len(w) > 1 or w.isdigit()}


def search(
    catalog: dict[str, Any], text: str, limit: int = 12, file: Path = FILE
) -> list[dict[str, Any]]:
    """Varer, hvor alle ord i teksten begynder et ord i navnet. De korteste navne først."""
    wanted = words(text)
    if not wanted or max(map(len, wanted)) < 3:
        return []
    longest = max(wanted, key=len)
    hits = []
    try:
        with _open(file) as lines:
            for line in lines:
                if longest not in line.lower():
                    continue
                name = words(line.split("\t")[1])
                if all(any(n.startswith(w) for n in name) for w in wanted):
                    hits.append(line)
    except OSError:
        return []
    hits.sort(key=lambda line: len(line.split("\t")[1]))
    out: dict[str, dict[str, Any]] = {}
    for item in _rows(catalog, iter(hits[:200])):
        out.setdefault(f"{norm(item['name'])}|{item['size']}", item)
        if len(out) >= limit:
            break
    return list(out.values())


def match(catalog: dict[str, Any], name: str, file: Path = FILE) -> dict[str, Any] | None:
    """Den vare, navnet næsten helt sikkert er. Ellers None, for et forkert gæt er værre."""
    wanted = words(name) - COMMON
    if not wanted or max(map(len, wanted)) < 4:
        return None
    longest, best, score = max(wanted, key=len), None, 0.0
    try:
        with _open(file) as lines:
            for line in lines:
                if longest not in line.lower():
                    continue
                known = words(line.split("\t")[1]) - COMMON
                same = len(wanted & known) / len(wanted | known)
                # Står styrken der, er den bedre end den samme vare uden
                same += 0.01 * (not line.endswith("\t\n"))
                if same > score:
                    best, score = line, same
    except OSError:
        return None
    return next(_rows(catalog, iter([best]))) if best and score >= 0.75 else None
