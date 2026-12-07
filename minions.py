"""Phase 3: copper-golem minions + work stations (station = barrel that fills with resources).

Minion tier sets the work speed; the tool you hand the golem sets its loot pool (by material,
like vanilla mining tiers) and adds speed. Upgrades are crafted from the previous tier.
"""
from classes import CASTABLE

# id, tier, name, colour, base period (ticks), base item, golem weather stage, upgrade material
TIERS = [
    ("copper", 1, "Copper", "gold", 1200, "minecraft:music_disc_13", "unaffected", None),
    ("iron", 2, "Iron", "white", 800, "minecraft:music_disc_cat", "exposed", "minecraft:iron_ingot"),
    ("gold", 3, "Gold", "yellow", 500, "minecraft:music_disc_blocks", "weathered", "minecraft:gold_ingot"),
    ("diamond", 4, "Diamond", "aqua", 300, "minecraft:music_disc_chirp", "oxidized", "minecraft:diamond"),
    # no fifth weathering stage: netherite shares the oxidized look and gets a soul-fire aura
    ("netherite", 5, "Netherite", "dark_red", 200, "minecraft:music_disc_mall", "oxidized", "minecraft:netherite_scrap"),
]
NETHERITE_TIER = 5       # always finds netherite-tier loot, tool or not
NIGHT = (13000, 23000)   # day time when minions sleep (no work, no catch-up)
SKILL_BONUS = 3          # % faster per owner skill level (stored when the minion is assigned)
MAX_CATCHUP = 30         # cycles produced at once after the area was unloaded
MIN_PERIOD = 60
UPGRADE_COUNT = 8        # material items around the minion in an upgrade recipe

# material -> (tool level, % speed, label). Level gates the loot pool like vanilla mining tiers.
TOOL_TIERS = [
    ("wooden", 1, 10, "Wood"), ("golden", 1, 30, "Gold"), ("stone", 2, 15, "Stone"),
    ("copper", 2, 20, "Copper"), ("iron", 3, 25, "Iron"), ("diamond", 4, 35, "Diamond"),
    ("netherite", 5, 45, "Netherite"),
]
EFFICIENCY_SPEED = 5     # % per Efficiency level (Lure for rods: 10%)
MAX_TOOL_SPEED = 70

STATIONS = {
    "mining": {"name": "Mining Station", "glyph": "⛏", "skill": "mining", "tool": "#minecraft:pickaxes",
               "icon": "minecraft:iron_ore", "particle": 'block{block_state:"minecraft:stone"}',
               "recipe": (["CPC", "CBC", "CCC"], {"C": "minecraft:cobblestone", "P": "minecraft:iron_pickaxe"})},
    "lumber": {"name": "Lumber Station", "glyph": "🪓", "skill": "woodcutting", "tool": "#minecraft:axes",
               "icon": "minecraft:oak_log", "particle": 'block{block_state:"minecraft:oak_log"}',
               "recipe": (["LAL", "LBL", "LLL"], {"L": "#minecraft:logs", "A": "minecraft:iron_axe"})},
    "farming": {"name": "Farming Station", "glyph": "🌾", "skill": "farming", "tool": "#minecraft:hoes",
                "icon": "minecraft:hay_block", "particle": "composter",
                "recipe": (["WHW", "WBW", "WWW"], {"W": "minecraft:wheat", "H": "minecraft:iron_hoe"})},
    "fishing": {"name": "Fishing Station", "glyph": "🎣", "skill": "fishing", "tool": "minecraft:fishing_rod",
                "icon": "minecraft:cod", "particle": "splash",
                "recipe": (["SRS", "SBS", "SSS"], {"S": "minecraft:string", "R": "minecraft:fishing_rod"})},
    "digging": {"name": "Excavation Station", "glyph": "⚒", "skill": "excavation", "tool": "#minecraft:shovels",
                "icon": "minecraft:gravel", "particle": 'block{block_state:"minecraft:dirt"}',
                "recipe": (["GSG", "GBG", "GGG"], {"G": "minecraft:gravel", "S": "minecraft:iron_shovel"})},
    "hunting": {"name": "Hunting Station", "glyph": "⚔", "skill": "combat", "tool": "#minecraft:swords",
                "icon": "minecraft:bone", "particle": "crit",
                "recipe": (["XSX", "XBX", "XXX"], {"X": "minecraft:bone", "S": "minecraft:iron_sword"})},
}
TOOL_NOUN = {"mining": "pickaxe", "lumber": "axe", "farming": "hoe", "fishing": "fishing rod",
             "digging": "shovel", "hunting": "sword"}

