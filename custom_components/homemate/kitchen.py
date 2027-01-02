"""Fælles madforslag. Hver plan får sin egen indkøbsliste."""
OPS = {"dish", "leftover", "vote", "plan", "check", "discard"}


def change(data, uid, members, rights, op, p, today):
    from .club import add, day, field, find, number, require

    require(uid in members)
    rows = data.setdefault("kitchen", [])
    if op == "dish":
        ingredients = list(dict.fromkeys(x.strip() for x in field(p, "items", 600).split(",") if x.strip()))
        require(0 < len(ingredients) <= 40, "Skriv 1–40 ingredienser adskilt af komma.")
        add(rows, name=field(p), owner=uid, items=ingredients, type=op, votes=[])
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
