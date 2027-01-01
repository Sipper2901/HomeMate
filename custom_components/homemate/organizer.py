"""Fælles lister, gentagelser og quiz. Facit forbliver på serveren."""
from datetime import date, timedelta

TOPICS = dict(clean="CleanMate", garden="GardenMate", travel="TravelMate",
              inventory="InventoryMate", birthday="BirthdayMate", fun="FunMate",
              memory="MemoryMate", energy="EnergyMate")
OPS = set(TOPICS) | {"finish", "pack", "stock", "answer", "erase"}


def change(data, uid, members, rights, op, p, today):
    from .club import add, day, field, find, number, require

    require(uid in members)
    rows = data.setdefault("lists", [])
    if op in TOPICS:
        values = {}
        if op not in ("fun", "inventory"):
            values["day"] = day(p)
            if op == "birthday":
                require(values["day"] <= today, "Angiv en fødselsdato senest i dag.")
        if op in ("clean", "garden"):
            values["interval"] = number(p, "interval", 365)
            values["place"] = field(p, "place")
        elif op == "inventory":
            values.update(qty=number(p, "qty"), minimum=number(p, "minimum"), place=field(p, "place"))
        elif op == "travel":
            items = list(dict.fromkeys(x.strip() for x in field(p, "items", 1200).split(",") if x.strip()))
            require(1 <= len(items) <= 80, "Angiv mellem 1 og 80 ting.")
            values.update(items=items, packed={})
        elif op == "fun":
            values.update(answer=field(p, "answer").casefold(), attempts={})
        elif op == "memory":
            values["story"] = field(p, "story", 1500)
        elif op == "energy":
            values.update(before=number(p, "before"), after=number(p, "after"), price=number(p, "price", 5000))
        add(rows, owner=uid, type=op, name=field(p), **values)
        return
    row = find(rows, p)
    kind = row["type"]
    if op == "erase":
        require(row["owner"] == uid or "family" in rights)
        rows.remove(row)
    elif op == "finish":
        require(kind in ("clean", "garden") and row["day"] <= today, "Opgaven er ikke forfalden.")
        next_day = date.fromisoformat(today) + timedelta(days=row["interval"])
        row.update(last=today, by=members[uid], day=next_day.isoformat())
    elif op == "pack":
        require(kind == "travel")
        key = str(number(p, "index", len(row["items"])))
        if p.get("packed") is True:
            row["packed"][key] = members[uid]
        else:
            row["packed"].pop(key, None)
    elif op == "stock":
        require(kind == "inventory")
        delta = number(p, "qty")
        qty = row["qty"] + (-delta if p.get("take") is True else delta)
        require(0 <= qty <= 100000, "Antallet skal være mellem 0 og 100.000.")
        row.update(qty=qty, by=members[uid], last=today)
    elif op == "answer":
        require(kind == "fun" and uid != row["owner"] and uid not in row["attempts"])
        row["attempts"][uid] = row["answer"] == field(p, "answer").casefold()


def snapshot(data, uid, members, rights, view="all"):
    rows = []
    for r in data.get("lists", []):
        if view != "all" and r["type"] != view:
            continue
        public = {k: v for k, v in r.items() if k not in ("owner", "answer", "attempts")}
        public.update(own=r["owner"] == uid, remove=r["owner"] == uid or "family" in rights)
        if r["type"] == "fun":
            public.update(correct=r["attempts"].get(uid),
                          winners=[members[k] for k, v in r["attempts"].items() if v and k in members])
            if uid in r["attempts"] or uid == r["owner"]:
                public["answer"] = r["answer"]
        rows.append(public)
    return rows
