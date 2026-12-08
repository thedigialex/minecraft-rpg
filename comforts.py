"""Waystone fast travel, Well Rested XP and floating damage numbers.

Waystones: the waystone structure carries an interaction entity tagged rpg.waystone. The first click anywhere gives
it an id (rpg.wsid) and records it in storage rpg:ways all; a player's discovered stones live in rpg:ways p<rpg.id>.
Clicking a stone you know opens a travel list whose buttons send rpg.ctrig WAY_CODE + id (WAY_CODE itself = home).

Home waystones: a crafted item (unlocked by discovering any waystone) builds a personal pillar tagged rpg.home, owned
via rpg.hown = the player's rpg.id. The bound one (serial rpg.hser on both) is stored in rpg:ways h<rpg.id>; placing
another moves home. /trigger home channels for HOME_WARMUP ticks, then travels like a waystone trip.
"""
import json

from classes import CASTABLE
from fx import transform

WAY_CODE = 6000000
WAY_COST_LEVELS = 1
WAY_COOLDOWN = 600       # ticks
HOME_WARMUP = 60        # ticks of standing still for /trigger home
RESTED_TICKS = 12000     # 10 minutes of play
RESTED_PCT = 50

# damage type -> number colour
DMG_COLORS = {"minecraft:magic": "light_purple", "minecraft:freeze": "aqua", "minecraft:lightning_bolt": "yellow",
              "minecraft:player_explosion": "gold", "minecraft:arrow": "green", "minecraft:sonic_boom": "dark_aqua"}


STAND_CHECK = ['execute unless entity @e[type=minecraft:interaction,tag=rpg.waystone,distance=..8] run tellraw @s {text:"[RPG] Stand at a waystone to travel.",color:"red"}', 'execute unless entity @e[type=minecraft:interaction,tag=rpg.waystone,distance=..8] run return 0']


