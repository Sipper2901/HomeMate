"""HomeMate account permissions for the bundled PostMate backend."""

FULL = {"post", "tasks", "xp", "orders", "shop"}
XP = {"std_points", "std_xp", "goal_xp", "goal_text", "daily_count", "daily_xp",
      "dare_points", "team_points", "star_value"}
TASK = {"tasks", "task_hour", "owner_check", "star_check"}
REQUIRE = {
    "tasks": {"task", "undo_task", "remove_task", "use_pack", "buy_gift"},
    "xp": {"pay", "give", "next_dare", "pot", "remove_pot"},
    "shop": {"item", "remove_item", "goods", "restore_goods", "clear_goods"},
    "orders": {"serve", "givers"},
    "post": {"share_wishes", "suggest", "address", "test"},
}


def rights(hass, user):
    fn = hass.data.get("homemate_grants")
    if fn:
        return set(fn(user))
    return FULL.copy() if user.is_owner else set()


def permitted(mate, user, action, data):
    have = rights(mate.hass, user)
    if action == "import":
        return FULL <= have
    if action in ("machine", "remove_machine", "pack", "remove_pack"):
        return {"tasks", "xp"} <= have
    if action == "settings":
        fields = set(data["settings"])
        if not fields or fields & {"admins", "admin_points"}:
            return False
        return (("xp" in have or not fields & XP)
                and ("tasks" in have or not fields & TASK)
                and ("post" in have or not fields - XP - TASK))
    if action in ("buy", "put"):
        by = mate.person(user.id)
        return bool(by and by == data["who"]) or "orders" in have
    if action == "task" and "xp" not in have and {"stars", "own", "xp"} & data["task"].keys():
        return False
    if action in ("move_task", "take_task") and "tasks" not in have:
        task = mate.book.task(data["id"])
        by = mate.person(user.id)
        assigned = task["who"][:1] if task["turn"] else task["who"]
        if not by or (assigned and by not in assigned) or task["done"]:
            return False
        if action == "take_task" and assigned:
            return False
    if action == "star":
        row = mate.book.pending(data["id"])
        if not row["owner"] and "tasks" not in have:
            return False
    return all(key in have for key, actions in REQUIRE.items() if action in actions)
