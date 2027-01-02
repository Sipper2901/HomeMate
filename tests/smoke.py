"""Kør i en tom testmappe med den udpakkede installation."""
import asyncio
from pathlib import Path
import sys
import logging
from homeassistant import config_entries, loader, bootstrap
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

async def main():
    directory = Path.cwd()
    assert (directory / "custom_components/homemate").is_dir()
    from preservation import check
    phase = sys.argv[1]
    assert phase in ("install", "start", "upgrade", "restore", "reapply", "restart",
                     "standalone", "transfer", "undo_transfer", "originals")
    assert (directory / "custom_components/homemate/pakke").is_dir()
    assert (directory / ".homemate-test").is_file()
    if phase == "install":
        assert not (directory / ".storage").exists()
    sys.path.insert(0, str(directory))
    hass = HomeAssistant(str(directory))
    loader.async_setup(hass)
    hass.config.skip_pip = True
    await bootstrap.async_from_config_dict({
        "homeassistant":{"latitude":55,"longitude":12,"time_zone":"Europe/Copenhagen","elevation":1,"unit_system":"metric"},
        "http":{"server_host":"127.0.0.1","server_port":8124},
    }, hass)
    try:
        from custom_components.homemate import MODULES
        if phase in ("upgrade", "restore", "reapply", "restart", "transfer", "undo_transfer", "originals"):
            await check(hass)
        if phase in ("transfer", "undo_transfer", "originals"):
            import json
            from custom_components.homemate import module_inventory
            from custom_components.homemate.install import choices
            inventory = module_inventory(hass)
            saved = directory / "module-ids.json"
            if phase == "transfer":
                assert all(inventory.values())
                saved.write_text(json.dumps(inventory))
            else:
                for domain, entries in json.loads(saved.read_text()).items():
                    for entry_id, entities in entries.items():
                        assert set(entities) <= set(inventory[domain][entry_id])
            states = await hass.async_add_executor_job(choices)
            assert set(states.values()) == ({"current"} if phase == "undo_transfer" else {"external"}), states
            from importlib import import_module
            for name in MODULES:
                module = import_module("custom_components." + name)
                assert module.async_setup_entry.__module__.startswith("custom_components.homemate.bundled.") == (phase == "undo_transfer")
            if phase == "originals":
                print("Syv selvstændige installationer gendannet med samme ID'er")
                return
            options = hass.config_entries.options
            form = await options.async_init(hass.config_entries.async_entries("homemate")[0].entry_id)
            if phase == "transfer":
                assert "transfer" in form["data_schema"].schema
                # Single transfer, mixed inventory and a second transfer before restart.
                first = {"transfer": ["fixmate"], "independent": True}
                from types import SimpleNamespace
                repo = SimpleNamespace(data=SimpleNamespace(domain="fixmate", full_name="example/FixMate"))
                hass.data["hacs"] = SimpleNamespace(repositories=SimpleNamespace(list_downloaded=[repo]))
                denied = await options.async_configure(form["flow_id"], first)
                assert denied["errors"]["base"] == "hacs_conflict"
                assert (await hass.async_add_executor_job(choices))["fixmate"] == "external"
                del hass.data["hacs"]
                options.async_abort(form["flow_id"])
                form = await options.async_init(hass.config_entries.async_entries("homemate")[0].entry_id)
                result = await options.async_configure(form["flow_id"], first)
                assert result["type"] == FlowResultType.CREATE_ENTRY, result
                local = directory / "custom_components/roommate/local.txt"
                local.write_text("behold")
                registry = directory / ".storage/hacs.repositories"
                assert not registry.exists()
                registry.write_text(json.dumps({"version":"6","data":{
                    "1":{"installed":True,"domain":"postmate"},
                    "2":{"installed":True,"domain":"homemate"}}}))
                entry = hass.config_entries.async_entries("homemate")[0]
                form = await options.async_init(entry.entry_id)
                status = form["description_placeholders"]["status"]
                assert all(name in status for name in ("PostMate","RoomMate","FixMate")), status
                offered = form["data_schema"].schema["transfer"].config["options"]
                assert {item["value"] for item in offered} == set(MODULES) - {"postmate","roommate","fixmate"}
                result = await options.async_configure(form["flow_id"], {"transfer":["barmate"],"independent":True})
                assert result["type"] == FlowResultType.CREATE_ENTRY, result
                assert all(hass.data["homemate_packages"][n] == "restart" for n in ("fixmate","barmate"))
                assert local.read_text() == "behold"
                local.unlink()
                registry.unlink()
                form = await options.async_init(entry.entry_id)
                cmd = {"transfer":[n for n in MODULES if n not in ("fixmate","barmate")]}
                denied = await options.async_configure(form["flow_id"], cmd)
                assert denied["errors"]["base"] == "transfer_only"
                cmd["independent"] = True
            else:
                cmd = {"restore": list(MODULES)}
            result = await options.async_configure(form["flow_id"], cmd)
            assert result["type"] == FlowResultType.CREATE_ENTRY, result
            print(phase, "OK")
            return
        if phase in ("restore", "reapply"):
            from custom_components.homemate.install import choices, restorable
            options = hass.config_entries.options
            entry = hass.config_entries.async_entries("homemate")[0]
            form = await options.async_init(entry.entry_id)
            packages = await hass.async_add_executor_job(choices)
            backups = await hass.async_add_executor_job(restorable)
            assert "fixmate" in backups
            from custom_components.fixmate import async_setup_entry as setup_fix
            assert (setup_fix.__module__ == "custom_components.homemate.bundled.fixmate") == (phase == "restore")
            assert packages["fixmate"] == ("current" if phase == "restore" else "update")
            result = await options.async_configure(form["flow_id"], {"restore": ["fixmate"]})
            assert result["type"] == FlowResultType.CREATE_ENTRY, result
            print("FixMate", phase, "OK")
            return
        if phase == "upgrade":
            import json
            from custom_components.homemate import module_inventory
            from custom_components.homemate.install import choices
            before = module_inventory(hass)
            assert all(before.values())
            (directory / "module-ids.json").write_text(json.dumps(before))
            options = hass.config_entries.options
            entry = hass.config_entries.async_entries("homemate")[0]
            form = await options.async_init(entry.entry_id)
            packages = await hass.async_add_executor_job(choices)
            updates = [name for name, state in packages.items() if state == "update"]
            if updates:
                assert "update_all" in form["data_schema"].schema
                if (directory / "via-options").exists():
                    result = await options.async_configure(form["flow_id"], {"update_all": True})
                    assert result["type"] == FlowResultType.CREATE_ENTRY, result
                else:
                    options.async_abort(form["flow_id"])
                    from custom_components.homemate.activation import combine
                    from inspect import unwrap
                    from types import SimpleNamespace
                    answers, failures = [], []
                    conn = SimpleNamespace(user=SimpleNamespace(is_admin=False, is_active=True, system_generated=False),
                        send_result=lambda _, value: answers.append(value), send_error=lambda _, code, text: failures.append(code))
                    cmd = {"id": 20, "domains": updates}
                    await unwrap(combine)(hass, conn, cmd)
                    assert failures.pop() == "unauthorized"
                    conn.user.is_admin = True
                    await unwrap(combine)(hass, conn, cmd)
                    assert answers == [{"restart": updates}], failures
                    await unwrap(combine)(hass, conn, cmd)
                    assert failures == ["changed"]
                after = await hass.async_add_executor_job(choices)
                assert all(after[name] == "current" for name in updates), after
            if "fixmate" in updates:
                (directory / "check-restore").touch()
            print("Moduler opdateret", updates, flush=True)
            return
        if phase == "restart":
            options = hass.config_entries.options
            entry = hass.config_entries.async_entries("homemate")[0]
            form = await options.async_init(entry.entry_id)
            assert form["type"] == FlowResultType.FORM
            assert len(hass.config_entries.async_entries("homemate")) == 1
        if phase == "install":
            flow = await hass.config_entries.flow.async_init("homemate", context={"source":"user"})
            bundled = (directory / "custom_components/homemate/bundled").is_dir()
            selection = {} if bundled else {"modules": list(MODULES[:-1])}
            result = await hass.config_entries.flow.async_configure(flow["flow_id"], selection)
            assert result["result"].state == config_entries.ConfigEntryState.LOADED, result
            if bundled:
                for domain in MODULES:
                    assert (directory / "custom_components" / domain / ".homemate-adapter").is_file()
                    assert not hass.config_entries.async_entries(domain)
                print("Syv moduler klargjort, ingen aktiveret")
                return
            assert not (directory / "custom_components" / MODULES[-1]).exists()
            options = hass.config_entries.options
            flow = await options.async_init(result["result"].entry_id)
            more = await options.async_configure(flow["flow_id"], {"modules":[MODULES[-1]]})
            assert more["type"] == FlowResultType.CREATE_ENTRY, more
            assert all((directory / "custom_components" / d / "manifest.json").is_file() for d in MODULES)
            print("Installation OK")
            return
        standalone = phase == "standalone"
        if standalone:
            flow = await hass.config_entries.flow.async_init("homemate", context={"source":"user"})
            await hass.config_entries.flow.async_configure(flow["flow_id"], {})
            phase = "start"
        assert hass.config_entries.async_entries("homemate")[0].state == config_entries.ConfigEntryState.LOADED
        for domain in MODULES if phase == "start" else ():
            if (directory / "custom_components/homemate/bundled").is_dir() and not standalone:
                from custom_components.homemate.activation import activate
                from inspect import unwrap
                from types import SimpleNamespace
                answers, failures = [], []
                conn = SimpleNamespace(user=SimpleNamespace(is_admin=False, is_active=True, system_generated=False),
                    send_result=lambda _, value: answers.append(value), send_error=lambda _, code, text: failures.append(code))
                action = unwrap(activate)
                message = {"id": 9, "domain": domain}
                await action(hass, conn, message)
                assert failures.pop() == "unauthorized" and not answers
                conn.user.is_admin = True
                if domain == "menumate":
                    await action(hass, conn, {**message, "children": "Uden alder"})
                    assert failures.pop() == "setup"
                    assert not hass.config_entries.flow.async_progress_by_handler(domain)
                    message.update(adults="Alex", children="Alma 6")
                from unittest.mock import patch
                from aiohttp import ClientSession
                with patch.object(ClientSession, "_request", side_effect=AssertionError("HTTP ved aktivering")) as http:
                    await action(hass, conn, message)
                    http.assert_not_called()
                assert answers == [{"loaded": True}], (domain, answers, failures)
                await action(hass, conn, message)
                assert failures == ["exists"]
                assert len(hass.config_entries.async_loaded_entries(domain)) == 1
                print(domain, "aktiveret i HomeMate", flush=True)
                continue
            flow = await hass.config_entries.flow.async_init(domain,context={"source":"user"})
            print(domain,flow["type"],flush=True)
            assert flow["type"] in (FlowResultType.FORM, FlowResultType.MENU)
            data = {"adults": "Alex"} if domain == "menumate" else {}
            result = await hass.config_entries.flow.async_configure(flow["flow_id"], data)
            entry = result["result"]
            print(domain, entry.state,flush=True)
            assert entry.state == config_entries.ConfigEntryState.LOADED
        if phase == "start":
            await check(hass, seed=True)
            if standalone:
                assert all(hass.config_entries.async_loaded_entries(name) for name in MODULES)
                return
        if phase == "restart":
            import json
            from custom_components.homemate import club, module_check, module_inventory
            from importlib import import_module
            for name in MODULES:
                component = import_module("custom_components." + name)
                assert component.async_setup_entry.__module__ == "custom_components.homemate.bundled." + name
                assert not (directory / "custom_components" / name / "frontend").exists()
            print("Syv moduler kører fra HomeMate")
            previous = directory / "module-ids.json"
            if previous.exists():
                before = json.loads(previous.read_text())
                after = module_inventory(hass)
                for domain, entries in before.items():
                    for entry_id, entities in entries.items():
                        assert set(entities) <= set(after[domain][entry_id]), domain
                print("Konfigurationsposter og entitets-ID’er bevaret")
            from types import SimpleNamespace
            from inspect import unwrap
            from unittest.mock import patch, AsyncMock
            from custom_components.homemate import family as fam
            answers, events, failures = [], [], []
            profile = SimpleNamespace(id="qa", is_active=True, is_owner=True, system_generated=False)
            socket = SimpleNamespace(user=profile, subscriptions={}, send_message=events.append,
                send_result=lambda _, value=None: answers.append(value),
                send_error=lambda *args: failures.append(args))
            profile.is_admin = False
            await unwrap(module_check)(hass, socket, {"id": 40})
            assert failures.pop()[1] == "unauthorized" and not answers
            profile.is_admin = True
            await unwrap(module_check)(hass, socket, {"id": 40})
            assert set(answers[-1]) == set(MODULES)
            assert all(r["entries"] for r in answers[-1].values())
            club.watch(hass, socket, {"id": 41})
            with patch.object(hass.auth, "async_get_users", AsyncMock(return_value=[profile])):
                fam_store, members, _ = hass.data[fam.KEY]
                members["qa"] = "Prøve"
                await unwrap(club.club)(hass, socket, {"id":42, "op":"care",
                    "payload":{"name":"Tur","day":"2027-01-02"}})
                assert answers[-1]["rows"][0]["name"] == "Tur", failures
                assert events and events[-1]["id"] == 41
                assert (await hass.data[club.KEY][0].async_load())["rows"][0]["name"] == "Tur"
                del members["qa"]
                await unwrap(club.club)(hass, socket, {"id":43})
                assert not answers[-1]["rows"]
            socket.subscriptions[41]()
            print("Familielager, signal og fjernet adgang OK")
        from homeassistant.components.frontend import DATA_PANELS
        if phase=="restart":
            from custom_components.homemate.bundled.menumate.cookbook_ha import CookbookMixin
            from types import SimpleNamespace
            sample=SimpleNamespace(
                recipes=[SimpleNamespace(name=name,minutes=20) for name in ("Pasta","Brød","Kage")],
                info_for=lambda name:SimpleNamespace(kind="dinner",kinds=["dinner"],
                    is_dinner=name!="Kage",makes=name=="Brød"))
            assert [r["name"] for r in CookbookMixin.recipes_state(sample) if r["on_menu"]]==[
                r.name for r in CookbookMixin.dinner_recipes(sample)]==["Pasta"]
        panels = hass.data[DATA_PANELS]
        assert panels["homemate"].sidebar_title == "HomeMate"
        assert all(panels[d].sidebar_title is None for d in MODULES if d != "menumate")
        from custom_components.homemate import modules, MODULES
        from types import SimpleNamespace
        for admin in (True, False):
            status = {}
            connection = SimpleNamespace(user=SimpleNamespace(id="test",is_owner=admin,is_admin=admin, permissions=SimpleNamespace(check_entity=lambda *_: admin)), send_result=lambda _, value: status.update(value))
            modules(hass, connection, {"id": 1})
            assert ("price_entity" in status["wattmate"]) == admin
            if phase == "restart":
                from custom_components.homemate import JOB, energy_appliances, energy_plan, energy_charge
                from custom_components.homemate.bundled.wattmate.prices import Prices, QUARTER, ceil
                from homeassistant.util import dt as dt_util
                from inspect import unwrap
                from unittest.mock import patch
                assert bool(status["wattmate"].get("planning")) == admin
                mate = hass.data["wattmate"]["mate"]
                now = ceil(dt_util.utcnow())
                prices = Prices({now + QUARTER*i: p for i,p in enumerate([4,3,2,1])})
                connection.user.is_active = True
                connection.user.system_generated = False
                errors, estimates = [], []
                connection.send_error = lambda _, code, text: errors.append(code)
                connection.send_result = lambda _, plan: estimates.append(plan)
                job = {"minutes":15,"kwh":1,"within":90,"profile":"flat"}
                with patch.object(mate, "prices", prices):
                    charge = dict(id=14, kwh=2, kw=4, within=90, quiet=0, resume=0)
                    await unwrap(energy_charge)(hass, connection, charge)
                    if admin:
                        result = estimates.pop()
                        assert result["cost"] == 3 and result["earliest"] == 7
                        from custom_components.homemate import charging
                        def revoke_charge(*args):
                            answer = charging(*args)
                            connection.user.permissions.check_entity=lambda *_: False
                            return answer
                        with patch("custom_components.homemate.charging", revoke_charge):
                            await unwrap(energy_charge)(hass, connection, charge)
                        connection.user.permissions.check_entity=lambda *_: True
                    assert errors.pop()=="denied" and not estimates
                    await unwrap(energy_plan)(hass, connection, {"id":5,"jobs":[job,job]})
                if admin:
                    assert estimates[0]["cost"] == 3 and estimates[0]["earliest"] == 7, estimates
                    from copy import deepcopy
                    from voluptuous import Schema, Invalid
                    with patch.object(mate, "book", deepcopy(mate.book)), patch.object(mate,"prices",prices):
                        key = mate.book.save_machine({"name":"Testvask","meter":"sensor.kwh","hours":0.25,"kwh":2})
                        saved = {"machine":key, "within":90, "after":15}
                        assert Schema(JOB)(saved) == saved
                        for invalid in ({**saved, "minutes":15},{**job,"after":-1},{**saved,"rules":[]}):
                            try:
                                Schema(JOB)(invalid)
                            except Invalid:
                                continue
                            raise AssertionError("Ugyldige apparatdata accepteret")
                        energy_appliances(hass, connection, {"id":6})
                        assert {"id":key,"name":"Testvask"} in estimates.pop()
                        request = {"id":7,"jobs":[job,saved]}
                        await unwrap(energy_plan)(hass, connection, request)
                        assert estimates.pop()["cost"] == 4
                        assert mate.book.machines[key]["plan"] is None
                        await unwrap(energy_plan)(hass, connection, {"id":8,"jobs":[saved,saved]})
                        assert errors.pop()=="denied"
                        connection.user.permissions.check_entity=lambda entity, _: entity!="sensor.kwh"
                        energy_appliances(hass, connection, {"id":9})
                        assert key not in {row["id"] for row in estimates.pop()}
                        await unwrap(energy_plan)(hass, connection, request)
                        assert errors.pop()=="denied"
                        connection.user.permissions.check_entity=lambda *_: True
                        from custom_components.homemate import schedule
                        def revoke(*args):
                            answer = schedule(*args)
                            connection.user.permissions.check_entity=lambda entity, _: entity!="sensor.kwh"
                            return answer
                        with patch("custom_components.homemate.schedule", revoke):
                            await unwrap(energy_plan)(hass, connection, request)
                        assert errors.pop()=="denied" and len(estimates)==1
                        connection.user.permissions.check_entity=lambda *_: True
                        mate.book.machines[key]["plan"]={"start":now.isoformat()}
                        await unwrap(energy_plan)(hass, connection, request)
                        assert errors.pop()=="denied"
                    print("WattMate · gemt apparat, rettigheder og reservation OK")
                else:
                    assert errors == ["denied"] and not estimates
            assert ("shop" in status.pop("_rights")) == admin
            assert set(status) == set(MODULES)
            assert all(item["loaded"] and bool(item["entries"]) == admin for item in status.values())
        for entry in hass.config_entries.async_entries():
            if entry.domain not in (*MODULES, "homemate"):
                continue
            assert await hass.config_entries.async_set_disabled_by(entry.entry_id,config_entries.ConfigEntryDisabler.USER)
            assert await hass.config_entries.async_set_disabled_by(entry.entry_id,None)
            assert entry.state == config_entries.ConfigEntryState.LOADED
        if phase=="restart":
            from homeassistant.core import Context
            from custom_components.homemate import appointments
            from inspect import unwrap
            from datetime import datetime, timezone
            from homeassistant.components.calendar.const import DATA_COMPONENT
            from custom_components.homemate import activity
            from homeassistant.exceptions import ServiceValidationError
            menu = hass.config_entries.async_loaded_entries("menumate")[0].runtime_data
            from custom_components.homemate.bundled.menumate import cookbook_ha as recipes
            from unittest.mock import patch, AsyncMock
            user=SimpleNamespace(is_active=True,system_generated=False,
                permissions=SimpleNamespace(check_entity=lambda *_:True))
            found={"results":[{"source":source,"title":"Test","url":"https://"+source+"/pasta"}
                              for source in ("mummum.dk","madmusen.dk")],"unavailable":[]}
            async def suggest():
                return await hass.services.async_call("menumate","get_recipes",
                    {"search":"pasta","suggest":True},blocking=True,return_response=True,context=Context(user_id="qa"))
            before=menu.recipe_rev
            with patch.object(hass.auth,"async_get_user",AsyncMock(return_value=user)), \
                    patch.object(recipes,"search_recipes",AsyncMock(return_value=found)) as search, \
                    patch.object(menu,"_read_link",AsyncMock(return_value=recipes.Draft(
                        name="Pasta",ingredients=[SimpleNamespace(name="Tomat")]))) as read, \
                    patch.object(menu,"ask_ai",AsyncMock(return_value='{"ids":[1,1,-1,88,true],"ideas":["Risotto","<img>"]}')) as ai:
                user.is_active=False
                try:
                    await suggest()
                    assert False,"Inaktiv bruger fik adgang"
                except ServiceValidationError:
                    pass
                search.assert_not_called()
                user.is_active=True
                result=await suggest()
                assert result["ideas"]==["Risotto"] and result["results"][0]["source"]=="madmusen.dk"
                assert len(result["results"])==2 and read.await_count==2
                assert all(c.kwargs["structured_only"] for c in read.await_args_list)
                assert "Tomat" in ai.await_args.args[0] and "https://" not in ai.await_args.args[0]
                ai.return_value="ikke JSON"
                assert (await suggest())["ai_failed"]
                search.return_value={"results":[],"unavailable":["Madmusen"]}
                ai.return_value='{"ideas":["Bønnegryde"]}'
                assert (await suggest())["ideas"]==["Bønnegryde"]
                assert menu.recipe_rev==before
            print("MenuMate AI-valg, adgang, kildekontrol og reserveforslag OK",flush=True)
            menu.add_manual("Testbrød", "Testbutik")
            bread = next(r for r in menu.rows() if r.text == "Testbrød")
            key = bread.key
            menu.own_prices[menu._own_key(bread)[0]] = {"guess":12}
            async def estimate(amount):
                await hass.services.async_call("menumate", "set_price_estimate",
                    {"key":key, "price":amount}, blocking=True, context=Context(user_id="guest"))
            await estimate(19.95)
            assert key not in menu.paid and key not in menu.checked
            shop = next(s for s in menu.store_lists() if any(i["key"]==key for i in s["items"]))
            line = next(i for i in shop["items"] if i["key"]==key)
            assert line["guess"]==19.95 and line["manual_estimate"] and shop["total"]==19.95, shop
            await estimate(None)
            assert menu.own_price(bread)["guess"] == 12
            menu.own_prices[menu._own_key(bread)[0]] = {"price":15}
            try:
                await estimate(9)
            except ServiceValidationError:
                pass
            else:
                raise AssertionError("Skøn må ikke erstatte kendt pris")
            assert menu.own_price(bread)["price"] == 15
            print("Fælles indkøbsskøn, samlet pris, rydning og beskyttet butikspris OK",flush=True)
            post = hass.data["postmate"]["mate"]
            who = "person.home_test"
            hass.states.async_set(who, "home", {"user_id": "test"})
            post.book.set_settings({"players": [who], "kids": [], "owner_check": "", "dare_points": 0, "team_points": 0})
            record = hass.data["homemate_record"]
            day = post.today.isoformat()
            await record("meal", "test", day, day, True)
            assert not post.book.balance(who)
            rules = {key: {"xp": 15, "points": 5} for key in activity.LABELS}
            validated = activity.settings._ws_schema({"type":"homemate/activity","id":1,"rules":rules})
            hass.data[activity.KEY].rules = validated["rules"]
            for key in rules:
                await record(key, None, day, "automation", True)
                await asyncio.gather(record(key,"test",day,"a",True),record(key,"test",day,"a",True))
                await record(key,"test",day,"b",True)
            assert post.book.balance(who) == 20
            assert post.book.standing(post.today)[who]["xp"] == 60
            await record("meal", "test", day, "a", False)
            assert post.book.balance(who) == 15
            assert post.book.standing(post.today)[who]["xp"] == 45
            from custom_components.postmate import ws_do
            await record("pet", "test", day, "a", False)
            pet = post.book.save_pet({"name": "Test", "meals": ["12:00"]}, post.local)
            errors = []
            connection = SimpleNamespace(user=SimpleNamespace(id="test",is_admin=True,is_owner=True),
                send_error=lambda *args:errors.append(args),send_result=lambda *_:None)
            for on, expected in ((True,15),(True,15),(False,10)):
                await unwrap(ws_do)(hass, connection, {"id": 2, "action":"feed",
                    "data":{"id":pet,"meal":day+"T12:00","on":on}})
                assert not errors and post.book.balance(who)==expected, errors
            print("Fælles XP, dagsgrænse, fodring og fortrydelse OK",flush=True)
            from custom_components.homemate import automation
            from unittest.mock import patch, AsyncMock
            engine = hass.data[automation.KEY]
            uid = "test"
            called = []
            async def scene(call):
                called.append(call.data["entity_id"])
            hass.services.async_register("scene", "turn_on", scene)
            hass.states.async_set("scene.test", "off")
            hass.states.async_set("sensor.test_price", "1")
            rule = {"name":"Pris", "source":"sensor.test_price", "value":"0.5",
                    "op":"below", "scene":"scene.test", "condition":who, "equals":"home"}
            connection.user.is_active = True
            connection.user.permissions = SimpleNamespace(check_entity=lambda *_: True)
            connection.user.is_owner = False
            async def add_rule(raw):
                msg = automation.rules._ws_schema({"type":"homemate/rules","id":13,"action":"add","rule":raw})
                await unwrap(automation.rules)(hass, connection, msg)
            connection.user.is_admin = True
            await add_rule(rule)
            assert errors.pop()[1] == "denied"
            connection.user.is_admin = True
            connection.user.is_owner = True
            await add_rule(rule)
            assert not errors, errors
            async def change_rule(action, key):
                msg = automation.rules._ws_schema({"type":"homemate/rules","id":14,"action":action,"key":key})
                await unwrap(automation.rules)(hass, connection, msg)

            key = engine.rows[-1]["id"]
            await add_rule(dict(rule,name="Andet navn",value="0.50"))
            assert errors.pop()[1]=="invalid" and len(engine.rows)==1
            await asyncio.gather(change_rule("pause",key),change_rule("pause",key))
            assert not engine.rows[0]["enabled"]
            await asyncio.gather(change_rule("enable",key),change_rule("enable",key))
            assert engine.rows[0]["enabled"] and not errors
            async with engine.lock:
                waiting = asyncio.create_task(change_rule("pause",key))
                await asyncio.sleep(0)
                connection.user.is_owner = False
            await waiting
            assert errors.pop()[1]=="denied" and engine.rows[0]["enabled"]
            connection.user.is_owner = True
            with patch.object(hass.auth, "async_get_user", AsyncMock(return_value=connection.user)):
                hass.states.async_set("sensor.test_price", "0.3")
                await hass.async_block_till_done()
                assert called == ["scene.test"], (called, engine.results)
                hass.states.async_set("sensor.test_price", "0.2")
                await hass.async_block_till_done()
                assert len(called) == 1
                await add_rule(dict(name="Vask",source="sensor.test_price",op="is",value="done",
                                    task="Tøm vaskemaskinen",person=who,review="photo"))
                assert not errors, errors
                hass.states.async_set("sensor.test_price","done")
                await hass.async_block_till_done()
                assert any(t["review"]=="photo" and t["by"]==who for t in post.book.tasks.values()), engine.results
                assert await engine.execute(engine.rows[-1],connection.user) == "Opgaven er allerede åben"
                await add_rule(dict(name="Morgen",at="07:00",days="week",scene="scene.test",
                                    task="Pak taske",person=who))
                assert not errors, errors
                await engine.tick(datetime(2026,1,4,7))
                assert len(called)==1
                await engine.tick(datetime(2026,1,5,7))
                assert len(called)==2 and any(t["text"]=="Pak taske" for t in post.book.tasks.values())
                await add_rule(dict(name="Indkøb",at="15:00",days="fri",
                                    task="Tjek madplan",person=who))
                assert not errors, errors
                await engine.tick(datetime(2026,1,8,15))
                await engine.tick(datetime(2026,1,9,14,59))
                assert not any(t["text"]=="Tjek madplan" for t in post.book.tasks.values())
                await engine.tick(datetime(2026,1,9,15))
                assert sum(t["text"]=="Tjek madplan" for t in post.book.tasks.values())==1
                await add_rule(dict(name="Aften",at="20:00",days="all",scene="scene.test",
                                    task="Efter scene",person=who))
                combined = engine.rows[-1]["id"]
                async def pause_during_scene(call):
                    await change_rule("pause",combined)
                hass.services.async_register("scene","turn_on",pause_during_scene)
                await engine.tick(datetime(2026,1,9,20))
                assert not errors and not engine.rows[-1]["enabled"]
                assert not any(t["text"]=="Efter scene" for t in post.book.tasks.values())
                await change_rule("remove",combined)
                assert combined not in engine.last and combined not in engine.results
                hass.services.async_register("scene","turn_on",scene)
                await add_rule(dict(name="Efterår",at="02:30",days="all",scene="scene.test",
                                    task="Efter urændring",person=who))
                autumn = engine.rows[-1]["id"]
                before = len(called)
                with patch.object(engine, "create_task", AsyncMock(side_effect=RuntimeError)):
                    await engine.tick(datetime(2026,10,25,2,30))
                assert "Scene aktiveret · Opgave kunne ikke bekræftes" in engine.results[autumn]
                engine.last.pop(autumn)
                await engine.tick(datetime(2026,10,25,2,30,fold=1))
                assert len(called)==before+1
                await engine.tick(datetime(2026,10,26,2,30))
                assert len(called)==before+2
                await change_rule("remove",autumn)
                assert autumn not in engine.last_slot
                from custom_components.homemate import family as fam, club
                profiles = hass.data[fam.KEY][1]
                stock_rule = dict(name="Lav beholdning",stock="low",task="Tjek lager",person=who)
                await add_rule(stock_rule)
                assert errors.pop()[1]=="invalid"
                profiles[uid]="Test"
                await add_rule(dict(stock_rule,scene="scene.test"))
                assert errors.pop()[1]=="invalid"
                await add_rule(stock_rule)
                assert not errors,errors
                stock_id=engine.rows[-1]["id"]
                connection.user.system_generated=False
                with patch.object(hass.auth,"async_get_users",AsyncMock(return_value=[connection.user])):
                    async def inventory(op,**payload):
                        await unwrap(club.club)(hass,connection,{"id":44,"op":op,"view":"inventory","payload":payload})
                        await hass.async_block_till_done()
                        assert not errors,errors
                    await inventory("inventory",name="Ris",place="Skab",qty=4,minimum=2)
                    item=hass.data[club.KEY][1]["lists"][0]["id"]
                    await inventory("stock",id=item,qty=1,take=True)
                    assert stock_id not in engine.results
                    await inventory("stock",id=item,qty=1,take=True)
                    assert "Opgave oprettet" in engine.results[stock_id]
                    engine.last.pop(stock_id)
                    await inventory("stock",id=item,qty=1,take=True)
                    assert stock_id not in engine.last
                    await inventory("stock",id=item,qty=4,take=False)
                    assert stock_id not in engine.last
                    await inventory("erase",id=item)
                del profiles[uid]
                await change_rule("remove",stock_id)
                from custom_components.homemate.notify import quiet
                for start,end,expected in [(22,7,{22,23,*range(7)}),(8,11,{8,9,10}),(7,7,set())]:
                    assert {h for h in range(24) if quiet(dict(start=start,end=end),h)} == expected
            from custom_components.homemate import household
            results=[]
            connection.send_result=lambda _,value:results.append(value)
            budget={"revision":0,"limit":100000,"fixed":20000}
            await unwrap(household.household)(hass, connection, {"id":1,"budget":budget})
            assert results[-1]["budget"]["revision"]==1 and len(results[-1]["months"])==3
            await unwrap(household.household)(hass, connection, {"id":2,"budget":budget})
            assert errors.pop()[1]=="conflict"
            await unwrap(household.household)(hass, connection, {"id":3,"tablet":True})
            assert set(results[-1])=={"activity"} and len(results[-1]["activity"]["weeks"])==4
            connection.user.is_owner=False
            await unwrap(household.household)(hass, connection, {"id":4})
            assert results[-1]=={}
            await unwrap(household.household)(hass, connection, {"id":5,"budget":budget})
            assert errors.pop()[1]=="denied"
            print("Fælles budget, samtidige ændringer og tabletadgang OK",flush=True)
            print("AutomationMate adgang, prisgrænse, scene og opgave OK",flush=True)
            from custom_components.homemate import family
            connection.user.is_owner = False
            async def post_action(name, raw):
                await unwrap(ws_do)(hass, connection, {"id": 8, "action": name, "data": raw})
            item = {"item":{"name":"Biograftur", "price":23}}
            await post_action("item",item)
            assert errors.pop()[1] == "admin"
            await unwrap(family.access)(hass, connection, {"id": 7, "account":"test","areas":["shop"]})
            assert errors.pop()[1] == "denied"
            owner = SimpleNamespace(user=SimpleNamespace(is_owner=True),send_error=connection.send_error,send_result=connection.send_result)
            connection.user.name = "Test"
            connection.user.system_generated = False
            with patch.object(hass.auth,"async_get_users", AsyncMock(return_value=[connection.user])):
                await unwrap(family.access)(hass, owner, {"id":7, "account":"test","areas":["shop"]})
                connection.user.is_admin = False
                await post_action("item", item)
                assert not errors and any(x["name"]=="Biograftur" and x["price"]==23 for x in post.book.shop.values()), errors
                await post_action("settings", {"settings":{"daily_xp":99}})
                assert errors.pop()[1]=="admin"
                await unwrap(family.access)(hass, owner, {"id":7, "account":"test","areas":["xp"]})
                await post_action("item", item)
                assert errors.pop()[1]=="admin"
            print("HA-admin afvist, separat butiksadgang, ændring og tilbagekaldelse OK",flush=True)
            from io import BytesIO
            from PIL import Image
            from custom_components.postmate.book import BookError
            profile = "person.owner"
            hass.states.async_set(profile, "home", {"user_id":"account"})
            [review] = post.book.save_task({"text":"Kontrollér", "review":"photo","who":[who]}, profile,post.today)
            jpeg=BytesIO()
            Image.new("RGB",(8,8)).save(jpeg,"JPEG")
            photo=await post.save_photo(jpeg.getvalue(),who)
            try:
                await post._known(photo,profile)
            except BookError:
                pass
            else:
                raise AssertionError("En anden person brugte uploadet")
            from custom_components.homemate import notify
            inbox=hass.data[notify.KEY]
            accounts=[connection.user,SimpleNamespace(id="account",is_active=True,system_generated=False)]
            async def delivered(uid):
                async with asyncio.timeout(4):
                    while not inbox.data.get(uid,{}).get("items"):
                        await asyncio.sleep(.01)
                    return inbox.data[uid]["items"][0]
            with patch.object(hass.auth,"async_get_users",AsyncMock(return_value=accounts)):
                await post.move_task(review,"done",who,photo)
                notice=await delivered("account")
                assert "godkendelse" in notice["text"] and "Kontrollér" not in str(notice)
                assert not inbox.data.get("test",{}).get("items")
            pending=next(r for r in post.book.stars if r["task"]==review)
            assert pending["photo"]==photo and not post.book.task(review)["done"]
            public=post.public()
            assert any(r["photo"]==photo for r in post.seen_by(public,profile)["waiting"])
            assert not any(r["photo"] for r in post.seen_by(public,"person.other")["waiting"])
            with patch.object(hass.auth,"async_get_users",AsyncMock(return_value=accounts)):
                await post.approve(pending["id"],True,profile)
                assert "godkendt" in (await delivered("test"))["text"]
            assert post.book.task(review)["done"] and not pending["photo"]
            print("Billedets afsender, synlighed og godkendelse OK",flush=True)
            for name in ("Test Familie", "Test Firma"):
                flow = await hass.config_entries.flow.async_init("local_calendar",context={"source":"user"})
                result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"calendar_name":name})
                assert result["result"].state == config_entries.ConfigEntryState.LOADED, result
            await hass.async_block_till_done()
            result, denied = [], []
            user=SimpleNamespace(id="test-person",permissions=SimpleNamespace(check_entity=lambda *_: True))
            conn=SimpleNamespace(user=user,send_result=lambda _,value:result.append(value),
                send_error=lambda _,code,text:denied.append(code),context=lambda _:Context())
            grant=unwrap(appointments.grants)
            create=unwrap(appointments.create)
            await grant(hass,conn,{"id":1})
            assert not result[-1]["allowed"], result
            family="calendar.test_familie"
            assert family in result[-1]["options"],result
            event={"id":2,"calendar":family,"summary":"Fiktivt besøg","start":"2030-04-04T10:00","end":"2030-04-04T11:00"}
            await create(hass,conn,event)
            await grant(hass,conn,{"id":3,"allowed":[family]})
            await create(hass,conn,dict(event,calendar="calendar.test_firma"))
            await create(hass,conn,dict(event,end=event["start"]))
            await create(hass,conn,event)
            assert result[-1] is True, (result,denied)
            user.id="anden"
            await create(hass,conn,event)
            user.id="test-person"
            await grant(hass,conn,{"id":4,"allowed":[]})
            await create(hass,conn,event)
            assert denied==["denied","denied","time","denied","denied"],denied
            for entity,count in [(family,1),("calendar.test_firma",0)]:
                rows=await hass.data[DATA_COMPONENT].get_entity(entity).async_get_events(
                    hass,datetime(2030,4,4,tzinfo=timezone.utc),datetime(2030,4,5,tzinfo=timezone.utc))
                assert len(rows)==count,rows
            from unittest.mock import patch, AsyncMock
            import httpx
            feed="\r\n".join(["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//HomeMate//DK","BEGIN:VEVENT","UID:abc@example.invalid","DTSTAMP:20300101T100000Z","DTSTART:20300404T070000Z","DTEND:20300404T080000Z","SUMMARY:Testvagt","END:VEVENT","END:VCALENDAR",""])
            response=httpx.Response(200,content=feed,request=httpx.Request("GET","https://example.invalid/test.ics"))
            with patch("homeassistant.components.remote_calendar.config_flow.get_calendar",AsyncMock(return_value=response)), patch("homeassistant.components.remote_calendar.coordinator.get_calendar",AsyncMock(return_value=response)):
                flow=await hass.config_entries.flow.async_init("remote_calendar",context={"source":"user"})
                result=await hass.config_entries.flow.async_configure(flow["flow_id"],{"calendar_name":"Test ICS","url":"https://example.invalid/test.ics","verify_ssl":True})
                assert result["result"].state==config_entries.ConfigEntryState.LOADED, result
                await hass.async_block_till_done()
                ics="calendar.test_ics"
                rows=await hass.data[DATA_COMPONENT].get_entity(ics).async_get_events(hass,datetime(2030,4,4,tzinfo=timezone.utc),datetime(2030,4,5,tzinfo=timezone.utc))
                assert rows[0].summary=="Testvagt"
                assert ics not in appointments.destinations(hass,user)
                await grant(hass,conn,{"id":5,"allowed":[ics]})
                assert denied[-1]=="denied" and len(denied)==6
                print("ICS læses og er skrivebeskyttet")
            print("Kalenderrettigheder og oprettelse OK")
        print("PASS", flush=True)
    finally:
        await hass.async_stop(force=True)

logging.basicConfig(level=logging.ERROR)
asyncio.run(main())
