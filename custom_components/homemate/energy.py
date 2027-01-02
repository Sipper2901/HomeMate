"""Find the cheapest non-overlapping schedule on WattMate's quarter-hour grid."""
from datetime import timedelta
from math import isfinite

STEP = timedelta(minutes=15)


def profile(job):
    size = job["minutes"] // 15
    weights = list(range(1, size + 1))
    if job["profile"] == "early":
        weights.reverse()
    elif job["profile"] == "flat":
        weights = [1] * size
    scale = job["kwh"] / sum(weights)
    return [weight * scale for weight in weights]


def schedule(prices, now, jobs):
    # Times are UTC, so a change of local clock never duplicates a slot.
    first = now.replace(minute=now.minute // 15 * 15, second=0, microsecond=0)
    if first < now:
        first += STEP
    horizon = max(job["within"] for job in jobs) // 15
    candidates = [[] for _ in range(horizon)]
    usage = []
    for index, job in enumerate(jobs):
        deadline = now + timedelta(minutes=job["within"])
        earliest = now + timedelta(minutes=job.get("after", 0))
        if "rules" in job:
            shape, zone, ready, quiet, until = job["rules"]
            if until is not None:
                deadline = min(deadline, until)
        else:
            shape = profile(job)
        if not shape or len(shape) > horizon or earliest + STEP * len(shape) > deadline:
            return {}
        usage.append(sum(shape))
        if prices.cap and max(shape) * 4 > prices.cap + 1e-9:
            return {}
        # Anchor WattMate's ready time to now, even when the user delays the start.
        costs = None
        if "rules" in job:
            costs = dict(prices.starts(now, shape, zone, ready, quiet, deadline))
        for slot in range(horizon):
            start = first + slot * STEP
            end = start + len(shape) * STEP
            if start < earliest:
                continue
            if end > deadline:
                break
            if any(prices.busy.get(start + i * STEP, 0) > 0 for i in range(len(shape))):
                continue
            cost = prices.cost(start, shape) if costs is None else costs.get(start)
            if cost is not None and isfinite(cost):
                candidates[slot].append((index, slot + len(shape), cost))

    # Keep the cheapest prefix for each subset of completed jobs and finish time.
    full = (1 << len(jobs)) - 1
    table = [{} for _ in range(horizon + 1)]
    table[0][0] = (0.0, ())
    baseline = None
    for slot, states in enumerate(table):
        if slot:
            for mask, plan in table[slot - 1].items():
                if mask not in states or plan[0] <= states[mask][0]:
                    states[mask] = plan
        if full in states and baseline is None:
            baseline = states[full]
        if slot == horizon:
            break
        for index, finish, cost in candidates[slot]:
            bit = 1 << index
            target = table[finish]
            for mask, (total, path) in states.items():
                if mask & bit:
                    continue
                new = mask | bit
                if new not in target or total + cost < target[new][0]:
                    target[new] = (total + cost, path + ((index, slot, finish, cost),))
    if baseline is None:
        return {}

    def describe(path):
        return [
            {"index": i, "start": (first + start * STEP).isoformat(),
             "end": (first + end * STEP).isoformat(), "cost": cost,
             "kwh": usage[i], "minutes": (end - start) * 15}
            for i, start, end, cost in path
        ]

    total, path = table[-1][full]
    return {"cost": total, "earliest": baseline[0], "runs": describe(path),
            "comparison": describe(baseline[1]) if baseline[1] != path else []}
