"""Mob levels 1-80 and level-band class XP.

A hostile mob gets its level the first time the pack sees it: distance from 0,0 sets the base, harsher biomes and
deep caves add to it, the Nether and the End start high. Health, melee damage, arrow damage and armor scale with it,
and the name reads "[Lv 34] Zombie". Killing a mob near your own level gives bonus class XP; mobs far below give none.
"""

MAX_LEVEL = 80
HP_PER_LEVEL = 0.08        # +8% max health per level above 1
DMG_PER_LEVEL = 0.025      # +2.5% melee and arrow damage per level above 1
ARMOR_PER_LEVEL = 0.125    # +1 armor per 8 levels
LEVEL_VERSION = 2         # bump when the scaling changes: mobs leveled before get re-scaled
BAND_XP = 40               # class XP for a kill in band b: b*BAND_XP - BAND_XP/2
BANDS = range(1, 9)        # band b = levels 10b-9 .. 10b
BAND_COLOR = {1: "gray", 2: "green", 3: "aqua", 4: "yellow", 5: "gold", 6: "red", 7: "dark_red", 8: "dark_purple"}
NO_LEVEL = {"ender_dragon", "wither"}

# (dimension, base level, blocks per level, cap before biome/depth/spread)
DIMENSIONS = [("minecraft:overworld", 1, 80, 55), ("minecraft:the_nether", 40, 50, 60), ("minecraft:the_end", 65, 250, 77)]
BIOME_BONUS = {
    "hard": (5, ["#minecraft:is_jungle", "#minecraft:is_badlands", "minecraft:dark_forest", "minecraft:pale_garden",
                 "minecraft:swamp", "minecraft:mangrove_swamp", "minecraft:snowy_slopes", "minecraft:frozen_peaks",
                 "minecraft:jagged_peaks", "minecraft:stony_peaks", "minecraft:ice_spikes", "minecraft:soul_sand_valley",
                 "minecraft:basalt_deltas"]),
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

    fn("lvl/load", ["scoreboard objectives add rpg.mlvl dummy",
                    "scoreboard players set #-1 rpg.const -1", "scoreboard players set #1000 rpg.const 1000"])
    fn("lvl/slow", ["execute as @e[type=#rpg:leveled,tag=!rpg.lv] at @s run function rpg:lvl/assign",
                    f"execute as @e[type=#rpg:leveled,tag=rpg.lv,tag=!rpg.lv{LEVEL_VERSION}] if score @s rpg.mlvl matches 1.. run function rpg:lvl/apply"])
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
        "execute store result score #r rpg.tmp run random value -3..3",
        "scoreboard players operation #l rpg.tmp += #r rpg.tmp",
        "execute if score #l rpg.tmp matches ..0 run scoreboard players set #l rpg.tmp 1",
        f"execute if score #l rpg.tmp matches {MAX_LEVEL + 1}.. run scoreboard players set #l rpg.tmp {MAX_LEVEL}",
        "scoreboard players operation @s rpg.mlvl = #l rpg.tmp",
        "function rpg:lvl/apply",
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
    ])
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
        "execute unless score @s rpg.class matches 1.. run return 0",
        "execute if entity @s[gamemode=creative] run return 0",
        "scoreboard players operation #pb rpg.tmp = @s rpg.clvl",
        "scoreboard players remove #pb rpg.tmp 1",
        "scoreboard players operation #pb rpg.tmp /= #10 rpg.const",
        "scoreboard players add #pb rpg.tmp 1",
        "execute if score #pb rpg.tmp matches 9.. run scoreboard players set #pb rpg.tmp 8",
        "scoreboard players operation #pb rpg.tmp -= #mb rpg.tmp",
        'execute if score #pb rpg.tmp matches 2.. run return run title @s actionbar {"text":"Too weak to teach you anything","color":"dark_gray"}',
        "scoreboard players operation #bx rpg.tmp = #mb rpg.tmp",
        f"scoreboard players set #k rpg.tmp {BAND_XP}",
        "scoreboard players operation #bx rpg.tmp *= #k rpg.tmp",
        f"scoreboard players remove #bx rpg.tmp {BAND_XP // 2}",
        "scoreboard players operation @s rpg.cxp += #bx rpg.tmp",
        "execute store result storage rpg:tmp lv.x int 1 run scoreboard players get #bx rpg.tmp",
        "function rpg:lvl/kill_msg with storage rpg:tmp lv",
        "function rpg:class/check_up",
    ])
    fn("lvl/kill_msg", ['$title @s actionbar {"text":"+$(x) class XP","color":"aqua"}'])

    fn("admin/mob_level", [  # /function rpg:admin/mob_level {level:40}: relevel the nearest mob
        "$execute as @n[type=#rpg:leveled,distance=..16] run function rpg:lvl/force {level:$(level)}"])
    fn("lvl/force", [*[f"tag @s remove rpg.lb{b}" for b in BANDS], "tag @s add rpg.lv",
                     "$scoreboard players set @s rpg.mlvl $(level)", "data remove entity @s CustomName", "function rpg:lvl/apply"])
    fn("lvl/uninstall", ["scoreboard objectives remove rpg.mlvl"])
