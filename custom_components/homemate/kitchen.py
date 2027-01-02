"""Fælles madforslag. Hver plan får sin egen indkøbsliste."""
OPS = {"dish", "leftover", "vote", "plan", "check", "discard"}


def change(data, uid, members, rights, op, p, today):
    from .club import add, day, field, find, number, require

    require(uid in members)
    rows = data.setdefault("kitchen", [])
    if op == "dish":
        ingredients = list(dict.fromkeys(x.strip() for x in field(p, "items", 600).split(",") if x.strip()))
        require(0 < len(ingredients) <= 40, "Skriv 1–40 ingredienser adskilt af komma.")
        details = {key: number(p, key, limit) for key, limit in
                   (("minutes", 1440), ("price", 100000), ("portions", 100)) if key in p}
        add(rows, name=field(p), owner=uid, items=ingredients, type=op, votes=[], **details)
        return
    if op == "leftover":
        add(rows, name=field(p), owner=uid, day=day(p), type=op)
        return
    row = find(rows, p)
    if op == "discard":
        require(row["owner"] == uid or "family" in rights)
        rows.remove(row)
    elif op == "check":
        require(row["type"] == "plan")
        i = number(p, "index", len(row["items"])) - 1
        require(p.get("done") is not None and type(p["done"]) is bool)
        row["done"][i] = p["done"]
    else:
        require(row["type"] == "dish")
        if op == "vote":
            selected = uid in row["votes"]
            for other in rows:
                if uid in other.get("votes", []):
                    other["votes"].remove(uid)
            if not selected:
                row["votes"].append(uid)
        else:
            when = day(p)
            require(not any(r["type"] == "plan" and r["day"] == when for r in rows),
                    "Der er allerede en ret på denne dato.")
            add(rows, type="plan", name=row["name"], owner=uid, day=when,
                items=row["items"], done=[False] * len(row["items"]))
            for other in rows:
                if other["type"] == "dish":
                    other["votes"] = []


def pantry(data, payload):
    """Match only the selected dish, without disclosing storage or other items."""
    from .club import find, require

    dish = find(data.get("kitchen", []), payload)
    require(dish["type"] == "dish")
    stock = {}
    for row in data.get("lists", []):
        if row["type"] == "inventory" and row["qty"] > 0:
            key = row["name"].strip().casefold()
            stock[key] = stock.get(key, False) or row["qty"] > row["minimum"]
    return {item: "available" if stock[item.casefold()] else "low"
            for item in dish["items"] if item.casefold() in stock}


def meal(data, when):
    for row in data.get("kitchen", []):
        if row["type"] == "plan" and row["day"] == when:
            return {"day": when, "name": row["name"], "missing": row["done"].count(False)}
    return {"day": when}


def snapshot(data, uid, members, rights):
    rows = []
    for row in data.get("kitchen", []):
        public = {k: v for k, v in row.items() if k not in ("owner", "votes")}
        public.update(votes=sum(key in members for key in row.get("votes", [])),
                      mine=uid in row.get("votes", []), remove=uid == row["owner"] or "family" in rights)
        rows.append(public)
    return rows
