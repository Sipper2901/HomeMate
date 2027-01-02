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
    for index, job in enumerate(jobs):
        shape = profile(job)
        if prices.cap and max(shape) * 4 > prices.cap + 1e-9:
            return {}
        deadline = now + timedelta(minutes=job["within"])
        for slot in range(horizon):
            start = first + slot * STEP
            end = start + len(shape) * STEP
            if end > deadline:
                break
            if any(prices.busy.get(start + i * STEP, 0) > 0 for i in range(len(shape))):
                continue
            cost = prices.cost(start, shape)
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
            baseline = states[full][0]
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
    total, path = table[-1][full]
    return {"cost": total, "earliest": baseline, "runs": [
        {"index": i, "start": (first + start * STEP).isoformat(),
         "end": (first + end * STEP).isoformat(), "cost": cost}
        for i, start, end, cost in path
    ]}
