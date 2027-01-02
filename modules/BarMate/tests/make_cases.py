"""Laver cases.json: tilfældige hylder regnet ud i Python, som JavaScript skal være enig i."""

import json
import random
from pathlib import Path

from custom_components.barmate.bar import Bar, guess, load_catalog

NAMES = """Fine XO|Ron Zacapa Centenario 23|Gin Mare|Tanqueray No. TEN
Jack Daniel's Old No. 7|Bols Blue Curaçao|Martini Extra Dry
Mückstein 80 Inländerrom|Glengarry Highland Single Malt
Jägermeister|Cointreau L'Unique|Blandy's Rich Madeira|Baileys Irish Cream|Stroh Jagertee
Marsala Superiore|Koskenkorva Mojito|Koskenkorva Vodka|Bacardi Gold|Bacardi|Southern Comfort
Fine Old Tawny|Rémy Martin VSOP|Bottega Limoncino|Ron Pampero Blanco|Ginger beer|limesaft|LIME
Fever-Tree Tonic|rom|Coca-Cola|Original|Romance|Ginseng|Æblejuice|piskefløde|7 Up|Maker’s Mark
Hindbærsirup|Monin Triple Sec|Mango|Schweppes Lemon|Gin & Tonic"""

DISHES = ["Laks med dild", "Bøf med løg", "Tacos", "Pandekager", "Grød", "Kylling i karry", "Salat"]


def main() -> None:
    catalog = load_catalog()
    rng = random.Random(7)
    kinds = catalog["kinds"]
    plans = []
    for _ in range(150):
        items = []
        for n, kind in enumerate(rng.sample(list(kinds), rng.randint(30, 66))):
            for copy in range(rng.choice([1, 1, 2])):
                size = kinds[kind]["size"]
                some = [0, 1, 2, 3.5, 10, 35, size, size * 2] if size > 1 else [0, 1, 2, 5]
                left = rng.choice(some)
                row = {"id": f"i{n}-{copy}", "name": kind, "kind": kind}
                items.append({**row, "size": size, "left": left})
                if rng.random() < 0.1:
                    items[-1]["keep"] = True
                if rng.random() < 0.4:
                    items[-1]["price"] = rng.randint(50, 400)
        bar = Bar(catalog, {"items": items})
        recipe, servings = rng.choice(catalog["recipes"]), rng.choice([1, 1, 2, 3, 6])
        plan = bar.plan(recipe, servings)
        dish = rng.choice(DISHES)
        food = bar.pair_food(dish)
        fit = food and [food["bottle"] and food["bottle"]["id"], [r["id"] for r in food["drinks"]]]
        row = {"recipe": recipe["id"], "servings": servings, "items": items}
        plans.append({**row, **plan, "dish": dish, "food": fit})
    names = [n for line in NAMES.split("\n") for n in line.split("|")]
    parties = []
    for case in plans[:60]:
        chosen = rng.sample(catalog["recipes"], rng.choice([1, 2, 3]))
        guests, per = rng.randint(1, 20), rng.randint(1, 5)
        total, many = guests * per, len(chosen)
        drinks = [(r, total // many + (n < total % many)) for n, r in enumerate(chosen)]
        plan = Bar(catalog, {"items": case["items"]}).party([d for d in drinks if d[1]])
        row = {"items": case["items"], "recipes": [r["id"] for r in chosen]}
        parties.append({**row, "guests": guests, "per": per, **plan})
    out = {"guess": [[n, guess(catalog, n)] for n in names], "plan": plans, "party": parties}
    path = Path(__file__).parent / "cases.json"
    path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
