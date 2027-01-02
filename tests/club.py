"""Run in HA's virtualenv with python tests/club.py."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import homeassistant
from custom_components.homemate.club import change, snapshot, record, totals


class Club(unittest.TestCase):
    def setUp(self):
        self.data = {}
        self.members = {"a": "Alex", "b": "Bo"}
        self.day = "2027-01-01"

    def act(self, op, uid="a", **payload):
        change(self.data, uid, self.members, ["tasks", "xp", "family"] if uid == "a" else [], op, payload, self.day)

    def read(self, uid="a"):
        return snapshot(self.data, uid, self.members, ["tasks", "xp", "family"] if uid == "a" else [], {})

    def test_family_week(self):
        from datetime import datetime
        from custom_components.homemate.club import family_week
        now = datetime.fromisoformat("2027-12-30T14:00:00+01:00")
        trip = dict(day="2028-01-01",at="14:30",name="Privat sted",driver=None,kind="Afhentning",declined=[])
        data = {"rides":[trip,dict(trip,driver="b"),dict(trip,declined=["a"]),
                         dict(trip,day="2027-12-30",at="13:30")],
                "kitchen":[dict(type="plan",day="2028-01-01",name="Privat",done=[False,True])],
                "lists":[dict(type="birthday",day="1990-01-05",name="Privat"),
                         dict(type="birthday",day="1991-01-06",name="Privat"),
                         dict(type="travel",day="2028-01-04",name="Privat"),
                         dict(type="inventory",qty=1,minimum=1,name="Privat")]}
        def read(uid="a",**options):
            return family_week(data,uid,self.members,options,now)["week"]
        self.assertEqual(len(read(rides=True)),1)
        self.assertEqual(sum(r["mine"] for r in read("b",rides=True)),1)
        rows=read(rides=True,meals=True,birthday=True,travel=True,inventory=True)
        self.assertEqual(len(rows),5)
        self.assertNotIn("Privat",str(rows))
        self.assertEqual(read(meals=True),[dict(day="2028-01-01",source="meals",count=1)])
        self.assertEqual(read(birthday=True),[dict(day="2028-01-05",source="birthday",count=1)])
        with self.assertRaises(ValueError):
            read("c",meals=True)
        with self.assertRaises(ValueError):
            read(wishes=True)
        with self.assertRaises(ValueError):
            read(rides=1)

    def test_wall_privacy(self):
        data = {"users":{"a":{"rows":[{"name":"Privat"}],"room":{"place":1}}},
                "rows":[{"type":"care","day":"2099-01-01","name":"Foder","notes":["Skjult"]},
                        {"type":"event","name":"Skjult"}],
                "kitchen":[{"type":"plan","day":"2099-01-01","name":"Suppe","items":["Skjult"]},
                           {"type":"dish","name":"Skjult"}]}
        def wall(view, uid="a"):
            return snapshot(data,uid,self.members,[],{},view)
        self.assertEqual(wall("wall_setup"),{"rows":[],"room":{"place":1}})
        self.assertEqual(wall("wall_count"),{"tasks":1,"meals":1,"member":True})
        self.assertEqual(wall("wall_count","c"),{"tasks":0,"meals":0,"member":False})
        shared=wall("wallmate")
        self.assertEqual(shared["kitchen"][0]["name"],"Suppe")
        self.assertNotIn("Privat",str(shared))
        self.assertNotIn("Skjult",str(shared))
        self.assertFalse(wall("wallmate","c")["rows"])

    def test_challenge(self):
        with self.assertRaises(ValueError):
            self.act("challenge", "b", name="Gå", target=2, reward="Film")
        self.act("challenge", name="Gå", target=2, reward="Film")
        key = self.read()["rows"][0]["id"]
        self.act("step", id=key)
        with self.assertRaises(ValueError):
            self.act("step", id=key)
        self.act("step", "b", id=key)
        self.assertEqual(self.read()["xp"], 20)
        self.assertEqual(self.read("b")["points"], 10)
        self.assertEqual(len(self.read()["medals"]), 1)
        self.act("comment", "b", id=key, text="Hurra")
        self.act("react", id=key)
        self.assertEqual(self.read("b")["rows"][0]["likes"], 1)

    def test_menu(self):
        for bad in (dict(minutes=0),dict(price=-1),dict(portions=True)):
            with self.assertRaises(ValueError):
                self.act("dish", name="Suppe", items="Løg", **bad)
        self.act("dish", name="Suppe", items="Løg, vand, Løg", minutes=25, price=40, portions=4)
        self.assertEqual(self.read()["kitchen"][0]["minutes"],25)
        key = self.read()["kitchen"][0]["id"]
        self.act("vote", "b", id=key)
        self.assertEqual(self.read()["kitchen"][0]["votes"], 1)
        self.act("plan", id=key, day=self.day)
        plan = self.read()["kitchen"][0]
        self.assertEqual(plan["items"], ["Løg", "vand"])
        self.act("check", "b", id=plan["id"], index=1, done=True)
        self.assertEqual(self.read()["kitchen"][0]["done"], [True, False])
        with self.assertRaises(ValueError):
            self.act("plan", id=key, day=self.day)

    def test_lists(self):
        for kind in ("garden", "clean"):
            self.act(kind, name="Vask", place="Stue", interval=7, day=self.day)
            key = self.read()["lists"][0]["id"]
            self.act("finish", "b", id=key)
            self.assertEqual(self.read()["lists"][0]["day"], "2027-01-08")
            with self.assertRaises(ValueError):
                self.act("finish", id=key)
        self.act("inventory", name="Ris", place="Køkken", qty=3, minimum=1)
        key = self.read()["lists"][0]["id"]
        self.act("stock", "b", id=key, qty=3, take=True)
        with self.assertRaises(ValueError):
            self.act("stock", "b", id=key, qty=1, take=True)
        self.act("travel", name="Rom", day=self.day, items="Pas, pung")
        self.act("pack", "b", id=self.read()["lists"][0]["id"], index=1, packed=True)
        self.assertEqual(self.read()["lists"][0]["packed"], {"1": "Bo"})
        self.act("birthday", name="Bo", day="2000-02-29")
        self.act("memory", name="Tur", day=self.day, story="Havet")
        self.act("energy", name="LED", day=self.day, before=20, after=10, price=250)
        self.assertFalse(self.read("other").get("lists"))

    def test_quiz(self):
        self.act("fun", name="2 + 2", answer="Fire")
        quiz = self.read("b")["lists"][0]
        self.assertNotIn("answer", quiz)
        self.act("answer", "b", id=quiz["id"], answer="fire")
        self.assertTrue(self.read("b")["lists"][0]["correct"])
        with self.assertRaises(ValueError):
            self.act("answer", "b", id=quiz["id"], answer="fire")

    def test_statistics(self):
        from datetime import date
        first = date(2027, 1, 1)
        record(self.data, "event", {}, first)
        record(self.data, "reserve", {}, first)
        record(self.data, "step", {}, first)
        self.assertEqual(totals(self.data, first), {"Holdånd": 1})
        self.assertEqual(totals(self.data, date(2027, 1, 29)), {})

    def test_wallet(self):
        self.act("allowance", account="b", amount=20)
        self.act("spend", "b", amount=5)
        key = self.read()["pending"][0]["id"]
        with self.assertRaises(ValueError):
            self.act("approve", "b", id=key)
        self.act("approve", id=key)
        with self.assertRaises(ValueError):
            self.act("approve", id=key)
        self.assertEqual(self.read("b")["balance"], 15)
        self.data["users"]["b"]["xp"] = 20
        self.act("exchange", "b", amount=2)
        self.act("approve", id=self.read()["pending"][0]["id"])
        self.assertEqual(self.read("b")["points"], 0)
        self.assertEqual(self.read("b")["balance"], 17)
        with self.assertRaises(ValueError):
            self.act("exchange", "b", amount=1)

    def test_wish(self):
        self.act("wish", name="Cykel")
        before = self.read()
        key = before["wishes"][0]["id"]
        self.act("reserve", "b", id=key)
        self.assertEqual(before, self.read())
        self.assertTrue(self.read("b")["wishes"][0]["reserved"])
        with self.assertRaises(ValueError):
            self.act("reserve", "b", id=key)
        self.act("reserve", "b", id=key, cancel=True)
        self.assertFalse(self.read("b")["wishes"][0]["taken"])

    def test_visibility(self):
        self.act("event", name="Hemmelig", day=self.day)
        self.assertFalse(self.read("b")["personal"])
        self.act("care", name="Vand", day=self.day)
        key = self.read()["rows"][0]["id"]
        self.act("done", "b", id=key)
        with self.assertRaises(ValueError):
            self.act("done", id=key)
        self.assertFalse(self.read("other")["rows"])
        with self.assertRaises(ValueError):
            self.act("remove", "other", id=key)


class Music(unittest.IsolatedAsyncioTestCase):
    async def test_timers(self):
        from inspect import unwrap
        from types import SimpleNamespace as Obj
        from unittest.mock import AsyncMock, Mock
        from datetime import timedelta
        from custom_components.homemate import music

        now = music.dt.utcnow()
        user = Obj(id="a", is_active=True, system_generated=False, permissions=Mock())
        user.permissions.check_entity.return_value = True
        hass = Obj(data={}, states=Mock(), auth=Obj(async_get_user=AsyncMock(return_value=user)),
                   services=Obj(async_call=AsyncMock()))
        hass.states.get.return_value = Obj(state="playing", attributes={"supported_features": 16385})
        engine = hass.data[music.KEY] = music.Timers(hass, AsyncMock(), [])
        conn = Obj(user=user, send_result=Mock(), send_error=Mock())
        command = unwrap(music.timers)
        plan = dict(entity="media_player.a", at=int(now.timestamp())+20, action="wake")
        await command(hass, conn, dict(id=1, schedule=plan))
        await command(hass, conn, dict(id=2, schedule=plan))
        self.assertEqual(len(engine.rows), 1)
        await engine.tick(now + timedelta(seconds=22))
        self.assertEqual(hass.services.async_call.await_args.args[1], "media_play")
        self.assertEqual(hass.services.async_call.await_args.kwargs["context"].user_id, "a")
        await command(hass, conn, dict(id=3, schedule={**plan,"action":"pause"}))
        user.permissions.check_entity.return_value = False
        await engine.tick(now + timedelta(seconds=23))
        hass.services.async_call.assert_awaited_once()
        await command(hass, conn, dict(id=4, schedule=plan))
        conn.send_error.assert_called_once()
        self.assertFalse(engine.rows)


class Notifications(unittest.IsolatedAsyncioTestCase):
    async def test_family_push(self):
        from types import SimpleNamespace
        from unittest.mock import AsyncMock
        from custom_components.homemate import family, notify

        user = SimpleNamespace(id="b", is_active=True, is_owner=True, system_generated=False)
        services = SimpleNamespace(async_services=lambda: {"notify": {"mobile_app_test": {}}},
                                   async_call=AsyncMock())
        hass = SimpleNamespace(data={family.KEY: (None, {"b": "Bo"})}, services=services,
                               auth=SimpleNamespace(async_get_users=AsyncMock(return_value=[user])))
        box = notify.Inbox(hass, AsyncMock(), {"b": {"club": True, "phone": "mobile_app_test",
                                                      "start": 0, "end": 0}})
        hass.data[notify.KEY] = box
        for topic in ["MenuMate", "PetMate"]:
            await notify.family_update(hass, topic, "a")
        self.assertEqual(len(box.data["b"]["items"]), 2)
        services.async_call.assert_awaited_once()
        self.assertNotIn("MenuMate", str(services.async_call.await_args))
        box.data["b"]["club"] = False
        await notify.family_update(hass, "Holdånd", "a")
        self.assertEqual(len(box.data["b"]["items"]), 2)


if __name__ == "__main__":
    unittest.main()
