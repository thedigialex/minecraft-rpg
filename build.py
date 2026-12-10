"""Builds the RPG Skills data pack + resource pack for Minecraft Java 26.4+.

Usage:  python build.py [path/to/vanilla/generated]   (optional: validates ids against registries.json)
Output: datapack/rpg_skills, resourcepack/rpg_resources, dist/*.zip
"""
import json
import os
import shutil
import sys
import zipfile

import anim
import backpacks
import castle
import charms
import classes
import comforts
import dinos
import dragons
import enchants
import extras
import nursery
import fx
import great
import hunter
import kit
import lore
import mage
import minions
import mob_levels
import mounts
import pets
import specs
import stats
import structures
import talent_ui
import talents
import wands
import warrior

ROOT = os.path.dirname(os.path.abspath(__file__))
DP = os.path.join(ROOT, "datapack", "rpg_skills")
RP = os.path.join(ROOT, "resourcepack", "rpg_resources")
DIST = os.path.join(ROOT, "dist")

DATA_FORMAT = (129, 129)      # 26.4 (it names 26.4-only mobs, so it can't load on 26.3)
RESOURCE_FORMAT = (97, 104)

# ---------------------------------------------------------------- tuning

# cumulative XP needed to reach each level (index = level)
THRESHOLDS = [0, 0, 100, 300, 650, 1200, 2000, 3200, 5000, 7500, 11000]
MAX_LEVEL = 10

SKILLS = {
    "mining":      {"name": "Mining",      "color": "gray"},
    "woodcutting": {"name": "Woodcutting", "color": "green"},
    "excavation":  {"name": "Excavation",  "color": "yellow"},
    "farming":     {"name": "Farming",     "color": "gold"},
    "fishing":     {"name": "Fishing",     "color": "aqua"},
    "combat":      {"name": "Combat",      "color": "red"},
}

PERKS = {
    "mining": {
        2: "+10% pickaxe mining speed",
        3: "10% chance to double mined drops",
        4: "+20% pickaxe mining speed",
        5: "Wooden pickaxes mine iron-tier ores · 35% double drops",
        6: "Night vision while holding a pickaxe below Y 50",
        7: "3x3 area mining (sneak for single blocks) · +30% speed",
        8: "50% double drops",
        9: "5x5 area mining · +40% speed",
        10: "Area mining costs no pickaxe durability",
    },
    "woodcutting": {
        2: "+10% axe chopping speed",
        3: "10% chance to double log drops",
        4: "+20% axe chopping speed",
        5: "Tree felling (sneak to chop one log) · 35% double logs",
        6: "Felled trees replant a sapling",
        7: "+30% axe chopping speed",
        8: "50% double logs",
        9: "+40% axe chopping speed",
        10: "Tree felling costs no axe durability",
    },
    "excavation": {
        2: "+10% shovel digging speed",
        3: "10% chance to double dug drops",
        4: "Treasure finds (3% per dig) · +20% speed",
        5: "35% double drops · 5% treasure",
        6: "+30% shovel digging speed",
        7: "3x3 area digging (sneak for single blocks)",
        8: "50% double drops · 8% treasure",
        9: "+40% shovel digging speed",
        10: "5x5 area digging",
    },
    "farming": {
        2: "10% chance to double harvested crops",
        3: "Auto-replant harvested crops (uses a dropped seed)",
        4: "Harvest treasure (3% per crop)",
        5: "35% double crops",
        6: "3x3 harvest while holding a hoe",
        7: "Harvest treasure 6%",
        8: "50% double crops",
        9: "5x5 harvest while holding a hoe",
        10: "Fertile aura: nearby crops grow a stage every 30s",
    },
    "fishing": {
        2: "10% chance of a bonus fish",
        3: "+1 Luck while holding a rod",
        4: "5% chance of a bonus treasure",
        5: "35% bonus fish",
        6: "+2 Luck while holding a rod",
        7: "10% bonus treasure",
        8: "50% bonus fish",
        9: "Water breathing while holding a rod",
        10: "15% bonus treasure · +3 Luck",
    },
    "combat": {
        2: "+0.5 attack damage",
        3: "+1 heart max health",
        4: "+1 attack damage",
        5: "Bloodlust: short Regeneration on every kill",
        6: "+2 hearts max health",
        7: "+1.5 attack damage · +10% knockback resistance",
        8: "Second Wind: Regeneration II below 4 hearts (60s cooldown)",
        9: "+3 hearts max health",
        10: "+2 attack damage · Bloodlust: stronger Regeneration on every kill",
    },
}

# double-drop chance (%) from level n upward
DOUBLE = {
    "mining": {3: 10, 5: 35, 8: 50},
    "woodcutting": {3: 10, 5: 35, 8: 50},
    "excavation": {3: 10, 5: 35, 8: 50},
    "farming": {2: 10, 5: 35, 8: 50},
}
TREASURE = {"excavation": {4: 3, 5: 5, 8: 8}, "farming": {4: 3, 7: 6}}
FISH_BONUS = {2: 10, 5: 35, 8: 50}
FISH_TREASURE = {4: 5, 7: 10, 10: 15}
SPEED = {  # block_break_speed multiplier while holding the skill's tool
    "mining": {2: 0.1, 4: 0.2, 7: 0.3, 9: 0.4},
    "woodcutting": {2: 0.1, 4: 0.2, 7: 0.3, 9: 0.4},
    "excavation": {2: 0.1, 4: 0.2, 6: 0.3, 9: 0.4},
}
LUCK = {3: 1, 6: 2, 10: 3}
AREA = {"mining": {7: 1, 9: 2}, "excavation": {7: 1, 10: 2}, "farming": {6: 1, 9: 2}}
FELL_MAX = 200
# specialization bonuses to a chance: (skill, chance) -> (spec objective, choice, +%)
SPEC_BONUS = {("mining", "double"): ("rpg.gs_mining5", 1, 15), ("woodcutting", "double"): ("rpg.gs_woodcutting5", 1, 15),
              ("farming", "double"): ("rpg.gs_farming5", 1, 15), ("excavation", "treasure"): ("rpg.gs_excavation5", 1, 5),
              ("fishing", "bonus"): ("rpg.gs_fishing5", 1, 15), ("fishing", "treasure"): ("rpg.gs_fishing5", 2, 5)}

WOODS = ["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak", "poplar"]
SAPLING = {w: f"{w}_sapling" for w in WOODS}
SAPLING["mangrove"] = "mangrove_propagule"
NETHER_WOODS = {"crimson": "crimson_fungus", "warped": "warped_fungus"}

MINING_XP = {
    "stone": 1, "deepslate": 1, "granite": 1, "diorite": 1, "andesite": 1, "tuff": 1, "calcite": 1,
    "netherrack": 1, "basalt": 1, "blackstone": 1, "end_stone": 2, "sandstone": 1, "red_sandstone": 1,
    "dripstone_block": 1, "magma_block": 2, "obsidian": 8, "crying_obsidian": 8, "amethyst_block": 2,
    "coal_ore": 3, "deepslate_coal_ore": 4, "copper_ore": 3, "deepslate_copper_ore": 4,
    "iron_ore": 6, "deepslate_iron_ore": 7, "gold_ore": 8, "deepslate_gold_ore": 9, "nether_gold_ore": 4,
    "lapis_ore": 8, "deepslate_lapis_ore": 9, "redstone_ore": 6, "deepslate_redstone_ore": 7,
    "diamond_ore": 25, "deepslate_diamond_ore": 28, "emerald_ore": 30, "deepslate_emerald_ore": 32,
    "nether_quartz_ore": 4, "ancient_debris": 50,
}
WOOD_XP = {}
for w in WOODS:
    WOOD_XP[f"{w}_log"] = 3
    WOOD_XP[f"{w}_wood"] = 3
for w in NETHER_WOODS:
    WOOD_XP[f"{w}_stem"] = 3
    WOOD_XP[f"{w}_hyphae"] = 3
WOOD_XP.update({"brown_mushroom_block": 2, "red_mushroom_block": 2, "mushroom_stem": 2})
DIG_XP = {
    "dirt": 1, "grass_block": 1, "coarse_dirt": 1, "podzol": 1, "rooted_dirt": 1, "mycelium": 2, "mud": 1,
    "sand": 1, "red_sand": 1, "gravel": 2, "clay": 4, "soul_sand": 2, "soul_soil": 2, "snow_block": 1,
}
# crops give XP per mature harvest (detected by a mark on the drop); melon/pumpkin via the stat
CROP_XP = 4
CROPS = ["wheat", "carrots", "potatoes", "beetroots", "nether_wart", "cocoa"]
FARM_BLOCK_XP = {"melon": 4, "pumpkin": 4}
BREED_XP = 8
FISH_XP = 15
KILL_XP = {
    "zombie": 10, "husk": 10, "drowned": 10, "zombie_villager": 10, "skeleton": 10, "stray": 10,
    "bogged": 10, "parched": 10, "spider": 10, "cave_spider": 10, "creeper": 12, "enderman": 15,
    "witch": 15, "slime": 4, "magma_cube": 4, "blaze": 15, "ghast": 20, "wither_skeleton": 20,
    "piglin": 8, "piglin_brute": 25, "zombified_piglin": 8, "hoglin": 15, "zoglin": 15,
    "pillager": 12, "vindicator": 15, "evoker": 30, "illusioner": 30, "ravager": 40, "vex": 5,
    "phantom": 12, "guardian": 15, "elder_guardian": 100, "shulker": 15, "silverfish": 2,
    "endermite": 3, "breeze": 20, "creaking": 20, "warden": 200, "wither": 300, "ender_dragon": 500,
    "zombie_nautilus": 10, "frostbite": 12,
}

# replanting: product item -> (crop block, seed item, soil block)
REPLANT = {
    "wheat": ("wheat", "wheat_seeds", "farmland"),
    "beetroot": ("beetroots", "beetroot_seeds", "farmland"),
    "carrot": ("carrots", None, "farmland"),
    "potato": ("potatoes", None, "farmland"),
    "nether_wart": ("nether_wart", None, "soul_sand"),
}
MATURE = {"wheat": 7, "carrots": 7, "potatoes": 7, "beetroots": 3, "nether_wart": 3}

TOOL_MATERIALS = [  # (prefix, tier, durability)  tier indexes TIER_TAGS
    ("wooden", 0, 59), ("golden", 0, 32), ("stone", 1, 131), ("copper", 2, 190),
    ("iron", 3, 250), ("diamond", 4, 1561), ("netherite", 5, 2031),
]
TIER_TAGS = ["wooden", "stone", "copper", "iron", "diamond", "netherite"]

AREA_BLACKLIST = [
    "spawner", "trial_spawner", "vault", "furnace", "blast_furnace", "smoker", "brewing_stand", "hopper",
    "dispenser", "dropper", "crafter", "ender_chest", "enchanting_table", "anvil", "chipped_anvil",
    "damaged_anvil", "beacon", "bell", "lodestone", "respawn_anchor", "conduit", "end_portal_frame",
    "reinforced_deepslate", "budding_amethyst", "heavy_core", "obsidian", "crying_obsidian",
    "ancient_debris", "netherite_block", "suspicious_sand", "suspicious_gravel", "bedrock",
    "#minecraft:shulker_boxes",
]

EXCAVATION_TREASURE = [  # item, weight, min, max
    ("flint", 20, 1, 3), ("clay_ball", 15, 2, 4), ("bone", 15, 1, 2), ("gold_nugget", 12, 2, 5),
    ("iron_nugget", 12, 3, 6), ("arrow", 8, 2, 4), ("amethyst_shard", 6, 1, 3), ("emerald", 4, 1, 1),
    ("name_tag", 2, 1, 1), ("diamond", 1, 1, 1),
]
FARMING_TREASURE = [
    ("bone_meal", 25, 3, 6), ("golden_carrot", 15, 1, 2), ("glistering_melon_slice", 12, 1, 2),
    ("pumpkin_pie", 12, 1, 2), ("honey_bottle", 10, 1, 1), ("glow_berries", 10, 2, 4),
    ("golden_apple", 3, 1, 1), ("cake", 2, 1, 1),
]

# ---------------------------------------------------------------- helpers

REGISTRY = None
GEN = None


def exists(kind, name):
    if REGISTRY is None:
        return True
    return f"minecraft:{name}" in REGISTRY[f"minecraft:{kind}"]["entries"]


def keep(kind, d):
    out = {k: v for k, v in d.items() if exists(kind, k)}
    dropped = sorted(set(d) - set(out))
    if dropped:
        print(f"  skipping unknown {kind}: {', '.join(dropped)}")
    return out


