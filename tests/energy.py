"""Use WattMate's real price model with deterministic UTC slots."""
from datetime import UTC, datetime, timedelta
from runpy import run_path
from itertools import permutations, combinations

Prices = run_path("modules/WattMate/custom_components/wattmate/prices.py")["Prices"]
planner = run_path("custom_components/homemate/energy.py")
schedule, profile = planner["schedule"], planner["profile"]
now = datetime(2030, 1, 1, tzinfo=UTC)
slots = [now + timedelta(minutes=15*i) for i in range(8)]
job = dict(minutes=15, within=120, profile="flat", kwh=1)
prices = Prices(dict(zip(slots, [4, 3, 0, 5, -1, 2, 1, 6])))
jobs = [job, dict(job, within=45, kwh=4), dict(job, kwh=2), dict(job, kwh=3)]
plan = schedule(prices, now, jobs)
# Exhaustive reference solution includes deadlines and all possible orders.
all_plans = [(times[-1], sum(prices.at(t)*j["kwh"] for t,j in zip(times, order)))
             for order in permutations(jobs) for times in combinations(slots, 4)
             if all(t + timedelta(minutes=15) <= now + timedelta(minutes=j["within"])
                    for t,j in zip(times, order))]
assert plan["cost"] == min(cost for _, cost in all_plans)
assert plan["earliest"] == min(all_plans)[1]
assert len({r["start"] for r in plan["runs"]}) == 4
assert schedule(prices.beside({slots[2]:0.1}, 0), now, jobs)["cost"] > plan["cost"]
assert not schedule(prices.beside({}, 3), now, jobs)
assert not schedule(Prices({now:2}), now, [job, job])
assert not schedule(prices, now + timedelta(seconds=1), [dict(job,within=30)]*2)
assert schedule(Prices({now:4,slots[1]:3},{now:1},0.5), now, [job,job])["cost"] == 3.5
early = dict(job, minutes=30, profile="early", kwh=3, within=30)
late = dict(early, profile="late")
assert profile(early) == [2,1] and profile(late) == [1,2]
assert schedule(prices, now, [early,job])["cost"] == 10
assert schedule(prices, now, [late,job])["cost"] == 9
print("EnergyMate · frister, profiler, fire apparater, reservationer og sol OK")