# (item, weight, min, max, min tool level 0-5). Fishing: rod = 2, +1 per Luck of the Sea level.
LOOT = {
    "mining": [("cobblestone", 60, 2, 4, 0), ("gravel", 15, 1, 3, 0), ("flint", 5, 1, 1, 0),
               ("coal", 20, 1, 3, 1),
               ("raw_copper", 14, 1, 3, 2), ("raw_iron", 10, 1, 2, 2), ("lapis_lazuli", 6, 2, 4, 2),
               ("amethyst_shard", 4, 1, 2, 2),
               ("raw_gold", 6, 1, 2, 3), ("redstone", 8, 2, 4, 3), ("diamond", 2, 1, 1, 3), ("emerald", 1, 1, 1, 3),
               ("obsidian", 4, 1, 1, 4), ("diamond", 2, 1, 1, 4),
               ("ancient_debris", 1, 1, 1, 5), ("diamond", 2, 1, 1, 5)],
    "lumber": [("oak_log", 30, 1, 2, 0), ("stick", 15, 2, 4, 0), ("apple", 4, 1, 1, 0),
               ("oak_log", 15, 2, 4, 1), ("birch_log", 20, 2, 4, 1), ("spruce_log", 20, 2, 4, 1), ("oak_sapling", 5, 1, 2, 1),
               ("dark_oak_log", 15, 2, 4, 2), ("jungle_log", 10, 2, 4, 2), ("acacia_log", 10, 2, 4, 2),
               ("cherry_log", 10, 2, 4, 3), ("mangrove_log", 8, 2, 4, 3),
               ("pale_oak_log", 6, 2, 4, 4), ("golden_apple", 1, 1, 1, 4),
               ("crimson_stem", 6, 2, 4, 5), ("warped_stem", 6, 2, 4, 5)],
    "farming": [("wheat_seeds", 20, 1, 3, 0), ("wheat", 20, 1, 3, 0),
                ("carrot", 20, 2, 4, 1), ("potato", 20, 2, 4, 1), ("beetroot", 15, 2, 4, 1),
                ("pumpkin", 8, 1, 1, 2), ("melon_slice", 8, 3, 6, 2), ("sugar_cane", 8, 2, 4, 2),
                ("cocoa_beans", 6, 2, 3, 3), ("sweet_berries", 6, 2, 4, 3), ("honeycomb", 4, 1, 2, 3), ("egg", 6, 1, 2, 3),
                ("golden_carrot", 2, 1, 2, 4), ("glistering_melon_slice", 2, 1, 1, 4),
                ("nether_wart", 6, 2, 4, 5)],
    "fishing": [("cod", 60, 1, 2, 0), ("salmon", 25, 1, 2, 0),
                ("pufferfish", 13, 1, 1, 2), ("tropical_fish", 2, 1, 1, 2), ("ink_sac", 5, 1, 2, 2),
                ("prismarine_shard", 4, 1, 2, 3), ("@treasure", 2, 1, 1, 3),
                ("nautilus_shell", 1, 1, 1, 4), ("@treasure", 3, 1, 1, 4),
                ("@treasure", 5, 1, 1, 5)],
    "digging": [("dirt", 40, 2, 4, 0), ("gravel", 25, 1, 3, 0), ("sand", 25, 1, 3, 0),
                ("flint", 10, 1, 2, 1), ("clay_ball", 12, 2, 4, 1), ("red_sand", 10, 1, 3, 1),
                ("mud", 8, 1, 3, 2), ("snowball", 6, 2, 4, 2), ("bone", 5, 1, 2, 2),
                ("soul_sand", 6, 1, 2, 3), ("soul_soil", 6, 1, 2, 3), ("gold_nugget", 4, 2, 5, 3),
                ("archer_pottery_sherd", 1, 1, 1, 4), ("prize_pottery_sherd", 1, 1, 1, 4), ("emerald", 2, 1, 1, 4),
                ("sniffer_egg", 1, 1, 1, 5), ("diamond", 1, 1, 1, 5)],
    "hunting": [("rotten_flesh", 30, 1, 3, 0), ("bone", 25, 1, 2, 0),
                ("string", 15, 1, 2, 1), ("feather", 12, 1, 2, 1), ("leather", 12, 1, 2, 1),
                ("beef", 8, 1, 2, 1), ("porkchop", 8, 1, 2, 1), ("arrow", 8, 2, 4, 1),
                ("gunpowder", 12, 1, 2, 2), ("spider_eye", 8, 1, 1, 2), ("rabbit_hide", 6, 1, 2, 2),
                ("ender_pearl", 5, 1, 1, 3), ("slime_ball", 6, 1, 2, 3), ("blaze_rod", 3, 1, 1, 3),
                ("ghast_tear", 2, 1, 1, 4), ("phantom_membrane", 3, 1, 1, 4), ("rabbit_foot", 2, 1, 1, 4),
                ("wither_skeleton_skull", 1, 1, 1, 5), ("shulker_shell", 2, 1, 1, 5)],
}
TOOL_LEVEL_NAMES = ["no tool", "wood/gold tier", "stone/copper tier", "iron tier", "diamond tier", "netherite tier"]


