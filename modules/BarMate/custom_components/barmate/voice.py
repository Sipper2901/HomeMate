"""Tal til baren gennem Home Assistants Assist: "Hvad kan jeg lave i baren?" """

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from homeassistant.core import CALLBACK_TYPE, Context, callback
from homeassistant.helpers.script import ScriptRunResult
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.trigger import async_initialize_triggers

from .bar import BarError, norm
from .const import DOMAIN

if TYPE_CHECKING:
    from .coordinator import BarMate

_LOGGER = logging.getLogger(__name__)
MAX_SPOKEN = 5

# Hvad der menes -> sætninger på dansk og engelsk
SENTENCES: dict[str, list[str]] = {
    "ready": [
        "(hvad|hvilke drinks) kan (jeg|vi) (lave|drikke|mixe) i baren",
        "hvilke drinks kan (jeg|vi) (lave|mixe) [lige nu|i aften]",
        "what [drinks] can (i|we) (make|mix) (at|in|from) the bar",
        "(what|which) drinks can (i|we) (make|mix) [right now|tonight]",
    ],
    "spin": [
        "(drej|spin) lykkehjulet",
        "vælg en drink [til (mig|os)]",
        "spin the (drink|drinks|bar) wheel",
        "(pick|choose) a drink [for (me|us)]",
    ],
    "how": [
        "hvordan (laver|mixer) (jeg|man|vi) [en|et] {drink} i baren",
        "hvad (er der|skal der) i [en|et] {drink} drink",
        "how do (i|you|we) (make|mix) [a|an] {drink} (at|in) the bar",
        "what goes in[to] [a|an] {drink} drink",
    ],
    "pair": [
        "hvad (skal|kan) (jeg|vi) drikke til {dish}",
        "hvilken vin passer til {dish}",
        "what (should|can) (i|we) drink with {dish}",
        "(what|which) wine goes with {dish}",
    ],
    "first": [
        "(hvad|hvilken flaske) skal drikkes først",
        "(what|which bottle) should (i|we) drink first",
    ],
    "open": ["åbn baren", "open the bar"],
    "close": ["luk baren", "close the bar"],
}

SAY = {
    "ready": ("I kan lave {n}: {x}.", "You can make {n}: {x}."),
    "drinks": ("{n} drinks", "{n} drinks"),
    "drink": ("1 drink", "1 drink"),
    "more": ("{x} og {n} mere", "{x} and {n} more"),
    "nothing": (
        "Hylden rækker ikke til en drink lige nu.",
        "There isn't enough on the shelf for a drink right now.",
    ),
    "spin": ("Hjulet siger {x}!", "The wheel says {x}!"),
    "how": ("Til {x} skal du bruge {y}.", "For {x} you need {y}."),
    "unknown": ("Den drink kender jeg ikke.", "I don't know that drink."),
    "pair": ("Til {d} passer din {x} godt.", "Your {x} goes well with {d}."),
    "pair_drink": ("Til {d} passer {x} godt.", "{x} goes well with {d}."),
    "pair_none": (
        "Der står ikke noget i baren, der passer til {d}.",
        "Nothing in the bar goes with {d}.",
    ),
    "first": (
        "Drik {x} først. Den blev åbnet for {n} dage siden.",
        "Drink {x} first. It was opened {n} days ago.",
    ),
    "first_today": ("{x} blev åbnet i dag.", "{x} was opened today."),
    "first_1": (
        "Drik {x} først. Den blev åbnet i går.",
        "Drink {x} first. It was opened yesterday.",
    ),
    "first_none": (
        "Jeg ved ikke af nogen åbne flasker, der haster.",
        "I don't know of any open bottles that are urgent.",
    ),
    "open": ("Baren er åben.", "The bar is open."),
    "close": ("Baren er lukket.", "The bar is closed."),
    "failed": ("Det gik galt i baren.", "Something went wrong at the bar."),
}


