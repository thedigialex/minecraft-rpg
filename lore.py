"""Recipe books hidden in structure chests. Carrying one teaches its recipes; new players only get a handbook."""
import json
import os

import minions
from classes import CLASSES, EMBLEMS, JOB_LEVELS, LORE_BOOKS, SEALS, plus_words, seal_name

AUTHORS = {"arms": "Old Master Varric", "seals": "The Last Archivist", "golems": "Tinker Odalys",
           "stations": "Foreman Brask"}
COLORS = {"arms": "red", "seals": "light_purple", "golems": "gold", "stations": "aqua"}

# vanilla chest table -> {book: % chance per chest}
CHESTS = {
    "simple_dungeon": {"arms": 20, "golems": 15},
    "abandoned_mineshaft": {"arms": 10, "golems": 12, "stations": 10},
    "pillager_outpost": {"arms": 25},
    "village/village_weaponsmith": {"arms": 30},
    "village/village_fletcher": {"arms": 25},
    "village/village_temple": {"arms": 25},
    "village/village_toolsmith": {"golems": 20, "stations": 30},
    "village/village_mason": {"stations": 25},
    "village/village_fisher": {"stations": 25},
    "village/village_butcher": {"stations": 20},
    "village/village_plains_house": {"stations": 10},
    "village/village_taiga_house": {"stations": 10},
    "village/village_savanna_house": {"stations": 10},
    "village/village_snowy_house": {"stations": 10},
    "village/village_desert_house": {"stations": 10},
    "shipwreck_supply": {"stations": 15},
    "trial_chambers/supply": {"golems": 15},
    "trial_chambers/corridor": {"golems": 10},
    "ruined_portal": {"golems": 10},
    "stronghold_library": {"seals": 50, "arms": 20},
    "stronghold_corridor": {"seals": 10},
    "woodland_mansion": {"seals": 30},
    "ancient_city": {"seals": 20},
    "desert_pyramid": {"seals": 12},
    "jungle_temple": {"seals": 20},
    "bastion_treasure": {"seals": 30},
    "end_city_treasure": {"seals": 20},
}

WEAPON_WORDS = {
    "Apprentice Staff (Mage)": "an amethyst shard in the top-right corner, then 2 sticks on the diagonal down to the bottom-left.",
    "Training Blade (Warrior)": "2 iron ingots on the diagonal from the top-right, a stick in the bottom-left corner.",
    "Hunter's Bow (Hunter)": "a bow in the centre, string on both sides, leather above and below, corners empty.",
}
STATION_TOOL = {"mining": "iron pickaxe", "lumber": "iron axe", "farming": "iron hoe", "fishing": "fishing rod",
                "digging": "iron shovel", "hunting": "iron sword"}
STATION_MAT = {"mining": "cobblestone", "lumber": "logs (any)", "farming": "wheat", "fishing": "string",
               "digging": "gravel", "hunting": "bones"}


def t(text, color="black", bold=False, italic=False):
    c = {"text": text, "color": color}
    if bold:
        c["bold"] = True
    if italic:
        c["italic"] = True
    return c


def page(title, *parts):
    return ["", t(title + "\n\n", "dark_blue", True), *parts]


def dark(color):
    return {"light_purple": "dark_purple", "green": "dark_green", "red": "dark_red", "aqua": "dark_aqua",
            "gold": "gold", "yellow": "gold", "white": "dark_gray"}.get(color, color)