def build(h):
    fn, js, snbt, exists = h["fn"], h["js"], h["snbt"], h["exists"]

    def station_item(sid, st):
        return {"minecraft:item_name": {"text": st["name"], "color": "gold"},
                "minecraft:custom_data": {"rpg_station": sid},
                "minecraft:enchantment_glint_override": True,
                "minecraft:lore": [{"text": "Place it, then right-click it with a Minion.", "color": "gray", "italic": False},
                                   {"text": f"Give the minion a {TOOL_NOUN[sid]} for better finds.", "color": "gray", "italic": False},
                                   {"text": "Resources collect inside the barrel.", "color": "gray", "italic": False}]}

    def minion_item(t):
        tid, n, name, color, period = t[0], t[1], t[2], t[3], t[4]
        nxt = next((u for u in TIERS if u[1] == n + 1), None)
        lore = [{"text": "Right-click a work station to assign.", "color": "gray", "italic": False},
                {"text": f"Works every {period // 20}s (faster with your skill and its tool).", "color": "dark_aqua", "italic": False}]
        if nxt:
            mat = nxt[7].split(":")[1].replace("_", " ")
            lore.append({"text": f"Upgrade: surround with {UPGRADE_COUNT} {mat}s.", "color": "dark_gray", "italic": False})
        return {"minecraft:item_name": {"text": f"{name} Minion", "color": color},
                "minecraft:item_model": f"rpg:minion_{tid}",
                "minecraft:custom_data": {"rpg_minion": n, "rpg_minion_item": True},
                "minecraft:max_stack_size": 1,
                "!minecraft:jukebox_playable": {},
                "minecraft:lore": lore,
                **CASTABLE}

    recipes = h["recipes"]
    for mat, *_ in TOOL_TIERS:
        js(f"data/rpg/tags/item/minion_tool/{mat}.json", {"values": [
            f"minecraft:{mat}_{t}" for t in ("pickaxe", "axe", "shovel", "hoe", "sword") if exists("item", f"{mat}_{t}")]})
    for sid, st in STATIONS.items():
        pattern, key = st["recipe"]
        js(f"data/rpg/recipe/station_{sid}.json", {
            "type": "minecraft:crafting_shaped", "category": "misc", "pattern": pattern,
            "key": dict(key, B="minecraft:barrel"),
            "result": {"id": "minecraft:barrel", "components": station_item(sid, st)}})
        js(f"data/rpg/loot_table/minion/station_item/{sid}.json", {"type": "minecraft:command", "pools": [{"rolls": 1, "entries": [
            {"type": "minecraft:item", "name": "minecraft:barrel",
             "modifier": {"type": "minecraft:set_components", "components": station_item(sid, st)}}]}]})
        recipes.append(f"rpg:station_{sid}")
        js(f"data/rpg/advancement/minion/place_{sid}.json", {
            "criteria": {"place": {"trigger": "minecraft:placed_block", "conditions": {
                "location": {"type": "minecraft:match_tool", "predicate": {
                    "predicates": {"minecraft:custom_data": f'{{rpg_station:"{sid}"}}'}}}}}},
            "rewards": {"function": f"rpg:minion/placed/{sid}"}})

    # minions: copper is crafted from scratch, every later tier from the tier below
    for t in TIERS:
        tid, n, name, color, period, base, _, mat = t
        js(f"data/rpg/loot_table/minion/item/{n}.json", {"type": "minecraft:command", "pools": [{"rolls": 1, "entries": [
            {"type": "minecraft:item", "name": base,
             "modifier": {"type": "minecraft:set_components", "components": minion_item(t)}}]}]})
        recipes.append(f"rpg:minion_{tid}")
        if n == 1:
            js(f"data/rpg/recipe/minion_{tid}.json", {
                "type": "minecraft:crafting_shaped", "category": "misc",
                "pattern": [" L ", "CSC", "CCC"],
                "key": {"L": "minecraft:lightning_rod", "C": "minecraft:copper_ingot", "S": "minecraft:soul_sand"},
                "result": {"id": base, "components": minion_item(t)}})
            continue
        prev = TIERS[n - 2]
        js(f"data/rpg/recipe/minion_{tid}.json", {
            "type": "minecraft:crafting_shaped", "category": "misc",
            "pattern": ["MMM", "MPM", "MMM"],
            "key": {"M": mat, "P": prev[5]},
            "result": {"id": base, "components": minion_item(t)}})
        # recipes only check the item type, so a plain disc would also work: count every craft,
        # subtract the ones made from a real minion, and undo the rest next tick
        js(f"data/rpg/advancement/minion/craft_{n}.json", {
            "criteria": {"c": {"trigger": "minecraft:recipe_crafted", "conditions": {"recipes": f"rpg:minion_{tid}"}}},
            "rewards": {"function": f"rpg:minion/crafted/{n}"}})
        js(f"data/rpg/advancement/minion/craft_ok_{n}.json", {
            "criteria": {"c": {"trigger": "minecraft:recipe_crafted", "conditions": {
                "recipes": f"rpg:minion_{tid}",
                "ingredients": [{"items": prev[5], "predicates": {"minecraft:custom_data": f"{{rpg_minion:{prev[1]}b}}"}}]}}},
            "rewards": {"function": f"rpg:minion/crafted_ok/{n}"}})
        fn(f"minion/crafted/{n}", [f"advancement revoke @s only rpg:minion/craft_{n}",
                                   f"scoreboard players add @s rpg.mbad{n} 1"])
        fn(f"minion/crafted_ok/{n}", [f"advancement revoke @s only rpg:minion/craft_ok_{n}",
                                      f"scoreboard players remove @s rpg.mbad{n} 1"])
        fn(f"minion/undo_craft/{n}", [
            f"scoreboard players remove @s rpg.mbad{n} 1",
            f"clear @s {base}[minecraft:custom_data~{{rpg_minion:{n}b}}] 1",
            f"give @s {prev[5]} 1",
            f"give @s {mat} {UPGRADE_COUNT}",
            "tellraw @s " + snbt({"text": f"[RPG] A {name} Minion must be crafted from a real {prev[2]} Minion. Materials returned.",
                                  "color": "red"}),
            f"execute if score @s rpg.mbad{n} matches 1.. run function rpg:minion/undo_craft/{n}",
        ])

    js("data/rpg/advancement/minion/use.json", {
        "criteria": {"use": {"trigger": "minecraft:using_item", "conditions": {
            "item": {"predicates": {"minecraft:custom_data": "{rpg_minion_item:1b}"}}}}},
        "rewards": {"function": "rpg:minion/on_use"}})
    js("data/rpg/advancement/minion/click.json", {
        "criteria": {"click": {"trigger": "minecraft:player_interacted_with_entity", "conditions": {
            "entity": {"type": "minecraft:entity_properties", "entity": "this",
                       "predicate": {"minecraft:entity_type": "minecraft:interaction"}}}}},
        "rewards": {"function": "rpg:minion/on_click"}})

    for sid, rows in LOOT.items():
        for lvl in range(6):
            entries = []
            for item, w, lo, hi, ml in rows:
                if ml > lvl:
                    continue
                if item == "@treasure":
                    entries.append({"type": "minecraft:loot_table", "value": "minecraft:gameplay/fishing/treasure", "weight": w})
                    continue
                if not exists("item", item):
                    continue
                e = {"type": "minecraft:item", "name": f"minecraft:{item}", "weight": w}
                if hi > 1:
                    e["modifier"] = {"type": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": lo, "max": hi}}
                entries.append(e)
            js(f"data/rpg/loot_table/minion/{sid}_{lvl}.json", {"type": "minecraft:chest", "pools": [{"rolls": 1, "entries": entries}]})

    # ---------------- load / tick
    js("data/rpg/predicate/night.json", {"type": "minecraft:time_check", "clock": "minecraft:overworld", "value": {"min": NIGHT[0], "max": NIGHT[1]},
                                          "period": 24000})
    objectives = ("sid", "mtier", "mskill", "period", "last", "full", "muse", "ver", "mtool", "mtspd", "msleep",
                  *[f"mbad{t[1]}" for t in TIERS[1:]])
    fn("minion/load", [
        *[f"scoreboard objectives add rpg.{o} dummy" for o in objectives],
        "scoreboard objectives add rpg.obarrel minecraft.custom:minecraft.open_barrel",
        "scoreboard players add #gt rpg.const 0",
        "scoreboard players add #next_sid rpg.const 0",
    ])
    fn("minion/tick", [
        "scoreboard players add #gt rpg.const 1",
        "execute as @a[scores={rpg.obarrel=1..}] at @s run function rpg:minion/opened_barrel",
        "execute as @e[type=minecraft:marker,tag=rpg.station] at @s unless block ~ ~ ~ minecraft:barrel run function rpg:minion/broken",
        "scoreboard players add #mt rpg.tmp 1",
        "execute if score #mt rpg.tmp matches 20.. run function rpg:minion/second",
    ])
    fn("minion/player_tick", [f"execute if score @s rpg.mbad{t[1]} matches 1.. run function rpg:minion/undo_craft/{t[1]}"
                              for t in TIERS[1:]])
    fn("minion/second", [
        "scoreboard players set #mt rpg.tmp 0",
        "scoreboard players add #zz rpg.tmp 1",
        "execute if score #zz rpg.tmp matches 2.. run scoreboard players set #zz rpg.tmp 0",
        "execute as @e[type=minecraft:marker,tag=rpg.station] at @s run function rpg:minion/station_tick",
    ])

    # ---------------- placing a station
    for sid, st in STATIONS.items():
        fn(f"minion/placed/{sid}", [
            f"advancement revoke @s only rpg:minion/place_{sid}",
            f'data modify storage rpg:tmp station set value {snbt({"type": sid, "name": st["name"], "glyph": st["glyph"], "icon": st["icon"]})}',
            "scoreboard players set #steps rpg.tmp 30",
            "execute anchored eyes positioned ^ ^ ^ run function rpg:minion/find_new",
        ])
    fn("minion/find_new", [
        "execute if block ~ ~ ~ minecraft:barrel align xyz positioned ~0.5 ~0.5 ~0.5 unless entity @e[type=minecraft:marker,tag=rpg.station,distance=..0.5] run return run function rpg:minion/create with storage rpg:tmp station",
        "scoreboard players remove #steps rpg.tmp 1",
        "execute if score #steps rpg.tmp matches 1.. positioned ^ ^ ^0.25 run function rpg:minion/find_new",
    ])
    fn("minion/create", [  # at the barrel centre, as the player
        "scoreboard players add #next_sid rpg.const 1",
        '$summon minecraft:marker ~ ~ ~ {Tags:["rpg.station","rpg.st_$(type)","rpg.new"],data:{type:"$(type)",name:"$(name)",glyph:"$(glyph)",tier:"",secs:0,tool:"none",tline:""}}',
        '$summon minecraft:item_display ~ ~0.85 ~ {Tags:["rpg.mlinked","rpg.new"],billboard:"vertical",item:{id:"$(icon)",count:1},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.4f,0.4f,0.4f]}}',
        '$summon minecraft:text_display ~ ~1.25 ~ {Tags:["rpg.mlinked","rpg.mlabel","rpg.new"],billboard:"center",background:1073741824,transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[0.6f,0.6f,0.6f]},text:"$(name)"}',
        "scoreboard players operation @e[tag=rpg.new,distance=..2] rpg.sid = #next_sid rpg.const",
        *[f"scoreboard players set @e[type=minecraft:marker,tag=rpg.new,distance=..1] rpg.{o} 0" for o in ("mtier", "full", "mtool", "mtspd", "msleep")],
        "execute as @e[type=minecraft:marker,tag=rpg.new,distance=..1] run function rpg:minion/label",
        "tag @e[tag=rpg.new,distance=..2] remove rpg.new",
        "playsound minecraft:block.barrel.open block @a ~ ~ ~ 0.8 1.4",
        '$tellraw @s ["",{"text":"$(glyph) $(name) placed. ","color":"gold"},{"text":"Right-click it while holding a Minion to put it to work.","color":"gray"}]',
    ])

    # ---------------- assigning a minion
    fn("minion/on_use", [
        "advancement revoke @s only rpg:minion/use",
        "execute if score @s rpg.muse matches 1.. run return run scoreboard players set @s rpg.muse 3",
        "scoreboard players set @s rpg.muse 3",
        "function rpg:minion/try_assign",
    ])
    # opening the barrel wins over using the held item, so assign on barrel open too
    fn("minion/opened_barrel", [
        "scoreboard players set @s rpg.obarrel 0",
        "execute unless items entity @s weapon.mainhand *[minecraft:custom_data~{rpg_minion_item:1b}] run return 0",
        "execute if score @s rpg.muse matches 1.. run return 0",
        "scoreboard players set @s rpg.muse 3",
        "function rpg:minion/try_assign",
    ])
    fn("minion/try_assign", [
        "tag @e[tag=rpg.assigner] remove rpg.assigner",
        "tag @s add rpg.assigner",
        "scoreboard players set #steps rpg.tmp 24",
        "scoreboard players set #found rpg.tmp 0",
        "execute anchored eyes positioned ^ ^ ^ run function rpg:minion/find_station",
        'execute if score #found rpg.tmp matches 0 run title @s actionbar {"text":"Look at a work station to assign this minion","color":"gray"}',
        "tag @s remove rpg.assigner",
    ])
    fn("minion/find_station", [
        "execute if block ~ ~ ~ minecraft:barrel align xyz positioned ~0.5 ~0.5 ~0.5 as @e[type=minecraft:marker,tag=rpg.station,distance=..0.5,limit=1] run return run function rpg:minion/assign",
        "execute unless block ~ ~ ~ #rpg:passable run return 0",
        "scoreboard players remove #steps rpg.tmp 1",
        "execute if score #steps rpg.tmp matches 1.. positioned ^ ^ ^0.25 run function rpg:minion/find_station",
    ])
    fn("minion/assign", [
        "scoreboard players set #found rpg.tmp 1",
        'execute if score @s rpg.mtier matches 1.. run return run title @a[tag=rpg.assigner,limit=1] actionbar {"text":"This station already has a minion","color":"red"}',
        "scoreboard players set #tier rpg.tmp 0",
        *[f"execute if items entity @e[tag=rpg.assigner,limit=1] weapon.mainhand *[minecraft:custom_data~{{rpg_minion:{t[1]}b}}] run scoreboard players set #tier rpg.tmp {t[1]}" for t in TIERS],
        "execute if score #tier rpg.tmp matches 0 run return 0",
        "scoreboard players operation @s rpg.mtier = #tier rpg.tmp",
        *[f"execute if entity @s[tag=rpg.st_{sid}] run scoreboard players operation @s rpg.mskill = @e[tag=rpg.assigner,limit=1] rpg.{st['skill']}.lvl" for sid, st in STATIONS.items()],
        "scoreboard players set @s rpg.mtool 0",
        "scoreboard players set @s rpg.mtspd 0",
        'data modify entity @s data.tool set value "none"',
        *[f'execute if score #tier rpg.tmp matches {t[1]} run data modify entity @s data.tier set value "{t[2]}"' for t in TIERS],
        "function rpg:minion/recalc",
        "scoreboard players operation @s rpg.last = #gt rpg.const",
        "scoreboard players set @s rpg.full 0",
        'item modify entity @e[tag=rpg.assigner,limit=1] weapon.mainhand {type:"minecraft:set_count",count:-1,add:true}',
        "tag @s add rpg.cur",
        "execute facing entity @e[tag=rpg.assigner,limit=1] feet rotated ~ 0 positioned ^ ^ ^1 align xz positioned ~0.5 ~-0.5 ~0.5 run function rpg:minion/spawn_minion",
        "tag @s remove rpg.cur",
        "function rpg:minion/label",
        "playsound minecraft:entity.copper_golem.spawn player @a ~ ~ ~ 1 1",
        "particle minecraft:happy_villager ~ ~0.8 ~ 0.6 0.4 0.6 0 15",
        'function rpg:fx/ring {p:"minecraft:electric_spark"}',
        'tellraw @a[tag=rpg.assigner,limit=1] {"text":"Tip: right-click the minion with a tool to boost it. Empty hand takes the tool back.","color":"gray"}',
    ])
    # period = base(tier) * (100 - skill bonus)% * (100 - tool speed)%
    fn("minion/recalc", [
        *[f"execute if score @s rpg.mtier matches {t[1]} run scoreboard players set @s rpg.period {t[4]}" for t in TIERS],
        "scoreboard players operation #pct rpg.tmp = @s rpg.mskill",
        f"scoreboard players set #k rpg.tmp {SKILL_BONUS}",
        "scoreboard players operation #pct rpg.tmp *= #k rpg.tmp",
        "scoreboard players set #k rpg.tmp 100",
        "scoreboard players operation #k rpg.tmp -= #pct rpg.tmp",
        "scoreboard players operation @s rpg.period *= #k rpg.tmp",
        "scoreboard players operation @s rpg.period /= #100 rpg.const",
        "scoreboard players set #k rpg.tmp 100",
        "scoreboard players operation #k rpg.tmp -= @s rpg.mtspd",
        "scoreboard players operation @s rpg.period *= #k rpg.tmp",
        "scoreboard players operation @s rpg.period /= #100 rpg.const",
        f"execute if score @s rpg.period matches ..{MIN_PERIOD - 1} run scoreboard players set @s rpg.period {MIN_PERIOD}",
        f"execute if score @s rpg.mtier matches {NETHERITE_TIER} run scoreboard players set @s rpg.mtool 5",
        "execute store result entity @s data.secs int 0.05 run scoreboard players get @s rpg.period",
    ])
    spawn = [
        'summon minecraft:copper_golem ~ ~ ~ {Tags:["rpg.mlinked","rpg.minion","rpg.new"],NoAI:1b,Invulnerable:1b,Silent:1b,PersistenceRequired:1b,next_weather_age:-2L,DeathLootTable:"minecraft:empty",drop_chances:{mainhand:0f}}',
        'summon minecraft:interaction ~ ~ ~ {Tags:["rpg.mlinked","rpg.mclick","rpg.newclick"],width:0.8f,height:1.15f,response:1b}',
        "scoreboard players operation @n[type=minecraft:copper_golem,tag=rpg.new] rpg.sid = @n[type=minecraft:marker,tag=rpg.cur] rpg.sid",
        "scoreboard players operation @n[type=minecraft:interaction,tag=rpg.newclick] rpg.sid = @n[type=minecraft:marker,tag=rpg.cur] rpg.sid",
        "rotate @n[type=minecraft:copper_golem,tag=rpg.new] facing entity @n[type=minecraft:marker,tag=rpg.cur]",
    ]
    for t in TIERS:
        spawn.append(f"execute if score #tier rpg.tmp matches {t[1]} run data merge entity @n[type=minecraft:copper_golem,tag=rpg.new] "
                     + snbt({"weather_state": t[6], "CustomName": {"text": f"{t[2]} Minion", "color": t[3]}}))
    spawn += ["tag @e[type=minecraft:copper_golem,tag=rpg.new] remove rpg.new",
              "tag @e[type=minecraft:interaction,tag=rpg.newclick] remove rpg.newclick"]
    fn("minion/spawn_minion", spawn)

    # older builds used a mannequin worker: swap it for a golem in the same spot
    fn("minion/has_mannequin", [
        "execute as @e[type=minecraft:mannequin,tag=rpg.minion,distance=..3] if score @s rpg.sid = #sid rpg.tmp run return 1",
        "return 0",
    ])
    fn("minion/migrate", [
        "scoreboard players operation #tier rpg.tmp = @s rpg.mtier",
        "tag @s add rpg.cur",
        "execute as @e[type=minecraft:mannequin,tag=rpg.minion,distance=..3] if score @s rpg.sid = #sid rpg.tmp at @s run function rpg:minion/spawn_minion",
        "execute as @e[type=minecraft:mannequin,tag=rpg.minion,distance=..3] if score @s rpg.sid = #sid rpg.tmp run kill @s",
        "tag @s remove rpg.cur",
        "execute unless score @s rpg.mtool matches 0.. run scoreboard players set @s rpg.mtool 0",
        "execute unless score @s rpg.mtspd matches 0.. run scoreboard players set @s rpg.mtspd 0",
        'execute unless data entity @s data.tool run data modify entity @s data.tool set value "none"',
        "function rpg:minion/recalc",
        "function rpg:minion/label",
    ])

    # ---------------- tools: right-click the golem (its interaction box)
    fn("minion/on_click", [
        "advancement revoke @s only rpg:minion/click",
        "tag @s add rpg.clicker",
        "execute as @e[type=minecraft:interaction,tag=rpg.mclick,distance=..8] if data entity @s interaction run function rpg:minion/click_check",
        "tag @s remove rpg.clicker",
    ])
    fn("minion/click_check", [  # as the interaction entity
        "execute on target unless entity @s[tag=rpg.clicker] run return 0",
        "data remove entity @s interaction",
        "scoreboard players operation #sid rpg.tmp = @s rpg.sid",
        "execute as @e[type=minecraft:marker,tag=rpg.station,distance=..3] if score @s rpg.sid = #sid rpg.tmp at @s run function rpg:minion/tool_click",
    ])
    tc = [
        "execute as @e[type=minecraft:copper_golem,tag=rpg.minion,distance=..3] if score @s rpg.sid = #sid rpg.tmp run tag @s add rpg.curgolem",
        "scoreboard players set #ok rpg.tmp 0",
        *[f"execute if entity @s[tag=rpg.st_{sid}] if items entity @a[tag=rpg.clicker,limit=1] weapon.mainhand {st['tool']} run scoreboard players set #ok rpg.tmp 1"
          for sid, st in STATIONS.items()],
        "execute if score #ok rpg.tmp matches 1 run function rpg:minion/give_tool",
        "execute if score #ok rpg.tmp matches 0 unless items entity @a[tag=rpg.clicker,limit=1] weapon.mainhand * run function rpg:minion/take_tool",
        "execute if score #ok rpg.tmp matches 0 if items entity @a[tag=rpg.clicker,limit=1] weapon.mainhand * run function rpg:minion/status_wrong",
        "tag @e[tag=rpg.curgolem] remove rpg.curgolem",
    ]
    fn("minion/tool_click", tc)
    fn("minion/give_tool", [
        "execute if items entity @e[tag=rpg.curgolem,limit=1] weapon.mainhand * at @a[tag=rpg.clicker,limit=1] run function rpg:minion/drop_tool",
        "item replace entity @e[tag=rpg.curgolem,limit=1] weapon.mainhand from entity @a[tag=rpg.clicker,limit=1] weapon.mainhand",
        "item replace entity @a[tag=rpg.clicker,limit=1] weapon.mainhand with minecraft:air",
        "function rpg:minion/read_tool",
        "playsound minecraft:entity.copper_golem.item_drop player @a ~ ~ ~ 1 1.2",
        "function rpg:minion/status",
    ])
    fn("minion/take_tool", [
        "execute unless items entity @e[tag=rpg.curgolem,limit=1] weapon.mainhand * run return run function rpg:minion/status",
        "execute at @a[tag=rpg.clicker,limit=1] run function rpg:minion/drop_tool",
        "item replace entity @e[tag=rpg.curgolem,limit=1] weapon.mainhand with minecraft:air",
        "function rpg:minion/read_tool",
        "playsound minecraft:entity.item.pickup player @a ~ ~ ~ 0.6 1",
        "function rpg:minion/status",
    ])
    fn("minion/drop_tool", [  # at the receiver, copies the golem's tool into a new item entity
        'summon minecraft:item ~ ~0.3 ~ {Tags:["rpg.tooldrop"],Item:{id:"minecraft:stick",count:1},PickupDelay:0}',
        "item replace entity @n[type=minecraft:item,tag=rpg.tooldrop] contents from entity @e[tag=rpg.curgolem,limit=1] weapon.mainhand",
        "tag @e[type=minecraft:item,tag=rpg.tooldrop] remove rpg.tooldrop",
    ])
    rt = ["scoreboard players set @s rpg.mtool 0", "scoreboard players set @s rpg.mtspd 0",
          'data modify entity @s data.tool set value "none"',
          "execute unless items entity @e[tag=rpg.curgolem,limit=1] weapon.mainhand * run return run function rpg:minion/tool_done",
          "execute if entity @s[tag=rpg.st_fishing] run return run function rpg:minion/read_rod"]
    for mat, lvl, spd, label in TOOL_TIERS:
        rt.append(f"execute if items entity @e[tag=rpg.curgolem,limit=1] weapon.mainhand #rpg:minion_tool/{mat} run function rpg:minion/set_tool "
                  + snbt({"lvl": lvl, "spd": spd, "label": label}))
    rt += [f'execute if items entity @e[tag=rpg.curgolem,limit=1] weapon.mainhand *[minecraft:enchantments~[{{enchantments:"minecraft:efficiency",levels:{{min:{e}}}}}]] run scoreboard players add @s rpg.mtspd {EFFICIENCY_SPEED}'
           for e in range(1, 6)]
    rt.append("function rpg:minion/tool_done")
    fn("minion/read_tool", rt)
    fn("minion/set_tool", ["$scoreboard players set @s rpg.mtool $(lvl)", "$scoreboard players set @s rpg.mtspd $(spd)",
                           '$data modify entity @s data.tool set value "$(label)"'])
    fn("minion/read_rod", [
        "execute unless items entity @e[tag=rpg.curgolem,limit=1] weapon.mainhand minecraft:fishing_rod run return run function rpg:minion/tool_done",
        "scoreboard players set @s rpg.mtool 2", "scoreboard players set @s rpg.mtspd 15",
        'data modify entity @s data.tool set value "Rod"',
        *[f'execute if items entity @e[tag=rpg.curgolem,limit=1] weapon.mainhand *[minecraft:enchantments~[{{enchantments:"minecraft:luck_of_the_sea",levels:{{min:{e}}}}}]] run scoreboard players add @s rpg.mtool 1'
          for e in range(1, 4)],
        *[f'execute if items entity @e[tag=rpg.curgolem,limit=1] weapon.mainhand *[minecraft:enchantments~[{{enchantments:"minecraft:lure",levels:{{min:{e}}}}}]] run scoreboard players add @s rpg.mtspd 10'
          for e in range(1, 4)],
        "function rpg:minion/tool_done",
    ])
    fn("minion/tool_done", [
        f"execute if score @s rpg.mtspd matches {MAX_TOOL_SPEED + 1}.. run scoreboard players set @s rpg.mtspd {MAX_TOOL_SPEED}",
        "function rpg:minion/recalc",
        "function rpg:minion/label",
    ])
    lvl_names = [f'execute if score @s rpg.mtool matches {i} run data modify storage rpg:tmp mstat.lvl set value "{n}"'
                 for i, n in enumerate(TOOL_LEVEL_NAMES)]
    fn("minion/status", [
        *lvl_names,
        "data modify storage rpg:tmp mstat.tier set from entity @s data.tier",
        "data modify storage rpg:tmp mstat.secs set from entity @s data.secs",
        "data modify storage rpg:tmp mstat.tool set from entity @s data.tool",
        "function rpg:minion/status_show with storage rpg:tmp mstat",
    ])
    fn("minion/status_show", [
        '$title @a[tag=rpg.clicker,limit=1] actionbar ["",{"text":"$(tier) Minion","color":"gold"},{"text":" · tool: ","color":"gray"},{"text":"$(tool)","color":"white"},{"text":" ($(lvl))","color":"dark_gray"},{"text":" · every $(secs)s","color":"aqua"}]',
    ])
    fn("minion/status_wrong", [
        *[f'execute if entity @s[tag=rpg.st_{sid}] run title @a[tag=rpg.clicker,limit=1] actionbar {{"text":"This minion needs a {TOOL_NOUN[sid]}","color":"red"}}'
          for sid in STATIONS],
    ])

    # ---------------- work loop (every second, as the station marker)
    work_fx = [f"execute if entity @s[tag=rpg.st_{sid}] run particle minecraft:{st['particle']} ~ ~0.55 ~ 0.25 0.1 0.25 0 4"
               for sid, st in STATIONS.items()]
    fn("minion/station_tick", [
        "execute unless score @s rpg.mtier matches 1.. run return 0",
        "execute if predicate rpg:night run return run function rpg:minion/sleeping",
        "execute if score @s rpg.msleep matches 1 run function rpg:minion/wake",
        "scoreboard players operation #sid rpg.tmp = @s rpg.sid",
        "execute if function rpg:minion/has_mannequin run function rpg:minion/migrate",
        "execute if score @s rpg.full matches 0 as @e[type=minecraft:copper_golem,tag=rpg.minion,distance=..3] if score @s rpg.sid = #sid rpg.tmp run swing @s mainhand",
        *[f"execute if score @s rpg.full matches 0 {l[len('execute '):]}" for l in work_fx],
        f"execute if score @s rpg.mtier matches {NETHERITE_TIER} as @e[type=minecraft:copper_golem,tag=rpg.minion,distance=..3] if score @s rpg.sid = #sid rpg.tmp at @s run particle minecraft:soul_fire_flame ~ ~0.9 ~ 0.3 0.4 0.3 0.01 3",
        "scoreboard players operation #el rpg.tmp = #gt rpg.const",
        "scoreboard players operation #el rpg.tmp -= @s rpg.last",
        "execute if score #el rpg.tmp < @s rpg.period run return 0",
        "function rpg:minion/produce",
    ])
    fn("minion/sleeping", [  # as the station: time stands still for it until morning
        "scoreboard players operation @s rpg.last = #gt rpg.const",
        "execute if score #zz rpg.tmp matches 0 run function rpg:fx/minion_zzz",
        "execute if score @s rpg.msleep matches 1 run return 0",
        "scoreboard players set @s rpg.msleep 1",
        "function rpg:minion/label",
    ])
    fn("minion/wake", ["scoreboard players set @s rpg.msleep 0", "function rpg:minion/label"])
    fn("minion/produce", [
        "scoreboard players operation #cyc rpg.tmp = #el rpg.tmp",
        "scoreboard players operation #cyc rpg.tmp /= @s rpg.period",
        f"execute if score #cyc rpg.tmp matches {MAX_CATCHUP + 1}.. run scoreboard players set #cyc rpg.tmp {MAX_CATCHUP}",
        "scoreboard players operation #adv rpg.tmp = #cyc rpg.tmp",
        "scoreboard players operation #adv rpg.tmp *= @s rpg.period",
        "scoreboard players operation @s rpg.last += #adv rpg.tmp",
        # if we capped the catch-up, don't keep a backlog
        "scoreboard players operation #el rpg.tmp = #gt rpg.const",
        "scoreboard players operation #el rpg.tmp -= @s rpg.last",
        "execute if score #el rpg.tmp >= @s rpg.period run scoreboard players operation @s rpg.last = #gt rpg.const",
        "scoreboard players operation #wasfull rpg.tmp = @s rpg.full",
        "scoreboard players set @s rpg.full 0",
        "function rpg:minion/produce_one",
        "execute if score @s rpg.full matches 0 run function rpg:fx/minion_drop",
        "execute unless score @s rpg.full = #wasfull rpg.tmp run function rpg:minion/label",
    ])
    one = ["execute unless function rpg:minion/has_space run return run scoreboard players set @s rpg.full 1"]
    for sid in STATIONS:
        for lvl in range(6):
            one.append(f"execute if entity @s[tag=rpg.st_{sid}] if score @s rpg.mtool matches {lvl} run loot insert ~ ~ ~ loot rpg:minion/{sid}_{lvl}")
    one += ["scoreboard players remove #cyc rpg.tmp 1",
            "execute if score #cyc rpg.tmp matches 1.. run function rpg:minion/produce_one"]
    fn("minion/produce_one", one)
    fn("minion/has_space", [f"execute unless items block ~ ~ ~ container.{i} * run return 1" for i in range(27)] + ["return 0"])

    # ---------------- label
    fn("minion/label", [
        "scoreboard players operation #sid rpg.tmp = @s rpg.sid",
        "execute as @e[type=minecraft:text_display,tag=rpg.mlabel,distance=..3] if score @s rpg.sid = #sid rpg.tmp run tag @s add rpg.curlabel",
        'execute unless score @s rpg.mtier matches 1.. run data modify entity @s data.status set value "No minion: right-click with one"',
        'execute unless score @s rpg.mtier matches 1.. run data modify entity @s data.scolor set value "gray"',
        'execute unless score @s rpg.mtier matches 1.. run data modify entity @s data.tline set value ""',
        'execute if score @s rpg.mtier matches 1.. if score @s rpg.full matches 0 run data modify entity @s data.scolor set value "green"',
        'execute if score @s rpg.mtier matches 1.. run function rpg:minion/label_working with entity @s data',
        'execute if score @s rpg.full matches 1 run data modify entity @s data.status set value "Storage full! Empty the barrel"',
        'execute if score @s rpg.full matches 1 run data modify entity @s data.scolor set value "red"',
        'execute if score @s rpg.mtier matches 1.. if score @s rpg.msleep matches 1 run data modify entity @s data.status set value "Sleeping until morning"',
        'execute if score @s rpg.mtier matches 1.. if score @s rpg.msleep matches 1 run data modify entity @s data.scolor set value "blue"',
        "function rpg:minion/label_set with entity @s data",
        "tag @e[tag=rpg.curlabel] remove rpg.curlabel",
    ])
    fn("minion/label_working", ['$data modify entity @s data.status set value "$(tier) Minion · every $(secs)s"',
                                '$data modify entity @s data.tline set value "\\nTool: $(tool)"'])
    fn("minion/label_set", ['$data modify entity @n[type=minecraft:text_display,tag=rpg.curlabel] text set value ["",{"text":"$(glyph) $(name)\\n","color":"gold"},{"text":"$(status)","color":"$(scolor)"},{"text":"$(tline)","color":"gray"}]'])

    # ---------------- breaking a station: hand back station, minion and its tool
    fn("minion/broken", [
        "scoreboard players operation #sid rpg.tmp = @s rpg.sid",
        "function rpg:minion/drop_station with entity @s data",
        *[f"execute if score @s rpg.mtier matches {t[1]} run loot spawn ~ ~ ~ loot rpg:minion/item/{t[1]}" for t in TIERS],
        "execute as @e[type=minecraft:copper_golem,tag=rpg.minion,distance=..3] if score @s rpg.sid = #sid rpg.tmp run tag @s add rpg.curgolem",
        "execute if items entity @e[tag=rpg.curgolem,limit=1] weapon.mainhand * run function rpg:minion/drop_tool",
        "item replace entity @e[tag=rpg.curgolem] weapon.mainhand with minecraft:air",
        "data modify entity @e[tag=rpg.curgolem,limit=1] DeathLootTable set value \"minecraft:empty\"",
        "tag @e[tag=rpg.curgolem] remove rpg.curgolem",
        "execute as @e[tag=rpg.mlinked,distance=..3] if score @s rpg.sid = #sid rpg.tmp run kill @s",
        "kill @s",
    ])
    fn("minion/drop_station", [
        "execute as @e[type=minecraft:item,distance=..1.5,limit=1] if items entity @s contents minecraft:barrel[!minecraft:custom_data] run kill @s",
        "$execute unless entity @a[gamemode=creative,distance=..8] run loot spawn ~ ~ ~ loot rpg:minion/station_item/$(type)",
    ])

    # ---------------- guide (chat) and admin
    guide = ['tellraw @s {"text":"━━━━━━━━ 🛠 Minions ━━━━━━━━","color":"gold"}',
             'tellraw @s {"text":"Recipes: find the books \\"Golemancy\\" (minions) and \\"The Workshop Ledger\\" (stations) in structure chests.","color":"yellow"}',
             'tellraw @s {"text":"1. Craft a work station and place it.","color":"gray"}',
             'tellraw @s {"text":"2. Craft a Copper Minion.","color":"gray"}',
             'tellraw @s {"text":"3. Look at the station and right-click with the Minion.","color":"gray"}',
             'tellraw @s {"text":"4. Right-click the minion with a tool: better tools find better loot and work faster.","color":"gray"}',
             'tellraw @s {"text":"5. Collect resources from the barrel. Hoppers work too.","color":"gray"}',
             'tellraw @s {"text":"Minions sleep at night and start again in the morning.","color":"gray"}',
             'tellraw @s {"text":"Upgrade: craft a minion with the next tier material (see Golemancy).","color":"gray"}',
             'tellraw @s {"text":"Break the station to get the station, minion and tool back.","color":"gray"}']
    for t in TIERS:
        guide.append("tellraw @s " + snbt(["", {"text": f" {t[2]} Minion", "color": t[3]},
                                           {"text": f"  every {t[4] // 20}s", "color": "dark_gray"}]))
    guide.append('tellraw @s {"text":" Tool tiers: none → wood/gold → stone/copper → iron → diamond → netherite. Fishing: rod, + Luck of the Sea. A Netherite Minion always finds netherite-tier loot.","color":"dark_gray"}')
    for sid, st in STATIONS.items():
        guide.append("tellraw @s " + snbt(["", {"text": f" {st['glyph']} {st['name']}", "color": "gold"},
                                           {"text": f"  takes a {TOOL_NOUN[sid]} · levels with {st['skill']}", "color": "dark_gray"}]))
    fn("menu/minions", guide)
    fn("admin/give_minion_kit", [
        *[f"loot give @s loot rpg:minion/station_item/{sid}" for sid in STATIONS],
        *[f"loot give @s loot rpg:minion/item/{t[1]}" for t in TIERS],
    ])
    return recipes


TIER_COLORS = {"copper": ((200, 110, 70), (120, 60, 40)), "iron": ((200, 200, 205), (120, 120, 130)),
               "gold": ((240, 200, 60), (160, 120, 30)), "diamond": ((90, 220, 220), (40, 130, 140)),
               "netherite": ((90, 76, 84), (44, 34, 40))}
GOLEM_STAGE_FILES = {"copper": "copper_golem", "iron": "copper_golem_exposed",
                     "gold": "copper_golem_weathered", "diamond": "copper_golem_oxidized"}
