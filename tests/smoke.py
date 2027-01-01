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
    phase = sys.argv[1]
    assert phase in ("install", "start", "restart")
    assert (directory / "custom_components/homemate/pakke").is_dir()
    assert (directory / ".homemate-test").is_file()
    if phase == "install":
        assert not (directory / ".storage").exists()
    sys.path.insert(0, str(directory))
    hass = HomeAssistant(str(directory))
    loader.async_setup(hass)
    hass.config.skip_pip = True
    await bootstrap.async_from_config_dict({"homeassistant":{"latitude":55,"longitude":12,"time_zone":"Europe/Copenhagen","elevation":1,"unit_system":"metric"}}, hass)
    try:
        from custom_components.homemate import MODULES
        if phase == "restart":
            options = hass.config_entries.options
            entry = hass.config_entries.async_entries("homemate")[0]
            form = await options.async_init(entry.entry_id)
            assert form["type"] == FlowResultType.FORM
            assert len(hass.config_entries.async_entries("homemate")) == 1
        if phase == "install":
            flow = await hass.config_entries.flow.async_init("homemate", context={"source":"user"})
            result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"modules":list(MODULES[:-1])})
            assert result["result"].state == config_entries.ConfigEntryState.LOADED, result
            assert not (directory / "custom_components" / MODULES[-1]).exists()
            options = hass.config_entries.options
            flow = await options.async_init(result["result"].entry_id)
            more = await options.async_configure(flow["flow_id"], {"modules":[MODULES[-1]]})
            assert more["type"] == FlowResultType.CREATE_ENTRY, more
            assert all((directory / "custom_components" / d / "manifest.json").is_file() for d in MODULES)
            print("Installation OK")
            return
        assert hass.config_entries.async_entries("homemate")[0].state == config_entries.ConfigEntryState.LOADED
        for domain in MODULES if phase == "start" else ():
            flow = await hass.config_entries.flow.async_init(domain,context={"source":"user"})
            print(domain,flow["type"],flush=True)
            assert flow["type"] in (FlowResultType.FORM, FlowResultType.MENU)
            data = {"adults": "Alex"} if domain == "menumate" else {}
            result = await hass.config_entries.flow.async_configure(flow["flow_id"], data)
            entry = result["result"]
            print(domain, entry.state,flush=True)
            assert entry.state == config_entries.ConfigEntryState.LOADED
        from homeassistant.components.frontend import DATA_PANELS
        panels = hass.data[DATA_PANELS]
        assert panels["homemate"].sidebar_title == "HomeMate"
        assert all(panels[d].sidebar_title is None for d in MODULES if d != "menumate")
        from custom_components.homemate import modules, MODULES
        from types import SimpleNamespace
        for admin in (True, False):
            status = {}
            connection = SimpleNamespace(user=SimpleNamespace(is_admin=admin, permissions=SimpleNamespace(check_entity=lambda *_: admin)), send_result=lambda _, value: status.update(value))
            modules(hass, connection, {"id": 1})
            assert ("price_entity" in status["wattmate"]) == admin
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
