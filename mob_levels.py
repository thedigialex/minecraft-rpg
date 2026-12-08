"""Mob levels 1-80, elites, level loot and level-band class XP.

A hostile mob gets its level the first time the pack sees it: distance from 0,0 sets the base, harsher biomes, deep
caves, night and thunderstorms add to it, the Nether and the End start high. Health, melee damage, arrow damage and
armor scale with it, and the name reads "[Lv 34] Zombie". About 1 in 50 is an elite with a trait. Higher levels drop
more: extra rolls of their normal loot, treasure, and maps to great structures. Killing a mob near your own level
gives bonus class XP; mobs far below give none.
"""
import os

MAX_LEVEL = 80
HP_PER_LEVEL = 0.08        # +8% max health per level above 1
DMG_PER_LEVEL = 0.025      # +2.5% melee and arrow damage per level above 1
ARMOR_PER_LEVEL = 0.125    # +1 armor per 8 levels
LEVEL_VERSION = 2         # bump when the scaling changes: mobs leveled before get re-scaled
BAND_XP = 40               # class XP for a kill in band b: b*BAND_XP - BAND_XP/2
BANDS = range(1, 9)        # band b = levels 10b-9 .. 10b
BAND_COLOR = {1: "gray", 2: "green", 3: "aqua", 4: "yellow", 5: "gold", 6: "red", 7: "dark_red", 8: "dark_purple"}
NO_LEVEL = {"ender_dragon", "wither"}
NIGHT_BONUS, STORM_BONUS = 3, 6   # overworld spawns at night / in a thunderstorm (the larger one counts)
ELITE_CHANCE = 0.02
ELITE_LEVELS = 2
# trait -> attribute modifiers (attribute, amount, operation) and an effect, on top of +50% health for every elite
ELITE_TRAITS = {
    "Swift": ([("movement_speed", 0.35, "add_multiplied_base")], None),
    "Armored": ([("armor", 8, "add_value"), ("armor_toughness", 4, "add_value"), ("knockback_resistance", 0.5, "add_value")], None),
    "Vampiric": ([("attack_damage", 0.25, "add_multiplied_base")], "regeneration"),
    "Brute": ([("scale", 0.25, "add_multiplied_base"), ("attack_damage", 0.4, "add_multiplied_base"),
               ("knockback_resistance", 0.3, "add_value")], None),
}
EXTRA_ROLLS = [(20, 0.35), (40, 0.35), (60, 0.35)]       # (min level, chance) of one more roll of the mob's own loot
TREASURE_CHANCE = [(25, 0.03), (50, 0.04), (70, 0.05)]  # (min level, chance) of a treasure roll, player kills only
MAP_LEVEL, MAP_CHANCE = 30, 0.015
XP_PER_BAND = 2                 # extra vanilla XP points per band on a player kill
ELITE_XP, ELITE_CLASS_XP = 20, 100
ASSIST_RANGE, ASSIST_PCT = 24, 50   # other players this close to a kill get this share of its class XP
# rapid-kill guard (stops AFK farms minting treasure and class XP): each kill adds KILL_HEAT, which cools by
# HEAT_COOL every half second (so 20 kills a minute never builds up); at FARM_HEAT the level bonuses pause
KILL_HEAT, HEAT_COOL, FARM_HEAT, HEAT_CAP = 30, 5, 600, 1200

# (dimension, base level, blocks per level, cap before biome/depth/spread)
DIMENSIONS = [("minecraft:overworld", 1, 80, 55), ("minecraft:the_nether", 40, 50, 60), ("minecraft:the_end", 65, 250, 77)]
BIOME_BONUS = {
    "hard": (5, ["#minecraft:is_jungle", "#minecraft:is_badlands", "minecraft:dark_forest", "minecraft:pale_garden",
                 "minecraft:swamp", "minecraft:mangrove_swamp", "minecraft:snowy_slopes", "minecraft:frozen_peaks",
                 "minecraft:jagged_peaks", "minecraft:stony_peaks", "minecraft:ice_spikes", "minecraft:soul_sand_valley",
                 "minecraft:basalt_deltas", "minecraft:ice_caves"]),
    "deep": (15, ["minecraft:deep_dark"]),
}


