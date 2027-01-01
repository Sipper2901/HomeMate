"""Smagning: gæsterne giver stjerner fra deres egen telefon, og aftenen får en vinder.

Ren data uden Home Assistant. Hver telefon har én stemme på hver smagsprøve og kan ændre den,
indtil smagningen er slut. Stillingen er hemmelig så længe, så ingen lader sig påvirke."""

from __future__ import annotations

import re
from datetime import date
from typing import Any

from .bar import BarError, new_id

VOTER = re.compile(r"[a-z0-9]{8,40}\Z")
MAX_SAMPLES = 12
MAX_VOTERS = 80
MAX_OLD = 50  # så mange færdige smagninger bliver husket


def _name(value: Any, limit: int = 60) -> str:
    return " ".join(value.split())[:limit].strip() if isinstance(value, str) else ""


class Tasting:
    def __init__(self) -> None:
        self.data: dict[str, Any] | None = None
        self.old: list[dict[str, Any]] = []  # de færdige, den nyeste først

    def load_old(self, rows: Any) -> None:
        self.old = []
        for row in rows if isinstance(rows, list) else []:
            try:
                samples = [
                    {
                        "name": _name(s["name"]), "stars": float(s["stars"]),
                        "votes": int(s["votes"]), "won": bool(s["won"]),
                    }
                    for s in row["samples"]
                ]  # fmt: skip
                keep = {"id": str(row["id"]), "name": _name(row["name"])}
                day = date.fromisoformat(row["day"]).isoformat()
                self.old.append({**keep, "day": day, "samples": samples})
            except (AttributeError, KeyError, TypeError, ValueError):
                continue
        self.old = self.old[:MAX_OLD]

    def load(self, data: Any) -> None:
        """Det gemte. Er det i stykker, begynder man bare en ny."""
        self.data = None
        try:
            samples = [{"id": str(s["id"]), "name": _name(s["name"])} for s in data["samples"]]
            ids = {s["id"] for s in samples}
            votes = {
                str(who): {k: int(n) for k, n in row.items() if k in ids and 1 <= int(n) <= 5}
                for who, row in data["votes"].items()
            }
            self.data = {
                "id": str(data["id"]),
                "name": _name(data["name"]),
                "blind": bool(data["blind"]),
                "done": bool(data["done"]),
                "samples": samples,
                "votes": votes,
            }
        except (AttributeError, KeyError, TypeError, ValueError):
            return

    def start(self, name: Any, samples: Any, blind: bool) -> None:
        names = [n for s in samples if (n := _name(s))] if isinstance(samples, list) else []
        names = list(dict.fromkeys(names))
        if not 2 <= len(names) <= MAX_SAMPLES:
            raise BarError("samples")
        self.data = {
            "id": new_id(),
            "name": _name(name),
            "blind": bool(blind),
            "done": False,
            "samples": [{"id": new_id(), "name": n} for n in names],
            "votes": {},
        }

    def stop(self, today: date) -> None:
        """Find vinderen, og husk resultatet. En smagning uden stjerner er ikke noget at huske."""
        if self.data is None or self.data["done"]:
            raise BarError("no_tasting")
        self.data["done"] = True
        rows = (self.public() or {})["samples"]
        if any(row["votes"] for row in rows):
            keep = ("name", "stars", "votes", "won")
            samples = [{k: row[k] for k in keep} for row in rows]
            head = {"id": self.data["id"], "name": self.data["name"], "day": today.isoformat()}
            self.old = [{**head, "samples": samples}, *self.old][:MAX_OLD]

    def forget(self, key: Any) -> None:
        if all(row["id"] != key for row in self.old):
            raise BarError("no_tasting")
        self.old = [row for row in self.old if row["id"] != key]

    def clear(self) -> None:
        self.data = None

    def vote(self, voter: Any, sample: Any, stars: Any) -> None:
        if self.data is None or self.data["done"]:
            raise BarError("no_tasting")
        if not isinstance(voter, str) or not VOTER.match(voter):
            raise BarError("vote")
        if isinstance(stars, bool) or not isinstance(stars, int) or not 1 <= stars <= 5:
            raise BarError("vote")
        if sample not in [s["id"] for s in self.data["samples"]]:
            raise BarError("vote")
        votes = self.data["votes"]
        if voter not in votes and len(votes) >= MAX_VOTERS:
            raise BarError("busy")
        votes.setdefault(voter, {})[sample] = stars

    def public(self) -> dict[str, Any] | None:
        """Det, alle må se. Navnene er skjult i en blindsmagning, og stillingen til det er slut."""
        if (data := self.data) is None:
            return None
        done, hidden = data["done"], data["blind"] and not data["done"]
        rows = []
        for number, sample in enumerate(data["samples"], 1):
            row = {"id": sample["id"], "n": number, "name": "" if hidden else sample["name"]}
            if done:
                stars = [v[sample["id"]] for v in data["votes"].values() if sample["id"] in v]
                row["votes"] = len(stars)
                row["stars"] = round(sum(stars) / len(stars), 2) if stars else 0
            rows.append(row)
        if done:
            rows.sort(key=lambda r: (-r["stars"], -r["votes"], r["n"]))
            best = rows[0]
            for row in rows:  # to kan dele sejren
                same = (row["stars"], row["votes"]) == (best["stars"], best["votes"])
                row["won"] = same and best["votes"] > 0
        keep = ("id", "name", "blind", "done")
        return {**{k: data[k] for k in keep}, "samples": rows, "voters": len(data["votes"])}
