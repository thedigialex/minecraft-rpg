"""Warrior path skills (Knight, Berserker, Warlord, Paladin, Juggernaut, Blademaster).

Skills run as the caster (tagged rpg.caster) with #pow and #rank set by class/try, and return 1 on success.
Effects that last (whirlwind, titan form, riposte, banner, consecration, blade storm) keep their power on
an entity score and tick from warrior/tick (per player) or warrior/fx_tick (world).
"""
from kit import beam, dash_end, dash_step, every, find_caster, hit, mob_timer, mob_timer_start

DAMAGE = {  # tenths of a heart-point before power scaling
    "shield_bash": 50, "whirlwind": 40, "slam": 70, "ground_slam": 60, "consecration": 40, "earthquake": 80,
    "avalanche": 60, "blade_storm": 45, "execute": 70, "execute_low": 210, "riposte": 100,
    "taunt": 30, "intercept": 45, "reckless": 60, "spear": 65, "pile": 90,
}
WHIRL_TICKS, WHIRL_EVERY = 60, 12
STORM_TICKS, STORM_EVERY = 55, 11      # hits land 11 ticks apart, past the 10-tick hurt immunity
TITAN = [("minecraft:scale", 0.5), ("minecraft:entity_interaction_range", 1.5), ("minecraft:knockback_resistance", 0.5)]
GROUND = 'minecraft:block{block_state:"minecraft:coarse_dirt"}'


def dmg(key, dtype="minecraft:player_attack"):
    return f'function rpg:class/set_damage {{base:{DAMAGE[key]},type:"{dtype}"}}'