class Voice:
    """Lytter, så længe stemmestyring er slået til."""

    def __init__(self, mate: BarMate) -> None:
        self.mate = mate
        self._unsub: list[CALLBACK_TYPE] = []
        self._run = 0

    @callback
    def listen(self) -> None:
        self.stop()
        if self.mate.settings["voice"]:
            run = self._run

            async def add(_hass: Any) -> None:
                await self._add(run)

            self._unsub.append(async_at_started(self.mate.hass, add))

    @callback
    def stop(self) -> None:
        self._run += 1  # en lytter, der stadig er ved at blive sat op, må ikke blive hængende
        for unsub in self._unsub:
            unsub()
        self._unsub = []

    async def _add(self, run: int) -> None:
        hass = self.mate.hass
        if run != self._run or "conversation" not in hass.config.components:
            return
        triggers = [
            {"platform": "conversation", "command": lines, "id": what}
            for what, lines in SENTENCES.items()
        ]
        unsub = await async_initialize_triggers(
            hass, triggers, self._heard, DOMAIN, "BarMate", _LOGGER.log
        )
        if unsub is None:
            return
        if run != self._run:
            unsub()
            return
        self._unsub.append(unsub)

    async def _heard(
        self, run_variables: dict[str, Any], context: Context | None = None
    ) -> ScriptRunResult:
        trigger = run_variables["trigger"]
        try:
            reply = await self.answer(trigger["id"], dict(trigger.get("slots") or {}))
        except Exception:
            _LOGGER.exception("Uventet fejl ved en stemmekommando")
            reply = self.say("failed")
        return ScriptRunResult(reply, None, {})

    def say(self, key: str, **values: Any) -> str:
        text = SAY[key][0 if self.mate.language() == "da" else 1]
        for name, value in values.items():
            text = text.replace(f"{{{name}}}", str(value))
        return text[:1].upper() + text[1:]

    def _list(self, names: list[str]) -> str:
        if len(names) < 2:
            return "".join(names)
        word = "og" if self.mate.language() == "da" else "and"
        return f"{', '.join(names[:-1])} {word} {names[-1]}"

    async def answer(self, what: str, slots: dict[str, Any]) -> str:
        mate = self.mate
        if what == "ready":
            names = [mate.title(r) for r in mate.ready()]
            if not names:
                return self.say("nothing")
            count = self.say("drink") if len(names) == 1 else self.say("drinks", n=len(names))
            rest = len(names) - MAX_SPOKEN
            heard = (
                self.say("more", x=", ".join(names[:MAX_SPOKEN]), n=rest)
                if rest > 0
                else self._list(names)
            )
            return self.say("ready", n=count, x=heard)
        if what == "spin":
            try:
                return self.say("spin", x=mate.title(mate.spin()))
            except BarError:
                return self.say("nothing")
        if what == "how":
            try:
                recipe = mate.bar.find_recipe(str(slots.get("drink", "")))
            except BarError:
                return self.say("unknown")
            language = "da" if mate.language() == "da" else "en"
            kinds = mate.catalog["kinds"]
            needs = [kinds[i[0]][language].lower() for i in recipe["ing"] if i[0] in kinds]
            return self.say("how", x=mate.title(recipe), y=self._list(needs))
        if what == "pair":
            dish = norm(str(slots.get("dish", "")))
            fit = mate.bar.pair_food(dish, mate.extra)
            if fit is None:
                return self.say("pair_none", d=dish)
            if fit["bottle"]:
                return self.say("pair", d=dish, x=fit["bottle"]["name"])
            return self.say("pair_drink", d=dish, x=mate.title(fit["drinks"][0]))
        if what == "first":
            if not (first := mate.drink_first()):
                return self.say("first_none")
            item, days = first[0]
            key = {0: "first_today", 1: "first_1"}.get(days, "first")
            return self.say(key, x=item["name"], n=days)
        await mate.set_open(what == "open")
        return self.say(what)
