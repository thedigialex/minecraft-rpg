"""Mage path skills (Pyromancer, Cryomancer, Stormcaller, Archmage, Necromancer, Elementalist).

Firebolt, Frost Nova, Blink and Meteor live in classes.py; this module adds the rest. Damage is in tenths of a
heart-point before power scaling (class/power: class level, rank, Mastery passives).
"""
from kit import (beam, dash_end, dash_step, dmg, find_caster, hit, mob_timer, mob_timer_start, timer, timer_start,
                 zone, zone_spawn)

DAMAGE = {
    "immolate": 30, "flame_wave": 55, "flame_trail": 15, "blaze_aura": 25, "ice_lance": 70, "blizzard": 30,
    "glide": 35, "thunderbolt": 110, "chain": 60, "rush": 50, "missile": 28, "drain": 30, "soul_burst": 45,
    "spirit": 25, "prism": 55, "ering": 50,
}
RAY = "execute anchored eyes positioned ^ ^ ^"
FIRE = "minecraft:flame"
ELECTRIC = "minecraft:electric_spark"
PILLAR_BLOCK = "minecraft:packed_mud"


def d(key, dtype="minecraft:magic"):
    return dmg(DAMAGE[key], dtype)


def no_target(text="No target in sight"):
    return f'execute unless entity @e[tag=rpg.target] run return run function rpg:class/msg {{text:"{text}",color:"gray"}}'