def build(h, skills):
    fn, js, snbt = h["fn"], h["js"], h["snbt"]

    objs = ("rpg.wsid", "rpg.wcd", "rpg.rested", "rpg.hown", "rpg.hser", "rpg.hcast", "rpg.hx", "rpg.hz")
    fn("comforts/load", [*[f"scoreboard objectives add {o} dummy" for o in objs],
                         'scoreboard objectives add home trigger {"text":"Home"}',
                         "scoreboard players set #3 rpg.const 3"])
    fn("comforts/uninstall", [*[f"scoreboard objectives remove {o}" for o in (*objs, "home")],
                              "data remove storage rpg:ways all"])
    fn("comforts/tick", [
        "execute if score @s home matches 1.. run function rpg:home/trigger",
        "execute if score @s rpg.hcast matches 1.. run function rpg:home/channel",
    ])
    fn("comforts/slow", [
        "scoreboard players enable @s home",
        "execute if score @s rpg.wcd matches 1.. run scoreboard players remove @s rpg.wcd 10",
        "execute if score @s rpg.rested matches 1.. run function rpg:rested/slow",
    ])
    # a light column over every waystone a player is near, so they can be spotted from afar
    # waystones from before the shrine update: build the shrine around the old pillar, keeping its interaction
    # (its id and every player's discovered list stay valid)
    fn("way/upgrade_all", ["execute as @e[type=minecraft:interaction,tag=rpg.waystone,tag=!rpg.ws2,tag=!rpg.home] at @s "
                           "run function rpg:way/upgrade"])
    fn("way/upgrade", [
        "tag @s add rpg.ws2",
        "tag @s add rpg.wsup",
        "execute store result storage rpg:tmp wu.v int 1 run random value 0..2",
        "execute align xyz positioned ~-4 ~-1 ~-4 run function rpg:way/upgrade_place with storage rpg:tmp wu",
        "kill @e[type=minecraft:interaction,tag=rpg.waystone,tag=!rpg.wsup,distance=..3]",
        "tp @s ~ ~1 ~",
        "data merge entity @s {height:6.0f}",
        "tag @s remove rpg.wsup",
    ])
    fn("way/upgrade_place", ["$place template rpg:waystone/$(v) ~ ~ ~"])
    fn("way/beam", ["execute as @e[type=interaction,tag=rpg.waystone] at @s if entity @a[distance=..96] run "
                    "particle minecraft:end_rod ~ ~10 ~ 0.05 2.5 0.05 0.01 3 force @a[distance=..96]"])

    # ---------------- Well Rested
    js("data/rpg/advancement/rested/slept.json", {"criteria": {"sleep": {"trigger": "minecraft:slept_in_bed"}},
                                                    "rewards": {"function": "rpg:rested/start"}})
    fn("rested/start", [
        "advancement revoke @s only rpg:rested/slept",
        f"scoreboard players set @s rpg.rested {RESTED_TICKS}",
        "tellraw @s " + snbt([{"text": "☾ Well Rested", "color": "aqua", "bold": True},
                              {"text": f": +{RESTED_PCT}% skill and class XP for the next {RESTED_TICKS // 1200} minutes of play.",
                               "color": "gray", "bold": False}]),
    ])
    fn("rested/slow", [
        "scoreboard players remove @s rpg.rested 10",
        "execute if score @s rpg.rested matches ..0 run tellraw @s "
        + snbt({"text": "☾ You're no longer Well Rested. Sleep in a bed to rest again.", "color": "gray"}),
        "execute if score @s rpg.rested matches ..0 run scoreboard players reset @s rpg.rested",
    ])
    boost = []
    for s in skills:  # x1.5, rounding up
        boost += [f"execute if score #g.{s} rpg.tmp matches 1.. run scoreboard players operation #g.{s} rpg.tmp *= #3 rpg.const",
                  f"execute if score #g.{s} rpg.tmp matches 1.. run scoreboard players add #g.{s} rpg.tmp 1",
                  f"execute if score #g.{s} rpg.tmp matches 1.. run scoreboard players operation #g.{s} rpg.tmp /= #2 rpg.const"]
    fn("rested/boost", boost)

    # ---------------- floating damage numbers (as the target, right after class/hit's damage)
    num = ['$summon minecraft:text_display ~$(x) ~1.7 ~$(z) {Tags:["rpg.fx","rpg.fx_num"],billboard:"center",'
           'text:{text:"$(n)",color:"$(c)",bold:true},background:0,shadow:1b,brightness:{sky:15,block:15},'
           'transformation:' + transform(scale=0.3) + '}']
    fn("dmgnum/text", num)
    fn("dmgnum/show", [
        "execute store result score #ha rpg.tmp run data get entity @s Health 10",
        "scoreboard players operation #hb rpg.tmp -= #ha rpg.tmp",
        "execute unless score #hb rpg.tmp matches 1.. run return 0",
        'data modify storage rpg:tmp dn set value {c:"white"}',
        *[f'execute if data storage rpg:tmp {{type:"{t}"}} run data modify storage rpg:tmp dn.c set value "{c}"'
          for t, c in DMG_COLORS.items()],
        "execute store result storage rpg:tmp dn.x float 0.1 run random value -4..4",
        "execute store result storage rpg:tmp dn.z float 0.1 run random value -4..4",
        "scoreboard players operation #dw rpg.tmp = #hb rpg.tmp",
        "scoreboard players operation #dw rpg.tmp /= #10 rpg.const",
        "scoreboard players operation #hb rpg.tmp %= #10 rpg.const",
        "execute store result storage rpg:tmp dn.w int 1 run scoreboard players get #dw rpg.tmp",
        "execute store result storage rpg:tmp dn.f int 1 run scoreboard players get #hb rpg.tmp",
        "function rpg:dmgnum/label with storage rpg:tmp dn",
        "execute at @s run function rpg:dmgnum/text with storage rpg:tmp dn",
    ])
    fn("dmgnum/label", ['$execute if score #hb rpg.tmp matches 0 run return run data modify storage rpg:tmp dn.n set value "$(w)"',
                        '$data modify storage rpg:tmp dn.n set value "$(w).$(f)"'])

    # ---------------- waystones
    js("data/rpg/advancement/way/click.json", {
        "criteria": {"click": {"trigger": "minecraft:player_interacted_with_entity", "conditions": {
            "entity": {"type": "minecraft:entity_properties", "entity": "this",
                       "predicate": {"minecraft:entity_type": "minecraft:interaction"}}}}},
        "rewards": {"function": "rpg:way/on_click"}})
    js("data/rpg/tags/block/way_clear.json", {"values": ["#minecraft:replaceable", "minecraft:moss_carpet"]})
    fn("way/on_click", [
        "advancement revoke @s only rpg:way/click",
        "tag @s add rpg.clicker",
        "execute as @e[type=minecraft:interaction,tag=rpg.waystone,distance=..8] if data entity @s interaction run function rpg:way/click_check",
        "tag @s remove rpg.clicker",
    ])
    fn("way/click_check", [  # as the interaction entity
        "execute on target unless entity @s[tag=rpg.clicker] run return 0",
        "data remove entity @s interaction",
        "execute at @s run particle minecraft:enchant ~ ~2 ~ 0.3 0.6 0.3 0.6 30",
        "execute if entity @s[tag=rpg.home] run return run function rpg:home/click",
        "scoreboard players set #athome rpg.tmp 0",
        "execute unless score @s rpg.wsid matches 1.. run function rpg:way/register",
        "scoreboard players operation #wid rpg.tmp = @s rpg.wsid",
        "execute store result storage rpg:tmp wq.wid int 1 run scoreboard players get @s rpg.wsid",
        "execute as @a[tag=rpg.clicker,limit=1] at @s run function rpg:way/use_pid",
    ])
    fn("way/register", [
        "scoreboard players add #ws rpg.const 1",
        "scoreboard players operation @s rpg.wsid = #ws rpg.const",
        "data modify storage rpg:tmp w set value {}",
        "execute store result storage rpg:tmp w.id int 1 run scoreboard players get @s rpg.wsid",
        "data modify storage rpg:tmp w.x set from entity @s Pos[0]",
        "data modify storage rpg:tmp w.y set from entity @s Pos[1]",
        "data modify storage rpg:tmp w.z set from entity @s Pos[2]",
        "execute store result storage rpg:tmp w.ix int 1 run data get entity @s Pos[0]",
        "execute store result storage rpg:tmp w.iz int 1 run data get entity @s Pos[2]",
        "function rpg:way/label with storage rpg:tmp w",
        "data modify storage rpg:ways all append from storage rpg:tmp w",
    ])
    fn("way/label", ['$data modify storage rpg:tmp w.label set value "Waystone $(id)  ·  $(ix), $(iz)"'])
    fn("way/use_pid", ["execute store result storage rpg:tmp wq.pid int 1 run scoreboard players get @s rpg.id",
                       "function rpg:way/use with storage rpg:tmp wq"])
    fn("way/use", [  # as the player, $(pid) $(wid)
        "$execute if data storage rpg:ways p$(pid)[{id:$(wid)}] run return run function rpg:way/menu with storage rpg:tmp wq",
        "$data modify storage rpg:ways p$(pid) append from storage rpg:ways all[{id:$(wid)}]",
        "$execute store result score #n rpg.tmp run data get storage rpg:ways p$(pid)",
        "playsound minecraft:block.beacon.activate player @s ~ ~ ~ 0.8 1.4",
        "particle minecraft:end_rod ~ ~1 ~ 0.4 0.8 0.4 0.05 25",
        "tellraw @s " + snbt([{"text": "✦ Waystone discovered! ", "color": "aqua", "bold": True},
                              {"text": "Waystones found: ", "color": "gray", "bold": False},
                              {"score": {"name": "#n", "objective": "rpg.tmp"}, "color": "white", "bold": False},
                              {"text": ". Right-click any waystone you've found to travel to the others.", "color": "gray", "bold": False}]),
        "execute if score #n rpg.tmp matches 1 run tellraw @s " + snbt(
            {"text": "[RPG] New recipe: Home Waystone (stone bricks, a compass and an ender pearl). Place it to set your home.",
             "color": "aqua"}),
        "recipe give @s rpg:home_waystone",
    ])
    fn("way/menu", [  # as the player, $(pid); #wid = the stone you're at, #athome 1 = it's your bound home
        "data modify storage rpg:ui a set value []",
        "$execute unless score #athome rpg.tmp matches 1 if data storage rpg:ways h$(pid) run data modify storage rpg:ui a append value "
        + snbt({"label": {"text": "⌂ Home", "color": "gold"}, "width": 220,
                "tooltip": {"text": f"Travel to your home waystone. Costs {WAY_COST_LEVELS} XP level."},
                "action": {"type": "minecraft:run_command", "command": f"/trigger rpg.ctrig set {WAY_CODE}"}}),
        "data modify storage rpg:tmp wl set value []",
        "$data modify storage rpg:tmp wl set from storage rpg:ways p$(pid)",
        "function rpg:way/menu_rows",
        "execute unless data storage rpg:ui a[0] run return run tellraw @s "
        + snbt({"text": "[RPG] Nowhere to travel yet. Discover more waystones, or place a Home Waystone.", "color": "gray"}),
        "function rpg:way/menu_show with storage rpg:ui",
    ])
    fn("way/menu_rows", [
        "execute unless data storage rpg:tmp wl[0] run return 0",
        "execute store result score #c rpg.tmp run data get storage rpg:tmp wl[0].id",
        f"scoreboard players add #c rpg.tmp {WAY_CODE}",
        "execute store result storage rpg:tmp wl[0].code int 1 run scoreboard players get #c rpg.tmp",
        "execute store result score #c rpg.tmp run data get storage rpg:tmp wl[0].id",
        "execute unless score #c rpg.tmp = #wid rpg.tmp run function rpg:way/menu_row with storage rpg:tmp wl[0]",
        "data remove storage rpg:tmp wl[0]",
        "function rpg:way/menu_rows",
    ])
    fn("way/menu_row", ['$data modify storage rpg:ui a append value {label:{text:"$(label)"},width:220,'
                        f'tooltip:{{text:"Travel here. Costs {WAY_COST_LEVELS} XP level."}},'
                        'action:{type:"minecraft:run_command",command:"/trigger rpg.ctrig set $(code)"}}'])
    d = {"type": "minecraft:multi_action", "title": {"text": "✦ Waystones", "color": "aqua", "bold": True},
         "body": [{"type": "minecraft:plain_message", "width": 240, "contents": {
             "text": f"Travel to a waystone you've found. Costs {WAY_COST_LEVELS} XP level; "
                     f"waystones recharge for {WAY_COOLDOWN // 20} seconds after use.", "color": "gray"}}],
         "columns": 1, "can_close_with_escape": True, "pause": False, "after_action": "none",
         "actions": "__A__", "exit_action": {"label": {"text": "Stay"}, "width": 120, "action": {"type": "minecraft:run_command", "command": "/trigger rpg.menu set 99"}}}
    fn("way/menu_show", ["$dialog show @s " + json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace('"__A__"', "$(a)")])

    # rpg.ctrig WAY_CODE + id, as the player at their position
    fn("way/travel_decode", [
        "scoreboard players operation #wid rpg.tmp = #t rpg.tmp",
        f"scoreboard players remove #wid rpg.tmp {WAY_CODE}",
        "execute store result storage rpg:tmp wq.wid int 1 run scoreboard players get #wid rpg.tmp",
        "execute store result storage rpg:tmp wq.pid int 1 run scoreboard players get @s rpg.id",
        "execute if score #wid rpg.tmp matches 0 run return run function rpg:home/from_stone",
        "function rpg:way/travel with storage rpg:tmp wq",
    ])
    fn("way/travel", [
        "$execute unless data storage rpg:ways p$(pid)[{id:$(wid)}] run return run tellraw @s "
        + snbt({"text": "[RPG] You haven't discovered that waystone.", "color": "red"}),
        *STAND_CHECK,
        "execute store result score #ok rpg.tmp run function rpg:way/cost",
        "execute unless score #ok rpg.tmp matches 1 run return 0",
        "function rpg:way/pay",
        "$data modify storage rpg:tmp wt set from storage rpg:ways p$(pid)[{id:$(wid)}]",
        "function rpg:way/tp with storage rpg:tmp wt",
        "function rpg:way/arrive",
    ])
    fn("way/cost", [  # 1 if the player can travel now
        "execute if score @s rpg.wcd matches 1.. run return run function rpg:way/cooling",
        f"execute unless entity @s[gamemode=creative] unless entity @s[level={WAY_COST_LEVELS}..] run tellraw @s "
        + snbt({"text": f"[RPG] Travelling costs {WAY_COST_LEVELS} XP level.", "color": "red"}),
        f"execute unless entity @s[gamemode=creative] unless entity @s[level={WAY_COST_LEVELS}..] run return 0",
        "return 1",
    ])
    fn("way/pay", [
        "function rpg:pet/travel_out",
        f"execute unless entity @s[gamemode=creative] run xp add @s -{WAY_COST_LEVELS} levels",
        f"scoreboard players set @s rpg.wcd {WAY_COOLDOWN}",
        "particle minecraft:reverse_portal ~ ~1 ~ 0.3 0.8 0.3 0.05 60",
        "playsound minecraft:entity.enderman.teleport player @a[distance=..16] ~ ~ ~ 0.8 0.8",
    ])
    fn("way/arrive", [  # after the tp: step out of anything solid, then effects and the place name
        *["execute at @s unless block ~ ~ ~ #rpg:way_clear run tp @s ~ ~1 ~" for _ in range(3)],
        *["execute at @s unless block ~ ~1 ~ #rpg:way_clear run tp @s ~ ~1 ~" for _ in range(3)],
        "execute at @s run particle minecraft:reverse_portal ~ ~1 ~ 0.3 0.8 0.3 0.05 60",
        "execute at @s run playsound minecraft:entity.enderman.teleport player @a[distance=..16] ~ ~ ~ 0.8 1.2",
        "title @s actionbar " + snbt([{"text": "✦ ", "color": "aqua"}, {"nbt": "wt.label", "storage": "rpg:tmp", "color": "aqua"}]),
        "execute if score @s rpg.pback matches 1 run function rpg:pet/travel_in",
    ])
    fn("way/tp", ["$execute in minecraft:overworld positioned $(x) $(y) $(z) run tp @s ~ ~ ~1 180 0"])  # one block south, facing the stone
    fn("way/cooling", [
        "scoreboard players operation #s rpg.tmp = @s rpg.wcd",
        "scoreboard players operation #s rpg.tmp /= #20 rpg.const",
        "scoreboard players add #s rpg.tmp 1",
        "tellraw @s " + snbt([{"text": "[RPG] Waystones are recharging: ", "color": "yellow"},
                              {"score": {"name": "#s", "objective": "rpg.tmp"}, "color": "white"},
                              {"text": "s left.", "color": "yellow"}]),
        "return 0",
    ])
    # build a waystone a couple of blocks in front of you
    fn("admin/waystone", ["execute rotated ~ 0 positioned ^ ^ ^6 align xyz positioned ~-4 ~-1 ~-4 run place template rpg:waystone/0",
                          "tellraw @s " + snbt({"text": "[RPG] Waystone built. Right-click it to discover it.", "color": "gray"})])

    # ---------------- home waystones
    item = {"minecraft:item_model": "minecraft:lodestone", "minecraft:item_name": {"text": "Home Waystone", "color": "gold"},
            "minecraft:custom_data": {"rpg_home": True}, "minecraft:max_stack_size": 1,
            "minecraft:lore": [{"text": "Right-click to build your home waystone in front of you.", "color": "gray", "italic": False},
                               {"text": "Go home from any waystone, or with /trigger home.", "color": "gray", "italic": False},
                               {"text": "Sneak + right-click the pillar to pick it back up.", "color": "dark_gray", "italic": False}],
            "minecraft:enchantment_glint_override": True, **CASTABLE}
    js("data/rpg/recipe/home_waystone.json", {
        "type": "minecraft:crafting_shaped", "category": "misc", "pattern": [" P ", "SCS", "SSS"],
        "key": {"P": "minecraft:ender_pearl", "C": "minecraft:compass", "S": "minecraft:stone_bricks"},
        "result": {"id": "minecraft:paper", "components": item}})
    js("data/rpg/loot_table/items/home_waystone.json", {"type": "minecraft:command", "pools": [{"rolls": 1, "entries": [
        {"type": "minecraft:item", "name": "minecraft:paper", "modifier": {"type": "minecraft:set_components", "components": item}}]}]})
    h["recipes"].append("rpg:home_waystone")
    fn("admin/give_home", ["loot give @s loot rpg:items/home_waystone"])
    js("data/rpg/advancement/home/use.json", {
        "criteria": {"use": {"trigger": "minecraft:using_item", "conditions": {
            "item": {"predicates": {"minecraft:custom_data": "{rpg_home:1b}"}}}}},
        "rewards": {"function": "rpg:home/on_use"}})
    fn("home/on_use", [
        "advancement revoke @s only rpg:home/use",
        "execute if score @s rpg.tuse matches 1.. run return run scoreboard players set @s rpg.tuse 3",
        "scoreboard players set @s rpg.tuse 3",
        "execute rotated ~ 0 positioned ^ ^ ^2 align xyz run function rpg:home/place",
    ])
    no = lambda text: "tellraw @s " + snbt({"text": f"[RPG] {text}", "color": "red"})  # noqa: E731
    fn("home/place", [  # as the player, at the block where the pillar goes
        "execute if block ~ ~-1 ~ #rpg:way_clear run return run " + no("A home waystone needs solid ground in front of you."),
        *[f"execute unless block ~ ~{y} ~ #rpg:way_clear run return run " + no("Not enough room: it needs a clear 1x4 space in front of you.")
          for y in range(4)],
        "execute if entity @e[type=minecraft:interaction,tag=rpg.waystone,distance=..4] run return run " + no("Too close to another waystone."),
        "clear @s *[minecraft:custom_data~{rpg_home:1b}] 1",
        "setblock ~ ~ ~ minecraft:stone_bricks",
        "setblock ~ ~1 ~ minecraft:chiseled_stone_bricks",
        "setblock ~ ~2 ~ minecraft:lodestone",
        "setblock ~ ~3 ~ minecraft:soul_lantern[hanging=false]",
        'summon minecraft:interaction ~0.5 ~ ~0.5 {Tags:["rpg.waystone","rpg.home","rpg.hnew"],width:1.3f,height:3.6f,response:1b}',
        "scoreboard players add #hs rpg.const 1",
        "scoreboard players operation @s rpg.hser = #hs rpg.const",
        "scoreboard players operation @n[type=minecraft:interaction,tag=rpg.hnew] rpg.hser = #hs rpg.const",
        "scoreboard players operation @n[type=minecraft:interaction,tag=rpg.hnew] rpg.hown = @s rpg.id",
        'data modify storage rpg:tmp h set value {dim:"minecraft:overworld",label:"⌂ Home"}',
        *[f'execute if dimension minecraft:{d} run data modify storage rpg:tmp h.dim set value "minecraft:{d}"'
          for d in ("the_nether", "the_end")],
        *[f"data modify storage rpg:tmp h.{a} set from entity @n[type=minecraft:interaction,tag=rpg.hnew] Pos[{i}]"
          for i, a in enumerate("xyz")],
        "execute store result storage rpg:tmp h.pid int 1 run scoreboard players get @s rpg.id",
        "function rpg:home/save with storage rpg:tmp h",
        "tag @e[type=minecraft:interaction,tag=rpg.hnew] remove rpg.hnew",
        "particle minecraft:end_rod ~0.5 ~2 ~0.5 0.4 1 0.4 0.05 30",
        "playsound minecraft:block.respawn_anchor.set_spawn player @a[distance=..16] ~ ~ ~ 1 1",
        "tellraw @s " + snbt([{"text": "⌂ Home set! ", "color": "gold", "bold": True},
                              {"text": "Travel here from any waystone, or with ", "color": "gray", "bold": False},
                              {"text": "/trigger home", "color": "yellow", "bold": False,
                               "click_event": {"action": "suggest_command", "command": "/trigger home"}},
                              {"text": ". Placing another moves your home.", "color": "gray", "bold": False}]),
    ])
    fn("home/save", ["$data modify storage rpg:ways h$(pid) set from storage rpg:tmp h"])

    fn("home/click", [  # as the interaction (rpg.clicker = the player)
        "scoreboard players operation #ho rpg.tmp = @s rpg.hown",
        "scoreboard players operation #hser rpg.tmp = @s rpg.hser",
        "tag @s add rpg.hclick",
        "execute as @a[tag=rpg.clicker,limit=1] at @s run function rpg:home/clicked",
        "tag @s remove rpg.hclick",
    ])
    fn("home/clicked", [  # as the player
        "execute unless score @s rpg.id = #ho rpg.tmp run return run tellraw @s "
        + snbt({"text": "[RPG] This is another adventurer's home waystone.", "color": "gray"}),
        "execute if predicate rpg:sneaking run return run function rpg:home/pickup",
        "scoreboard players set #athome rpg.tmp 0",
        "execute if score @s rpg.hser = #hser rpg.tmp run scoreboard players set #athome rpg.tmp 1",
        "scoreboard players set #wid rpg.tmp -1",
        "execute store result storage rpg:tmp wq.pid int 1 run scoreboard players get @s rpg.id",
        "function rpg:way/menu with storage rpg:tmp wq",
    ])
    fn("home/pickup", [  # as the owner
        "execute as @e[type=minecraft:interaction,tag=rpg.hclick,limit=1] at @s align xyz run function rpg:home/dismantle",
        "execute unless score @s rpg.hser = #hser rpg.tmp run return 0",
        "scoreboard players reset @s rpg.hser",
        "execute store result storage rpg:tmp wq.pid int 1 run scoreboard players get @s rpg.id",
        "function rpg:home/forget with storage rpg:tmp wq",
        "tellraw @s " + snbt({"text": "[RPG] You no longer have a home. Place a Home Waystone to set one.", "color": "yellow"}),
    ])
    fn("home/forget", ["$data remove storage rpg:ways h$(pid)"])
    fn("home/dismantle", [  # as the interaction, at its block; a broken pillar gives nothing back
        "execute if block ~ ~2 ~ minecraft:lodestone run loot give @a[tag=rpg.clicker,limit=1] loot rpg:items/home_waystone",
        "execute if block ~ ~2 ~ minecraft:lodestone run fill ~ ~ ~ ~ ~3 ~ minecraft:air",
        "playsound minecraft:block.stone.break player @a[distance=..16] ~ ~ ~ 1 0.8",
        "particle minecraft:poof ~0.5 ~1.5 ~0.5 0.3 1 0.3 0.02 20",
        "kill @s",
    ])

    # from the waystone menu (instant, at a stone) or /trigger home (stand still first)
    fn("home/from_stone", [
        "execute unless score @s rpg.hser matches 1.. run return run " + no("You don't have a home waystone."),
        *STAND_CHECK,
        "execute store result score #ok rpg.tmp run function rpg:way/cost",
        "execute unless score #ok rpg.tmp matches 1 run return 0",
        "function rpg:way/pay",
        "function rpg:home/go with storage rpg:tmp wq",
    ])
    fn("home/go", [  # $(pid)
        "$data modify storage rpg:tmp wt set from storage rpg:ways h$(pid)",
        "function rpg:home/tp with storage rpg:tmp wt",
        "function rpg:way/arrive",
    ])
    fn("home/tp", ["$execute in $(dim) positioned $(x) $(y) $(z) run tp @s ~ ~ ~1 180 0"])
    fn("home/trigger", [
        "scoreboard players set @s home 0",
        "execute unless score @s rpg.hser matches 1.. run return run tellraw @s "
        + snbt({"text": "[RPG] You don't have a home yet. Craft a Home Waystone (the recipe unlocks when you discover a waystone) "
                        "and right-click to place it.", "color": "yellow"}),
        "execute if score @s rpg.hcast matches 1.. run return 0",
        "execute store result score #ok rpg.tmp run function rpg:way/cost",
        "execute unless score #ok rpg.tmp matches 1 run return 0",
        f"scoreboard players set @s rpg.hcast {HOME_WARMUP}",
        "execute store result score @s rpg.hx run data get entity @s Pos[0] 10",
        "execute store result score @s rpg.hz run data get entity @s Pos[2] 10",
        "playsound minecraft:block.respawn_anchor.charge player @a[distance=..16] ~ ~ ~ 0.8 1",
        "title @s actionbar " + snbt({"text": f"⌂ Heading home… stand still for {HOME_WARMUP // 20} seconds", "color": "gold"}),
    ])
    fn("home/channel", [
        "scoreboard players remove @s rpg.hcast 1",
        "execute store result score #x rpg.tmp run data get entity @s Pos[0] 10",
        "execute store result score #z rpg.tmp run data get entity @s Pos[2] 10",
        "scoreboard players operation #x rpg.tmp -= @s rpg.hx",
        "scoreboard players operation #z rpg.tmp -= @s rpg.hz",
        "execute unless score #x rpg.tmp matches -5..5 run return run function rpg:home/cancel",
        "execute unless score #z rpg.tmp matches -5..5 run return run function rpg:home/cancel",
        "particle minecraft:portal ~ ~1 ~ 0.4 0.8 0.4 0.4 8",
        "execute if score @s rpg.hcast matches 1.. run return 0",
        "execute store result score #ok rpg.tmp run function rpg:way/cost",
        "execute unless score #ok rpg.tmp matches 1 run return 0",
        "function rpg:way/pay",
        "execute store result storage rpg:tmp wq.pid int 1 run scoreboard players get @s rpg.id",
        "function rpg:home/go with storage rpg:tmp wq",
    ])
    fn("home/cancel", ["scoreboard players reset @s rpg.hcast",
                       "title @s actionbar " + snbt({"text": "⌂ Trip home cancelled: you moved", "color": "red"})])