def book_pages(book):
    if book == "arms":
        out = [page(LORE_BOOKS[book], t("Three paths are open to those who would fight. Carve the emblem of your path, "
                                        "hold it up, and it will claim you.\n\n", italic=True),
                    t("Changing path later means starting over.", "dark_gray"))]
        for cname, c in CLASSES.items():
            out.append(page(f"{c['jobs'][0]} Emblem", t(plus_words(EMBLEMS[cname]) + ".\n\n"),
                            t(c["blurb"], "dark_gray")))
        out.append(page("Starter weapons", *[x for name, words in WEAPON_WORDS.items()
                                             for x in (t(name + ": ", dark(COLORS[book]), True), t(words + "\n\n"))]))
        return out
    if book == "seals":
        out = [page(LORE_BOOKS[book], t("A path is walked in three steps. Each step is sealed with a token "
                                        "of what was overcome.\n\n", italic=True),
                    t(f"A seal opens a choice of paths: the first at class level {JOB_LEVELS[1]}, "
                      f"the second at {JOB_LEVELS[2]}.", "dark_gray"))]
        for cname, c in CLASSES.items():
            out.append(page(f"Path of the {c['jobs'][0]}", *[x for tier, lv in JOB_LEVELS.items() for x in (
                t(f"{seal_name(cname, tier)} (Lv {lv})\n", dark(c["color"]), True),
                t(plus_words(SEALS[(cname, tier)]) + ".\n"),
                t(" / ".join(p["name"] for p in c["paths"][tier]) + "\n\n", "dark_gray"))]))
        return out
    if book == "golems":
        out = [page(LORE_BOOKS[book], t("Copper remembers lightning. Give it a soul to hold the spark, "
                                        "and it will work for you without rest.\n\n", italic=True)),
               page("Copper Minion", t("Lightning rod on top.\nSoul sand in the centre.\n"
                                       "Copper ingots in the other 5 slots; top corners empty.\n\n"),
                    t("Right-click a work station with it.", "dark_gray"))]
        lines = []
        for tr in minions.TIERS[1:]:
            prev = minions.TIERS[tr[1] - 2][2]
            lines += [t(f"{tr[2]}: ", dark(tr[3]), True),
                      t(f"{prev} Minion in the centre, 8 {tr[7].split(':')[1].replace('_', ' ')} around it.\n\n")]
        out.append(page("Upgrades", *lines))
        out.append(page("Speed", *[t(f"{tr[2]}: every {tr[4] // 20}s\n") for tr in minions.TIERS],
                        t("\nA Netherite Minion finds the rarest things even without a tool.", "dark_gray")))
        return out
    out = [page(LORE_BOOKS[book], t("Every station is a barrel with the right tool set on top, "
                                    "packed round with the stuff of the trade.\n\n", italic=True),
                t("Barrel in the centre, tool above it, 7 of the material in every other slot.", "dark_gray"))]
    items = list(minions.STATIONS.items())
    for i in range(0, len(items), 3):
        out.append(page("Stations", *[x for sid, st in items[i:i + 3] for x in (
            t(st["name"] + "\n", dark(COLORS[book]), True),
            t(f"{STATION_TOOL[sid]} on top, {STATION_MAT[sid]} around\n\n"))]))
    out.append(page("Tools", t("Hand the golem a tool of its trade. Better material, better finds: "
                               "wood/gold, stone/copper, iron, diamond, netherite.\n\nEfficiency makes it faster. "
                               "An empty hand takes the tool back.")))
    return out


def handbook_pages():
    where = {"arms": "dungeons, villages, outposts", "seals": "strongholds, mansions, temples, bastions",
             "golems": "dungeons, mineshafts, trial chambers", "stations": "villages, shipwrecks, mineshafts"}
    return [
        page("RPG Handbook", t("Skills, classes and minions.\n\n"),
             t("Menu: type /trigger rpg.menu\n\n", "dark_gray"),
             t("Your skills grow as you mine, chop, dig, farm, fish and fight. Each level unlocks perks.", "dark_gray")),
        page("Classes", t("Pick a class by crafting its emblem and right-clicking it. Seals let you choose a path "
                          f"at class level {JOB_LEVELS[1]} and {JOB_LEVELS[2]}. Every level gives a skill point.\n\n"),
             t("Minions are copper golems that work a station and fill its barrel.", "dark_gray")),
        page("Lost recipes", t("The recipes are written in old books. Carry one to learn it.\n\n"),
             *[x for b, name in LORE_BOOKS.items() for x in (t(name + "\n", dark(COLORS[b]), True),
                                                             t(where[b] + "\n", "dark_gray"))]),
    ]


def book_components(title, author, pages, color, lore_id=None):
    comps = {"minecraft:written_book_content": {"title": title, "author": author, "pages": pages, "resolved": True},
             "minecraft:item_name": {"text": title, "color": color}}
    if lore_id:
        comps["minecraft:custom_data"] = {"rpg_lore": lore_id}
        comps["minecraft:enchantment_glint_override"] = True
    return comps


