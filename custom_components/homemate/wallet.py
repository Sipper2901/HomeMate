"""Familieaftaler i hele kroner, uden betalinger eller bankforbindelse."""

OPS = {"allowance", "goal", "exchange", "spend", "approve", "reject", "wish", "reserve", "unwish"}


def change(data, uid, members, rights, op, p, today):
    from .club import add, field, find, number, require

    require(uid in members)
    users = data["users"]
    mine = users[uid]
    if op in ("wish", "reserve", "unwish"):
        wishes = data.setdefault("wishes", [])
        if op == "wish":
            add(wishes, name=field(p), owner=uid)
            return
        wish = find(wishes, p)
        if op == "unwish":
            require(wish["owner"] == uid)
            wishes.remove(wish)
            return
        require(wish["owner"] in members and wish["owner"] != uid)
        if p.get("cancel") is True:
            require(wish.get("by") == uid)
            wish.pop("by")
        else:
            require(wish.get("by") not in members, "Ønsket er allerede reserveret.")
            wish["by"] = uid
        return
    if op == "goal":
        mine["goal"] = dict(name=field(p), amount=number(p, "amount"))
        return
    pending = data.setdefault("pending", [])
    if op in ("exchange", "spend"):
        amount = number(p, "amount", 10000)
        require(not any(r["owner"] == uid for r in pending), "Du har allerede en åben anmodning.")
        check(mine, op, amount)
        add(pending, owner=uid, amount=amount, type=op, day=today)
        return
    require("xp" in rights)
    if op == "allowance":
        target = field(p, "account")
        require(target in members and target != uid)
        amount = number(p, "amount", 10000)
    else:
        request = find(pending, p)
        target = request["owner"]
        require(target != uid, "En anden skal godkende.")
        if op == "reject":
            pending.remove(request)
            return
        require(target in members)
        op, amount = request["type"], request["amount"]
        check(users[target], op, amount)
        pending.remove(request)
    account = users.setdefault(target, {})
    if op == "exchange":
        account["xp"] -= amount * 10
    delta = -amount if op == "spend" else amount
    account["balance"] = account.get("balance", 0) + delta
    ledger = account.setdefault("ledger", [])
    ledger.insert(0, dict(day=today, type=op, amount=delta, by=members[uid]))
    del ledger[100:]


def check(account, op, amount):
    from .club import require

    if op == "exchange":
        require(account.get("xp", 0) >= 10 * amount, "Du mangler hold-XP.")
    else:
        require(account.get("balance", 0) >= amount, "Der er ikke nok i sparegrisen.")


def snapshot(data, uid, members, rights):
    if uid not in members:
        return {}
    mine = data["users"].get(uid, {}) if "users" in data else {}
    result = dict(balance=mine.get("balance", 0), ledger=mine.get("ledger", []),
                  goal=mine.get("goal"), wishes=[], pending=[], accounts=[])
    if "xp" in rights:
        result["accounts"] = [[key, name] for key, name in members.items() if key != uid]
    for r in data.get("pending", []):
        if r["owner"] == uid or "xp" in rights:
            result["pending"].append(dict(id=r["id"], name=members.get(r["owner"], "Tidligere medlem"),
                                          own=r["owner"] == uid, amount=r["amount"], type=r["type"]))
    for r in data.get("wishes", []):
        if r["owner"] not in members:
            continue
        wish = dict(id=r["id"], name=r["name"], owner=members[r["owner"]], own=r["owner"] == uid)
        if not wish["own"]:
            wish.update(taken=r.get("by") in members, reserved=r.get("by") == uid)
        result["wishes"].append(wish)
    return result
