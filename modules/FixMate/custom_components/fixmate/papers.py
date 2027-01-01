"""Abonnementer og kontrakter, der skal siges op i tide, og gavekort, der skal bruges."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date, timedelta
from typing import Any

from .fields import THING_ID, BookError, add, day, new_id, number, phone, plain, text

MAX_CONTRACTS = 200
MAX_CARDS = 200
PER = {"month": 1, "quarter": 3, "half": 6, "year": 12}  # måneder mellem to betalinger
CONTRACT_NOTICE = 14  # dage før den sidste dag, det kan siges op
CARD_NOTICE = (7, 30)  # dage før gavekortet udløber
TOP = 10_000_000


class Papers:
    """Den del af bogen, der ved, hvad der løber, og hvad der udløber."""

    contracts: dict[str, dict[str, Any]]
    cards: dict[str, dict[str, Any]]

    def load_papers(self, data: Mapping[str, Any]) -> None:
        # {id: {name, price, per, until: dagen, bindingen eller perioden slutter, notice: dage,
        #       renew: hvor tit den fornyer sig selv, first: den dag, man selv skrev,
        #       kept, told: den dag, det gælder for, phone, note}}
        self.contracts = data.get("contracts") or {}
        # {id: {name, amount, left, until, code, note, told: 30, 7 eller None}}
        self.cards = data.get("cards") or {}

    # --- abonnementer ----------------------------------------------------------------------

    def save_contract(self, raw: Mapping[str, Any]) -> str:
        key = str(raw.get("id") or "")
        if key and key not in self.contracts:
            raise BookError("gone")
        if not key and len(self.contracts) >= MAX_CONTRACTS:
            raise BookError("full")
        old = self.contracts.get(key) or {}
        until, renew = day(raw.get("until")), raw.get("renew")
        if renew in PER and not until:
            raise BookError("until")
        notice = int(number(raw.get("notice"), 366) or 0)
        if renew in PER and notice >= PER[renew] * 28:  # så var det altid for sent
            raise BookError("notice")
        same = bool(old) and old["until"] == until
        self.contracts[key := key or new_id()] = {
            "name": text(raw.get("name"), need=True),
            "price": number(plain(raw.get("price")), TOP),
            "per": raw["per"] if raw.get("per") in PER else "month",
            "until": until,
            "notice": notice,
            "renew": renew if renew in PER else "",
            "first": old["first"] if same else until,
            "kept": old["kept"] if same else None,
            "told": old["told"] if same else None,
            "phone": phone(raw.get("phone")),
            "note": text(raw.get("note"), 300),
        }
        return key

    def contract(self, key: Any) -> dict[str, Any]:
        if not isinstance(key, str) or key not in self.contracts:
            raise BookError("gone")
        return self.contracts[key]

    def remove_contract(self, key: Any) -> None:
        self.contract(key)
        del self.contracts[key]

    def keep(self, key: Any) -> None:
        """Vi beholder det, så der ikke bliver spurgt mere, før det næste gang kan siges op."""
        row = self.contract(key)
        row["kept"] = row["until"]

    def roll(self, today: date) -> bool:
        """Det, der er fornyet, får en ny dag. Svarer med, om der skete noget."""
        moved = False
        for row in self.contracts.values():
            if not row["renew"] or date.fromisoformat(row["until"]) >= today:
                continue
            first, step = date.fromisoformat(row["first"]), PER[row["renew"]]
            # Fra den første dag, så den 31. bliver ved med at være den sidste i måneden
            n = max(0, (today.year - first.year) * 12 + today.month - first.month) // step
            while (until := add(first, n * step, "months")) < today:
                n += 1
            row["until"], moved = until.isoformat(), True
        return moved

    def last_call(self, row: Mapping[str, Any]) -> date | None:
        """Den sidste dag, det kan siges op, så det slutter til tiden."""
        if not row["until"]:
            return None
        return date.fromisoformat(row["until"]) - timedelta(days=row["notice"])

    def deciding(self, today: date) -> list[str]:
        """Dem, der skal siges op nu, hvis de ikke skal fortsætte. Den, der haster mest, først."""
        rows = {
            k: last
            for k, r in self.contracts.items()
            if (last := self.last_call(r))
            and 0 <= (last - today).days <= CONTRACT_NOTICE
            and r["kept"] != r["until"]
        }
        return sorted(rows, key=lambda k: (rows[k], self.contracts[k]["name"]))

    # --- gavekort --------------------------------------------------------------------------

    def save_card(self, raw: Mapping[str, Any]) -> str:
        """Beløbet er det, der er tilbage. Det første, der blev skrevet, bliver husket."""
        key = str(raw.get("id") or "")
        if key and key not in self.cards:
            raise BookError("gone")
        if not key and len(self.cards) >= MAX_CARDS:
            raise BookError("full")
        old = self.cards.get(key) or {}
        until, left = day(raw.get("until")), number(plain(raw.get("left")), TOP)
        amount = old.get("amount")
        self.cards[key := key or new_id()] = {
            "name": text(raw.get("name"), need=True),
            "amount": left if amount is None or left is None else max(amount, left),
            "left": left,
            "until": until,
            "code": text(raw.get("code"), 120),
            "note": text(raw.get("note"), 300),
            "told": old["told"] if old and old["until"] == until else None,
        }
        return key

    def card(self, key: Any) -> dict[str, Any]:
        if not isinstance(key, str) or key not in self.cards:
            raise BookError("gone")
        return self.cards[key]

    def remove_card(self, key: Any) -> None:
        self.card(key)
        del self.cards[key]

    def spend(self, key: Any, cost: Any) -> None:
        """Brugt i butikken. Uden et beløb er det hele brugt."""
        row, paid = self.card(key), number(plain(cost), TOP)
        if paid is None:
            row["left"] = 0.0
        elif row["left"] is None or paid > row["left"]:
            raise BookError("left")
        else:
            row["left"] = round(row["left"] - paid, 2)

    def expiring(self, today: date, within: int = max(CARD_NOTICE)) -> list[str]:
        """Gavekort, der ikke er brugt, og som snart udløber. Det første først."""
        rows = {
            k: r["until"]
            for k, r in self.cards.items()
            if r["until"]
            and r["left"] != 0
            and 0 <= (date.fromisoformat(r["until"]) - today).days <= within
        }
        return sorted(rows, key=lambda k: (rows[k], self.cards[k]["name"]))

    # --- beskeder --------------------------------------------------------------------------

    def paper_news(self, today: date) -> tuple[list[str], list[str]]:
        """Det, der skal siges nu: abonnementer og gavekort. De huskes som sagt."""
        deciding = []
        for key in self.deciding(today):
            row = self.contracts[key]
            if row["told"] != row["until"]:
                row["told"] = row["until"]
                deciding.append(key)
        cards = []
        for key in self.expiring(today):
            row = self.cards[key]
            left = (date.fromisoformat(row["until"]) - today).days
            step = next(n for n in CARD_NOTICE if left <= n)
            if row["told"] is None or row["told"] > step:
                row["told"] = step
                cards.append(key)
        return deciding, cards

    def monthly(self) -> float:
        """Det, det hele koster om måneden."""
        rows = self.contracts.values()
        return round(sum((r["price"] or 0) / PER[r["per"]] for r in rows), 2)

    def public_papers(self, today: date) -> dict[str, Any]:
        ask = self.deciding(today)
        contracts = []
        for key, row in self.contracts.items():
            last = self.last_call(row)
            contracts.append(
                {
                    **{k: v for k, v in row.items() if k not in ("told", "kept", "first")},
                    "id": key,
                    "last": last.isoformat() if last else None,
                    "days": (last - today).days if last else None,
                    "ask": key in ask,
                }
            )
        cards = []
        for key, row in self.cards.items():
            until = date.fromisoformat(row["until"]) if row["until"] else None
            days = (until - today).days if until else None
            cards.append({**{k: v for k, v in row.items() if k != "told"}, "id": key, "days": days})
        done = {c["id"]: c["left"] == 0 or (c["days"] or 0) < 0 for c in cards}
        return {
            "contracts": sorted(contracts, key=lambda r: (not r["ask"], r["name"].casefold())),
            "monthly": self.monthly(),
            "cards": sorted(
                cards, key=lambda r: (done[r["id"]], r["until"] or "9999", r["name"].casefold())
            ),
        }

    # --- backup ----------------------------------------------------------------------------

    def restore_papers(self, raw: Papers) -> None:
        """Alt fra filen bliver tjekket, som var det skrevet ind."""
        if len(raw.contracts) > MAX_CONTRACTS or len(raw.cards) > MAX_CARDS:
            raise BookError("backup")
        for key, row in raw.contracts.items():
            if not THING_ID.match(key):
                raise BookError("backup")
            new = self.contracts.pop(self.save_contract({**row, "id": ""}))
            days = {k: day(row[k]) for k in ("first", "kept", "told")}
            if new["renew"] and not days["first"]:
                raise BookError("backup")
            self.contracts[key] = {**new, **days}
        for key, row in raw.cards.items():
            if not THING_ID.match(key):
                raise BookError("backup")
            new = self.cards.pop(self.save_card({**row, "id": ""}))
            told = row["told"] if row["told"] in CARD_NOTICE else None
            self.cards[key] = {**new, "amount": number(row["amount"], TOP), "told": told}

    def add_papers(self, other: Papers) -> None:
        """Dem, der ikke er her i forvejen."""
        contracts = {k: r for k, r in other.contracts.items() if k not in self.contracts}
        cards = {k: r for k, r in other.cards.items() if k not in self.cards}
        if len(self.contracts) + len(contracts) > MAX_CONTRACTS:
            raise BookError("full")
        if len(self.cards) + len(cards) > MAX_CARDS:
            raise BookError("full")
        self.contracts = {**self.contracts, **contracts}
        self.cards = {**self.cards, **cards}
