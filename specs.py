"""Gathering specializations: at Lv 5 and Lv 10 of each gathering skill, pick one of two.

Choices live in rpg.gs_<skill><level> (0 = not chosen, 1 or 2). The hooks that make them work are small
additions in build.py's gathering code; they test these scores.
"""
import json

SKILL_ORDER = ["mining", "woodcutting", "excavation", "farming", "fishing", "combat"]
SPECS = {  # skill -> level -> [(name, description), (name, description)]
    "mining": {5: [("Prospector", "+15% double drop chance"), ("Tunneler", "Haste I while holding a pickaxe")],
               10: [("Geologist", "3% chance of a gem when you mine"), ("Demolitionist", "Line mode reaches 4 blocks farther (13 blocks)")]},
    "woodcutting": {5: [("Lumberjack", "+15% double log chance"), ("Arborist", "Felled trees drop extra apples and sticks")],
                    10: [("Forester", "Felled trees replant half-grown"), ("Timber Titan", "Haste II while holding an axe")]},
    "excavation": {5: [("Archaeologist", "+5% treasure chance"), ("Earthmover", "+20% shovel digging speed")],
                   10: [("Relic Hunter", "Treasure can be a rare relic"), ("Landscaper", "Area digging costs no shovel durability")]},
    "farming": {5: [("Harvester", "+15% double crop chance"), ("Green Thumb", "Fertile aura from now on, at half speed")],
                10: [("Rancher", "Breeding gives double XP and sometimes twins"), ("Botanist", "Harvesting grows the crops around it a stage")]},
    "fishing": {5: [("Angler", "+15% bonus fish chance"), ("Treasure Diver", "+5% bonus treasure chance")],
                10: [("Sea Legs", "Dolphin's Grace and Conduit Power while holding a rod"), ("Lucky Lure", "+2 Luck while holding a rod")]},
    "combat": {5: [("Brawler", "+1 attack damage"), ("Survivor", "+2 hearts max health")],
               10: [("Executioner", "Kills give Strength I for 5s"), ("Bulwark", "Resistance I while below half health")]},
}
COLORS = {"mining": "gray", "woodcutting": "green", "excavation": "yellow", "farming": "gold", "fishing": "aqua", "combat": "red"}
GEMS = [("emerald", 3), ("diamond", 1), ("lapis_lazuli", 6), ("amethyst_shard", 6), ("redstone", 6), ("quartz", 4)]
RELICS = [("diamond", 6), ("emerald", 6), ("heart_of_the_sea", 1), ("music_disc_relic", 1), ("sniffer_egg", 1),
          ("golden_apple", 4), ("echo_shard", 2), ("netherite_scrap", 1)]
BREEDABLE = ["cow", "sheep", "pig", "chicken", "rabbit", "goat", "horse", "donkey", "llama", "wolf", "cat", "fox",
             "mooshroom", "panda", "hoglin", "strider", "camel", "armadillo", "bee", "axolotl", "ocelot"]
TWIN_CHANCE = 25


def obj(s, lv):
    return f"rpg.gs_{s}{lv}"


def code(s, lv, choice):
    return 4000 + SKILL_ORDER.index(s) * 100 + (0 if lv == 5 else 10) + choice