def band_of(level):
    return min(8, (level - 1) // 10 + 1)


def build(h):
    fn, js = h["fn"], h["js"]
    mobs = [m for m in h["kill_mobs"] if m not in NO_LEVEL]
    js("data/rpg/tags/entity_type/leveled.json", {"values": [f"minecraft:{m}" for m in mobs]})
    for key, (_, biomes) in BIOME_BONUS.items():
        js(f"data/rpg/tags/worldgen/biome/lvl_{key}.json", {"values": [{"id": b, "required": False} if not b.startswith("#") else b
                                                                         for b in biomes]})

    js("data/rpg/predicate/thunder.json", {"type": "minecraft:weather_check", "thundering": True})
    js("data/rpg/predicate/elite_roll.json", {"type": "minecraft:random_chance", "chance": ELITE_CHANCE})
    write_loot(h, mobs)

    fn("lvl/load", ["scoreboard objectives add rpg.mlvl dummy", "scoreboard objectives add rpg.krate dummy",
                    "scoreboard players set #-1 rpg.const -1", "scoreboard players set #1000 rpg.const 1000"])
    fn("lvl/slow", ["execute as @e[type=#rpg:leveled,tag=!rpg.lv] at @s run function rpg:lvl/assign",
                    f"execute as @e[type=#rpg:leveled,tag=rpg.lv,tag=!rpg.lv{LEVEL_VERSION}] if score @s rpg.mlvl matches 1.. run function rpg:lvl/apply"])
    fn("lvl/player_slow", [
        "scoreboard players add @s rpg.krate 0",   # loot conditions need the score to exist
        f"execute if score @s rpg.krate matches 1.. run scoreboard players remove @s rpg.krate {HEAT_COOL}",
        f"execute if score @s rpg.krate matches {HEAT_CAP + 1}.. run scoreboard players set @s rpg.krate {HEAT_CAP}",
    ])
    fn("lvl/tick", ["execute as @e[type=#minecraft:arrows,tag=!rpg.lva] run function rpg:lvl/arrow"])

    # ---- picking the level
    fn("lvl/assign", [
        "tag @s add rpg.lv",
        "execute if entity @s[tag=rpg.badd] run return run function rpg:lvl/from_boss",
        "execute if entity @s[tag=rpg.boss] run return 0",
        "execute store result score #x rpg.tmp run data get entity @s Pos[0]",
        "execute store result score #z rpg.tmp run data get entity @s Pos[2]",
        "execute if score #x rpg.tmp matches ..-1 run scoreboard players operation #x rpg.tmp *= #-1 rpg.const",
        "execute if score #z rpg.tmp matches ..-1 run scoreboard players operation #z rpg.tmp *= #-1 rpg.const",
        # max + min/2 is within ~12% of the true distance
        "scoreboard players operation #d rpg.tmp = #x rpg.tmp",
        "scoreboard players operation #d rpg.tmp > #z rpg.tmp",
        "scoreboard players operation #m rpg.tmp = #x rpg.tmp",
        "scoreboard players operation #m rpg.tmp < #z rpg.tmp",
        "scoreboard players operation #m rpg.tmp /= #2 rpg.const",
        "scoreboard players operation #d rpg.tmp += #m rpg.tmp",
        "scoreboard players set #l rpg.tmp -1",
        *[f"execute if dimension {dim} run function rpg:lvl/dim_{i}" for i, (dim, *_) in enumerate(DIMENSIONS)],
        "execute if score #l rpg.tmp matches -1 run function rpg:lvl/dim_0",
        *[f"execute if biome ~ ~ ~ #rpg:lvl_{key} run scoreboard players add #l rpg.tmp {bonus}"
          for key, (bonus, _) in BIOME_BONUS.items()],
        "execute if dimension minecraft:overworld if entity @s[y=-64,dy=63] run scoreboard players add #l rpg.tmp 5",
        "execute if dimension minecraft:overworld if entity @s[y=-64,dy=31] run scoreboard players add #l rpg.tmp 5",
        f"execute if dimension minecraft:overworld if predicate rpg:thunder run scoreboard players add #l rpg.tmp {STORM_BONUS}",
        f"execute if dimension minecraft:overworld unless predicate rpg:thunder if predicate rpg:night run scoreboard players add #l rpg.tmp {NIGHT_BONUS}",
        "execute store result score #r rpg.tmp run random value -3..3",
        "scoreboard players operation #l rpg.tmp += #r rpg.tmp",
        "scoreboard players set #elite rpg.tmp 0",
        "execute unless data entity @s CustomName if predicate rpg:elite_roll run scoreboard players set #elite rpg.tmp 1",
        f"execute if score #elite rpg.tmp matches 1 run scoreboard players add #l rpg.tmp {ELITE_LEVELS}",
        "execute if score #l rpg.tmp matches ..0 run scoreboard players set #l rpg.tmp 1",
        f"execute if score #l rpg.tmp matches {MAX_LEVEL + 1}.. run scoreboard players set #l rpg.tmp {MAX_LEVEL}",
        "scoreboard players operation @s rpg.mlvl = #l rpg.tmp",
        "function rpg:lvl/apply",
        "execute if score #elite rpg.tmp matches 1 run function rpg:lvl/elite",
    ])
    for i, (dim, base, per, cap) in enumerate(DIMENSIONS):
        fn(f"lvl/dim_{i}", [
            "scoreboard players operation #l rpg.tmp = #d rpg.tmp",
            f"scoreboard players set #k rpg.tmp {per}",
            "scoreboard players operation #l rpg.tmp /= #k rpg.tmp",
            f"scoreboard players add #l rpg.tmp {base}",
            f"execute if score #l rpg.tmp matches {cap + 1}.. run scoreboard players set #l rpg.tmp {cap}",
        ])
    fn("lvl/from_boss", [  # a boss's helpers fight at its level
        "scoreboard players set #l rpg.tmp 0",
        "execute store result score #l rpg.tmp run scoreboard players get @n[tag=rpg.boss,distance=..32] rpg.mlvl",
        "execute if score #l rpg.tmp matches ..0 run return run function rpg:lvl/assign_plain",
        "scoreboard players operation @s rpg.mlvl = #l rpg.tmp",
        "function rpg:lvl/apply",
    ])
    fn("lvl/assign_plain", ["tag @s remove rpg.badd", "function rpg:lvl/assign"])

    # ---- applying it: #e = levels above 1 that count (bosses count half)
    fn("lvl/apply", [
        f"tag @s add rpg.lv{LEVEL_VERSION}",
        "scoreboard players operation #e rpg.tmp = @s rpg.mlvl",
        "scoreboard players remove #e rpg.tmp 1",
        "execute if entity @s[tag=rpg.boss] run scoreboard players operation #e rpg.tmp /= #2 rpg.const",
        f"execute store result storage rpg:tmp lv.h double {HP_PER_LEVEL} run scoreboard players get #e rpg.tmp",
        f"execute store result storage rpg:tmp lv.d double {DMG_PER_LEVEL} run scoreboard players get #e rpg.tmp",
        f"execute store result storage rpg:tmp lv.a double {ARMOR_PER_LEVEL} run scoreboard players get #e rpg.tmp",
        "execute store result storage rpg:tmp lv.l int 1 run scoreboard players get @s rpg.mlvl",
        *[f"execute if score @s rpg.mlvl matches {10 * b - 9}..{10 * b} run function rpg:lvl/band {{b:{b},c:\"{BAND_COLOR[b]}\"}}"
          for b in BANDS],
        "function rpg:lvl/mods with storage rpg:tmp lv",
        "execute store result entity @s Health float 0.01 run attribute @s minecraft:max_health get 100",
        "execute unless data entity @s CustomName run function rpg:lvl/name",
        "execute unless data entity @s DeathLootTable run function rpg:lvl/loot",
    ])
    fn("lvl/loot", [f'execute if entity @s[type=minecraft:{m}] run return run data modify entity @s DeathLootTable set value "rpg:lvl/{m}"'
                    for m in mobs if has_vanilla_loot(h, m)])

    # ---- elites
    traits = list(ELITE_TRAITS)
    fn("lvl/elite", [
        "tag @s add rpg.elite",
        "data modify entity @s Glowing set value 1b",
        "attribute @s minecraft:max_health modifier add rpg:elite 0.5 add_multiplied_total",
        f"execute store result score #t rpg.tmp run random value 1..{len(traits)}",
        *[f"execute if score #t rpg.tmp matches {i} run function rpg:lvl/trait/{t.lower()}" for i, t in enumerate(traits, 1)],
        "execute store result entity @s Health float 0.01 run attribute @s minecraft:max_health get 100",
        "function rpg:lvl/elite_name with storage rpg:tmp lv",
    ])
    for t, (mods, effect) in ELITE_TRAITS.items():
        fn(f"lvl/trait/{t.lower()}", [
            f'data modify storage rpg:tmp lv.t set value "{t}"',
            *[f"attribute @s minecraft:{a} modifier add rpg:elite_t {v} {op}" for a, v, op in mods],
            *([f"effect give @s minecraft:{effect} infinite 0 true"] if effect else []),
        ])
    fn("lvl/elite_name", ['$data modify entity @s CustomName set value {"text":"[Lv $(l)] ","color":"$(c)",'
                          '"extra":[{"text":"★ $(t) ","color":"gold","bold":true},{"translate":"$(k)","color":"gold"}]}'])
    js("data/rpg/advancement/lvl/kill_elite.json", {
        "criteria": {"kill": {"trigger": "minecraft:player_killed_entity", "conditions": {
            "entity": {"type": "minecraft:entity_properties", "entity": "this",
                       "predicate": {"minecraft:nbt": "{Tags:[\"rpg.elite\"]}"}}}}},
        "rewards": {"function": "rpg:lvl/kill_elite"}})
    fn("lvl/kill_elite", [
        "advancement revoke @s only rpg:lvl/kill_elite",
        "execute if entity @s[gamemode=creative] run return 0",
        f"execute if score @s rpg.krate matches {FARM_HEAT}.. run return 0",
        f"xp add @s {ELITE_XP} points",
        'title @s actionbar {"text":"★ Elite slain!","color":"gold","bold":true}',
        "tag @s add rpg.killer",
        f"execute at @s as @a[distance=..{ASSIST_RANGE},tag=!rpg.killer,gamemode=!spectator,gamemode=!creative,scores={{rpg.class=1..}}] "
        f"run function rpg:lvl/elite_assist",
        "tag @s remove rpg.killer",
        "execute unless score @s rpg.class matches 1.. run return 0",
        f"scoreboard players add @s rpg.cxp {ELITE_CLASS_XP}",
        "function rpg:class/check_up",
    ])
    fn("lvl/elite_assist", [f"scoreboard players add @s rpg.cxp {ELITE_CLASS_XP * ASSIST_PCT // 100}",
                            'title @s actionbar {"text":"★ Elite slain! (assist)","color":"gold"}',
                            "function rpg:class/check_up"])
    fn("lvl/band", ["$tag @s add rpg.lb$(b)", '$data modify storage rpg:tmp lv.c set value "$(c)"'])
    fn("lvl/mods", [
        *[f"attribute @s minecraft:{a} modifier remove rpg:lvl" for a in ("max_health", "armor", "attack_damage")],
        "$attribute @s minecraft:max_health modifier add rpg:lvl $(h) add_multiplied_base",
        "$attribute @s minecraft:armor modifier add rpg:lvl $(a) add_value",
        # creepers, ghasts and the like have no attack_damage: this line just fails for them
        "$attribute @s minecraft:attack_damage modifier add rpg:lvl $(d) add_multiplied_base",
    ])
    fn("lvl/name", [
        *[f'execute if entity @s[type=minecraft:{m}] run data modify storage rpg:tmp lv.k set value "entity.minecraft.{m}"'
          for m in mobs],
        "function rpg:lvl/name_set with storage rpg:tmp lv",
    ])
    fn("lvl/name_set", ['$data modify entity @s CustomName set value {"text":"[Lv $(l)] ","color":"$(c)",'
                        '"extra":[{"translate":"$(k)","color":"white"}]}'])

    # ---- arrows shot by a leveled mob hit harder
    fn("lvl/arrow", [
        "tag @s add rpg.lva",
        "scoreboard players set #l rpg.tmp 0",
        "execute on origin if entity @s[tag=rpg.lv] run scoreboard players operation #l rpg.tmp = @s rpg.mlvl",
        "execute unless score #l rpg.tmp matches 2.. run return 0",
        "scoreboard players remove #l rpg.tmp 1",
        f"scoreboard players set #k rpg.tmp {round(DMG_PER_LEVEL * 1000)}",
        "scoreboard players operation #l rpg.tmp *= #k rpg.tmp",
        "scoreboard players operation #l rpg.tmp += #1000 rpg.const",
        "execute store result score #ad rpg.tmp run data get entity @s damage 1000",
        "scoreboard players operation #ad rpg.tmp *= #l rpg.tmp",
        "scoreboard players operation #ad rpg.tmp /= #1000 rpg.const",
        "execute store result entity @s damage double 0.001 run scoreboard players get #ad rpg.tmp",
    ])

    # ---- class XP by level band: nothing for mobs two or more bands below you
    for b in BANDS:
        js(f"data/rpg/advancement/lvl/kill_b{b}.json", {
            "criteria": {"kill": {"trigger": "minecraft:player_killed_entity", "conditions": {
                "entity": {"type": "minecraft:entity_properties", "entity": "this",
                           "predicate": {"minecraft:nbt": "{Tags:[\"rpg.lb" + str(b) + "\"]}"}}}}},
            "rewards": {"function": f"rpg:lvl/kill_b{b}"}})
        fn(f"lvl/kill_b{b}", [f"advancement revoke @s only rpg:lvl/kill_b{b}",
                              f"scoreboard players set #mb rpg.tmp {b}", "function rpg:lvl/kill"])
    fn("lvl/kill", [
        "execute if entity @s[gamemode=creative] run return 0",
        f"scoreboard players add @s rpg.krate {KILL_HEAT}",
        f'execute if score @s rpg.krate matches {FARM_HEAT}.. run return run title @s actionbar '
        '{"text":"Killing very fast: level bonuses paused for a moment","color":"dark_gray"}',
        *[f"execute if score #mb rpg.tmp matches {b} run xp add @s {b * XP_PER_BAND} points" for b in BANDS],
        "tag @s add rpg.killer",
        f"execute at @s as @a[distance=..{ASSIST_RANGE},tag=!rpg.killer,gamemode=!spectator,gamemode=!creative,scores={{rpg.class=1..}}] "
        "run function rpg:lvl/kill_assist",
        "tag @s remove rpg.killer",
        "scoreboard players set #assist rpg.tmp 0",
        "function rpg:lvl/kill_class",
    ])
    fn("lvl/kill_assist", ["scoreboard players set #assist rpg.tmp 1", "function rpg:lvl/kill_class"])
    fn("lvl/kill_class", [
        "execute unless score @s rpg.class matches 1.. run return 0",
        "scoreboard players operation #pb rpg.tmp = @s rpg.clvl",
        "scoreboard players remove #pb rpg.tmp 1",
        "scoreboard players operation #pb rpg.tmp /= #10 rpg.const",
        "scoreboard players add #pb rpg.tmp 1",
        "execute if score #pb rpg.tmp matches 9.. run scoreboard players set #pb rpg.tmp 8",
        "scoreboard players operation #pb rpg.tmp -= #mb rpg.tmp",
        "execute if score #pb rpg.tmp matches 2.. if score #assist rpg.tmp matches 1 run return 0",
        'execute if score #pb rpg.tmp matches 2.. run return run title @s actionbar {"text":"Too weak to teach you anything","color":"dark_gray"}',
        "scoreboard players operation #bx rpg.tmp = #mb rpg.tmp",
        f"scoreboard players set #k rpg.tmp {BAND_XP}",
        "scoreboard players operation #bx rpg.tmp *= #k rpg.tmp",
        f"scoreboard players remove #bx rpg.tmp {BAND_XP // 2}",
        f"scoreboard players set #k rpg.tmp {ASSIST_PCT}",
        "execute if score #assist rpg.tmp matches 1 run scoreboard players operation #bx rpg.tmp *= #k rpg.tmp",
        "execute if score #assist rpg.tmp matches 1 run scoreboard players operation #bx rpg.tmp /= #100 rpg.const",
        "scoreboard players operation @s rpg.cxp += #bx rpg.tmp",
        "execute store result storage rpg:tmp lv.x int 1 run scoreboard players get #bx rpg.tmp",
        "execute if score #assist rpg.tmp matches 1 run function rpg:lvl/assist_msg with storage rpg:tmp lv",
        "execute if score #assist rpg.tmp matches 0 run function rpg:lvl/kill_msg with storage rpg:tmp lv",
        "function rpg:class/check_up",
    ])
    fn("lvl/kill_msg", ['$title @s actionbar {"text":"+$(x) class XP","color":"aqua"}'])
    fn("lvl/assist_msg", ['$title @s actionbar {"text":"+$(x) class XP (assist)","color":"aqua"}'])

    fn("admin/mob_level", [  # /function rpg:admin/mob_level {level:40}: relevel the nearest mob
        "$execute as @n[type=#rpg:leveled,distance=..16] run function rpg:lvl/force {level:$(level)}"])
    fn("lvl/force", [*[f"tag @s remove rpg.lb{b}" for b in BANDS], "tag @s add rpg.lv",
                     "$scoreboard players set @s rpg.mlvl $(level)", "data remove entity @s CustomName", "function rpg:lvl/apply"])
    fn("lvl/uninstall", ["scoreboard objectives remove rpg.mlvl", "scoreboard objectives remove rpg.krate"])


def has_vanilla_loot(h, mob):
    return not h.get("gen") or os.path.exists(os.path.join(h["gen"], "data", "minecraft", "loot_table", "entities", f"{mob}.json"))


def write_loot(h, mobs):
    """rpg:lvl/<mob> = the mob's vanilla loot plus level pools; set as DeathLootTable on leveled mobs."""
    js = h["js"]

    def all_of(*terms):
        return {"type": "minecraft:all_of", "terms": list(terms)}

    def lvl_at_least(n):
        return {"type": "minecraft:entity_scores", "entity": "this", "scores": {"rpg.mlvl": {"min": n}}}
    elite = {"type": "minecraft:entity_properties", "entity": "this", "predicate": {"minecraft:nbt": "{Tags:[\"rpg.elite\"]}"}}
    # killed by a player who isn't farming (rpg.krate below the guard)
    player = {"type": "minecraft:all_of", "terms": [
        {"type": "minecraft:killed_by_player"},
        {"type": "minecraft:entity_scores", "entity": "attacking_player", "scores": {"rpg.krate": {"max": FARM_HEAT - 1}}}]}

    def ench_book():
        return {"type": "minecraft:item", "name": "minecraft:book", "weight": 4,
                "modifier": {"type": "minecraft:enchant_randomly", "options": "#minecraft:on_random_loot"}}

    def item(name, w, lo=1, hi=1):
        e = {"type": "minecraft:item", "name": f"minecraft:{name}", "weight": w}
        if hi > 1:
            e["modifier"] = {"type": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": lo, "max": hi}}
        return e
    js("data/rpg/loot_table/lvl/treasure.json", {"type": "minecraft:entity", "pools": [{"rolls": 1, "entries": [
        ench_book(), item("diamond", 3), item("emerald", 4, 1, 4), item("golden_apple", 2), item("name_tag", 1),
        item("experience_bottle", 4, 2, 5), item("gold_ingot", 4, 1, 3)]}]})
    js("data/rpg/tags/worldgen/structure/great.json", {"values": ["rpg:castle_keep", "rpg:crypt", "rpg:arcane_academy",
                                                                  "rpg:bandit_fortress", "rpg:sun_temple", "rpg:jungle_ziggurat",
                                                                  "rpg:frost_hall", "rpg:witch_coven"]})
    js("data/rpg/loot_table/lvl/map.json", {"type": "minecraft:entity", "pools": [{"rolls": 1, "entries": [{
        "type": "minecraft:item", "name": "minecraft:map", "modifier": [
            {"type": "minecraft:exploration_map", "destination": "#rpg:great", "decoration": "minecraft:red_x",
             "zoom": 2, "search_radius": 50, "skip_existing_chunks": True},
            {"type": "minecraft:set_name", "name": {"text": "Map to a Great Structure", "color": "gold"}, "target": "item_name"},
            {"type": "minecraft:filtered", "item_filter": {"predicates": {"minecraft:map_id": {}}},
             "on_fail": {"type": "minecraft:discard"}}]}]}]})
    for m in mobs:
        if not has_vanilla_loot(h, m):
            continue
        own = {"type": "minecraft:loot_table", "value": f"minecraft:entities/{m}"}
        pools = [{"rolls": 1, "entries": [own]}]
        pools += [{"rolls": 1, "entries": [own], "condition": all_of(lvl_at_least(lv), {"type": "minecraft:random_chance", "chance": c})}
                  for lv, c in EXTRA_ROLLS]
        pools += [{"rolls": 1, "entries": [{"type": "minecraft:loot_table", "value": "rpg:lvl/treasure"}],
                   "condition": all_of(player, lvl_at_least(lv), {"type": "minecraft:random_chance", "chance": c})}
                  for lv, c in TREASURE_CHANCE]
        pools.append({"rolls": 1, "entries": [{"type": "minecraft:loot_table", "value": "rpg:lvl/map"}],
                      "condition": all_of(player, lvl_at_least(MAP_LEVEL), {"type": "minecraft:random_chance", "chance": MAP_CHANCE},
                                    {"type": "minecraft:location_check", "predicate": {"dimension": "minecraft:overworld"}})})
        pools.append({"rolls": 2, "entries": [own], "condition": elite})
        pools.append({"rolls": 1, "entries": [{"type": "minecraft:loot_table", "value": "rpg:lvl/treasure"}],
                      "condition": all_of(player, elite)})
        js(f"data/rpg/loot_table/lvl/{m}.json", {"type": "minecraft:entity", "pools": pools})