def write(path, text):
    full = os.path.join(DP, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(text.rstrip("\n") + "\n")


def fn(name, lines):
    write(f"data/rpg/function/{name}.mcfunction", "\n".join(lines))


def js(path, obj):
    write(path, json.dumps(obj, indent=2, ensure_ascii=False))


def snbt(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def steps(table, lvl_score, cmd):
    """Highest matching level wins: emits 'execute if score .. matches N.. run return run <cmd(value)>'."""
    return [f"execute if score @s {lvl_score} matches {lvl}.. run return run {cmd(val)}"
            for lvl, val in sorted(table.items(), reverse=True)]


def chance_fn(s, kind, table):
    """skills/<s>/chance_<kind>: #chance from the level table, plus a specialization bonus."""
    fn(f"skills/{s}/chance_{kind}_base", ["scoreboard players set #chance rpg.tmp 0",
                                          *steps(table, lvl(s), lambda v: f"scoreboard players set #chance rpg.tmp {v}")])
    lines = [f"function rpg:skills/{s}/chance_{kind}_base"]
    if (s, kind) in SPEC_BONUS:
        o, choice, plus = SPEC_BONUS[(s, kind)]
        lines.append(f"execute if score @s {o} matches {choice} run scoreboard players add #chance rpg.tmp {plus}")
    fn(f"skills/{s}/chance_{kind}", lines)


def icon(skill):
    return {"type": "object", "atlas": "minecraft:items", "sprite": f"rpg:item/skill/{skill}"}


def lvl(s):
    return f"rpg.{s}.lvl"


def xp(s):
    return f"rpg.{s}.xp"


# ---------------------------------------------------------------- build


def build():
    global MINING_XP, WOOD_XP, DIG_XP, KILL_XP, FARM_BLOCK_XP
    MINING_XP = keep("block", MINING_XP)
    WOOD_XP = keep("block", WOOD_XP)
    DIG_XP = keep("block", DIG_XP)
    FARM_BLOCK_XP = keep("block", FARM_BLOCK_XP)
    KILL_XP = keep("entity_type", KILL_XP)
    woods = [w for w in WOODS if exists("block", f"{w}_log")]

    if os.path.isdir(DP):
        shutil.rmtree(DP)

    js("pack.mcmeta", {"pack": {
        "description": [{"text": "RPG Skills ", "color": "gold"}, {"text": "· skills, classes & world", "color": "gray"}],
        "min_format": DATA_FORMAT[0], "max_format": DATA_FORMAT[1]}})
    js("data/minecraft/tags/function/load.json", {"values": ["rpg:load"]})
    js("data/minecraft/tags/function/tick.json", {"values": ["rpg:tick"]})

    gathered = {  # skill -> list of (objective, criterion, xp)
        "mining": [(f"rpg.b.{b}", f"minecraft.mined:minecraft.{b}", x) for b, x in MINING_XP.items()],
        "woodcutting": [(f"rpg.b.{b}", f"minecraft.mined:minecraft.{b}", x) for b, x in WOOD_XP.items()],
        "excavation": [(f"rpg.b.{b}", f"minecraft.mined:minecraft.{b}", x) for b, x in DIG_XP.items()],
        "farming": [(f"rpg.b.{b}", f"minecraft.mined:minecraft.{b}", x) for b, x in FARM_BLOCK_XP.items()]
                   + [(f"rpg.b.{c}", f"minecraft.mined:minecraft.{c}", 0) for c in CROPS],
        "combat": [(f"rpg.k.{m}", f"minecraft.killed:minecraft.{m}", x) for m, x in KILL_XP.items()],
    }
    # placing a block you later break gives no XP (blocks whose item has the same id)
    placed = {s: [(f"rpg.p.{o.split('.')[-1]}", f"minecraft.used:minecraft.{o.split('.')[-1]}")
                  for o, _, x in rows if x > 0 and exists("item", o.split('.')[-1])]
              for s, rows in gathered.items() if s != "combat"}

    # ---- load
    L = [
        "scoreboard objectives add rpg.tmp dummy",
        "scoreboard objectives add rpg.const dummy",
        'scoreboard objectives add rpg.menu trigger {"text":"RPG Menu"}',
        'scoreboard objectives add rpg.toggle trigger {"text":"RPG Area Toggle"}',
        "scoreboard objectives add rpg.area_off dummy",
        "scoreboard objectives add rpg.amode dummy",
        "scoreboard objectives add rpg.held dummy",
        "scoreboard objectives add rpg.held_last dummy",
        "scoreboard objectives add rpg.hp health",
        "scoreboard objectives add rpg.sw_cd dummy",
        "scoreboard objectives add rpg.deaths deathCount",
        "scoreboard objectives add rpg.fish minecraft.custom:minecraft.fish_caught",
        "scoreboard objectives add rpg.bred minecraft.custom:minecraft.animals_bred",
        "scoreboard objectives add rpg.kills minecraft.custom:minecraft.mob_kills",
    ]
    for s, meta in SKILLS.items():
        L += [f'scoreboard objectives add {xp(s)} dummy {snbt({"text": meta["name"] + " XP"})}',
              f'scoreboard objectives add {lvl(s)} dummy {snbt({"text": meta["name"] + " Level"})}',
              f"scoreboard objectives add rpg.{s}.debt dummy"]
    seen = set()
    for rows in gathered.values():
        for o, c, _ in rows:
            if o not in seen:
                seen.add(o)
                L.append(f"scoreboard objectives add {o} {c}")
    for rows in placed.values():
        for o, c in rows:
            if o not in seen:
                seen.add(o)
                L.append(f"scoreboard objectives add {o} {c}")
    for i, t in enumerate(THRESHOLDS):
        if i:
            L.append(f"scoreboard players set #t{i} rpg.const {t}")
    L += ["scoreboard players set #10 rpg.const 10",
          # menu buttons run /trigger, and its "Triggered [RPG Class]" chat line means nothing to players: turn command
          # feedback off once, so anyone who turns it back on keeps it
          "execute unless score #cfb rpg.const matches 1 run gamerule send_command_feedback false",
          "scoreboard players set #cfb rpg.const 1",
          "data modify storage rpg:menu bars_f set value " + snbt(["■" * i for i in range(11)]),
          "data modify storage rpg:menu bars_e set value " + snbt(["■" * (10 - i) for i in range(11)]),
          "gamerule block_drops true",
          "function rpg:class/load",
          "function rpg:talent/load",
          "function rpg:warrior/load",
          "function rpg:kit/load",
          "function rpg:comforts/load",
          "function rpg:pet/load",
          "function rpg:dino/load",
          "function rpg:nurse/load",
          "function rpg:boss/load",
          "function rpg:dragon/load", "function rpg:anim/load", "function rpg:ench/load",
          "function rpg:stat/load",
          "function rpg:lvl/load",
          "function rpg:food/load",
          # scores of removed features (soul return, Sky Horn crafting) left in older worlds
          *[f"scoreboard objectives remove {o}" for o in ("rpg.soul", "rpg.soult", "rpg.soulp", "rpg.hcraft", "rpg.hok")],
          "function rpg:spec/load",
          "scoreboard objectives add rpg.hudv dummy",
          "scoreboard objectives add rpg.fxt dummy",
          "function rpg:minion/load",
          "function rpg:lore/load"]
    fn("load", L)

    # ---- tick
    fn("tick", [
        "execute as @e[type=player] at @s run function rpg:player/tick",
        "execute as @e[type=minecraft:wolf,tag=rpg.pbrain] at @s run function rpg:pet/brain_tick",
        "function rpg:dino/tick",
        "function rpg:nurse/tick",
        "function rpg:boss/tick_all",
        "function rpg:dragon/tick",
        "function rpg:lvl/tick",
        "scoreboard players add #timer rpg.tmp 1",
        "execute if score #timer rpg.tmp matches 10.. run function rpg:slow",
        "function rpg:class/fx/tick",
        "function rpg:minion/tick",
        "function rpg:fx/tick",
        "scoreboard players add #ol rpg.tmp 1",
        "execute if score #ol rpg.tmp matches 5.. run function rpg:area/outline_all",
        'execute as @e[type=item,tag=!rpg.seen] if items entity @s contents *[minecraft:custom_data~{rpg_mature:1b}] run data remove entity @s Item.components."minecraft:custom_data"',
        "tag @e[type=item,tag=!rpg.seen] add rpg.seen",
    ])
    fn("slow", [
        "scoreboard players set #timer rpg.tmp 0",
        "scoreboard players add #aura rpg.tmp 1",
        # Green Thumb's aura pulses every other cycle
        "execute if score #aura rpg.tmp matches 60.. run scoreboard players add #aura2 rpg.tmp 1",
        "execute if score #aura2 rpg.tmp matches 2.. run scoreboard players set #aura2 rpg.tmp 0",
        "function rpg:pet/slow",
        "function rpg:dino/slow",
        "function rpg:nurse/slow",
        "function rpg:boss/slow",
        "function rpg:lvl/slow",
        "function rpg:way/upgrade_all",
        "function rpg:way/beam",
        "function rpg:ench/slow",
        "execute as @e[type=player] at @s run function rpg:player/slow",
        "execute if score #aura rpg.tmp matches 60.. run scoreboard players set #aura rpg.tmp 0",
    ])

    # ---- player
    fn("player/tick", [
        "execute unless score @s rpg.mining.lvl matches 1.. run function rpg:player/init",
        "execute unless score @s rpg.id matches 1.. run function rpg:class/init",
        "execute unless score @s rpg.tv matches 1.. run function rpg:talent/migrate",
        "execute if score @s rpg.tv matches 1 run function rpg:talent/migrate2",
        "execute unless score @s rpg.stv matches 1 run function rpg:stat/intro",
        "execute unless score @s rpg.ver matches 6.. run function rpg:lore/migrate",
        "function rpg:minion/player_tick",
        "execute if score @s rpg.hudv matches 1.. run function rpg:hud_cleanup",
        "execute if score @s rpg.muse matches 1.. run scoreboard players remove @s rpg.muse 1",
        "execute if score @s rpg.tuse matches 1.. run scoreboard players remove @s rpg.tuse 1",
        "execute if score @s rpg.deaths matches 1.. run function rpg:player/respawned",
        "scoreboard players set #msg rpg.tmp 0",
        *[f"scoreboard players set #g.{s} rpg.tmp 0" for s in SKILLS],
        *[f"scoreboard players set #c.{s} rpg.tmp 0" for s in SKILLS],
        *[f"function rpg:gather/{s}" for s in gathered],
        *[f"function rpg:gather/placed_{s}" for s in placed],
        "execute if score @s rpg.fish matches 1.. run function rpg:skills/fishing/catch",
        "execute if score @s rpg.bred matches 1.. run function rpg:skills/farming/bred",
        "execute if score @s rpg.kills matches 1.. if score @s rpg.puid matches 1.. run function rpg:pet/owner_kill",
        "execute if score @s rpg.kills matches 1.. run function rpg:skills/combat/kill",
        "execute if entity @s[gamemode=creative] run function rpg:player/creative",
        "function rpg:class/vxp",
        "function rpg:class/eat",
        "execute if score @s rpg.rested matches 1.. run function rpg:rested/boost",
        "function rpg:ench/player_tick",
        "execute if score @s rpg.class matches 1.. run function rpg:class/gain",
        "execute if score @s rpg.ctrig matches 1.. run function rpg:class/trigger",
        "function rpg:comforts/tick",
        "execute if score @s rpg.class matches 1.. run function rpg:class/tick",
        *[f"execute if score #c.{s} rpg.tmp matches 1.. run function rpg:skills/{s}/event"
          for s in ("mining", "woodcutting", "excavation", "farming")],
        *[f"execute if score #g.{s} rpg.tmp matches 1.. run function rpg:skills/add_xp/{s}" for s in SKILLS],
        "execute if score @s rpg.combat.lvl matches 8.. if score @s rpg.hp matches 1..7 unless score @s rpg.sw_cd matches 1.. run function rpg:skills/combat/second_wind",
        "execute if score @s rpg.menu matches 1.. run function rpg:menu/handle",
        "execute if score @s rpg.toggle matches 1.. run function rpg:menu/toggle",
    ])
    fn("player/init", [
        *[f"scoreboard players set @s {lvl(s)} 1" for s in SKILLS],
        *[f"scoreboard players set @s {xp(s)} 0" for s in SKILLS],
        *[f"scoreboard players set @s rpg.{s}.debt 0" for s in SKILLS],
        "scoreboard players set @s rpg.held_last -1",
        "scoreboard players enable @s rpg.menu",
        "scoreboard players enable @s rpg.toggle",
        'tellraw @s [{"text":"⚔ RPG Skills ","color":"gold","bold":true},{"text":"active. Type ","color":"gray","bold":false},{"text":"/trigger rpg.menu","color":"yellow","bold":false,"click_event":{"action":"suggest_command","command":"/trigger rpg.menu"}},{"text":" for the menu, or click ","color":"gray","bold":false},{"text":"[Skills]","color":"aqua","bold":false,"click_event":{"action":"run_command","command":"/trigger rpg.menu set 4"}}]',
    ])
    fn("player/respawned", [
        "scoreboard players reset @s rpg.deaths",
        *[f"function rpg:skills/{s}/apply" for s in SKILLS],
        "function rpg:class/apply",
        "scoreboard players set @s rpg.held_last -1",
    ])
    fn("player/creative", [  # stats still count in creative; drop them
        *[f"scoreboard players set #g.{s} rpg.tmp 0" for s in SKILLS],
        *[f"scoreboard players set #c.{s} rpg.tmp 0" for s in SKILLS],
    ])
    fn("player/slow", [
        "function rpg:player/held",
        "function rpg:lore/check",
        "execute if score @s rpg.class matches 1.. run function rpg:class/slow",
        "function rpg:comforts/slow",
        "function rpg:nurse/player_slow",
        "function rpg:food/slow",
        "function rpg:lvl/player_slow",
        "execute if score @s rpg.puid matches 1.. run function rpg:pet/player_check",
        "execute if score @s rpg.sw_cd matches 1.. run scoreboard players remove @s rpg.sw_cd 10",
        "execute if score @s rpg.mining.lvl matches 5.. if items entity @s weapon.mainhand minecraft:wooden_pickaxe[!minecraft:custom_data~{rpg_tierup:1b}] run item modify entity @s weapon.mainhand rpg:tierup_wood",
        "execute unless score @s rpg.mining.lvl matches 5.. if items entity @s weapon.mainhand minecraft:wooden_pickaxe[minecraft:custom_data~{rpg_tierup:1b}] run item modify entity @s weapon.mainhand rpg:tierdown_wood",
        "execute if score @s rpg.mining.lvl matches 6.. if score @s rpg.held matches 1 if entity @s[y=-64,dy=113] run effect give @s minecraft:night_vision 15 0 true",
        "execute if score @s rpg.fishing.lvl matches 9.. if score @s rpg.held matches 5 run effect give @s minecraft:water_breathing 5 0 true",
        "execute if score #aura rpg.tmp matches 60.. if score @s rpg.farming.lvl matches 10.. unless entity @s[gamemode=spectator] run function rpg:skills/farming/aura",
        "execute if score #aura rpg.tmp matches 60.. if score #aura2 rpg.tmp matches 0 if score @s rpg.farming.lvl matches 5..9 if score @s rpg.gs_farming5 matches 2 unless entity @s[gamemode=spectator] run function rpg:skills/farming/aura",
        "execute if score @s rpg.gs_mining5 matches 2 if score @s rpg.held matches 1 run effect give @s minecraft:haste 2 0 true",
        "execute if score @s rpg.gs_woodcutting10 matches 2 if score @s rpg.held matches 2 run effect give @s minecraft:haste 2 1 true",
        "execute if score @s rpg.gs_fishing10 matches 1 if score @s rpg.held matches 5 run effect give @s minecraft:dolphins_grace 2 0 true",
        "execute if score @s rpg.gs_fishing10 matches 1 if score @s rpg.held matches 5 run effect give @s minecraft:conduit_power 12 0 true",
        "execute if score @s rpg.gs_combat10 matches 2 run function rpg:skills/combat/bulwark",
    ])
    fn("skills/combat/bulwark", [
        "execute store result score #mh rpg.tmp run attribute @s minecraft:max_health get",
        "scoreboard players operation #h2 rpg.tmp = @s rpg.hp",
        "scoreboard players operation #h2 rpg.tmp *= #2 rpg.const",
        "execute if score #h2 rpg.tmp < #mh rpg.tmp run effect give @s minecraft:resistance 2 0 true",
    ])
    fn("player/held", [
        "scoreboard players set @s rpg.held 0",
        "execute if items entity @s weapon.mainhand #minecraft:pickaxes run scoreboard players set @s rpg.held 1",
        "execute if items entity @s weapon.mainhand #minecraft:axes run scoreboard players set @s rpg.held 2",
        "execute if items entity @s weapon.mainhand #minecraft:shovels run scoreboard players set @s rpg.held 3",
        "execute if items entity @s weapon.mainhand #minecraft:hoes run scoreboard players set @s rpg.held 4",
        "execute if items entity @s weapon.mainhand minecraft:fishing_rod run scoreboard players set @s rpg.held 5",
        "execute unless score @s rpg.held = @s rpg.held_last run function rpg:player/held_changed",
    ])
    fn("player/held_changed", [
        "attribute @s minecraft:block_break_speed modifier remove rpg:skill_speed",
        "attribute @s minecraft:luck modifier remove rpg:skill_luck",
        "attribute @s minecraft:block_break_speed modifier remove rpg:spec_speed",
        "attribute @s minecraft:luck modifier remove rpg:spec_luck",
        "execute if score @s rpg.held matches 3 if score @s rpg.gs_excavation5 matches 2 run attribute @s minecraft:block_break_speed modifier add rpg:spec_speed 0.2 add_multiplied_base",
        "execute if score @s rpg.held matches 5 if score @s rpg.gs_fishing10 matches 2 run attribute @s minecraft:luck modifier add rpg:spec_luck 2 add_value",
        "execute if score @s rpg.held matches 1 run function rpg:skills/mining/speed",
        "execute if score @s rpg.held matches 2 run function rpg:skills/woodcutting/speed",
        "execute if score @s rpg.held matches 3 run function rpg:skills/excavation/speed",
        "execute if score @s rpg.held matches 5 run function rpg:skills/fishing/luck",
        "scoreboard players operation @s rpg.held_last = @s rpg.held",
    ])

    # ---- gather: stat objectives -> XP (#g.skill) and block counts (#c.skill)
    for s, rows in gathered.items():
        fn(f"gather/{s}", [
            f'execute if score @s {o} matches 1.. run function rpg:xp/counted {snbt({"obj": o, "xp": x, "skill": s})}'
            for o, _, x in rows])
    for s, rows in placed.items():
        fn(f"gather/placed_{s}", [
            f'execute if score @s {o} matches 1.. run function rpg:xp/placed {snbt({"obj": o, "skill": s})}'
            for o, _ in rows])
    fn("xp/counted", [
        "$scoreboard players operation #n rpg.tmp = @s $(obj)",
        "$scoreboard players reset @s $(obj)",
        "$scoreboard players operation #c.$(skill) rpg.tmp += #n rpg.tmp",
        "$execute if score @s rpg.$(skill).debt matches 1.. run function rpg:xp/pay_debt {skill:\"$(skill)\"}",
        "$scoreboard players set #v rpg.tmp $(xp)",
        "scoreboard players operation #v rpg.tmp *= #n rpg.tmp",
        "$scoreboard players operation #g.$(skill) rpg.tmp += #v rpg.tmp",
    ])
    fn("xp/pay_debt", [
        "$scoreboard players operation #d rpg.tmp = @s rpg.$(skill).debt",
        "scoreboard players operation #d rpg.tmp < #n rpg.tmp",
        "$scoreboard players operation @s rpg.$(skill).debt -= #d rpg.tmp",
        "scoreboard players operation #n rpg.tmp -= #d rpg.tmp",
    ])
    fn("xp/placed", [
        "$scoreboard players operation @s rpg.$(skill).debt += @s $(obj)",
        "$scoreboard players reset @s $(obj)",
        "$execute if score @s rpg.$(skill).debt matches 5000.. run scoreboard players set @s rpg.$(skill).debt 5000",
    ])

    # ---- per-skill XP / level-up / perk text / apply
    for s, meta in SKILLS.items():
        name, color = meta["name"], meta["color"]
        fn(f"skills/add_xp/{s}", [
            f"scoreboard players operation @s {xp(s)} += #g.{s} rpg.tmp",
            *[f"execute if score @s {lvl(s)} matches {n - 1} if score @s {xp(s)} >= #t{n} rpg.const run function rpg:skills/{s}/levelup"
              for n in range(2, MAX_LEVEL + 1)],
            *[f'execute if score @s {lvl(s)} matches ..{MAX_LEVEL - 1} unless score #msg rpg.tmp matches 1 {cond} score @s rpg.rested matches 1.. run title @s actionbar [{snbt({"text": "+", "color": color})},{snbt({"score": {"name": f"#g.{s}", "objective": "rpg.tmp"}, "color": color})},{snbt({"text": f" {name} XP", "color": color})}{rest}]'
              for cond, rest in (("unless", ""), ("if", "," + snbt({"text": "  ☾ rested", "color": "aqua"})))],
        ])
        fn(f"skills/{s}/levelup", [
            f"scoreboard players add @s {lvl(s)} 1",
            "title @s times 5 50 15",
            'title @s title {"text":"LEVEL UP!","color":"gold","bold":true}',
            "title @s subtitle " + snbt([{"text": f"{name} ", "color": color},
                                         {"text": "Level ", "color": "white"},
                                         {"score": {"name": "@s", "objective": lvl(s)}, "color": "yellow"}]),
            "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.6 1.2",
            "particle minecraft:totem_of_undying ~ ~1 ~ 0.4 0.6 0.4 0.3 40",
            'function rpg:fx/ring {p:"minecraft:end_rod"}',
            f"function rpg:fx/helix {{p:{snbt(fx.dust(color))}}}",
            *[f'execute if score @s {lvl(s)} matches {n} run function rpg:fx/text {{text:"{name} {n}",color:"{color}",y:2.1}}'
              for n in range(2, MAX_LEVEL + 1)],
            *[f"execute if score @s {lvl(s)} matches {n} run tellraw @s " + snbt(
                ["", icon(s), {"text": f" {name} {n}", "color": color, "bold": True},
                 {"text": " unlocked: ", "color": "gray"}, {"text": PERKS[s][n], "color": "white"}])
              for n in range(2, MAX_LEVEL + 1)],
            *[f"execute if score @s {lvl(s)} matches {n} run function rpg:spec/prompt/{s}{n}" for n in (5, 10)],
            f"function rpg:skills/{s}/apply",
            "scoreboard players set @s rpg.held_last -1",
        ])

    for s in ("mining", "woodcutting", "excavation"):
        fn(f"skills/{s}/speed", steps(SPEED[s], lvl(s), lambda v: f"attribute @s minecraft:block_break_speed modifier add rpg:skill_speed {v} add_multiplied_base"))
    fn("skills/fishing/luck", steps(LUCK, lvl("fishing"), lambda v: f"attribute @s minecraft:luck modifier add rpg:skill_luck {v} add_value"))
    for s in SKILLS:
        if s != "combat":
            fn(f"skills/{s}/apply", ["scoreboard players set @s rpg.held_last -1"])

    # combat passives
    fn("skills/combat/apply", [
        "attribute @s minecraft:attack_damage modifier remove rpg:combat_damage",
        "attribute @s minecraft:max_health modifier remove rpg:combat_health",
        "attribute @s minecraft:knockback_resistance modifier remove rpg:combat_kb",
        "attribute @s minecraft:attack_damage modifier remove rpg:spec_combat",
        "attribute @s minecraft:max_health modifier remove rpg:spec_combat",
        "execute if score @s rpg.gs_combat5 matches 1 run attribute @s minecraft:attack_damage modifier add rpg:spec_combat 1 add_value",
        "execute if score @s rpg.gs_combat5 matches 2 run attribute @s minecraft:max_health modifier add rpg:spec_combat 4 add_value",
        "function rpg:skills/combat/apply_damage",
        "function rpg:skills/combat/apply_health",
        "execute if score @s rpg.combat.lvl matches 7.. run attribute @s minecraft:knockback_resistance modifier add rpg:combat_kb 0.1 add_value",
    ])
    fn("skills/combat/apply_damage", steps({2: 0.5, 4: 1, 7: 1.5, 10: 2}, lvl("combat"),
                                           lambda v: f"attribute @s minecraft:attack_damage modifier add rpg:combat_damage {v} add_value"))
    fn("skills/combat/apply_health", steps({3: 2, 6: 4, 9: 6}, lvl("combat"),
                                           lambda v: f"attribute @s minecraft:max_health modifier add rpg:combat_health {v} add_value"))
    fn("skills/combat/kill", [
        "execute if score @s rpg.combat.lvl matches 10.. run effect give @s minecraft:regeneration 4 1 true",
        "execute if score @s rpg.combat.lvl matches 5..9 run effect give @s minecraft:regeneration 2 1 true",
        "execute if score @s rpg.gs_combat10 matches 1 run effect give @s minecraft:strength 5 0 true",
        "function rpg:kit/on_kill",
        "scoreboard players reset @s rpg.kills",
    ])
    fn("skills/combat/second_wind", [
        "effect give @s minecraft:regeneration 6 1",
        "scoreboard players set @s rpg.sw_cd 1200",
        "playsound minecraft:block.beacon.power_select player @s ~ ~ ~ 0.7 1.6",
        "particle minecraft:heart ~ ~1.2 ~ 0.4 0.4 0.4 0 8",
        'title @s actionbar {"text":"❤ Second Wind!","color":"red","bold":true}',
        'function rpg:fx/text {text:"❤ Second Wind",color:"red",y:2.1}',
    ])

    # fishing
    fn("skills/fishing/catch", [
        "scoreboard players operation #n rpg.tmp = @s rpg.fish",
        "scoreboard players reset @s rpg.fish",
        "execute if entity @s[gamemode=creative] run return 0",
        f"scoreboard players set #v rpg.tmp {FISH_XP}",
        "scoreboard players operation #v rpg.tmp *= #n rpg.tmp",
        "scoreboard players operation #g.fishing rpg.tmp += #v rpg.tmp",
        "function rpg:skills/fishing/chance_bonus",
        "execute store result score #r rpg.tmp run random value 1..100",
        "execute if score #r rpg.tmp <= #chance rpg.tmp run function rpg:skills/fishing/bonus",
        "function rpg:skills/fishing/chance_treasure",
        "execute store result score #r rpg.tmp run random value 1..100",
        "execute if score #r rpg.tmp <= #chance rpg.tmp run function rpg:skills/fishing/treasure",
    ])
    chance_fn("fishing", "bonus", FISH_BONUS)
    chance_fn("fishing", "treasure", FISH_TREASURE)
    fn("skills/fishing/bonus", [
        "loot give @s loot minecraft:gameplay/fishing/fish",
        'title @s actionbar {"text":"🐟 Bonus catch!","color":"aqua"}',
        'function rpg:fx/text {text:"+1 fish",color:"aqua",y:2.1}',
        "scoreboard players set #msg rpg.tmp 1",
        "playsound minecraft:entity.fishing_bobber.splash player @s ~ ~ ~ 0.5 1.4",
    ])
    fn("skills/fishing/treasure", [
        "loot give @s loot minecraft:gameplay/fishing/treasure",
        'title @s actionbar {"text":"✦ Treasure catch!","color":"gold","bold":true}',
        'function rpg:fx/text {text:"✦ Treasure!",color:"gold",y:2.1}',
        "scoreboard players set #msg rpg.tmp 1",
        "playsound minecraft:entity.player.levelup player @s ~ ~ ~ 0.5 1.8",
    ])

    # ---- gathering events (doubling, area, felling, treasure, replant)
    for s in DOUBLE:
        chance_fn(s, "double", DOUBLE[s])
    for s in TREASURE:
        chance_fn(s, "treasure", TREASURE[s])
    for s in AREA:
        fn(f"skills/{s}/radius_base", ["scoreboard players set #rad rpg.tmp 0",
                                       *steps(AREA[s], lvl(s), lambda v: f"scoreboard players set #rad rpg.tmp {v}")])
        fn(f"skills/{s}/radius", [f"function rpg:skills/{s}/radius_base"] + (
            # Demolitionist: the longest line
            ["execute if score @s rpg.amode matches 1 if score @s rpg.gs_mining10 matches 2 if score #rad rpg.tmp matches 2 run scoreboard players set #rad rpg.tmp 3"]
            if s == "mining" else []))

    fn("drops/roll", [  # as a fresh item entity, #chance set by caller
        "tag @s add rpg.rolled",
        "execute store result score #r rpg.tmp run random value 1..100",
        "execute if score #r rpg.tmp > #chance rpg.tmp run return 0",
        "execute store result entity @s Item.count int 2 run data get entity @s Item.count",
        "particle minecraft:wax_on ~ ~0.3 ~ 0.2 0.2 0.2 0 4",
    ])

    fn("skills/mining/event", [
        "execute if score @s rpg.mining.lvl matches 7.. if items entity @s weapon.mainhand #minecraft:pickaxes unless score @s rpg.area_off matches 1 unless predicate rpg:sneaking run function rpg:area/start {kind:\"pick\",skill:\"mining\"}",
        "execute if score @s rpg.mining.lvl matches 3.. run function rpg:skills/mining/double",
        "execute if score @s rpg.gs_mining10 matches 1 run function rpg:spec/geologist",
    ])
    fn("skills/excavation/event", [
        "execute if score @s rpg.excavation.lvl matches 7.. if items entity @s weapon.mainhand #minecraft:shovels unless score @s rpg.area_off matches 1 unless predicate rpg:sneaking run function rpg:area/start {kind:\"shovel\",skill:\"excavation\"}",
        "execute if score @s rpg.excavation.lvl matches 4.. run function rpg:skills/excavation/treasure",
        "execute if score @s rpg.excavation.lvl matches 3.. run function rpg:skills/excavation/double",
    ])
    fn("skills/woodcutting/event", [
        "execute if score @s rpg.woodcutting.lvl matches 5.. if items entity @s weapon.mainhand #minecraft:axes unless score @s rpg.area_off matches 1 unless predicate rpg:sneaking run function rpg:fell/start",
        "execute if score @s rpg.woodcutting.lvl matches 3.. run function rpg:skills/woodcutting/double",
    ])
    for s in ("mining", "excavation", "woodcutting"):
        fn(f"skills/{s}/double", [
            f"function rpg:skills/{s}/chance_double",
            "execute as @e[type=item,tag=!rpg.seen,tag=!rpg.rolled,distance=..12] run function rpg:drops/roll",
        ])
    fn("skills/excavation/treasure", [
        "function rpg:skills/excavation/chance_treasure",
        "execute store result score #r rpg.tmp run random value 1..100",
        "execute if score #r rpg.tmp > #chance rpg.tmp run return 0",
        "scoreboard players set #relic rpg.tmp 0",
        "execute if score @s rpg.gs_excavation10 matches 1 store result score #relic rpg.tmp run random value 1..4",
        "execute unless score #relic rpg.tmp matches 1 at @e[type=item,tag=!rpg.seen,distance=..7,sort=nearest,limit=1] run loot spawn ~ ~ ~ loot rpg:treasure/excavation",
        "execute if score #relic rpg.tmp matches 1 at @e[type=item,tag=!rpg.seen,distance=..7,sort=nearest,limit=1] run loot spawn ~ ~ ~ loot rpg:spec/relic",
        'title @s actionbar {"text":"✦ You unearthed something!","color":"gold"}',
        'execute at @e[type=item,tag=!rpg.seen,distance=..7,sort=nearest,limit=1] run function rpg:fx/text {text:"✦",color:"gold",y:0.4}',
        "scoreboard players set #msg rpg.tmp 1",
        "playsound minecraft:block.amethyst_block.chime player @s ~ ~ ~ 1 1.2",
    ])

    # farming: marked mature drops give XP, double, replant, treasure; hoe gives area harvest
    fn("skills/farming/event", [
        "execute if score @s rpg.farming.lvl matches 6.. if items entity @s weapon.mainhand #minecraft:hoes unless score @s rpg.area_off matches 1 unless predicate rpg:sneaking run function rpg:area/start {kind:\"crop\",skill:\"farming\"}",
        "scoreboard players set #replant rpg.tmp 0",
        "execute if score @s rpg.farming.lvl matches 3.. run scoreboard players set #replant rpg.tmp 1",
        "function rpg:skills/farming/chance_double",
        "scoreboard players operation #dchance rpg.tmp = #chance rpg.tmp",
        "scoreboard players set #harvest rpg.tmp 0",
        "execute as @e[type=item,tag=!rpg.seen,distance=..12] if items entity @s contents *[minecraft:custom_data~{rpg_mature:1b}] at @s run function rpg:skills/farming/mature_item",
        f"scoreboard players set #v rpg.tmp {CROP_XP}",
        "scoreboard players operation #v rpg.tmp *= #harvest rpg.tmp",
        "scoreboard players operation #g.farming rpg.tmp += #v rpg.tmp",
        "execute if score @s rpg.farming.lvl matches 4.. if score #harvest rpg.tmp matches 1.. run function rpg:skills/farming/treasure",
        "execute if score @s rpg.gs_farming10 matches 2 if score #harvest rpg.tmp matches 1.. at @e[type=item,tag=!rpg.seen,distance=..12,sort=nearest,limit=1] run function rpg:skills/farming/aura_small",
    ])
    fn("skills/farming/mature_item", [
        "scoreboard players add #harvest rpg.tmp 1",
        'data remove entity @s Item.components."minecraft:custom_data"',
        "scoreboard players operation #chance rpg.tmp = #dchance rpg.tmp",
        "execute unless entity @s[tag=rpg.rolled] run function rpg:drops/roll",
        "execute if score #replant rpg.tmp matches 1 run function rpg:skills/farming/replant",
    ])
    rp = []
    for product, (crop, seed, soil) in REPLANT.items():
        args = snbt({"crop": f"minecraft:{crop}", "seed": f"minecraft:{seed or product}"})
        rp.append(f"execute if items entity @s contents minecraft:{product} align xyz if block ~ ~ ~ minecraft:air if block ~ ~-1 ~ minecraft:{soil} positioned ~0.5 ~0.5 ~0.5 run return run function rpg:skills/farming/replant_with {args}")
    fn("skills/farming/replant", rp)
    fn("skills/farming/replant_with", [  # positioned at crop centre, as the mature drop
        "$execute if items entity @s contents $(seed) run return run function rpg:skills/farming/plant {crop:\"$(crop)\"}",
        "$execute as @e[type=item,tag=!rpg.seen,distance=..1.5] if items entity @s contents $(seed) run return run function rpg:skills/farming/plant {crop:\"$(crop)\"}",
    ])
    fn("skills/farming/plant", [
        "$setblock ~ ~ ~ $(crop)",
        "particle minecraft:happy_villager ~ ~ ~ 0.25 0.1 0.25 0 3",
        "execute store result score #cnt rpg.tmp run data get entity @s Item.count",
        "execute if score #cnt rpg.tmp matches ..1 run return run kill @s",
        "scoreboard players remove #cnt rpg.tmp 1",
        "execute store result entity @s Item.count int 1 run scoreboard players get #cnt rpg.tmp",
    ])
    fn("skills/farming/treasure", [
        "function rpg:skills/farming/chance_treasure",
        "execute store result score #r rpg.tmp run random value 1..100",
        "execute if score #r rpg.tmp > #chance rpg.tmp run return 0",
        "execute at @e[type=item,tag=!rpg.seen,distance=..12,sort=nearest,limit=1] run loot spawn ~ ~ ~ loot rpg:treasure/farming",
        'title @s actionbar {"text":"✦ A bountiful harvest!","color":"gold"}',
        'execute at @e[type=item,tag=!rpg.seen,distance=..12,sort=nearest,limit=1] run function rpg:fx/text {text:"✦",color:"gold",y:0.4}',
        "scoreboard players set #msg rpg.tmp 1",
        "playsound minecraft:block.amethyst_block.chime player @s ~ ~ ~ 1 1.4",
    ])
    fn("skills/farming/bred", [
        "execute if entity @s[gamemode=creative] run return run scoreboard players reset @s rpg.bred",
        f"scoreboard players set #v rpg.tmp {BREED_XP}",
        "execute if score @s rpg.gs_farming10 matches 1 run scoreboard players set #v rpg.tmp " + str(BREED_XP * 2),
        "execute if score @s rpg.gs_farming10 matches 1 run function rpg:spec/rancher",
        "scoreboard players operation #v rpg.tmp *= @s rpg.bred",
        "scoreboard players operation #g.farming rpg.tmp += #v rpg.tmp",
        "scoreboard players reset @s rpg.bred",
    ])
    aura = []
    for crop, top in MATURE.items():
        for a in range(top - 1, -1, -1):
            aura.append(f"fill ~-4 ~-1 ~-4 ~4 ~1 ~4 minecraft:{crop}[age={a + 1}] replace minecraft:{crop}[age={a}]")
    aura.append("particle minecraft:composter ~ ~0.5 ~ 3 0.5 3 0 25")
    fn("skills/farming/aura", aura)
    fn("skills/farming/aura_small", [l.replace("~-4 ~-1 ~-4 ~4 ~1 ~4", "~-1 ~-1 ~-1 ~1 ~1 ~1") for l in aura[:-1]]
       + ["particle minecraft:composter ~ ~0.3 ~ 1 0.3 1 0 8"])

    # ---- area breaking (pick / shovel / crop), executed as the player
    fn("area/start", [
        "tag @e[type=item,tag=!rpg.seen,distance=..7,sort=nearest,limit=1] add rpg.center",
        "execute unless entity @e[type=item,tag=rpg.center] run return 0",
        "$data modify storage rpg:tmp kind set value \"$(kind)\"",
        "$function rpg:skills/$(skill)/radius",
        "function rpg:tool/read",
        "scoreboard players set #broken rpg.tmp 0",
        "gamerule block_drops false",
        "$execute at @e[type=item,tag=rpg.center,limit=1] align xyz run function rpg:area/orient {kind:\"$(kind)\"}",
        "gamerule block_drops true",
        "tag @e[type=item,tag=rpg.center] remove rpg.center",
        "execute unless score #broken rpg.tmp matches 1.. run return 0",
        "execute if data storage rpg:tmp {kind:\"crop\"} run return 0",
        "execute if data storage rpg:tmp {kind:\"shovel\"} unless score @s rpg.gs_excavation10 matches 2 run function rpg:tool/apply_damage",
        "execute if data storage rpg:tmp {kind:\"pick\"} unless score @s rpg.mining.lvl matches 10.. run function rpg:tool/apply_damage",
        "$scoreboard players operation #g.$(skill) rpg.tmp += #broken rpg.tmp",
    ])
    write_area()

    # ---- felling
    fn("fell/start", [
        "function rpg:fell/find_src",
        "execute unless entity @e[type=item,tag=rpg.center] run return 0",
        "execute at @e[type=item,tag=rpg.center,limit=1] align xyz run function rpg:fell/at_base",
        "tag @e[type=item,tag=rpg.center] remove rpg.center",
    ])
    fn("fell/find_src", [
        "execute as @e[type=item,tag=!rpg.seen,distance=..7,sort=nearest] if items entity @s contents #minecraft:logs run return run tag @s add rpg.center",
    ])
    fn("fell/at_base", [
        "scoreboard players set #leaf rpg.tmp 0",
        "scoreboard players set #depth rpg.tmp 0",
        "function rpg:fell/up",
        "execute if score #leaf rpg.tmp matches 0 run return 0",
        "function rpg:tool/read",
        f"scoreboard players set #fmax rpg.tmp {FELL_MAX}",
        "execute unless score @s rpg.woodcutting.lvl matches 10.. if score #cap rpg.tmp < #fmax rpg.tmp run scoreboard players operation #fmax rpg.tmp = #cap rpg.tmp",
        "scoreboard players set #broken rpg.tmp 0",
        'summon minecraft:marker ~0.5 ~0.5 ~0.5 {Tags:["rpg.fellbase"]}',
        "gamerule block_drops false",
        "function rpg:fell/visit",
        "gamerule block_drops true",
        "execute as @e[type=item,tag=!rpg.seen,distance=..48] run tp @s @n[type=minecraft:marker,tag=rpg.fellbase]",
        "execute if score @s rpg.woodcutting.lvl matches 6.. unless score @s rpg.gs_woodcutting10 matches 1 run function rpg:fell/replant {stage:0}",
        "execute if score @s rpg.gs_woodcutting10 matches 1 run function rpg:fell/replant {stage:1}",
        "execute if score @s rpg.gs_woodcutting5 matches 2 if score #broken rpg.tmp matches 1.. at @n[type=minecraft:marker,tag=rpg.fellbase] run loot spawn ~ ~ ~ loot rpg:spec/arborist",
        "kill @e[type=minecraft:marker,tag=rpg.fellbase]",
        "execute if score #broken rpg.tmp matches 1.. run playsound minecraft:block.wood.break block @a ~ ~ ~ 1 0.6",
        "execute unless score @s rpg.woodcutting.lvl matches 10.. run function rpg:tool/apply_damage",
        f"scoreboard players set #v rpg.tmp {WOOD_XP.get('oak_log', 3)}",
        "scoreboard players operation #v rpg.tmp *= #broken rpg.tmp",
        "scoreboard players operation #g.woodcutting rpg.tmp += #v rpg.tmp",
    ])
    fn("fell/up", [
        "scoreboard players add #depth rpg.tmp 1",
        "execute if score #depth rpg.tmp matches ..48 if block ~ ~1 ~ #rpg:tree_logs positioned ~ ~1 ~ run return run function rpg:fell/up",
        "function rpg:fell/canopy",
    ])
    canopy = []
    offs = sorted(((dx, dy, dz) for dx in range(-3, 4) for dy in range(-1, 4) for dz in range(-3, 4)),
                  key=lambda p: abs(p[0]) + abs(p[1]) + abs(p[2]))
    for dx, dy, dz in offs:
        if (dx, dy, dz) == (0, 0, 0):
            continue
        canopy.append(f"execute if block ~{dx} ~{dy} ~{dz} #minecraft:leaves[persistent=false] run return run scoreboard players set #leaf rpg.tmp 1")
        canopy.append(f"execute if block ~{dx} ~{dy} ~{dz} #rpg:nether_canopy run return run scoreboard players set #leaf rpg.tmp 1")
    fn("fell/canopy", canopy)
    visit = []
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if (dx, dy, dz) != (0, 0, 0):
                    visit.append(f"execute positioned ~{dx} ~{dy} ~{dz} if block ~ ~ ~ #rpg:tree_logs run function rpg:fell/chop")
    fn("fell/visit", visit)
    fn("fell/chop", [
        "execute if score #broken rpg.tmp >= #fmax rpg.tmp run return 0",
        "loot spawn ~0.5 ~0.5 ~0.5 mine ~ ~ ~ mainhand",
        "setblock ~ ~ ~ minecraft:air destroy",
        "scoreboard players add #broken rpg.tmp 1",
        "function rpg:fell/visit",
    ])
    rep = ["execute unless block ~ ~ ~ minecraft:air run return 0"]
    for w in woods:
        for part in ("log", "wood"):
            mac, stage = ("", "") if w == "mangrove" else ("$", "[stage=$(stage)]")
            rep.append(f"{mac}execute if items entity @n[type=minecraft:item,tag=rpg.center] contents minecraft:{w}_{part} if block ~ ~-1 ~ #rpg:sapling_soil run return run setblock ~ ~ ~ minecraft:{SAPLING[w]}{stage}")
    for w, fungus in NETHER_WOODS.items():
        for part in ("stem", "hyphae"):
            rep.append(f"execute if items entity @n[type=minecraft:item,tag=rpg.center] contents minecraft:{w}_{part} if block ~ ~-1 ~ #minecraft:nylium run return run setblock ~ ~ ~ minecraft:{fungus}")
    fn("fell/replant", rep)

    # ---- tools: tier, durability read / damage
    tr = ["scoreboard players set #tier rpg.tmp 0", "scoreboard players set #maxdmg rpg.tmp 0",
          "scoreboard players set #unb rpg.tmp 0"]
    for mat, tier, dur in TOOL_MATERIALS:
        tr.append(f"execute if items entity @s weapon.mainhand #rpg:material/{mat} run scoreboard players set #tier rpg.tmp {tier}")
        tr.append(f"execute if items entity @s weapon.mainhand #rpg:material/{mat} run scoreboard players set #maxdmg rpg.tmp {dur}")
    tr += [
        "execute if items entity @s weapon.mainhand *[minecraft:custom_data~{rpg_tierup:1b}] run scoreboard players set #tier rpg.tmp 1",
        *[f'execute if items entity @s weapon.mainhand *[minecraft:enchantments~[{{enchantments:"minecraft:unbreaking",levels:{{min:{u}}}}}]] run scoreboard players set #unb rpg.tmp {u}'
          for u in (1, 2, 3)],
        "scoreboard players set #dmg rpg.tmp 0",
        'summon minecraft:item_display ~ ~ ~ {Tags:["rpg.probe"]}',
        "item replace entity @n[type=minecraft:item_display,tag=rpg.probe] contents from entity @s weapon.mainhand",
        'execute store result score #dmg rpg.tmp run data get entity @n[type=minecraft:item_display,tag=rpg.probe] item.components."minecraft:damage"',
        "kill @e[type=minecraft:item_display,tag=rpg.probe]",
        # blocks we may still break: remaining durability * (unbreaking + 1)
        "scoreboard players set #cap rpg.tmp 100000",
        "execute if score #maxdmg rpg.tmp matches 1.. run function rpg:tool/cap",
    ]
    fn("tool/read", tr)
    fn("tool/cap", [
        "scoreboard players operation #cap rpg.tmp = #maxdmg rpg.tmp",
        "scoreboard players operation #cap rpg.tmp -= #dmg rpg.tmp",
        "scoreboard players operation #u1 rpg.tmp = #unb rpg.tmp",
        "scoreboard players add #u1 rpg.tmp 1",
        "scoreboard players operation #cap rpg.tmp *= #u1 rpg.tmp",
    ])
    fn("tool/apply_damage", [  # cost = ceil(#broken / (unbreaking+1))
        "execute unless score #maxdmg rpg.tmp matches 1.. run return 0",
        "scoreboard players operation #u1 rpg.tmp = #unb rpg.tmp",
        "scoreboard players add #u1 rpg.tmp 1",
        "scoreboard players operation #cost rpg.tmp = #broken rpg.tmp",
        "scoreboard players operation #cost rpg.tmp += #unb rpg.tmp",
        "scoreboard players operation #cost rpg.tmp /= #u1 rpg.tmp",
        "scoreboard players operation #dmg rpg.tmp += #cost rpg.tmp",
        "execute if score #dmg rpg.tmp >= #maxdmg rpg.tmp run return run function rpg:tool/break",
        "execute store result storage rpg:tmp dmg int 1 run scoreboard players get #dmg rpg.tmp",
        "function rpg:tool/set_damage with storage rpg:tmp",
    ])
    fn("tool/set_damage", [
        '$item modify entity @s weapon.mainhand {type:"minecraft:set_components",components:{"minecraft:damage":$(dmg)}}',
    ])
    fn("tool/break", [
        "item replace entity @s weapon.mainhand with minecraft:air",
        "playsound minecraft:entity.item.break player @a ~ ~ ~ 1 1",
        "particle minecraft:poof ~ ~1 ~ 0.2 0.2 0.2 0.02 6",
    ])

    # ---- menu
    write_menu()

    # ---- admin
    fn("admin/set_level", [  # /function rpg:admin/set_level {skill:"mining",level:10}
        "$scoreboard players set @s rpg.$(skill).lvl $(level)",
        "$scoreboard players operation @s rpg.$(skill).xp = #t$(level) rpg.const",
        "$function rpg:skills/$(skill)/apply",
        "scoreboard players set @s rpg.held_last -1",
        '$tellraw @s {"text":"[RPG] $(skill) set to level $(level)","color":"gray"}',
    ])
    fn("admin/max_all", [f'function rpg:admin/set_level {{skill:"{s}",level:{MAX_LEVEL}}}' for s in SKILLS])
    fn("admin/reset_me", [*[f'function rpg:admin/set_level {{skill:"{s}",level:1}}' for s in SKILLS],
                          *[f"scoreboard players set @s rpg.{s}.debt 0" for s in SKILLS]])
    fn("admin/class_level", [  # /function rpg:admin/class_level {level:20}
        "$scoreboard players set @s rpg.clvl $(level)",
        "$scoreboard players operation @s rpg.cxp = #ct$(level) rpg.const",
        "function rpg:class/apply",
        "scoreboard players operation @s rpg.mana = @s rpg.mana_max",
        '$tellraw @s {"text":"[RPG] Class level set to $(level)","color":"gray"}',
    ])
    fn("admin/full_mana", ["scoreboard players operation @s rpg.mana = @s rpg.mana_max",
                           *[f"scoreboard players set @s rpg.cd{k} 0" for k in classes.skill_codes()]])
    fn("admin/uninstall", [
        "execute as @a run function rpg:class/bar_remove",
        "kill @e[tag=rpg.fx]",
        "kill @e[tag=rpg.banner]",
        "kill @e[tag=rpg.consec]",
        "function rpg:kit/uninstall",
        "function rpg:comforts/uninstall",
        "function rpg:pet/uninstall",
        "function rpg:dino/uninstall",
        "function rpg:nurse/uninstall",
        "function rpg:boss/uninstall",
        "function rpg:dragon/uninstall", "function rpg:anim/uninstall", "function rpg:ench/uninstall", "function rpg:pack/uninstall",
        "function rpg:stat/uninstall",
        "function rpg:lvl/uninstall",
        "function rpg:food/uninstall",
        "execute as @a run attribute @s minecraft:block_break_speed modifier remove rpg:skill_speed",
        "execute as @a run attribute @s minecraft:luck modifier remove rpg:skill_luck",
        "execute as @a run attribute @s minecraft:attack_damage modifier remove rpg:combat_damage",
        "execute as @a run attribute @s minecraft:max_health modifier remove rpg:combat_health",
        "execute as @a run attribute @s minecraft:knockback_resistance modifier remove rpg:combat_kb",
        *[f"execute as @a run attribute @s minecraft:{a} modifier remove rpg:{m}" for a in (
            "armor", "armor_toughness", "max_health", "knockback_resistance", "movement_speed", "attack_speed", "attack_damage",
            "block_break_speed", "luck", "scale", "entity_interaction_range")
          for m in ("tb14", "tb15", "tb16", "tb24", "tb25", "tb26", "tb_ls", "tb_cmd", "titan", "spec_speed", "spec_luck", "spec_combat")],
        *[f"execute as @a run attribute @s {a} modifier remove rpg:class_{n}" for a, n in (
            ("minecraft:armor", "armor"), ("minecraft:armor_toughness", "toughness"), ("minecraft:max_health", "health"),
            ("minecraft:knockback_resistance", "kb"), ("minecraft:movement_speed", "speed"))],
        *[f"scoreboard objectives remove {o}" for o in ("rpg.class", "rpg.job", "rpg.clvl", "rpg.cxp", "rpg.mana",
                                                         "rpg.mana_max", "rpg.sel", "rpg.use", "rpg.cds", "rpg.id", "rpg.oid",
                                                         "rpg.life", "rpg.ctrig", "rpg.bowshot", "rpg.xbowshot",
                                                         "rpg.cd1", "rpg.cd2", "rpg.cd3", "rpg.cd4", "rpg.cd5",
                                                         *[f"rpg.cd{k}" for k in classes.skill_codes() if k > 3],
                                                         *[f"rpg.rk{k}" for k in classes.RANK_CODES],
                                                         "rpg.eq1", "rpg.eq2", "rpg.eq3", "rpg.p1", "rpg.p2", "rpg.pend", "rpg.tv", "rpg.cdw",
                                                         "rpg.ww", "rpg.wwp", "rpg.titan", "rpg.ripo", "rpg.ripp", "rpg.bs", "rpg.bsp", "rpg.dres",
                                                         *[specs.obj(sk, lv) for sk in specs.SKILL_ORDER for lv in (5, 10)],
                                                         "rpg.sid", "rpg.mtier", "rpg.mskill", "rpg.period", "rpg.last",
                                                         "rpg.full", "rpg.muse", "rpg.ver", "rpg.obarrel",
                                                         "rpg.mtool", "rpg.mtspd", "rpg.mbad2", "rpg.mbad3", "rpg.mbad4",
                                                         "rpg.mbad5", "rpg.hudv", "rpg.tuse", "rpg.emconf", "rpg.emt", "rpg.vxp", "rpg.vxp_last", "rpg.amode", "rpg.msleep", "rpg.fxt",
                                                         *[f"rpg.eat_{f}" for f in classes.FOOD_MANA],
                                                         *[f"rpg.lr_{b}" for b in classes.LORE_BOOKS])],
        *[f"scoreboard objectives remove {o}" for o in sorted(seen)],
        *[f"scoreboard objectives remove {o}" for s in SKILLS for o in (xp(s), lvl(s), f"rpg.{s}.debt")],
        *[f"scoreboard objectives remove {o}" for o in ("rpg.tmp", "rpg.const", "rpg.menu", "rpg.toggle", "rpg.area_off",
                                                         "rpg.held", "rpg.held_last", "rpg.hp", "rpg.sw_cd", "rpg.deaths",
                                                         "rpg.fish", "rpg.bred", "rpg.kills")],
        'tellraw @s {"text":"[RPG] Scores and modifiers removed. Now run /datapack disable \\"file/rpg_skills\\" (or remove the folder).","color":"yellow"}',
    ])

    # ---- predicates, item modifiers, tags, loot
    js("data/rpg/predicate/sneaking.json", {"type": "minecraft:entity_properties", "entity": "this",
                                            "predicate": {"minecraft:flags": {"is_sneaking": True}}})
    js("data/rpg/item_modifier/tierup_wood.json", {"type": "minecraft:sequence", "functions": [
        {"type": "minecraft:set_components", "components": {
            "minecraft:tool": {"rules": [
                {"blocks": "#minecraft:incorrect_for_stone_tool", "correct_for_drops": False},
                {"blocks": "#minecraft:mineable/pickaxe", "correct_for_drops": True, "speed": 2.0}]},
            "minecraft:custom_data": {"rpg_tierup": True}}},
        {"type": "minecraft:set_lore", "mode": "append",
         "lore": [{"text": "Skilled Miner: mines iron-tier ores", "color": "gold", "italic": False}]},
    ]})
    js("data/rpg/item_modifier/tierdown_wood.json", {"type": "minecraft:set_components", "components": {
        "minecraft:tool": {"rules": [
            {"blocks": "#minecraft:incorrect_for_wooden_tool", "correct_for_drops": False},
            {"blocks": "#minecraft:mineable/pickaxe", "correct_for_drops": True, "speed": 2.0}]},
        "!minecraft:custom_data": {}, "minecraft:lore": []}})
    tree_logs = [f"minecraft:{w}_{p}" for w in woods for p in ("log", "wood")]
    tree_logs += [f"minecraft:{w}_{p}" for w in NETHER_WOODS for p in ("stem", "hyphae")]
    js("data/rpg/tags/block/tree_logs.json", {"values": tree_logs})
    js("data/rpg/tags/block/nether_canopy.json", {"values": [
        f"minecraft:{b}" for b in ("nether_wart_block", "warped_wart_block", "shroomlight")]})
    js("data/rpg/tags/block/sapling_soil.json", {"values": [f"minecraft:{b}" for b in (
        "dirt", "grass_block", "podzol", "coarse_dirt", "rooted_dirt", "mycelium", "moss_block",
        "pale_moss_block", "mud", "muddy_mangrove_roots", "farmland") if exists("block", b)]})
    js("data/rpg/tags/block/area_blacklist.json", {"values": [
        (b if b.startswith("#") else f"minecraft:{b}") for b in AREA_BLACKLIST
        if b.startswith("#") or exists("block", b)]})
    for mat, _, _ in TOOL_MATERIALS:
        js(f"data/rpg/tags/item/material/{mat}.json", {"values": [
            f"minecraft:{mat}_{t}" for t in ("pickaxe", "axe", "shovel", "hoe") if exists("item", f"{mat}_{t}")]})
    for name, table in (("excavation", EXCAVATION_TREASURE), ("farming", FARMING_TREASURE)):
        entries = []
        for item, w, lo, hi in table:
            if not exists("item", item):
                continue
            e = {"type": "minecraft:item", "name": f"minecraft:{item}", "weight": w}
            if hi > 1:
                e["modifier"] = {"type": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": lo, "max": hi}}
            entries.append(e)
        if name == "excavation":  # fossilized dinosaur eggs
            entries.append({"type": "minecraft:loot_table", "value": "rpg:items/dino_egg_random", "weight": 3})
        js(f"data/rpg/loot_table/treasure/{name}.json", {"type": "minecraft:chest", "pools": [{"rolls": 1, "entries": entries}]})
    write_crop_loot()
    menu_body, menu_rest = write_dialog()
    helpers = {"fn": fn, "js": js, "snbt": snbt, "exists": exists, "icon": icon, "kill_mobs": list(KILL_XP),
               "recipes": [], "vanilla_loot": VANILLA_LOOT, "menu_body": menu_body, "menu_rest": menu_rest,
               "gen": GEN, "dp": DP}
    classes.build(helpers)
    wands.build(helpers)
    talents.build(helpers)
    talent_ui.build(helpers)
    stats.build(helpers)
    mob_levels.build(helpers)
    extras.build(helpers)
    warrior.build(helpers)
    mage.build(helpers)
    hunter.build(helpers)
    specs.build(helpers)
    minions.build(helpers)
    nursery.build(helpers)
    lore.build(helpers)
    great.register(structures)
    dragons.register(structures)
    castle.register(structures)
    enchants.register(structures, great)
    backpacks.register(structures)
    structures.build(helpers)
    great.build(helpers)
    dragons.build(helpers)
    anim.build(helpers)
    enchants.build(helpers)
    backpacks.build(helpers)
    fx.build(helpers)
    comforts.build(helpers, SKILLS)
    pets.build(helpers)
    dinos.build(helpers)
    kit.build(helpers)  # last: collects what the skill modules registered
    fn("admin/give_books", ["loot give @s loot rpg:items/handbook",
                            *[f"loot give @s loot rpg:items/lore_{b}" for b in classes.LORE_BOOKS]])
    fn("admin/give_class_items", [
        "loot give @s loot rpg:items/handbook",
        *[f"loot give @s loot rpg:items/lore_{b}" for b in classes.LORE_BOOKS],
        *[f"loot give @s loot rpg:items/emblem_{c}" for c in classes.CLASSES],
        *[f"loot give @s loot rpg:items/seal_{c}_{t}" for c in classes.CLASSES for t in classes.JOB_LEVELS],
        *[f"loot give @s loot rpg:items/{w[0]}" for w in classes.WEAPONS.values()],
        "loot give @s loot rpg:items/tome",
    ])
    # the corner HUD was removed: delete the per-player boss bars it left in worlds
    fn("hud_cleanup", [
        "execute store result storage rpg:tmp hud.id int 1 run scoreboard players get @s rpg.id",
        "function rpg:hud_cleanup_bars with storage rpg:tmp hud",
        "scoreboard players reset @s rpg.hudv",
    ])
    fn("hud_cleanup_bars", [f"$bossbar remove rpg:hud$(id)_{i}" for i in range(4)])
    print(f"datapack written: {DP}")


def write_area():
    write_area_line()
    write_outline()
    fn("area/orient", [
        "$execute if score @s rpg.amode matches 1 unless data storage rpg:tmp {kind:\"crop\"} run return run function rpg:area/line_dir {kind:\"$(kind)\"}",
        "$execute if entity @s[x_rotation=45..90] run return run function rpg:area/plane {plane:\"xz\",kind:\"$(kind)\"}",
        "$execute if entity @s[x_rotation=-90..-45] run return run function rpg:area/plane {plane:\"xz\",kind:\"$(kind)\"}",
        "$execute if entity @s[y_rotation=-45..45] run return run function rpg:area/plane {plane:\"xy\",kind:\"$(kind)\"}",
        "$execute if entity @s[y_rotation=135..180] run return run function rpg:area/plane {plane:\"xy\",kind:\"$(kind)\"}",
        "$execute if entity @s[y_rotation=-180..-135] run return run function rpg:area/plane {plane:\"xy\",kind:\"$(kind)\"}",
        "$function rpg:area/plane {plane:\"zy\",kind:\"$(kind)\"}",
    ])
    # crops: always the horizontal plane
    fn("area/plane", [
        "$execute if data storage rpg:tmp {kind:\"crop\"} run return run function rpg:area/radius {plane:\"xz\",kind:\"$(kind)\"}",
        "$function rpg:area/radius {plane:\"$(plane)\",kind:\"$(kind)\"}",
    ])
    fn("area/radius", [
        *[f"$execute if score #rad rpg.tmp matches {r} run return run function rpg:area/grid/$(plane)_{r} {{kind:\"$(kind)\"}}"
          for r in (1, 2)],
    ])
    for plane in ("xz", "xy", "zy"):
        for r in (1, 2):
            lines = []
            for a in range(-r, r + 1):
                for b in range(-r, r + 1):
                    if a == 0 and b == 0:
                        continue
                    off = {"xz": (a, 0, b), "xy": (a, b, 0), "zy": (0, b, a)}[plane]
                    lines.append(f"$execute positioned ~{off[0]} ~{off[1]} ~{off[2]} run function rpg:area/try_$(kind)")
            fn(f"area/grid/{plane}_{r}", lines)
    tiers = [f"execute if score #tier rpg.tmp matches {i} if block ~ ~ ~ #minecraft:incorrect_for_{t}_tool run return 0"
             for i, t in enumerate(TIER_TAGS)]
    brk = [
        "execute if score #broken rpg.tmp >= #cap rpg.tmp run return 0",
        "loot spawn ~0.5 ~0.5 ~0.5 mine ~ ~ ~ mainhand",
        "setblock ~ ~ ~ minecraft:air destroy",
        "scoreboard players add #broken rpg.tmp 1",
    ]
    fn("area/try_pick", [
        "execute unless block ~ ~ ~ #minecraft:mineable/pickaxe run return 0",
        "execute if block ~ ~ ~ #rpg:area_blacklist run return 0",
        *tiers, *brk])
    fn("area/try_shovel", [
        "execute unless block ~ ~ ~ #minecraft:mineable/shovel run return 0",
        "execute if block ~ ~ ~ #rpg:area_blacklist run return 0",
        *brk])
    fn("area/try_crop", [
        *[f"execute if block ~ ~ ~ minecraft:{c}[age={a}] run return run function rpg:area/harvest" for c, a in MATURE.items()],
    ])
    fn("area/harvest", [
        "loot spawn ~0.5 ~0.5 ~0.5 mine ~ ~ ~ mainhand",
        "setblock ~ ~ ~ minecraft:air destroy",
        "scoreboard players add #broken rpg.tmp 1",
    ])


LINE_LEN = {1: 5, 2: 9, 3: 13}     # line mode: blocks in the line, counting the one you broke (3 = Demolitionist)
LINE_DIRS = {"px": (1, 0, 0), "nx": (-1, 0, 0), "py": (0, 1, 0), "ny": (0, -1, 0), "pz": (0, 0, 1), "nz": (0, 0, -1)}
OUTLINE_PARTICLE = "minecraft:dust{color:[0.45,0.9,1.0],scale:0.6}"


def line_dir_fn(name, target):
    """Picks the axis the player faces (yaw 0 = +z, -90 = +x) and calls target {dir, kind}."""
    pick = [("x_rotation=45..90", "ny"), ("x_rotation=-90..-45", "py"), ("y_rotation=-45..45", "pz"),
            ("y_rotation=-135..-45", "px"), ("y_rotation=45..135", "nx")]
    fn(name, [f'$execute if entity @s[{sel}] run return run function {target} {{dir:"{d}",kind:"$(kind)"}}' for sel, d in pick]
       + [f'$function {target} {{dir:"nz",kind:"$(kind)"}}'])


def write_area_line():
    line_dir_fn("area/line_dir", "rpg:area/line_go")
    fn("area/line_go", [f'$execute if score #rad rpg.tmp matches {r} run return run function rpg:area/line/$(dir)_{r} {{kind:"$(kind)"}}'
                        for r in LINE_LEN])
    for d, (dx, dy, dz) in LINE_DIRS.items():
        for r, n in LINE_LEN.items():
            fn(f"area/line/{d}_{r}", [f"$execute positioned ~{dx * i} ~{dy * i} ~{dz * i} run function rpg:area/try_$(kind)"
                                      for i in range(1, n)])


def box_edges(lo, hi, step=0.5, pad=0.02):
    """Particle points along the 12 edges of the box lo..hi (block-corner coords)."""
    lo = [v - pad for v in lo]
    hi = [v + pad for v in hi]
    pts = set()
    for axis in range(3):
        o1, o2 = [a for a in range(3) if a != axis]
        for c1 in (lo[o1], hi[o1]):
            for c2 in (lo[o2], hi[o2]):
                n = max(1, round((hi[axis] - lo[axis]) / step))
                for k in range(n + 1):
                    p = [0.0, 0.0, 0.0]
                    p[axis] = lo[axis] + (hi[axis] - lo[axis]) * k / n
                    p[o1], p[o2] = c1, c2
                    pts.add(tuple(round(v, 2) for v in p))
    return sorted(pts)


def write_outline():
    """Shows the blocks an area break will take: particles around them, only for that player."""
    def draw(name, lo, hi):
        fn(name, [f"particle {OUTLINE_PARTICLE} ~{x} ~{y} ~{z} 0 0 0 0 1 normal @s" for x, y, z in box_edges(lo, hi)])
    for r in (1, 2):
        draw(f"area/ol/xz_{r}", (-r, 0, -r), (r + 1, 1, r + 1))
        draw(f"area/ol/xy_{r}", (-r, -r, 0), (r + 1, r + 1, 1))
        draw(f"area/ol/zy_{r}", (0, -r, -r), (1, r + 1, r + 1))
    for d, v in LINE_DIRS.items():
        for r, n in LINE_LEN.items():
            lo = [min(0, c * (n - 1)) for c in v]
            hi = [max(1, c * (n - 1) + 1) for c in v]
            draw(f"area/ol/line_{d}_{r}", lo, hi)
    fn("area/outline_all", ["scoreboard players set #ol rpg.tmp 0",
                            "execute as @a[gamemode=!creative,gamemode=!spectator] at @s run function rpg:area/outline_player"])
    fn("area/outline_player", [
        "execute if score @s rpg.area_off matches 1 run return 0",
        "execute if predicate rpg:sneaking run return 0",
        'execute if score @s rpg.mining.lvl matches 7.. if items entity @s weapon.mainhand #minecraft:pickaxes run return run function rpg:area/outline_skill {skill:"mining"}',
        'execute if score @s rpg.excavation.lvl matches 7.. if items entity @s weapon.mainhand #minecraft:shovels run return run function rpg:area/outline_skill {skill:"excavation"}',
    ])
    fn("area/outline_skill", ["$function rpg:skills/$(skill)/radius", "scoreboard players set #steps rpg.tmp 25",
                              "execute anchored eyes positioned ^ ^ ^ run function rpg:area/aim"])
    fn("area/aim", [
        "execute unless block ~ ~ ~ #rpg:passable align xyz run return run function rpg:area/outline_at",
        "scoreboard players remove #steps rpg.tmp 1",
        "execute if score #steps rpg.tmp matches 1.. positioned ^ ^ ^0.2 run function rpg:area/aim",
    ])
    fn("area/outline_at", [
        'execute if score @s rpg.amode matches 1 run return run function rpg:area/ol_line_dir {kind:"x"}',
        "execute if entity @s[x_rotation=45..90] run return run function rpg:area/ol_plane {plane:\"xz\"}",
        "execute if entity @s[x_rotation=-90..-45] run return run function rpg:area/ol_plane {plane:\"xz\"}",
        "execute if entity @s[y_rotation=-45..45] run return run function rpg:area/ol_plane {plane:\"xy\"}",
        "execute if entity @s[y_rotation=135..180] run return run function rpg:area/ol_plane {plane:\"xy\"}",
        "execute if entity @s[y_rotation=-180..-135] run return run function rpg:area/ol_plane {plane:\"xy\"}",
        "function rpg:area/ol_plane {plane:\"zy\"}",
    ])
    fn("area/ol_plane", [f"$execute if score #rad rpg.tmp matches {r} run return run function rpg:area/ol/$(plane)_{r}" for r in (1, 2)])
    line_dir_fn("area/ol_line_dir", "rpg:area/ol_line")
    fn("area/ol_line", [f"$execute if score #rad rpg.tmp matches {r} run return run function rpg:area/ol/line_$(dir)_{r}" for r in LINE_LEN])


def write_crop_loot():
    """Copies vanilla crop loot tables and marks the mature product drop so the pack can award XP."""
    mark = {"type": "minecraft:set_custom_data", "tag": "{rpg_mature:1b}"}
    src = VANILLA_LOOT
    if not src:
        print("  (no vanilla data path given: crop loot tables not regenerated, keeping existing)")
        return
    for crop in CROPS:
        with open(os.path.join(src, f"{crop}.json"), encoding="utf-8") as f:
            t = json.load(f)
        mature = {"type": "minecraft:match_block", "blocks": f"minecraft:{crop}",
                  "state": {"age": str(MATURE.get(crop, 2))}}
        entry = t["pools"][0]["entries"][0]
        if entry["type"] == "minecraft:alternatives":
            target = entry["children"][0]
            cond_mark = mark
        else:
            target = entry
            cond_mark = dict(mark, condition=mature)
        mods = target.get("modifier", [])
        if isinstance(mods, dict):
            mods = [mods]
        target["modifier"] = mods + [cond_mark]
        js(f"data/minecraft/loot_table/blocks/{crop}.json", t)


def write_dialog():
    """The static menu (quick-actions key). /trigger rpg.menu opens the same menu with a live Character button
    (talent_ui menu/open), so this returns its body and the buttons after that one."""
    body = [{"type": "minecraft:plain_message", "width": 280, "contents": {
        "text": "Level up by playing: mine, chop, dig, farm, fish and fight. "
                "Each skill unlocks perks up to level 10.", "color": "gray"}}]
    rest = [
            {"label": {"text": "📊 Gathering skills"}, "width": 220,
             "action": {"type": "minecraft:run_command", "command": "/trigger rpg.menu set 4"}},
            {"label": {"text": "🌿 Specializations", "color": "green"}, "width": 220,
             "action": {"type": "minecraft:run_command", "command": "/trigger rpg.ctrig set 22"}},
            {"label": {"text": "Classes & emblems"}, "width": 220,
             "action": {"type": "minecraft:show_dialog", "dialog": "rpg:choose_class"}},
            {"label": {"text": "✦ Skill perks", "color": "aqua"}, "width": 220,
             "action": {"type": "minecraft:run_command", "command": "/trigger rpg.menu set 5"}},
            {"label": {"text": "🐾 Pets & mounts guide", "color": "gold"}, "width": 220,
             "action": {"type": "minecraft:show_dialog", "dialog": "rpg:pets_guide"}},
            {"label": {"text": "⛏ Area mode: square → line → off"}, "width": 220,
             "action": {"type": "minecraft:run_command", "command": "/trigger rpg.toggle"}},
            {"label": {"text": "🛠 Minion guide", "color": "gold"}, "width": 220,
             "action": {"type": "minecraft:run_command", "command": "/trigger rpg.menu set 3"}},
            {"label": {"text": "Reset class", "color": "red"}, "width": 220,
             "action": {"type": "minecraft:show_dialog", "dialog": "rpg:reset_class"}},
    ]
    js("data/rpg/dialog/menu.json", {
        "type": "minecraft:multi_action",
        "title": {"text": "⚔ RPG Skills", "color": "gold", "bold": True},
        "external_title": {"text": "⚔ RPG Menu"},
        "body": body, "columns": 1, "can_close_with_escape": True, "pause": False, "after_action": "none",
        "actions": [{"label": {"text": "⚔ Character & skills", "color": "light_purple"}, "width": 220,
                     "action": {"type": "minecraft:run_command", "command": "/trigger rpg.ctrig set 19"}}, *rest],
        "exit_action": {"label": {"text": "Close"}, "width": 120, "action": {"type": "minecraft:run_command", "command": "/trigger rpg.menu set 99"}},
    })
    js("data/minecraft/tags/dialog/quick_actions.json", {"values": ["rpg:menu"]})
    js("data/minecraft/tags/dialog/pause_screen_additions.json", {"values": ["rpg:menu"]})
    return body, rest


def write_menu():
    skills = list(SKILLS.items())
    fn("menu/handle", [
        # dialogs stay open after a click (after_action none): closing them would drop back to the pause
        # screen, which freezes single-player before the click is handled
        "dialog clear @s",
        "execute if score @s rpg.menu matches 1 run function rpg:menu/open",
        "execute if score @s rpg.menu matches 4 run function rpg:menu/main",
        "execute if score @s rpg.menu matches 2 run function rpg:menu/class",
        "execute if score @s rpg.menu matches 3 run function rpg:menu/minions",
        # 11-16 were the old per-skill perk lists (chat buttons in old messages still send them)
        "execute if score @s rpg.menu matches 5 run function rpg:menu/perks",
        "execute if score @s rpg.menu matches 11..16 run function rpg:menu/perks",
        "scoreboard players set @s rpg.menu 0",
        "scoreboard players enable @s rpg.menu",
    ])
    fn("menu/toggle", [
        "dialog clear @s",
        # cycle: square -> line -> off -> square
        "scoreboard players set #st rpg.tmp 0",
        "execute if score @s rpg.amode matches 1 run scoreboard players set #st rpg.tmp 1",
        "execute if score @s rpg.area_off matches 1 run scoreboard players set #st rpg.tmp 2",
        "execute if score #st rpg.tmp matches 0 run scoreboard players set @s rpg.amode 1",
        "execute if score #st rpg.tmp matches 1 run scoreboard players set @s rpg.area_off 1",
        "execute if score #st rpg.tmp matches 2 run scoreboard players set @s rpg.area_off 0",
        "execute if score #st rpg.tmp matches 2 run scoreboard players set @s rpg.amode 0",
        'execute if score #st rpg.tmp matches 0 run tellraw @s {"text":"[RPG] Area mining/digging: LINE (a straight line away from you). Felling and harvest on.","color":"green"}',
        'execute if score #st rpg.tmp matches 1 run tellraw @s {"text":"[RPG] Area mining, digging, harvest and tree felling: OFF","color":"red"}',
        'execute if score #st rpg.tmp matches 2 run tellraw @s {"text":"[RPG] Area mining/digging: SQUARE. Felling and harvest on. Sneak to skip.","color":"green"}',
        "scoreboard players set @s rpg.toggle 0",
        "scoreboard players enable @s rpg.toggle",
    ])
    main = ['tellraw @s {"text":"━━━━━━━━ ⚔ RPG Skills ━━━━━━━━","color":"gold"}']
    for i, (s, meta) in enumerate(skills):
        main.append(f"function rpg:menu/line/{s}")
    main += [
        'tellraw @s ["",{"text":"[Class]","color":"light_purple","click_event":{"action":"run_command","command":"/trigger rpg.menu set 2"}},{"text":"  "},{"text":"[Area/Felling toggle]","color":"aqua","click_event":{"action":"run_command","command":"/trigger rpg.toggle"},"hover_event":{"action":"show_text","value":"Turn area mining, digging, harvest and tree felling on/off"}},{"text":"  Sneak while breaking to skip area effects.","color":"dark_gray"}]',
        'tellraw @s {"text":"━━━━━━━━━━━━━━━━━━━━━━━━━━━━","color":"gold"}',
    ]
    fn("menu/main", main)
    calc = ["scoreboard players set #prev rpg.tmp 0", "scoreboard players set #next rpg.tmp 0"]
    for n in range(1, MAX_LEVEL + 1):
        calc.append(f"execute if score #lvl rpg.tmp matches {n} run scoreboard players operation #prev rpg.tmp = #t{n} rpg.const")
        if n < MAX_LEVEL:
            calc.append(f"execute if score #lvl rpg.tmp matches {n} run scoreboard players operation #next rpg.tmp = #t{n + 1} rpg.const")
    calc += [
        "scoreboard players set #seg rpg.tmp 10",
        "execute if score #lvl rpg.tmp matches ..9 run function rpg:menu/seg",
        "execute store result storage rpg:menu i int 1 run scoreboard players get #seg rpg.tmp",
        "function rpg:menu/bar with storage rpg:menu",
    ]
    fn("menu/calc", calc)
    fn("menu/seg", [
        "scoreboard players operation #span rpg.tmp = #next rpg.tmp",
        "scoreboard players operation #span rpg.tmp -= #prev rpg.tmp",
        "scoreboard players operation #seg rpg.tmp = #xp rpg.tmp",
        "scoreboard players operation #seg rpg.tmp -= #prev rpg.tmp",
        "scoreboard players operation #seg rpg.tmp *= #10 rpg.const",
        "scoreboard players operation #seg rpg.tmp /= #span rpg.tmp",
        "execute if score #seg rpg.tmp matches 10.. run scoreboard players set #seg rpg.tmp 9",
        "execute if score #seg rpg.tmp matches ..-1 run scoreboard players set #seg rpg.tmp 0",
    ])
    fn("menu/bar", [
        "$data modify storage rpg:menu f set from storage rpg:menu bars_f[$(i)]",
        "$data modify storage rpg:menu e set from storage rpg:menu bars_e[$(i)]",
    ])
    for i, (s, meta) in enumerate(skills):
        name, color = meta["name"], meta["color"]
        head = ["", icon(s), {"text": f" {name} ", "color": color, "bold": True},
                {"text": "Lv ", "color": "gray"}, {"score": {"name": "@s", "objective": lvl(s)}, "color": "white", "bold": True},
                {"text": "  "}, {"nbt": "f", "storage": "rpg:menu", "interpret": True, "color": "green"},
                {"nbt": "e", "storage": "rpg:menu", "interpret": True, "color": "dark_gray"}, {"text": "  "}]
        perks_btn = {"text": "  [Perks]", "color": "aqua",
                     "click_event": {"action": "run_command", "command": "/trigger rpg.menu set 5"},
                     "hover_event": {"action": "show_text", "value": "Show your skill perks"}}
        fn(f"menu/line/{s}", [
            f"scoreboard players operation #lvl rpg.tmp = @s {lvl(s)}",
            f"scoreboard players operation #xp rpg.tmp = @s {xp(s)}",
            "function rpg:menu/calc",
            f"execute if score #lvl rpg.tmp matches {MAX_LEVEL}.. run return run tellraw @s " + snbt(
                head + [{"text": "MAX", "color": "gold", "bold": True}, perks_btn]),
            "tellraw @s " + snbt(head + [{"score": {"name": "@s", "objective": xp(s)}, "color": "white"},
                                         {"text": "/", "color": "gray"},
                                         {"score": {"name": "#next", "objective": "rpg.tmp"}, "color": "gray"},
                                         {"text": " XP", "color": "gray"}, perks_btn]),
        ])
    write_perks_dialog(skills)


PERK_KINDS = [  # a later perk of the same kind replaces the earlier one in the summary
    ("durability", "free"), ("double", "double"), ("bonus fish", "fish"), ("treasure", "treasure"), ("speed", "speed"),
    ("3x3", "area"), ("5x5", "area"), ("luck", "luck"), ("attack damage", "damage"), ("max health", "health"),
    ("knockback", "knockback"), ("bloodlust", "bloodlust"), ("felling (", "felling"),
]


def perk_summary(s, n):
    """What a skill at level n gives, with superseded perks dropped: '35% double drops · +20% speed · ...'."""
    kept = {}
    for lv in range(2, n + 1):
        for part in PERKS[s][lv].split(" · "):
            low = part.lower()
            kind = next((k for key, k in PERK_KINDS if key in low), part)
            kept.pop(kind, None)
            kept[kind] = part
    return " · ".join(kept.values()) or "nothing yet"


def write_perks_dialog(skills):
    """One dialog with every gathering skill: its level, what it gives now and what's next (rpg.menu 5)."""
    lines = []
    for s, _ in skills:
        for n in range(1, MAX_LEVEL + 1):
            nxt = f"Lv {n + 1}: {PERKS[s][n + 1]}" if n < MAX_LEVEL else "all perks unlocked"
            sel = f"execute if score @s {lvl(s)} matches {n}" if 1 < n < MAX_LEVEL else \
                f"execute if score @s {lvl(s)} matches {'..1' if n == 1 else f'{MAX_LEVEL}..'}"
            lines += [f"{sel} run data modify storage rpg:ui pk_{s} set value {snbt(perk_summary(s, n))}",
                      f"{sel} run data modify storage rpg:ui nx_{s} set value {snbt(nxt)}"]
        lines.append(f"execute store result storage rpg:ui lv_{s} int 1 run scoreboard players get @s {lvl(s)}")
    lines.append("function rpg:menu/perks_show with storage rpg:ui")
    fn("menu/perks", lines)
    body = [""]
    for i, (s, meta) in enumerate(skills):
        body += [icon(s), {"text": f" {meta['name']} ", "color": meta["color"], "bold": True},
                 {"text": f"Lv $(lv_{s})\n", "color": "white"},
                 {"text": f"$(pk_{s})\n", "color": "green"},
                 {"text": f"Next → $(nx_{s})" + ("" if i == len(skills) - 1 else "\n\n"), "color": "dark_gray"}]
    d = {"type": "minecraft:multi_action", "title": {"text": "✦ Skill perks", "color": "aqua", "bold": True},
         "body": [{"type": "minecraft:plain_message", "width": 320, "contents": body}],
         "columns": 1, "can_close_with_escape": True, "pause": False, "after_action": "none",
         "actions": [{"label": {"text": "📊 Skill XP"}, "width": 150,
                      "action": {"type": "minecraft:run_command", "command": "/trigger rpg.menu set 4"}}],
         "exit_action": {"label": {"text": "← Menu"}, "width": 150,
                         "action": {"type": "minecraft:run_command", "command": "/trigger rpg.menu set 1"}}}
    fn("menu/perks_show", ["$dialog show @s " + snbt(d)])


# ---------------------------------------------------------------- resource pack

ICON_PALETTE = {
    ".": None, "k": (40, 30, 22), "w": (137, 103, 60), "W": (104, 78, 46), "s": (172, 172, 178),
    "S": (120, 120, 128), "h": (230, 230, 236), "g": (90, 170, 60), "G": (55, 120, 40), "y": (226, 196, 70),
    "Y": (170, 140, 40), "b": (80, 150, 220), "B": (40, 90, 160), "r": (200, 50, 50), "R": (130, 28, 28),
    "f": (220, 220, 220), "o": (230, 140, 40),
}
ICONS = {
    "mining": [
        "................",
        "....kkkkkkk.....",
        "...kshhhhhsk....",
        "..ksSkkkkkSsk...",
        "..kSk..kwk.kSk..",
        "...k..kwk...kk..",
        "......kwk.......",
        ".....kwk........",
        "....kwk.........",
        "...kwk..........",
        "..kWk...........",
        ".kWk............",
        ".kk.............",
        "................",
        "................",
        "................",
    ],
    "woodcutting": [
        "................",
        "........kkk.....",
        ".......kshsk....",
        "......kshhsSk...",
        "......kwkssSk...",
        ".....kwk.kSSk...",
        "....kwk...kk....",
        "...kwk..........",
        "..kWk...........",
        ".kWk............",
        ".kk.............",
        "................",
        "....kkkkkk......",
        "...kgGgGgGk.....",
        "...kWwWwWwk.....",
        "....kkkkkk......",
    ],
    "excavation": [
        "................",
        "...........kkk..",
        "..........kshk..",
        ".........kshsk..",
        "........kshSk...",
        ".......kwkSk....",
        "......kwk.k.....",
        ".....kwk........",
        "....kwk.........",
        "...kWk..........",
        "..kWk...........",
        "..kk............",
        "................",
        "...kkkkkkkkk....",
        "..kYyYyYyYyYk...",
        "...kkkkkkkkk....",
    ],
    "farming": [
        "................",
        "........kkkkk...",
        ".......kshhhSk..",
        "......kwkkkkk...",
        ".....kwk........",
        "....kwk.........",
        "...kwk..........",
        "..kWk...........",
        ".kWk.....kk.....",
        ".kk.....kyYk....",
        ".......kyYyYk...",
        "........kyYk....",
        "....kk...kGk....",
        "...kgGk..kGk....",
        "..kgGgGkkgGk....",
        "...kkkkkkkk.....",
    ],
    "fishing": [
        "...........kk...",
        "..........kwk...",
        ".........kwkk...",
        "........kwk.f...",
        ".......kwk..f...",
        "......kwk...f...",
        ".....kWk....f...",
        "....kWk.....f...",
        "...kWk......f...",
        "..kWk.......f...",
        "..kk.....kkkfk..",
        ".........kbbbBk.",
        "........kbBbbBBk",
        ".........kbbbBk.",
        "..........kkkk..",
        "................",
    ],
    "combat": [
        ".............kk.",
        "............khk.",
        "...........khsk.",
        "..........khsk..",
        ".........khsk...",
        "........khsk....",
        ".......khsk.....",
        "..kk..khsk......",
        "..kYkkhsk.......",
        "...kYYsk........",
        "....kYYk........",
        "...kwkkYk.......",
        "..kwk..kk.......",
        ".kWk............",
        ".kk.............",
        "................",
    ],
}


def build_resourcepack():
    from PIL import Image
    from placeholder_art import ICON_ORDER
    global ITEM_MODEL_ICONS
    ITEM_MODEL_ICONS = [n for n in ICON_ORDER if n.split("/")[0] in ("minion", "emblem", "seal", "wand")]
    if os.path.isdir(RP):
        shutil.rmtree(RP)
    os.makedirs(RP)
    with open(os.path.join(RP, "pack.mcmeta"), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"pack": {"description": [{"text": "RPG Skills ", "color": "gold"}, {"text": "· resources", "color": "gray"}],
                            "min_format": RESOURCE_FORMAT[0], "max_format": RESOURCE_FORMAT[1]}}, f, indent=2, ensure_ascii=False)
    tex = os.path.join(RP, "assets", "rpg", "textures", "item", "skill")
    os.makedirs(tex)
    for name, rows in ICONS.items():
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        for y, row in enumerate(rows):
            for x, c in enumerate(row.ljust(16, ".")[:16]):
                rgb = ICON_PALETTE[c]
                if rgb:
                    img.putpixel((x, y), rgb + (255,))
        img.save(os.path.join(tex, f"{name}.png"))
    palette = dict(ICON_PALETTE, **classes.ICON_PALETTE_EXTRA)
    for name, rows in classes.ICONS.items():
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        for y, row in enumerate(rows):
            for x, c in enumerate(row.ljust(16, ".")[:16]):
                if palette[c]:
                    img.putpixel((x, y), palette[c] + (255,))
        out = os.path.join(RP, "assets", "rpg", "textures", "item", f"{name}.png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        img.save(out)
    apply_art_sheets()
    for rel, obj in (
            ("items/staff.json", {"model": {"type": "minecraft:model", "model": "rpg:item/staff"}}),
            ("sounds.json", {"silent": {"sounds": []}}),
            *[(f"items/{n.replace('/', '_')}.json", {"model": {"type": "minecraft:model", "model": f"rpg:item/{n.replace('/', '_')}"}})
              for n in ITEM_MODEL_ICONS],
            *[(f"models/item/{n.replace('/', '_')}.json", {"parent": "minecraft:item/handheld_rod" if n.startswith("wand/") else "minecraft:item/generated",
                                                            "textures": {"layer0": f"rpg:item/{n}"}})
              for n in ITEM_MODEL_ICONS],
            ("models/item/staff.json", {"parent": "minecraft:item/handheld_rod", "textures": {"layer0": "rpg:item/staff"}})):
        out = os.path.join(RP, "assets", "rpg", rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, indent=2)
    print(f"resource pack written: {RP}")


def apply_art_sheets():
    """Slice the Pixel Studio sheets in art/ over the code-drawn fallbacks."""
    from PIL import Image
    from placeholder_art import ICON_ORDER, icon_sheet
    art = os.path.join(ROOT, "art")
    textures = os.path.join(RP, "assets", "rpg", "textures")
    icons = os.path.join(art, "icons_16.png")
    drawn = icon_sheet()
    sheet = Image.open(icons).convert("RGBA") if os.path.exists(icons) else drawn
    for n, name in enumerate(ICON_ORDER):
        box = ((n % 8) * 16, (n // 8) * 16, (n % 8) * 16 + 16, (n // 8) * 16 + 16)
        cell = sheet.crop(box) if box[3] <= sheet.height else None
        if cell is None or not cell.getbbox():  # cell not drawn in art/ yet
            cell = drawn.crop(box)
        out = os.path.join(textures, "item", f"{name}.png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        cell.save(out)
    # golem tiers repaint the vanilla weathering stages (affects every copper golem)
    golems = os.path.join(art, "golems.png")
    if os.path.exists(golems):
        sheet = Image.open(golems).convert("RGBA")
        out_dir = os.path.join(RP, "assets", "minecraft", "textures", "entity", "copper_golem")
        os.makedirs(out_dir, exist_ok=True)
        for n, t in enumerate(minions.GOLEM_STAGE_FILES):
            sheet.crop((n * 64, 0, n * 64 + 64, 64)).save(os.path.join(out_dir, f"{minions.GOLEM_STAGE_FILES[t]}.png"))
    mounts.write_resourcepack(RP)
    dragons.write_resourcepack(RP)
    dinos.write_resourcepack(RP)
    nursery.write_resourcepack(RP)
    eggs = sorted(e.split(":")[1] for e in REGISTRY["minecraft:item"]["entries"] if e.endswith("_spawn_egg")) if REGISTRY else []
    charms.write_resourcepack(RP, eggs, [f"dino_{sp}_icon" for sp in dinos.SPECIES] + [f"mount_{k}_icon" for k in nursery.MOUNT_KINDS])


def zip_dir(src, dest):
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _, files in os.walk(src):
            for f in files:
                p = os.path.join(base, f)
                z.write(p, os.path.relpath(p, src).replace(os.sep, "/"))


VANILLA_LOOT = None

if __name__ == "__main__":
    if len(sys.argv) > 1:
        gen = GEN = sys.argv[1]
        with open(os.path.join(gen, "reports", "registries.json"), encoding="utf-8") as f:
            REGISTRY = json.load(f)
        VANILLA_LOOT = os.path.join(gen, "data", "minecraft", "loot_table", "blocks")
    else:
        # keep previously generated crop loot tables when rebuilding without vanilla data
        keep_loot = os.path.join(DP, "data", "minecraft", "loot_table")
        stash = os.path.join(ROOT, ".loot_stash")
        if os.path.isdir(keep_loot):
            shutil.rmtree(stash, ignore_errors=True)
            shutil.copytree(keep_loot, stash)
    build()
    if VANILLA_LOOT is None and os.path.isdir(os.path.join(ROOT, ".loot_stash")):
        shutil.copytree(os.path.join(ROOT, ".loot_stash"), os.path.join(DP, "data", "minecraft", "loot_table"))
        shutil.rmtree(os.path.join(ROOT, ".loot_stash"))
    build_resourcepack()
    os.makedirs(DIST, exist_ok=True)
    zip_dir(DP, os.path.join(DIST, "rpg_skills_datapack.zip"))
    zip_dir(RP, os.path.join(DIST, "rpg_skills_resources.zip"))
    print(f"zips in {DIST}")