def build(h):
    fn, js, snbt, exists = h["fn"], h["js"], h["snbt"], h["exists"]
    objs = [obj(s, lv) for s in SKILL_ORDER for lv in (5, 10)]
    fn("spec/load", [f"scoreboard objectives add {o} dummy" for o in objs])
    fn("spec/reset", [*[f"scoreboard players set @s {o} 0" for o in objs], "function rpg:spec/apply"])
    fn("spec/apply", ["function rpg:skills/combat/apply", "scoreboard players set @s rpg.held_last -1"])

    # choose: trigger 4000 + skill*100 + (0 | 10) + choice
    dec = ["scoreboard players operation #v rpg.tmp = #t rpg.tmp"]
    for s in SKILL_ORDER:
        for lv, pair in SPECS[s].items():
            for i, (name, desc) in enumerate(pair, start=1):
                dec.append(f"execute if score #v rpg.tmp matches {code(s, lv, i)} run return run function rpg:spec/choose/{s}{lv}_{i}")
                fn(f"spec/choose/{s}{lv}_{i}", [
                    f'execute unless score @s rpg.{s}.lvl matches {lv}.. run return run function rpg:class/msg {{text:"Reach level {lv} first",color:"red"}}',
                    f'execute if score @s {obj(s, lv)} matches 1.. run return run function rpg:class/msg {{text:"Already chosen (a Tome of Forgetting resets it)",color:"gray"}}',
                    f"scoreboard players set @s {obj(s, lv)} {i}",
                    "function rpg:spec/apply",
                    "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.6 1.4",
                    'function rpg:fx/ring {p:"minecraft:happy_villager"}',
                    f'function rpg:fx/text {{text:"{name}",color:"{COLORS[s]}",y:2.1}}',
                    "tellraw @s " + snbt(["", {"text": f"[RPG] {s.capitalize()} specialization: ", "color": "gray"},
                                          {"text": name, "color": COLORS[s], "bold": True}, {"text": f" ({desc})", "color": "gray"}]),
                    "function rpg:spec/ui",
                ])
    fn("spec/choose_decode", dec)

    # prompt on reaching Lv 5 / 10 (called from the skill's levelup)
    for s in SKILL_ORDER:
        for lv, pair in SPECS[s].items():
            parts = ["", {"text": f"✦ Choose a {s.capitalize()} specialization: ", "color": "gold"}]
            for i, (name, desc) in enumerate(pair, start=1):
                parts += [{"text": f"[{name}]", "color": COLORS[s], "bold": True,
                           "hover_event": {"action": "show_text", "value": desc},
                           "click_event": {"action": "run_command", "command": f"/trigger rpg.ctrig set {code(s, lv, i)}"}},
                          {"text": "  or  " if i == 1 else ""}]
            fn(f"spec/prompt/{s}{lv}", [f"execute unless score @s {obj(s, lv)} matches 1.. run tellraw @s " + snbt(parts)])

    # dialog: two buttons per skill level
    rows = ["data modify storage rpg:ui a set value []"]
    for s in SKILL_ORDER:
        for lv, pair in SPECS[s].items():
            for i, (name, desc) in enumerate(pair, start=1):
                tip = {"text": f"{s.capitalize()} Lv {lv}: {name}\n{desc}"}
                chosen = {"label": [{"text": "✔ ", "color": "green"}, {"text": name, "color": COLORS[s], "bold": True}],
                          "tooltip": tip, "width": 150, "action": {"type": "minecraft:run_command", "command": "/trigger rpg.ctrig set 22"}}
                other = {"label": {"text": name, "color": "dark_gray", "strikethrough": True},
                         "tooltip": tip, "width": 150, "action": {"type": "minecraft:run_command", "command": "/trigger rpg.ctrig set 22"}}
                locked = {"label": [{"text": f"🔒 Lv {lv} ", "color": "dark_gray"}, {"text": name, "color": "dark_gray"}],
                          "tooltip": tip, "width": 150, "action": {"type": "minecraft:run_command", "command": "/trigger rpg.ctrig set 22"}}
                pick = {"label": [{"text": f"{s.capitalize()} {lv}: ", "color": "gray"}, {"text": name, "color": COLORS[s]}],
                        "tooltip": {"text": tip["text"] + "\nClick to choose (permanent)."}, "width": 150,
                        "action": {"type": "minecraft:run_command", "command": f"/trigger rpg.ctrig set {code(s, lv, i)}"}}
                o = obj(s, lv)
                rows += [
                    f"execute if score @s {o} matches {i} run data modify storage rpg:ui a append value {snbt(chosen)}",
                    f"execute if score @s {o} matches {3 - i} run data modify storage rpg:ui a append value {snbt(other)}",
                    f"execute unless score @s {o} matches 1.. unless score @s rpg.{s}.lvl matches {lv}.. run data modify storage rpg:ui a append value {snbt(locked)}",
                    f"execute unless score @s {o} matches 1.. if score @s rpg.{s}.lvl matches {lv}.. run data modify storage rpg:ui a append value {snbt(pick)}",
                ]
    fn("spec/ui_rows", rows)
    d = {"type": "minecraft:multi_action", "title": {"text": "🌿 Specializations", "color": "green", "bold": True},
         "body": [{"type": "minecraft:plain_message", "width": 320, "contents": {
             "text": "At level 5 and 10 of each gathering skill, pick one of two. Hover for details. "
                     "Choices are permanent until a Tome of Forgetting.", "color": "gray"}}],
         "columns": 2, "can_close_with_escape": True, "pause": False, "after_action": "close",
         "actions": "__A__", "exit_action": {"label": {"text": "← Menu"}, "width": 120,
                                             "action": {"type": "minecraft:run_command", "command": "/trigger rpg.menu set 1"}}}
    fn("spec/ui", ["function rpg:spec/ui_rows", "function rpg:spec/ui_show with storage rpg:ui"])
    fn("spec/ui_show", ["$dialog show @s " + json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace('"__A__"', "$(a)")])

    # loot for Geologist / Arborist / Relic Hunter
    def table(path, entries):
        js(f"data/rpg/loot_table/spec/{path}.json", {"type": "minecraft:chest", "pools": [{"rolls": 1, "entries": entries}]})
    table("gems", [{"type": "minecraft:item", "name": f"minecraft:{i}", "weight": w} for i, w in GEMS if exists("item", i)])
    table("relic", [{"type": "minecraft:item", "name": f"minecraft:{i}", "weight": w} for i, w in RELICS if exists("item", i)])
    js("data/rpg/loot_table/spec/arborist.json", {"type": "minecraft:chest", "pools": [
        {"rolls": 1, "entries": [{"type": "minecraft:item", "name": "minecraft:apple",
                                  "modifier": {"type": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 1, "max": 2}}}]},
        {"rolls": 1, "entries": [{"type": "minecraft:item", "name": "minecraft:stick",
                                  "modifier": {"type": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 2, "max": 5}}}]}]})
    fn("spec/geologist", [
        "execute store result score #r rpg.tmp run random value 1..100",
        "execute if score #r rpg.tmp matches 4.. run return 0",
        "execute at @e[type=item,tag=!rpg.seen,distance=..7,sort=nearest,limit=1] run loot spawn ~ ~ ~ loot rpg:spec/gems",
        'execute at @e[type=item,tag=!rpg.seen,distance=..7,sort=nearest,limit=1] run function rpg:fx/text {text:"✦",color:"aqua",y:0.4}',
        "playsound minecraft:block.amethyst_block.chime player @s ~ ~ ~ 1 1.6",
    ])

    # Rancher twins
    breed = [m for m in BREEDABLE if exists("entity_type", m)]
    js("data/rpg/tags/entity_type/breedable.json", {"values": [f"minecraft:{m}" for m in breed]})
    js("data/rpg/predicate/baby.json", {"type": "minecraft:entity_properties", "entity": "this",
                                        "predicate": {"minecraft:flags": {"is_baby": True}}})
    # the newborn is the nearest baby not yet marked; marking every one keeps older babies out of later picks
    fn("spec/rancher", ["execute as @n[type=#rpg:breedable,predicate=rpg:baby,tag=!rpg.twin,distance=..10] at @s run function rpg:spec/newborn"])
    fn("spec/newborn", [
        "tag @s add rpg.twin",
        "execute store result score #r rpg.tmp run random value 1..100",
        f"execute if score #r rpg.tmp matches {TWIN_CHANCE + 1}.. run return 0",
        "function rpg:spec/twin",
    ])
    fn("spec/twin", [
                     *[f'execute if entity @s[type=minecraft:{m}] run summon minecraft:{m} ~ ~ ~ {{Age:-24000,Tags:["rpg.twin"]}}' for m in breed],
                     "particle minecraft:heart ~ ~0.6 ~ 0.3 0.3 0.3 0 5",
                     'function rpg:fx/text {text:"Twins!",color:"gold",y:1}'])