def build(h):
    fn = h["fn"]
    sk = "class/skill/mage"

    def bolt(name, particle, hit_fn, range_steps=48):
        """A straight bolt from the eyes; `hit_fn` runs as the first target it touches."""
        fn(f"mage/{name}_step", [
            f"particle {particle} ~ ~ ~ 0.05 0.05 0.05 0.01 3",
            f"execute unless block ~ ~ ~ #rpg:passable run return run particle {particle} ~ ~ ~ 0.2 0.2 0.2 0.02 6",
            f"execute positioned ~-0.5 ~-0.5 ~-0.5 as @e[type=#rpg:targets,dx=0,dy=0,dz=0,limit=1] at @s run return run function rpg:{hit_fn}",
            "scoreboard players remove #steps rpg.tmp 1",
            f"execute if score #steps rpg.tmp matches 1.. positioned ^ ^ ^0.5 run function rpg:mage/{name}_step",
        ])
        return [f"scoreboard players set #steps rpg.tmp {range_steps}", f"{RAY} run function rpg:mage/{name}_step"]

    # ================= Pyromancer
    fn(f"{sk}/immolate", [
        "function rpg:class/find_target {range:48}", no_target(),
        "execute as @e[tag=rpg.target] at @s run function rpg:mage/immolate_on",
        "tag @e[tag=rpg.target] remove rpg.target",
        "playsound minecraft:item.firecharge.use player @a ~ ~ ~ 1 0.8",
        "return 1",
    ])
    fn("mage/immolate_on", [*mob_timer_start("burn", 50), "data merge entity @s {Fire:100s}",
                            "particle minecraft:flame ~ ~1 ~ 0.3 0.6 0.3 0.05 30"])
    mob_timer("burn", 10, [
        d("immolate"), "execute if entity @e[tag=rpg.caster] run " + hit(),
        "particle minecraft:flame ~ ~0.5 ~ 0.3 0.8 0.3 0.04 18", "particle minecraft:lava ~ ~1 ~ 0.2 0.3 0.2 0 2",
        "playsound minecraft:entity.blaze.burn player @a ~ ~ ~ 0.6 1.2",
    ])
    rows = []
    for dist in range(1, 9):
        w = 0.5 + dist * 0.35
        rows.append(f"execute rotated ~ 0 positioned ^ ^ ^{dist} run function rpg:mage/wave_row {{w:{w:.2f},r:{w + 0.7:.2f}}}")
    fn(f"{sk}/flame_wave", [d("flame_wave"), *rows, "tag @e[tag=rpg.hit] remove rpg.hit",
                            "playsound minecraft:entity.blaze.shoot player @a ~ ~ ~ 1 0.6",
                            "playsound minecraft:item.firecharge.use player @a ~ ~ ~ 1 0.6", "return 1"])
    fn("mage/wave_row", ["$particle minecraft:flame ~ ~0.4 ~ $(w) 0.2 $(w) 0.02 30",
                         "$execute as @e[type=#rpg:targets,tag=!rpg.hit,distance=..$(r)] run function rpg:mage/burn_hit"])
    fn("mage/burn_hit", ["tag @s add rpg.hit", hit(), "data merge entity @s {Fire:80s}"])
    start = dash_step(fn, "mage/flame_dash_step", steps_extra=[
        "particle minecraft:flame ~ ~0.3 ~ 0.2 0.1 0.2 0.02 4",
        "scoreboard players operation #m rpg.tmp = #moved rpg.tmp", "scoreboard players operation #m rpg.tmp %= #3 rpg.const",
        "execute if score #m rpg.tmp matches 0 run function rpg:mage/fire_patch",
    ])
    fn(f"{sk}/flame_dash", ["scoreboard players set #steps rpg.tmp 16", "function rpg:class/range_scale", *start, *dash_end(),
                            "effect give @s minecraft:fire_resistance 3 0 true",
                            "playsound minecraft:entity.blaze.shoot player @a ~ ~ ~ 1 1.2", "return 1"])
    fn("mage/fire_patch", zone_spawn("fire", 60))
    zone("fire", 20, [d("flame_trail"), "execute if entity @e[tag=rpg.caster] as @e[type=#rpg:targets,distance=..1.3] run function rpg:mage/burn_hit",
                      "tag @e[tag=rpg.hit] remove rpg.hit"],
         vis=["particle minecraft:flame ~ ~0.15 ~ 0.3 0.05 0.3 0.01 1"])
    fn(f"{sk}/blazing_aura", ["function rpg:class/dur {base:8}", *timer_start("blazing_aura"),
                              "function rpg:mage/fire_res with storage rpg:tmp",
                              'function rpg:fx/ring {p:"minecraft:flame"}',
                              "playsound minecraft:entity.blaze.ambient player @a ~ ~ ~ 1 0.7", "return 1"])
    fn("mage/fire_res", ["$effect give @s minecraft:fire_resistance $(d) 0 true"])
    timer("blazing_aura", 20, [d("blaze_aura"), "execute as @e[type=#rpg:targets,distance=..3] run function rpg:mage/burn_hit",
                               "tag @e[tag=rpg.hit] remove rpg.hit",
                               "particle minecraft:flame ~ ~1 ~ 1.5 0.6 1.5 0.02 25"])

    # ================= Cryomancer
    fn(f"{sk}/ice_lance", [*bolt("lance", "minecraft:snowflake", "mage/lance_hit", 64),
                           "playsound minecraft:block.glass.break player @a ~ ~ ~ 0.6 1.8", "return 1"])
    fn("mage/lance_hit", [
        "scoreboard players set #x rpg.tmp 0",
        "execute store result score #fz rpg.tmp run data get entity @s TicksFrozen",
        "execute if score #fz rpg.tmp matches 1.. run scoreboard players set #x rpg.tmp 1",
        'execute if entity @s[nbt={active_effects:[{id:"minecraft:slowness"}]}] run scoreboard players set #x rpg.tmp 1',
        dmg(DAMAGE["ice_lance"], "minecraft:freeze"),
        "execute if score #x rpg.tmp matches 1 run " + dmg(DAMAGE["ice_lance"] * 2, "minecraft:freeze"),
        hit(), "effect give @s minecraft:slowness 2 1",
        'particle minecraft:item{item:"minecraft:ice"} ~ ~1 ~ 0.3 0.4 0.3 0.1 20',
        'execute if score #x rpg.tmp matches 1 run function rpg:fx/text {text:"Shatter!",color:"aqua",y:1.4}',
        "playsound minecraft:block.glass.break player @a ~ ~ ~ 1 1.2",
    ])

    def aim(steps=48):
        """Lines that put marker rpg.aim where the caster is looking (first block or monster)."""
        return [f"scoreboard players set #steps rpg.tmp {steps}", 'summon minecraft:marker ~ ~ ~ {Tags:["rpg.aim"]}',
                f"{RAY} run function rpg:class/skill/mage/aim_step"]
    fn(f"{sk}/blizzard", [*aim(), "function rpg:class/dur {base:6}",
                          "execute at @n[type=minecraft:marker,tag=rpg.aim] run function rpg:mage/blizzard_at",
                          "kill @e[type=minecraft:marker,tag=rpg.aim]",
                          "playsound minecraft:entity.player.hurt_freeze player @a ~ ~ ~ 1 0.6", "return 1"])
    fn("mage/blizzard_at", zone_spawn("blizzard") + ["playsound minecraft:item.elytra.flying player @a ~ ~ ~ 0.6 1.6"])
    zone("blizzard", 20, [d("blizzard", "minecraft:freeze"),
                          "execute if entity @e[tag=rpg.caster] as @e[type=#rpg:targets,distance=..4.5] run function rpg:mage/chill"],
         vis=["particle minecraft:snowflake ~ ~2.5 ~ 3 1.5 3 0.02 12", "particle minecraft:white_ash ~ ~1 ~ 3 1 3 0 6"])
    fn("mage/chill", [hit(), "effect give @s minecraft:slowness 2 2", "data merge entity @s {TicksFrozen:120}"])
    start = dash_step(fn, "mage/glide_step", steps_extra=[
        "fill ~-1 ~-1 ~-1 ~1 ~-1 ~1 minecraft:frosted_ice replace minecraft:water",
        "particle minecraft:snowflake ~ ~0.2 ~ 0.3 0.1 0.3 0.01 4",
        "execute as @e[type=#rpg:targets,tag=!rpg.hit,distance=..1.6] run function rpg:mage/glide_hit",
    ])
    fn(f"{sk}/frost_glide", [d("glide", "minecraft:freeze"), "scoreboard players set #steps rpg.tmp 20", "function rpg:class/range_scale",
                             *start, *dash_end(), "playsound minecraft:block.powder_snow.step player @a ~ ~ ~ 1 0.6",
                             "playsound minecraft:item.elytra.flying player @a ~ ~ ~ 0.4 1.8", "return 1"])
    fn("mage/glide_hit", ["tag @s add rpg.hit", "function rpg:mage/chill"])
    fn(f"{sk}/frost_armor", ["function rpg:class/dur {base:10}", *timer_start("frost_armor"),
                             "function rpg:mage/frost_armor_on with storage rpg:tmp",
                             'function rpg:fx/ring {p:"minecraft:snowflake"}',
                             "playsound minecraft:block.glass.place player @a ~ ~ ~ 1 0.7", "return 1"])
    fn("mage/frost_armor_on", ["$effect give @s minecraft:absorption $(d) 1"])
    timer("frost_armor", 10, ["particle minecraft:snowflake ~ ~1 ~ 0.4 0.6 0.4 0.01 4"])

    # ================= Stormcaller
    fn(f"{sk}/thunderbolt", [
        "function rpg:class/find_target {range:48}", no_target(),
        d("thunderbolt", "minecraft:lightning_bolt"),
        "execute as @e[tag=rpg.target] at @s run function rpg:mage/thunder_hit",
        "tag @e[tag=rpg.target] remove rpg.target", "return 1",
    ])
    fn("mage/thunder_hit", [hit(), "effect give @s minecraft:slowness 1 9", "effect give @s minecraft:weakness 1 4",
                            f"particle {ELECTRIC} ~ ~5 ~ 0.05 5 0.05 0 120", "particle minecraft:flash{color:[0.8,0.9,1.0,1.0]} ~ ~1 ~ 0 0 0 0 1",
                            f"particle {ELECTRIC} ~ ~0.2 ~ 1 0.1 1 0.3 30",
                            "playsound minecraft:entity.lightning_bolt.thunder player @a ~ ~ ~ 0.8 1.4",
                            "playsound minecraft:entity.lightning_bolt.impact player @a ~ ~ ~ 1 1"])
    fn(f"{sk}/chain_lightning", [
        "function rpg:class/find_target {range:48}", no_target(),
        d("chain", "minecraft:lightning_bolt"),
        "tag @e[tag=rpg.target] add rpg.beamto",
        f"{RAY} run " + beam("electric", ELECTRIC),
        "tag @e[tag=rpg.target] remove rpg.beamto",
        "execute as @e[tag=rpg.target] at @s run function rpg:mage/chain_hit",
        "tag @e[tag=rpg.target] add rpg.ccur", "tag @e[tag=rpg.target] remove rpg.target",
        "scoreboard players operation #n rpg.tmp = #rank rpg.tmp", "scoreboard players add #n rpg.tmp 1",
        "function rpg:mage/chain_next",
        "tag @e[tag=rpg.chained] remove rpg.chained", "tag @e[tag=rpg.ccur] remove rpg.ccur",
        "playsound minecraft:entity.lightning_bolt.thunder player @a ~ ~ ~ 0.5 1.8", "return 1",
    ])
    fn("mage/chain_hit", ["tag @s add rpg.chained", hit(), f"particle {ELECTRIC} ~ ~1 ~ 0.3 0.5 0.3 0.2 25",
                          "effect give @s minecraft:slowness 1 3", "playsound minecraft:entity.lightning_bolt.impact player @a ~ ~ ~ 0.6 1.6"])
    fn("mage/chain_next", [
        "execute unless score #n rpg.tmp matches 1.. run return 0",
        "execute at @e[tag=rpg.ccur,limit=1] as @e[type=#rpg:targets,tag=!rpg.chained,distance=..7,sort=nearest,limit=1] run tag @s add rpg.beamto",
        "execute unless entity @e[tag=rpg.beamto] run return 0",
        "execute at @e[tag=rpg.ccur,limit=1] positioned ~ ~1 ~ run function rpg:kit/beam/electric",
        "execute as @e[tag=rpg.beamto] at @s run function rpg:mage/chain_hit",
        "tag @e[tag=rpg.ccur] remove rpg.ccur", "tag @e[tag=rpg.beamto] add rpg.ccur", "tag @e[tag=rpg.beamto] remove rpg.beamto",
        "scoreboard players remove #n rpg.tmp 1",
        "function rpg:mage/chain_next",
    ])
    start = dash_step(fn, "mage/rush_step", steps_extra=[
        f"particle {ELECTRIC} ~ ~1 ~ 0.2 0.4 0.2 0.05 6",
        "execute as @e[type=#rpg:targets,tag=!rpg.hit,distance=..1.8] run function rpg:class/hit_once",
    ])
    fn(f"{sk}/lightning_rush", [d("rush", "minecraft:lightning_bolt"), "scoreboard players set #steps rpg.tmp 28",
                                "function rpg:class/range_scale", f"particle {ELECTRIC} ~ ~1 ~ 0.3 0.6 0.3 0.2 30",
                                *start, *dash_end(),
                                "execute at @s run particle minecraft:flash{color:[0.8,0.9,1.0,1.0]} ~ ~1 ~ 0 0 0 0 1",
                                "execute at @s run playsound minecraft:entity.lightning_bolt.impact player @a ~ ~ ~ 1 1.4", "return 1"])
    fn(f"{sk}/overcharge", ["function rpg:class/dur {base:8}", *timer_start("overcharge"),
                            f"particle {ELECTRIC} ~ ~1 ~ 0.5 0.8 0.5 0.3 60", 'function rpg:fx/ring {p:"minecraft:electric_spark"}',
                            "playsound minecraft:block.beacon.power_select player @a ~ ~ ~ 1 1.8", "return 1"])
    timer("overcharge", 1, ["function rpg:kit/cd_tick", f"particle {ELECTRIC} ~ ~1 ~ 0.3 0.5 0.3 0.05 1"])

    # ================= Archmage (Meteor is in classes.py)
    fn(f"{sk}/arcane_missiles", [
        "function rpg:class/find_target {range:48}", no_target(),
        "execute as @e[tag=rpg.target] run function rpg:mage/missiles_on",
        "tag @e[tag=rpg.target] remove rpg.target",
        "playsound minecraft:entity.illusioner.cast_spell player @a ~ ~ ~ 1 1.4", "return 1",
    ])
    fn("mage/missiles_on", mob_timer_start("missile", 50))
    beam("arcane", "minecraft:witch")
    mob_timer("missile", 10, [
        "execute unless entity @e[tag=rpg.caster] run return 0",
        "tag @s add rpg.beamto",
        "execute as @e[tag=rpg.caster,limit=1] at @s anchored eyes positioned ^ ^ ^0.6 run function rpg:kit/beam/arcane",
        "tag @s remove rpg.beamto",
        d("missile"), hit(), "particle minecraft:witch ~ ~1 ~ 0.2 0.3 0.2 0.1 10",
        "playsound minecraft:entity.evoker.cast_spell player @a ~ ~ ~ 0.4 2",
    ])
    fn(f"{sk}/time_warp", [
        "scoreboard players operation #oid rpg.tmp = @s rpg.id",
        "execute as @e[type=minecraft:marker,tag=rpg.z_rune] if score @s rpg.oid = #oid rpg.tmp run tag @s add rpg.myrune",
        "execute if entity @e[tag=rpg.myrune] run return run function rpg:mage/warp_back",
        *zone_spawn("rune", 200),
        "scoreboard players set #cdo rpg.tmp 20",
        "particle minecraft:enchant ~ ~1 ~ 0.4 0.4 0.4 1 40",
        "playsound minecraft:block.respawn_anchor.charge player @a ~ ~ ~ 1 1.4",
        'function rpg:class/msg {text:"Time rune set: cast again within 10s to return",color:"light_purple"}',
        "return 1",
    ])
    fn("mage/warp_back", [
        "particle minecraft:reverse_portal ~ ~1 ~ 0.3 0.6 0.3 0.05 40",
        "execute at @e[tag=rpg.myrune,limit=1] run tp @s ~ ~ ~",
        "kill @e[tag=rpg.myrune]",
        "execute at @s run particle minecraft:portal ~ ~1 ~ 0.3 0.6 0.3 0.6 60",
        "execute at @s run playsound minecraft:block.respawn_anchor.deplete player @a ~ ~ ~ 1 1.6",
        "return 1",
    ])
    zone("rune", 1000, [], end=["particle minecraft:poof ~ ~0.3 ~ 0.2 0.1 0.2 0.02 8"],
         vis=["particle minecraft:enchant ~ ~0.6 ~ 0.3 0.3 0.3 0.6 3", "particle minecraft:end_rod ~ ~0.1 ~ 0.3 0 0.3 0 1"])
    fn(f"{sk}/mana_shield", [
        "function rpg:class/dur {base:15}",
        "scoreboard players operation #a rpg.tmp = #rank rpg.tmp", "scoreboard players remove #a rpg.tmp 1",
        "scoreboard players operation #a rpg.tmp /= #2 rpg.const", "scoreboard players add #a rpg.tmp 1",
        "execute store result storage rpg:tmp a int 1 run scoreboard players get #a rpg.tmp",
        "function rpg:mage/mana_shield_on with storage rpg:tmp",
        'function rpg:fx/ring {p:"minecraft:enchant"}',
        "particle minecraft:end_rod ~ ~1 ~ 0.5 0.8 0.5 0.02 25",
        "playsound minecraft:block.amethyst_block.resonate player @a ~ ~ ~ 1 0.8", "return 1",
    ])
    fn("mage/mana_shield_on", ["$effect give @s minecraft:absorption $(d) $(a)", "$effect give @s minecraft:resistance $(d) 0"])

    # ================= Necromancer
    beam("soul", "minecraft:dust{color:[0.55,0.05,0.15],scale:1.0}")
    fn(f"{sk}/life_drain", [
        "function rpg:class/find_target {range:32}", no_target(),
        "execute as @e[tag=rpg.target] run function rpg:mage/drain_on",
        "tag @e[tag=rpg.target] remove rpg.target",
        "playsound minecraft:entity.wither.ambient player @a ~ ~ ~ 0.4 1.6", "return 1",
    ])
    fn("mage/drain_on", mob_timer_start("drain", 40))
    mob_timer("drain", 10, [
        "execute unless entity @e[tag=rpg.caster] run return 0",
        "tag @s add rpg.beamto",
        "execute as @e[tag=rpg.caster,limit=1] at @s anchored eyes positioned ^ ^ ^0.6 run function rpg:kit/beam/soul",
        "tag @s remove rpg.beamto",
        d("drain"), hit(),
        "effect give @e[tag=rpg.caster,limit=1] minecraft:regeneration 2 1 true",
        "execute at @e[tag=rpg.caster,limit=1] run particle minecraft:heart ~ ~2 ~ 0.3 0.2 0.3 0 1",
        "particle minecraft:damage_indicator ~ ~1 ~ 0.2 0.3 0.2 0.1 4",
    ])
    fn(f"{sk}/soul_burst", [
        "execute store result score #n rpg.tmp if entity @e[type=#rpg:targets,distance=..5]",
        'execute if score #n rpg.tmp matches 0 run return run function rpg:class/msg {text:"No souls nearby",color:"gray"}',
        d("soul_burst"),
        "execute as @e[type=#rpg:targets,distance=..5] at @s run function rpg:mage/soul_hit",
        "execute if score #n rpg.tmp matches 5.. run scoreboard players set #n rpg.tmp 4",
        "scoreboard players remove #n rpg.tmp 1",
        "execute store result storage rpg:tmp a int 1 run scoreboard players get #n rpg.tmp",
        "function rpg:mage/soul_heal with storage rpg:tmp",
        'function rpg:fx/ring {p:"minecraft:soul"}',
        "playsound minecraft:entity.wither.shoot player @a ~ ~ ~ 0.7 0.8", "return 1",
    ])
    fn("mage/soul_hit", [hit(), "effect give @s minecraft:wither 3 1", "particle minecraft:soul ~ ~1 ~ 0.2 0.4 0.2 0.05 8"])
    fn("mage/soul_heal", ["$effect give @s minecraft:regeneration 3 $(a) true"])
    fn(f"{sk}/corpse_swap", [
        "function rpg:class/find_target {range:40}", no_target("No monster in sight"),
        'summon minecraft:marker ~ ~ ~ {Tags:["rpg.swap"]}',
        "particle minecraft:soul ~ ~1 ~ 0.3 0.6 0.3 0.05 20",
        "execute at @e[tag=rpg.target,limit=1] run tp @s ~ ~ ~",
        "execute as @e[tag=rpg.target] at @n[type=minecraft:marker,tag=rpg.swap] run tp @s ~ ~ ~",
        "execute as @e[tag=rpg.target] at @s run function rpg:mage/dazed",
        "kill @e[type=minecraft:marker,tag=rpg.swap]",
        "tag @e[tag=rpg.target] remove rpg.target",
        "execute at @s run particle minecraft:soul ~ ~1 ~ 0.3 0.6 0.3 0.05 20",
        "execute at @s run playsound minecraft:entity.enderman.teleport player @a ~ ~ ~ 1 0.5", "return 1",
    ])
    fn("mage/dazed", ["effect give @s minecraft:slowness 2 3", "effect give @s minecraft:nausea 4 0", "effect give @s minecraft:weakness 2 0",
                      "particle minecraft:soul ~ ~1 ~ 0.3 0.6 0.3 0.05 20"])
    fn(f"{sk}/raise_dead", [
        "function rpg:class/dur {base:15}",
        "scoreboard players operation #oid rpg.tmp = @s rpg.id",
        "execute as @e[type=minecraft:item_display,tag=rpg.spirit] if score @s rpg.oid = #oid rpg.tmp run kill @s",
        *[f"function rpg:mage/spirit_new {{i:{i}}}" for i in (1, 2, 3)],
        "particle minecraft:soul ~ ~1 ~ 0.6 0.6 0.6 0.05 40",
        "playsound minecraft:entity.wither_skeleton.ambient player @a ~ ~ ~ 1 0.6",
        "playsound minecraft:block.soul_sand.break player @a ~ ~ ~ 1 0.6", "return 1",
    ])
    fn("mage/spirit_new", [
        'summon minecraft:item_display ~ ~2 ~ {Tags:["rpg.spirit","rpg.snew"],billboard:"center",'
        'item:{id:"minecraft:skeleton_skull",count:1},transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],'
        'translation:[0f,0f,0f],scale:[0.55f,0.55f,0.55f]},teleport_duration:2}',
        "scoreboard players operation @n[type=minecraft:item_display,tag=rpg.snew] rpg.oid = @s rpg.id",
        "scoreboard players operation @n[type=minecraft:item_display,tag=rpg.snew] rpg.tmp = #pow rpg.tmp",
        "scoreboard players operation @n[type=minecraft:item_display,tag=rpg.snew] rpg.life = #dur rpg.tmp",
        "scoreboard players operation @n[type=minecraft:item_display,tag=rpg.snew] rpg.life *= #20 rpg.const",
        "$scoreboard players set @n[type=minecraft:item_display,tag=rpg.snew] rpg.sidx $(i)",
        "tag @e[type=minecraft:item_display,tag=rpg.snew] remove rpg.snew",
    ])
    fn("kit/spirit_tick", [
        "scoreboard players remove @s rpg.life 1",
        "execute if score @s rpg.life matches ..0 run particle minecraft:soul ~ ~ ~ 0.2 0.2 0.2 0.05 12",
        "execute if score @s rpg.life matches ..0 run return run kill @s",
        "particle minecraft:soul_fire_flame ~ ~-0.2 ~ 0.05 0.05 0.05 0 1",
        "scoreboard players operation #oid rpg.tmp = @s rpg.oid",
        "tag @s add rpg.me",
        "execute as @e[type=#rpg:casters] if score @s rpg.id = #oid rpg.tmp at @s rotated ~ 0 run function rpg:mage/spirit_place",
        "tag @s remove rpg.me",
        "scoreboard players operation #m rpg.tmp = @s rpg.life", "scoreboard players operation #m rpg.tmp %= #20 rpg.const",
        "scoreboard players operation #i rpg.tmp = @s rpg.sidx", "scoreboard players operation #i rpg.tmp *= #6 rpg.const",
        "execute unless score #m rpg.tmp = #i rpg.tmp run return 0",
        "execute as @e[type=#rpg:hostiles,distance=..8,sort=nearest,limit=1] run tag @s add rpg.beamto",
        "execute unless entity @e[tag=rpg.beamto] run return 0",
        "scoreboard players operation #pow rpg.tmp = @s rpg.tmp",
        find_caster(),
        "function rpg:kit/beam/soul",
        d("spirit"),
        "execute if entity @e[tag=rpg.caster] as @e[tag=rpg.beamto] run " + hit(),
        "execute at @e[tag=rpg.beamto,limit=1] run particle minecraft:soul ~ ~1 ~ 0.2 0.3 0.2 0.05 6",
        "tag @e[tag=rpg.beamto] remove rpg.beamto", "tag @e[tag=rpg.caster] remove rpg.caster",
        "playsound minecraft:entity.vex.charge player @a ~ ~ ~ 0.4 1.4",
    ])
    fn("mage/spirit_place", [
        "execute if score @e[tag=rpg.me,limit=1] rpg.sidx matches 1 run tp @e[tag=rpg.me,limit=1] ^1.3 ^2.1 ^0.2",
        "execute if score @e[tag=rpg.me,limit=1] rpg.sidx matches 2 run tp @e[tag=rpg.me,limit=1] ^-1.3 ^2.1 ^0.2",
        "execute if score @e[tag=rpg.me,limit=1] rpg.sidx matches 3 run tp @e[tag=rpg.me,limit=1] ^ ^2.7 ^-0.9",
    ])

    # ================= Elementalist
    fn("mage/prism_fire", ["data merge entity @s {Fire:100s}", "particle minecraft:flame ~ ~1 ~ 0.3 0.5 0.3 0.05 20",
                           "playsound minecraft:item.firecharge.use player @a ~ ~ ~ 0.8 1.2"])
    fn("mage/prism_frost", ["effect give @s minecraft:slowness 3 2", "data merge entity @s {TicksFrozen:140}",
                            "particle minecraft:snowflake ~ ~1 ~ 0.3 0.5 0.3 0.05 20", "playsound minecraft:block.glass.break player @a ~ ~ ~ 0.8 1.4"])
    fn("mage/prism_storm", ["effect give @s minecraft:slowness 1 9", f"particle {ELECTRIC} ~ ~1 ~ 0.3 0.5 0.3 0.2 25",
                            "playsound minecraft:entity.lightning_bolt.impact player @a ~ ~ ~ 0.6 1.6"])
    for el, part in (("fire", FIRE), ("frost", "minecraft:snowflake"), ("storm", ELECTRIC)):
        fn(f"mage/pbolt_{el}", bolt(f"pb_{el}", part, f"mage/pb_hit_{el}", 48))
        fn(f"mage/pb_hit_{el}", [hit(), f"function rpg:mage/prism_{el}"])
    fn(f"{sk}/prismatic_bolt", [
        d("prism"), "execute store result score #r rpg.tmp run random value 0..2",
        "execute if score #r rpg.tmp matches 0 run function rpg:mage/pbolt_fire",
        "execute if score #r rpg.tmp matches 1 run function rpg:mage/pbolt_frost",
        "execute if score #r rpg.tmp matches 2 run function rpg:mage/pbolt_storm",
        "playsound minecraft:block.amethyst_block.chime player @a ~ ~ ~ 1 1.2", "return 1",
    ])
    fn(f"{sk}/elemental_storm", [*timer_start("elemental_storm", 41),
                                 "particle minecraft:end_rod ~ ~1 ~ 0.4 0.6 0.4 0.05 20",
                                 "playsound minecraft:block.beacon.activate player @a ~ ~ ~ 1 1.6", "return 1"])
    timer("elemental_storm", 20, [
        "execute if score @s rpg.t_elemental_storm matches 40 run function rpg:mage/ering {el:fire,p:\"minecraft:flame\",t:\"minecraft:magic\"}",
        "execute if score @s rpg.t_elemental_storm matches 20 run function rpg:mage/ering {el:frost,p:\"minecraft:snowflake\",t:\"minecraft:freeze\"}",
        "execute if score @s rpg.t_elemental_storm matches 0 run function rpg:mage/ering {el:storm,p:\"minecraft:electric_spark\",t:\"minecraft:lightning_bolt\"}",
    ])
    fn("mage/ering", [
        f'$function rpg:class/set_damage {{base:{DAMAGE["ering"]},type:"$(t)"}}',
        "$execute as @e[type=#rpg:targets,distance=..5.5] at @s run function rpg:mage/ering_hit {el:$(el)}",
        '$function rpg:fx/ring {p:"$(p)"}',
        "$particle $(p) ~ ~1 ~ 2.5 0.5 2.5 0.05 60",
        "playsound minecraft:entity.evoker.cast_spell player @a ~ ~ ~ 1 1.2",
    ])
    fn("mage/ering_hit", [hit(), "$function rpg:mage/prism_$(el)"])
    fn(f"{sk}/earthen_pillar", [
        'execute unless block ~ ~5 ~ #minecraft:air run return run function rpg:class/msg {text:"No room above you",color:"gray"}',
        'execute unless block ~ ~6 ~ #minecraft:air run return run function rpg:class/msg {text:"No room above you",color:"gray"}',
        *zone_spawn("pillar", 160),
        f"fill ~ ~ ~ ~ ~4 ~ {PILLAR_BLOCK} replace #minecraft:air",
        "tp @s ~ ~5 ~",
        f'particle minecraft:block{{block_state:"{PILLAR_BLOCK}"}} ~ ~2 ~ 0.5 2 0.5 0 80',
        "playsound minecraft:block.mud_bricks.place player @a ~ ~ ~ 1 0.6",
        "playsound minecraft:entity.warden.dig player @a ~ ~ ~ 0.4 1.6", "return 1",
    ])
    zone("pillar", 1000, [], end=[
        f"fill ~ ~ ~ ~ ~4 ~ minecraft:air replace {PILLAR_BLOCK}",
        f'particle minecraft:block{{block_state:"{PILLAR_BLOCK}"}} ~ ~2 ~ 0.5 2 0.5 0 60',
        "playsound minecraft:block.mud_bricks.break player @a ~ ~ ~ 1 0.6",
        "scoreboard players operation #oid rpg.tmp = @s rpg.oid",
        "execute as @a[distance=..10] if score @s rpg.id = #oid rpg.tmp run effect give @s minecraft:slow_falling 3 0 true",
    ])
    fn(f"{sk}/prism_shield", ["function rpg:class/dur {base:10}", *timer_start("prism_shield"),
                              "function rpg:mage/prism_on with storage rpg:tmp",
                              'function rpg:fx/ring {p:"minecraft:end_rod"}',
                              "playsound minecraft:block.amethyst_cluster.place player @a ~ ~ ~ 1 0.8", "return 1"])
    fn("mage/prism_on", ["$effect give @s minecraft:absorption $(d) 1", "$effect give @s minecraft:fire_resistance $(d) 0"])
    timer("prism_shield", 10, ["particle minecraft:end_rod ~ ~1 ~ 0.4 0.6 0.4 0.01 3"])