def book_entry(comps, weight=None):
    e = {"type": "minecraft:item", "name": "minecraft:written_book",
         "modifier": {"type": "minecraft:set_components", "components": comps}}
    if weight is not None:
        e["weight"] = weight
    return e


def groups(recipes):
    def pick(*prefixes):
        return [r for r in recipes if r.split(":")[1].startswith(prefixes)]
    return {"arms": pick("emblem_", "apprentice_staff", "wand_", "training_blade", "hunters_bow"), "seals": pick("seal_"),
            "golems": pick("minion_"), "stations": pick("station_")}


def build(h):
    fn, js, snbt = h["fn"], h["js"], h["snbt"]
    comps = {b: book_components(name, AUTHORS[b], book_pages(b), COLORS[b], b) for b, name in LORE_BOOKS.items()}
    for b, c in comps.items():
        js(f"data/rpg/loot_table/items/lore_{b}.json", {"type": "minecraft:command", "pools": [{"rolls": 1, "entries": [book_entry(c)]}]})
    js("data/rpg/loot_table/items/handbook.json", {"type": "minecraft:command", "pools": [{"rolls": 1, "entries": [
        book_entry(book_components("RPG Handbook", "RPG Skills", handbook_pages(), "gold"))]}]})

    # chest loot: copy the vanilla table and add one pool per book
    if h["vanilla_loot"]:
        src = os.path.join(os.path.dirname(h["vanilla_loot"]), "chests")
        extra = h.get("chest_extra", {})  # other items hidden in chests: table -> [(entry, %)]
        for table in sorted(set(CHESTS) | set(extra)):
            books = CHESTS.get(table, {})
            path = os.path.join(src, *table.split("/")) + ".json"
            if not os.path.exists(path):
                print(f"  (no vanilla chest table {table}, skipped)")
                continue
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            for b, pct in books.items():
                data.setdefault("pools", []).append({"rolls": 1, "entries": [
                    book_entry(comps[b], pct), {"type": "minecraft:empty", "weight": 100 - pct}]})
            for entry, pct in extra.get(table, []):
                data.setdefault("pools", []).append({"rolls": 1, "entries": [
                    dict(entry, weight=pct), {"type": "minecraft:empty", "weight": 100 - pct}]})
            js(f"data/minecraft/loot_table/chests/{table}.json", data)

    g = groups(h["recipes"])
    held = ["weapon.offhand", "container.*"]
    fn("lore/check", [f'execute unless score @s rpg.lr_{b} matches 1 if items entity @s {slot} minecraft:written_book[minecraft:custom_data~{{rpg_lore:"{b}"}}] run function rpg:lore/learn/{b}'
                      for b in LORE_BOOKS for slot in held])
    for b, name in LORE_BOOKS.items():
        fn(f"lore/learn/{b}", [
            f"scoreboard players set @s rpg.lr_{b} 1",
            *[f"recipe give @s {r}" for r in g[b]],
            "tellraw @s " + snbt(["", {"text": "📖 You studied ", "color": "gray"}, {"text": name, "color": COLORS[b], "bold": True},
                                  {"text": f": {len(g[b])} recipes added to your recipe book.", "color": "gray"}]),
            "playsound minecraft:item.book.page_turn master @s ~ ~ ~ 1 1",
            'function rpg:fx/spin {model:"minecraft:written_book"}',
            "particle minecraft:enchant ~ ~1.2 ~ 0 0 0 2 80",
            "playsound minecraft:entity.player.levelup master @s ~ ~ ~ 0.5 1.6",
        ])
    fn("lore/load", [f"scoreboard objectives add rpg.lr_{b} dummy" for b in LORE_BOOKS])
    # v6: recipes are no longer handed out; old free guides become the handbook
    fn("lore/migrate", [
        *[f"recipe take @s {r}" for r in h["recipes"]],
        *[f"execute if score @s rpg.lr_{b} matches 1 run recipe give @s {r}" for b in LORE_BOOKS for r in g[b]],
        'clear @s minecraft:written_book[minecraft:item_name={"text":"RPG Guide","color":"gold"}]',
        "loot give @s loot rpg:items/handbook",
        "scoreboard players set @s rpg.ver 6",
    ])
    fn("admin/learn_all", [f"function rpg:lore/learn/{b}" for b in LORE_BOOKS])
