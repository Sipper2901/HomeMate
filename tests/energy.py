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

# Delayed starts apply to both the optimum and the earliest feasible reference.
delayed = dict(job, after=75)
plan = schedule(prices, now, [delayed, job])
assert plan["cost"] == 0 and plan["earliest"] == 1
assert sum(r["cost"] for r in plan["comparison"]) == plan["earliest"]
assert plan["comparison"][-1]["start"] == slots[5].isoformat()
assert plan["runs"][-1]["start"] == slots[6].isoformat()
assert not schedule(prices, now, [dict(job, after=60, within=60), job])
assert not schedule(prices, now, [dict(job, after=105)]*2)
# 23:30 to 01:30, quiet from 23:45 to 00:31. A 30-minute run must start at 00:45.
midnight = now - timedelta(minutes=30)
night = Prices({midnight + i*timedelta(minutes=15): i for i in range(8)})
saved = dict(within=120, rules=((1, 2), UTC, None, (1425, 31), None))
plan = schedule(night, midnight, [saved, job])
assert plan["runs"][-1]["kwh"] == 3 and plan["runs"][-1]["minutes"] == 30
assert plan["runs"][-1]["start"] == slots[3].isoformat() and plan["cost"] == 17
assert not schedule(night, midnight, [dict(saved, after=91), job])
assert not schedule(night, midnight, [dict(saved, rules=((1,2), UTC, 60, (1425,31), None)),job])
assert not schedule(night, midnight, [dict(saved, rules=((1,2), UTC, None, (1425,31),slots[4])),job])
print("EnergyMate · tidligste start, stilleperiode over midnat og apparatfrister OK")


charging = planner["charging"]
request = dict(kwh=2, kw=4, within=120, quiet=0, resume=0)
plan = charging(prices, now, request, UTC)
assert plan["cost"] == -1 and plan["earliest"] == 7
assert len(plan["runs"]) == 2 and len(plan["comparison"]) == 1
assert sum(r["kwh"] for r in plan["runs"]) == 2
assert not charging(prices, now, dict(request, within=15), UTC)
assert not charging(prices, now, dict(request, kwh=float("nan")), UTC)
assert charging(prices, now, dict(request, after=75), UTC)["cost"] == 3
assert charging(prices, now, dict(request, quiet=22, resume=1), UTC)["cost"] == 0
assert not charging(prices, now, dict(request, quiet=22, resume=6), UTC)
assert charging(prices.beside({slots[4]:0.1}, 0), now, request, UTC)["cost"] == 1
limited = charging(prices.beside({}, 2),now,request,UTC)
assert limited["kw"] == 2 and limited["cost"] == 1
sun = Prices({slots[1]:4,slots[2]:3,slots[4]:2},{slots[1]:1},0.5)
solar = charging(sun,now,request,UTC)
assert solar["cost"] == 2.5 and solar["missing"]==5
assert not charging(prices,now+timedelta(seconds=1),dict(request,within=30),UTC)
print("Opladning · priser, sol, pauser, begrænset effekt, manglende data og reservationer OK")