def build(h):
    fn, js, exists = h["fn"], h["js"], h["exists"]
    js("data/rpg/tags/entity_type/hostiles.json", {"values": [f"minecraft:{m}" for m in h["kill_mobs"] if exists("entity_type", m)]})
    fn("warrior/load", [
        *[f"scoreboard objectives add rpg.{o} dummy" for o in ("ww", "wwp", "titan", "ripo", "ripp", "bs", "bsp")],
        "scoreboard objectives add rpg.dres minecraft.custom:minecraft.damage_resisted",
    ])
    sk = "class/skill/warrior"

    # ---- Knight
    fn(f"{sk}/shield_bash", [
        "function rpg:class/find_target {range:8}",
        'execute unless entity @e[tag=rpg.target] run return run function rpg:class/msg {text:"No target in reach",color:"gray"}',
        dmg("shield_bash"),
        "function rpg:class/dur {base:2}",
        "execute as @e[tag=rpg.target] at @s run function rpg:warrior/bash_hit with storage rpg:tmp",
        "tag @e[tag=rpg.target] remove rpg.target",
        "playsound minecraft:item.shield.block player @a ~ ~ ~ 1 0.6",
        "playsound minecraft:block.anvil.land player @a ~ ~ ~ 0.3 1.8",
        "return 1",
    ])
    fn("warrior/bash_hit", [
        "function rpg:class/hit with storage rpg:tmp",
        "$effect give @s minecraft:slowness $(d) 6",
        "$effect give @s minecraft:weakness $(d) 1",
        "execute facing entity @e[tag=rpg.caster,limit=1] feet rotated ~ 0 positioned ^ ^ ^-1.5 if block ~ ~ ~ #rpg:passable if block ~ ~1 ~ #rpg:passable run tp @s ~ ~ ~",
        "particle minecraft:crit ~ ~1 ~ 0.3 0.4 0.3 0.2 15",
    ])
    fn(f"{sk}/taunt", [
        "execute unless entity @e[type=#rpg:hostiles,distance=..10] run return run function rpg:class/msg {text:\"No monsters to taunt\",color:\"gray\"}",
        dmg("taunt"),
        "execute as @e[type=#rpg:hostiles,distance=..10] run function rpg:warrior/taunt_one",
        "function rpg:class/dur {base:6}",
        "function rpg:warrior/resist with storage rpg:tmp",
        "particle minecraft:angry_villager ~ ~2.2 ~ 0.4 0.2 0.4 0 6",
        "playsound minecraft:entity.ravager.roar player @a ~ ~ ~ 0.7 1.3",
        "return 1",
    ])
    fn("warrior/taunt_one", [
        hit(),
        "effect give @s minecraft:glowing 3 0 true",
        "particle minecraft:angry_villager ~ ~1.8 ~ 0.2 0.2 0.2 0 2",
    ])
    fn("warrior/resist", ["$effect give @s minecraft:resistance $(d) 0"])
    fn(f"{sk}/bulwark", [
        "function rpg:class/dur {base:10}",
        # absorption level grows with rank: I, II, II, III, III
        "scoreboard players operation #a rpg.tmp = #rank rpg.tmp",
        "scoreboard players operation #a rpg.tmp /= #2 rpg.const",
        "execute store result storage rpg:tmp a int 1 run scoreboard players get #a rpg.tmp",
        "function rpg:warrior/bulwark_self with storage rpg:tmp",
        "execute as @a[distance=..6] run function rpg:warrior/bulwark_one with storage rpg:tmp",
        'function rpg:fx/ring {p:"minecraft:wax_on"}',
        "playsound minecraft:item.armor.equip_netherite player @a ~ ~ ~ 1 0.8",
        "return 1",
    ])
    fn("warrior/bulwark_self", ["$effect give @s minecraft:absorption $(d) $(a)"])
    fn("warrior/bulwark_one", ["$effect give @s minecraft:absorption $(d) $(a)",
                               "particle minecraft:wax_on ~ ~1 ~ 0.4 0.6 0.4 0 10"])

    # ---- Berserker
    fn(f"{sk}/whirlwind", [
        f"scoreboard players set @s rpg.ww {WHIRL_TICKS}",
        "scoreboard players operation @s rpg.wwp = #pow rpg.tmp",
        "playsound minecraft:entity.breeze.idle_ground player @a ~ ~ ~ 1 0.7",
        "return 1",
    ])
    fn("warrior/ww_tick", [
        "scoreboard players remove @s rpg.ww 1",
        "particle minecraft:sweep_attack ~ ~1 ~ 1.2 0.2 1.2 0 1",
        *every("@s rpg.ww", WHIRL_EVERY),
        "scoreboard players operation #pow rpg.tmp = @s rpg.wwp",
        "tag @s add rpg.caster",
        dmg("whirlwind"),
        "execute as @e[type=#rpg:targets,distance=..3.2] run function rpg:class/hit with storage rpg:tmp",
        "tag @s remove rpg.caster",
        "execute rotated ~ 0 run particle minecraft:sweep_attack ^1.5 ^1 ^ 0 0 0 0 1",
        "execute rotated ~ 0 run particle minecraft:sweep_attack ^-1.5 ^1 ^ 0 0 0 0 1",
        "execute rotated ~ 0 run particle minecraft:sweep_attack ^ ^1 ^1.5 0 0 0 0 1",
        "execute rotated ~ 0 run particle minecraft:sweep_attack ^ ^1 ^-1.5 0 0 0 0 1",
        "playsound minecraft:entity.player.attack.sweep player @a ~ ~ ~ 1 1.2",
    ])
    fn(f"{sk}/bloodrage", [
        'execute if entity @s[type=minecraft:player] unless score @s rpg.hp matches 9.. run return run function rpg:class/msg {text:"Too hurt to rage",color:"red"}',
        "damage @s 6 minecraft:magic",
        "function rpg:class/dur {base:8}",
        "function rpg:warrior/rage with storage rpg:tmp",
        "particle minecraft:damage_indicator ~ ~1 ~ 0.4 0.5 0.4 0.1 12",
        "playsound minecraft:entity.ravager.roar player @a ~ ~ ~ 1 0.8",
        "return 1",
    ])
    fn("warrior/rage", ["$effect give @s minecraft:strength $(d) 1", "$effect give @s minecraft:regeneration $(d) 0"])
    fn(f"{sk}/leap_slam", [
        'summon minecraft:marker ~ ~ ~ {Tags:["rpg.dash"]}',
        "scoreboard players set #steps rpg.tmp 16",
        "function rpg:class/range_scale",
        "execute rotated ~ 0 positioned ^ ^ ^0.5 run function rpg:warrior/leap_step",
        "execute at @n[type=minecraft:marker,tag=rpg.dash] run tp @s ~ ~ ~",
        "kill @e[type=minecraft:marker,tag=rpg.dash]",
        dmg("slam"),
        "function rpg:class/dur {base:2}",
        "execute at @s run function rpg:warrior/slam_at",
        "return 1",
    ])
    fn("warrior/leap_step", [
        "execute unless block ~ ~ ~ #rpg:passable run return 0",
        "execute unless block ~ ~1 ~ #rpg:passable run return 0",
        "tp @n[type=minecraft:marker,tag=rpg.dash] ~ ~ ~",
        "particle minecraft:poof ~ ~0.8 ~ 0.1 0.1 0.1 0 1",
        "scoreboard players remove #steps rpg.tmp 1",
        "execute if score #steps rpg.tmp matches 1.. positioned ^ ^ ^0.5 run function rpg:warrior/leap_step",
    ])
    fn("warrior/slam_at", [  # at the slam point; damage and #dur already set
        "execute as @e[type=#rpg:targets,distance=..3.5] run function rpg:warrior/slow_hit {amp:1}",
        f"particle {GROUND} ~ ~0.2 ~ 1.5 0.1 1.5 0 60",
        "particle minecraft:explosion ~ ~0.3 ~ 0.5 0 0.5 0 3",
        'function rpg:fx/ring {p:"minecraft:cloud"}',
        "playsound minecraft:entity.generic.explode player @a ~ ~ ~ 0.6 1.3",
        "playsound minecraft:block.anvil.land player @a ~ ~ ~ 0.5 0.6",
    ])
    fn("warrior/slow_hit", [
        "function rpg:class/hit with storage rpg:tmp",
        "execute store result storage rpg:tmp slow.d int 1 run scoreboard players get #dur rpg.tmp",
        "$data modify storage rpg:tmp slow.a set value $(amp)",
        "function rpg:warrior/slow_apply with storage rpg:tmp slow",
    ])
    fn("warrior/slow_apply", ["$effect give @s minecraft:slowness $(d) $(a)"])

    # ---- Warlord
    fn(f"{sk}/war_cry", [
        "function rpg:class/dur {base:10}",
        "function rpg:warrior/war_cry_fx with storage rpg:tmp",
        'function rpg:fx/ring {p:"minecraft:crit"}',
        "particle minecraft:angry_villager ~ ~2 ~ 0.6 0.3 0.6 0 8",
        "playsound minecraft:entity.ravager.roar player @a ~ ~ ~ 1.2 0.9",
        "playsound minecraft:event.raid.horn player @a ~ ~ ~ 0.4 1.4",
        "return 1",
    ])
    fn("warrior/war_cry_fx", [
        "$effect give @a[distance=..10] minecraft:strength $(d) 0",
        "$effect give @e[type=#rpg:hostiles,distance=..10] minecraft:weakness $(d) 0",
        "effect give @e[type=#rpg:hostiles,distance=..10] minecraft:glowing 3 0 true",
    ])
    fn(f"{sk}/rally_banner", [
        'summon minecraft:marker ~ ~ ~ {Tags:["rpg.dash"]}',
        "scoreboard players set #moved rpg.tmp 0", "scoreboard players set #steps rpg.tmp 24",
        "function rpg:class/range_scale",
        "execute positioned ~ ~0.1 ~ positioned ^ ^ ^0.5 run function rpg:class/skill/mage/blink_step",
        "particle minecraft:cloud ~ ~0.3 ~ 0.4 0.1 0.4 0.02 10",
        "execute at @n[type=minecraft:marker,tag=rpg.dash] run tp @s ~ ~ ~",
        "kill @e[type=minecraft:marker,tag=rpg.dash]",
        "execute at @s run function rpg:warrior/plant_banner",
        "return 1",
    ])
    fn("warrior/plant_banner", [
        "execute align xz positioned ~0.5 ~ ~0.5 run summon minecraft:item_display ~ ~1 ~ "
        '{Tags:["rpg.banner","rpg.newb"],billboard:"vertical",item:{id:"minecraft:red_banner",count:1},'
        "transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[1.2f,1.2f,1.2f]}}",
        "function rpg:class/dur {base:10}",
        "scoreboard players operation #life rpg.tmp = #dur rpg.tmp",
        "scoreboard players operation #life rpg.tmp *= #20 rpg.const",
        "scoreboard players operation @n[type=minecraft:item_display,tag=rpg.newb] rpg.life = #life rpg.tmp",
        "tag @e[type=minecraft:item_display,tag=rpg.newb] remove rpg.newb",
        "particle minecraft:happy_villager ~ ~1 ~ 0.5 0.8 0.5 0 15",
        "playsound minecraft:block.wool.place player @a ~ ~ ~ 1 0.8",
        "playsound minecraft:event.raid.horn player @a ~ ~ ~ 0.3 1.8",
        "playsound minecraft:entity.breeze.jump player @a ~ ~ ~ 1 0.8",
    ])
    fn("warrior/banner_tick", [
        "scoreboard players remove @s rpg.life 1",
        "execute if score @s rpg.life matches ..0 run particle minecraft:poof ~ ~ ~ 0.2 0.6 0.2 0.02 15",
        "execute if score @s rpg.life matches ..0 run return run kill @s",
        *every("@s rpg.life", 20),
        "effect give @a[distance=..6] minecraft:regeneration 2 0 true",
        "particle minecraft:happy_villager ~ ~-0.8 ~ 3 0.2 3 0 20",
    ])
    fn(f"{sk}/ground_slam", [
        dmg("ground_slam"),
        "function rpg:class/dur {base:3}",
        "execute as @e[type=#rpg:targets,distance=..4] run function rpg:warrior/slow_hit {amp:2}",
        f"particle {GROUND} ~ ~0.2 ~ 2 0.1 2 0 80",
        'function rpg:fx/ring {p:"minecraft:cloud"}',
        "playsound minecraft:block.anvil.land player @a ~ ~ ~ 0.7 0.5",
        "playsound minecraft:entity.generic.explode player @a ~ ~ ~ 0.4 1.5",
        "return 1",
    ])

    # ---- Paladin (Holy Smite lives in classes.py)
    fn(f"{sk}/consecration", [
        'summon minecraft:marker ~ ~ ~ {Tags:["rpg.consec","rpg.newc"]}',
        "scoreboard players operation @n[type=minecraft:marker,tag=rpg.newc] rpg.oid = @s rpg.id",
        "scoreboard players operation @n[type=minecraft:marker,tag=rpg.newc] rpg.tmp = #pow rpg.tmp",
        "function rpg:class/dur {base:6}",
        "scoreboard players operation #life rpg.tmp = #dur rpg.tmp",
        "scoreboard players operation #life rpg.tmp *= #20 rpg.const",
        "scoreboard players operation @n[type=minecraft:marker,tag=rpg.newc] rpg.life = #life rpg.tmp",
        "tag @e[type=minecraft:marker,tag=rpg.newc] remove rpg.newc",
        'function rpg:fx/ring {p:"minecraft:end_rod"}',
        "playsound minecraft:block.beacon.activate player @a ~ ~ ~ 1 1.5",
        "return 1",
    ])
    fn("warrior/consec_tick", [
        "scoreboard players remove @s rpg.life 1",
        "execute if score @s rpg.life matches ..0 run return run kill @s",
        "particle minecraft:end_rod ~ ~0.1 ~ 2 0 2 0 2",
        "particle minecraft:dust{color:[1.0,0.9,0.4],scale:1.2} ~ ~0.1 ~ 2.5 0 2.5 0 3",
        *every("@s rpg.life", 20),
        "scoreboard players operation #pow rpg.tmp = @s rpg.tmp",
        "scoreboard players operation #oid rpg.tmp = @s rpg.oid",
        find_caster(),
        dmg("consecration", "minecraft:magic"),
        "execute if entity @e[tag=rpg.caster] as @e[type=#minecraft:undead,distance=..4] run function rpg:class/hit with storage rpg:tmp",
        "execute as @e[type=#minecraft:undead,distance=..4] run data merge entity @s {Fire:40s}",
        "tag @e[tag=rpg.caster] remove rpg.caster",
        "effect give @a[distance=..4] minecraft:regeneration 2 0 true",
    ])
    fn(f"{sk}/divine_shield", [
        "function rpg:class/dur {base:3}",
        "function rpg:warrior/divine with storage rpg:tmp",
        "particle minecraft:end_rod ~ ~1 ~ 0.5 0.9 0.5 0.05 40",
        'function rpg:fx/ring {p:"minecraft:totem_of_undying"}',
        "playsound minecraft:block.beacon.power_select player @a ~ ~ ~ 1 1.6",
        "return 1",
    ])
    fn("warrior/divine", ["$effect give @s minecraft:resistance $(d) 4", "$effect give @s minecraft:glowing $(d) 0 true"])

    # ---- Juggernaut
    fn(f"{sk}/earthquake", [
        dmg("earthquake"),
        "scoreboard players set #steps rpg.tmp 20",
        "function rpg:class/range_scale",
        "execute rotated ~ 0 positioned ^ ^ ^1 run function rpg:warrior/quake_step",
        "tag @e[tag=rpg.hit] remove rpg.hit",
        "playsound minecraft:entity.warden.sonic_boom player @a ~ ~ ~ 0.4 0.6",
        "playsound minecraft:block.anvil.land player @a ~ ~ ~ 0.6 0.5",
        "return 1",
    ])
    fn("warrior/quake_step", [
        "execute unless block ~ ~ ~ #rpg:passable unless block ~ ~1 ~ #rpg:passable run return 0",
        f"particle {GROUND} ~ ~0.1 ~ 0.4 0.1 0.4 0 8",
        "particle minecraft:poof ~ ~0.2 ~ 0.2 0.1 0.2 0.02 1",
        "execute as @e[type=#rpg:targets,tag=!rpg.hit,distance=..1.6] run function rpg:warrior/launch",
        "scoreboard players remove #steps rpg.tmp 1",
        "execute if score #steps rpg.tmp matches 1.. positioned ^ ^ ^0.5 run function rpg:warrior/quake_step",
    ])
    fn("warrior/launch", ["tag @s add rpg.hit", "function rpg:class/hit with storage rpg:tmp",
                          "effect give @s minecraft:levitation 1 2 true"])
    fn(f"{sk}/titan_form", [
        "function rpg:class/dur {base:10}",
        "scoreboard players operation @s rpg.titan = #dur rpg.tmp",
        "scoreboard players operation @s rpg.titan *= #20 rpg.const",
        "function rpg:warrior/titan_clear",
        *[f"attribute @s {a} modifier add rpg:titan {v} add_value" for a, v in TITAN],
        "particle minecraft:explosion ~ ~1 ~ 0.5 0.5 0.5 0 4",
        'function rpg:fx/ring {p:"minecraft:end_rod"}',
        "playsound minecraft:entity.iron_golem.repair player @a ~ ~ ~ 1 0.5",
        "playsound minecraft:entity.ravager.roar player @a ~ ~ ~ 1 0.6",
        "return 1",
    ])
    fn("warrior/titan_clear", [f"attribute @s {a} modifier remove rpg:titan" for a, _ in TITAN])
    fn("warrior/titan_tick", [
        "scoreboard players remove @s rpg.titan 1",
        "execute unless score @s rpg.titan matches 0 run return 0",
        "function rpg:warrior/titan_clear",
        "particle minecraft:poof ~ ~1 ~ 0.4 0.8 0.4 0.02 20",
        "playsound minecraft:entity.iron_golem.damage player @a ~ ~ ~ 0.6 1.4",
        'function rpg:class/msg {text:"Titan Form fades",color:"gray"}',
    ])
    fn(f"{sk}/avalanche", [
        dmg("avalanche"),
        'summon minecraft:marker ~ ~ ~ {Tags:["rpg.dash"]}',
        "scoreboard players set #steps rpg.tmp 32",
        "function rpg:class/range_scale",
        "execute rotated ~ 0 positioned ^ ^ ^0.5 run function rpg:warrior/avalanche_step",
        "execute at @n[type=minecraft:marker,tag=rpg.dash] run tp @s ~ ~ ~",
        "kill @e[type=minecraft:marker,tag=rpg.dash]",
        "tag @e[tag=rpg.hit] remove rpg.hit",
        "effect give @s minecraft:resistance 1 1 true",
        "playsound minecraft:entity.ravager.attack player @a ~ ~ ~ 1 0.7",
        "playsound minecraft:entity.breeze.wind_burst player @a ~ ~ ~ 1 0.6",
        "return 1",
    ])
    fn("warrior/avalanche_step", [
        "execute unless block ~ ~ ~ #rpg:passable run return 0",
        "execute unless block ~ ~1 ~ #rpg:passable run return 0",
        "tp @n[type=minecraft:marker,tag=rpg.dash] ~ ~ ~",
        f"particle {GROUND} ~ ~0.2 ~ 0.3 0.1 0.3 0 4",
        "particle minecraft:cloud ~ ~0.5 ~ 0.2 0.2 0.2 0 1",
        "execute as @e[type=#rpg:targets,tag=!rpg.hit,distance=..1.8] run function rpg:warrior/launch",
        "scoreboard players remove #steps rpg.tmp 1",
        "execute if score #steps rpg.tmp matches 1.. positioned ^ ^ ^0.5 run function rpg:warrior/avalanche_step",
    ])

    # ---- Blademaster
    fn(f"{sk}/blade_storm", [
        'execute unless entity @e[type=#rpg:targets,distance=..4] run return run function rpg:class/msg {text:"No enemies close enough",color:"gray"}',
        "execute as @e[type=#rpg:targets,distance=..4] run function rpg:warrior/storm_mark",
        'function rpg:fx/ring {p:"minecraft:sweep_attack"}',
        "playsound minecraft:item.trident.riptide_1 player @a ~ ~ ~ 1 1.4",
        "return 1",
    ])
    fn("warrior/storm_mark", [f"scoreboard players set @s rpg.bs {STORM_TICKS}",
                              "scoreboard players operation @s rpg.oid = @e[tag=rpg.caster,limit=1] rpg.id",
                              "scoreboard players operation @s rpg.bsp = #pow rpg.tmp"])
    fn("warrior/storm_tick", [
        "scoreboard players remove @s rpg.bs 1",
        *every("@s rpg.bs", STORM_EVERY),
        "scoreboard players operation #pow rpg.tmp = @s rpg.bsp",
        "scoreboard players operation #oid rpg.tmp = @s rpg.oid",
        find_caster(),
        dmg("blade_storm"),
        "execute if entity @e[tag=rpg.caster] run function rpg:class/hit with storage rpg:tmp",
        "tag @e[tag=rpg.caster] remove rpg.caster",
        "particle minecraft:sweep_attack ~ ~1 ~ 0.3 0.3 0.3 0 2",
        "particle minecraft:crit ~ ~1 ~ 0.3 0.4 0.3 0.3 8",
        "playsound minecraft:entity.player.attack.sweep player @a ~ ~ ~ 0.8 1.5",
    ])
    fn(f"{sk}/execute", [
        "function rpg:class/find_target {range:8}",
        'execute unless entity @e[tag=rpg.target] run return run function rpg:class/msg {text:"No target in reach",color:"gray"}',
        "execute as @e[tag=rpg.target] at @s run function rpg:warrior/exec_hit",
        "tag @e[tag=rpg.target] remove rpg.target",
        "return 1",
    ])
    fn("warrior/exec_hit", [  # low = health*10 <= max_health*3
        "execute store result score #h rpg.tmp run data get entity @s Health 10",
        "execute store result score #mh rpg.tmp run attribute @s minecraft:max_health get 3",
        "execute if score #h rpg.tmp <= #mh rpg.tmp run return run function rpg:warrior/exec_low",
        dmg("execute"),
        "function rpg:class/hit with storage rpg:tmp",
        "particle minecraft:sweep_attack ~ ~1 ~ 0 0 0 0 1",
        "playsound minecraft:entity.player.attack.strong player @a ~ ~ ~ 1 0.8",
    ])
    fn("warrior/exec_low", [
        dmg("execute_low"),
        "function rpg:class/hit with storage rpg:tmp",
        "particle minecraft:damage_indicator ~ ~1 ~ 0.3 0.4 0.3 0.2 12",
        "particle minecraft:sweep_attack ~ ~1 ~ 0.2 0.2 0.2 0 3",
        'function rpg:fx/text {text:"Execute!",color:"dark_red",y:1.6}',
        "playsound minecraft:entity.player.attack.crit player @a ~ ~ ~ 1 0.6",
        "playsound minecraft:item.trident.thunder player @a ~ ~ ~ 0.3 1.8",
    ])
    fn(f"{sk}/riposte", [
        "function rpg:class/dur {base:3}",
        "scoreboard players operation @s rpg.ripo = #dur rpg.tmp",
        "scoreboard players operation @s rpg.ripo *= #20 rpg.const",
        "scoreboard players operation @s rpg.ripp = #pow rpg.tmp",
        "scoreboard players set @s rpg.dres 0",
        "function rpg:warrior/ripo_on with storage rpg:tmp",
        "particle minecraft:wax_off ~ ~1 ~ 0.4 0.6 0.4 0 12",
        "playsound minecraft:item.shield.block player @a ~ ~ ~ 1 1.4",
        "return 1",
    ])
    fn("warrior/ripo_on", ["$effect give @s minecraft:resistance $(d) 4 true"])
    fn("warrior/ripo_tick", [
        "scoreboard players remove @s rpg.ripo 1",
        "execute if score @s rpg.dres matches 1.. run function rpg:warrior/counter",
    ])
    fn("warrior/counter", [
        "scoreboard players set @s rpg.ripo 0",
        "scoreboard players set @s rpg.dres 0",
        "scoreboard players operation #pow rpg.tmp = @s rpg.ripp",
        "tag @s add rpg.caster",
        dmg("riposte"),
        "execute as @e[type=#rpg:targets,distance=..3.5] run function rpg:class/hit with storage rpg:tmp",
        "tag @s remove rpg.caster",
        'function rpg:fx/ring {p:"minecraft:sweep_attack"}',
        "particle minecraft:crit ~ ~1 ~ 1 0.5 1 0.3 25",
        "playsound minecraft:entity.player.attack.sweep player @a ~ ~ ~ 1 0.8",
        "playsound minecraft:item.shield.block player @a ~ ~ ~ 1 0.6",
        'function rpg:fx/text {text:"Riposte!",color:"red",y:2.1}',
    ])

    # ---- Intercept (Knight): dash that stops at the first enemy, knocks it back and stuns it
    start = dash_step(fn, "warrior/intercept_step", steps_extra=["particle minecraft:cloud ~ ~0.5 ~ 0.2 0.2 0.2 0 2"],
                      stop=["execute as @e[type=#rpg:targets,distance=..1.6,sort=nearest,limit=1] run return run tag @s add rpg.target"])
    fn(f"{sk}/intercept", [
        "tag @e[tag=rpg.target] remove rpg.target",
        "scoreboard players set #steps rpg.tmp 16", "function rpg:class/range_scale", *start, *dash_end(),
        dmg("intercept"),
        "execute as @e[tag=rpg.target] at @s run function rpg:warrior/intercept_hit",
        "tag @e[tag=rpg.target] remove rpg.target",
        "effect give @s minecraft:resistance 1 1 true",
        "playsound minecraft:item.shield.block player @a ~ ~ ~ 1 0.5",
        "playsound minecraft:entity.breeze.wind_burst player @a ~ ~ ~ 1 0.8",
        "return 1",
    ])
    fn("warrior/intercept_hit", [
        hit(), "effect give @s minecraft:slowness 2 9", "effect give @s minecraft:jump_boost 2 128 true",
        "execute facing entity @e[tag=rpg.caster,limit=1] feet rotated ~ 0 positioned ^ ^ ^-2 if block ~ ~ ~ #rpg:passable if block ~ ~1 ~ #rpg:passable run tp @s ~ ~ ~",
        "particle minecraft:crit ~ ~1.8 ~ 0.3 0.2 0.3 0.1 12",
        'function rpg:fx/text {text:"Stunned!",color:"yellow",y:2.2}',
    ])

    # ---- Reckless Blow (Berserker): power x(1 + 2 x missing health share)
    fn(f"{sk}/reckless_blow", [
        "function rpg:class/find_target {range:8}",
        'execute unless entity @e[tag=rpg.target] run return run function rpg:class/msg {text:"No target in reach",color:"gray"}',
        "execute store result score #mh rpg.tmp run attribute @s minecraft:max_health get",
        "scoreboard players operation #k rpg.tmp = #mh rpg.tmp",
        "scoreboard players operation #k rpg.tmp -= @s rpg.hp",
        "execute if score #k rpg.tmp matches ..-1 run scoreboard players set #k rpg.tmp 0",
        "scoreboard players set #j rpg.tmp 200", "scoreboard players operation #k rpg.tmp *= #j rpg.tmp",
        "execute if score #mh rpg.tmp matches 1.. run scoreboard players operation #k rpg.tmp /= #mh rpg.tmp",
        "scoreboard players add #k rpg.tmp 100",
        "scoreboard players operation #pow rpg.tmp *= #k rpg.tmp", "scoreboard players operation #pow rpg.tmp /= #100 rpg.const",
        dmg("reckless"),
        "execute as @e[tag=rpg.target] at @s run function rpg:warrior/reckless_hit",
        "tag @e[tag=rpg.target] remove rpg.target",
        "return 1",
    ])
    fn("warrior/reckless_hit", [
        hit(),
        "particle minecraft:damage_indicator ~ ~1 ~ 0.3 0.4 0.3 0.2 10",
        "particle minecraft:sweep_attack ~ ~1 ~ 0.3 0.2 0.3 0 2",
        f"particle {GROUND} ~ ~0.2 ~ 0.6 0.1 0.6 0 25",
        "playsound minecraft:entity.player.attack.crit player @a ~ ~ ~ 1 0.5",
        "playsound minecraft:entity.zombie.attack_iron_door player @a ~ ~ ~ 0.6 0.7",
    ])

    # ---- Spear Throw (Warlord)
    spear = beam("spear", "minecraft:crit")
    fn(f"{sk}/spear_throw", [
        "function rpg:class/find_target {range:48}",
        'execute unless entity @e[tag=rpg.target] run return run function rpg:class/msg {text:"No target in sight",color:"gray"}',
        dmg("spear"),
        "tag @e[tag=rpg.target] add rpg.beamto",
        "execute anchored eyes positioned ^ ^ ^0.6 run " + spear,
        "tag @e[tag=rpg.target] remove rpg.beamto",
        "execute as @e[tag=rpg.target] at @s run function rpg:warrior/spear_hit",
        "tag @e[tag=rpg.target] remove rpg.target",
        "playsound minecraft:item.trident.throw player @a ~ ~ ~ 1 0.7",
        "return 1",
    ])
    fn("warrior/spear_hit", [
        hit(), "effect give @s minecraft:slowness 2 9", "effect give @s minecraft:jump_boost 2 128 true",
        'particle minecraft:block{block_state:"minecraft:oak_planks"} ~ ~1 ~ 0.2 0.3 0.2 0 15',
        "playsound minecraft:item.trident.hit player @a ~ ~ ~ 1 0.8",
        'function rpg:fx/text {text:"Pinned!",color:"gold",y:2.2}',
    ])

    # ---- Lightstep (Paladin): blink that heals allies at both ends
    fn(f"{sk}/lightstep", [
        'summon minecraft:marker ~ ~ ~ {Tags:["rpg.dash"]}',
        "scoreboard players set #moved rpg.tmp 0", "scoreboard players set #steps rpg.tmp 24",
        "function rpg:class/range_scale",
        "execute positioned ~ ~0.1 ~ positioned ^ ^ ^0.5 run function rpg:class/skill/mage/blink_step",
        "execute if score #moved rpg.tmp matches ..1 run kill @e[type=minecraft:marker,tag=rpg.dash]",
        'execute if score #moved rpg.tmp matches ..1 run return run function rpg:class/msg {text:"Nowhere to go",color:"gray"}',
        "function rpg:warrior/light_heal",
        "execute at @n[type=minecraft:marker,tag=rpg.dash] run tp @s ~ ~ ~",
        "kill @e[type=minecraft:marker,tag=rpg.dash]",
        "execute at @s run function rpg:warrior/light_heal",
        "execute at @s run playsound minecraft:block.beacon.power_select player @a ~ ~ ~ 1 1.8",
        "return 1",
    ])
    fn("warrior/light_heal", [
        "effect give @a[distance=..4] minecraft:instant_health 1 0",
        "effect give @a[distance=..4] minecraft:regeneration 4 1",
        "particle minecraft:end_rod ~ ~1 ~ 0.4 0.9 0.4 0.05 30",
        "particle minecraft:flash{color:[1.0,1.0,0.8,1.0]} ~ ~1 ~ 0 0 0 0 1",
    ])

    # ---- Piledriver (Juggernaut): lift for a second, then slam down
    fn(f"{sk}/piledriver", [
        "function rpg:class/find_target {range:8}",
        'execute unless entity @e[tag=rpg.target] run return run function rpg:class/msg {text:"No target in reach",color:"gray"}',
        "execute as @e[tag=rpg.target] at @s run function rpg:warrior/pile_lift",
        "tag @e[tag=rpg.target] remove rpg.target",
        "playsound minecraft:entity.iron_golem.attack player @a ~ ~ ~ 1 0.6",
        "return 1",
    ])
    fn("warrior/pile_lift", [*mob_timer_start("pile", 20), "effect give @s minecraft:levitation 1 6 true",
                             f"particle {GROUND} ~ ~0.2 ~ 0.6 0.1 0.6 0 30"])
    mob_timer("pile", 4, ["particle minecraft:poof ~ ~ ~ 0.2 0.1 0.2 0 2"], end=[
        "effect clear @s minecraft:levitation",
        "data merge entity @s {Motion:[0.0d,-2.5d,0.0d]}",
        dmg("pile"), "execute if entity @e[tag=rpg.caster] run " + hit(),
        "effect give @s minecraft:slowness 2 3",
        "particle minecraft:explosion ~ ~ ~ 0.2 0.2 0.2 0 2",
        "playsound minecraft:entity.generic.explode player @a ~ ~ ~ 0.6 1.4",
        "playsound minecraft:block.anvil.land player @a ~ ~ ~ 0.6 0.5",
    ])

    # ---- Wind Step (Blademaster): a dash along your full look direction
    start = dash_step(fn, "warrior/wind_step_s", steps_extra=["particle minecraft:small_gust ~ ~0.8 ~ 0.1 0.1 0.1 0 1"], flat=False)
    fn(f"{sk}/wind_step", [
        "scoreboard players set #steps rpg.tmp 16", "function rpg:class/range_scale", *start,
        "execute if score #moved rpg.tmp matches ..1 run kill @e[type=minecraft:marker,tag=rpg.dash]",
        'execute if score #moved rpg.tmp matches ..1 run return run function rpg:class/msg {text:"No room to dash",color:"gray"}',
        *dash_end(),
        "effect give @s minecraft:slow_falling 2 0 true",
        "execute at @s run particle minecraft:gust ~ ~1 ~ 0 0 0 0 1",
        "execute at @s run playsound minecraft:entity.breeze.wind_burst player @a ~ ~ ~ 1 1.4",
        "return 1",
    ])

    # ---- ticking
    fn("warrior/tick", [  # per warrior player
        "execute if score @s rpg.ww matches 1.. run function rpg:warrior/ww_tick",
        "execute if score @s rpg.titan matches 1.. run function rpg:warrior/titan_tick",
        "execute if score @s rpg.ripo matches 1.. run function rpg:warrior/ripo_tick",
    ])
    fn("warrior/fx_tick", [  # once per tick
        "execute as @e[type=minecraft:item_display,tag=rpg.banner] at @s run function rpg:warrior/banner_tick",
        "execute as @e[type=minecraft:marker,tag=rpg.consec] at @s run function rpg:warrior/consec_tick",
        "execute as @e[type=#rpg:targets,scores={rpg.bs=1..}] at @s run function rpg:warrior/storm_tick",
    ])
