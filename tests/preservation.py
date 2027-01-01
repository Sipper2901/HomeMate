"""Round-trip checks against real FixMate and shared HA stores in tests/check.sh."""
from datetime import timedelta
import json
from pathlib import Path
from types import SimpleNamespace


async def check(hass, *, seed=False):
    assert Path(".homemate-test").is_file()
    fixture = Path("service-book.json")
    mate = hass.config_entries.async_loaded_entries("fixmate")[0].runtime_data
    hub = hass.data["mates_hub"]
    messages = hass.data["mates_post"]
    owner = SimpleNamespace(id="fixture", is_admin=True)
    if seed:
        thing = mate.book.save_thing({"name": "Testpumpe", "serial": "QA-42", "note": "Østfløj"})
        task = mate.book.save_task({"thing": thing, "name": "Skift filter", "every": 3,
                                    "unit": "months"}, mate.today)
        await mate.changed()
        hub.auto = False
        await hub._save()
        await hub.personal(owner, {"key": "layout", "revision": 0, "rows": ["fixmate", "menumate"]})
        plan = f"{mate.today + timedelta(days=1)}/away/fixmate"
        await hub._save_plans({owner.id: [plan]})
        await messages.change({"gather": 15})
        fixture.write_text(json.dumps([thing, task, plan]))
    thing, task, plan = json.loads(fixture.read_text())
    assert mate.book.things[thing]["serial"] == "QA-42"
    assert mate.book.things[thing]["note"] == "Østfløj"
    assert mate.book.tasks[task]["thing"] == thing
    assert mate.book.tasks[task]["every"] == 3
    assert (await hub.personal(owner, {"key": "layout"}))["rows"] == ["fixmate", "menumate"]
    assert hub._plans[owner.id] == [plan]
    assert hub.auto is False
    assert messages.settings["gather"] == 15
    print("Servicebog og fire fælles lagre OK", flush=True)
