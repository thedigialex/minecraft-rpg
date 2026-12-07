"""Hunter path skills (Ranger, Trapper, Beastmaster, Marksman, Shadow Stalker, Wild Warden).

kind 1 skills empower the arrow just fired (@e[tag=rpg.shot]); kind 2 skills fire when you start drawing.
Effects that land with the arrow use class/hunter/track {tag:"rpg.a_<name>"} and kit.impact. A monster hit by the
arrow is immune to more damage for half a second, so impact damage on that monster comes from a monster timer.
"""
from classes import BUFF_CODES, buff_where
from kit import (dash_end, dash_step, dmg, hit, impact, mob_timer, mob_timer_start, timer, timer_start, zone, zone_spawn)
from talents import cond

DAMAGE = {"hawk": 60, "venom": 15, "net": 25, "caltrop": 15, "roar": 40, "smoke": 35, "vine": 25, "spore": 10, "rootwalk": 40}
NEAREST = "@e[type=#rpg:targets,distance=..2.5,sort=nearest,limit=1]"
PET_LIFE = 30          # seconds, before rank scaling
HEADSHOT_TICKS, HEADSHOT_PER_TICK = 20, 7   # +50% at launch, then +7% of that per tick in flight (x3.6 max)


def fx_amount(bid):
    c, t, pi, code = buff_where(bid)[0]
    return c["paths"][t][pi - 1]["buffs"][BUFF_CODES[code][1]]["fx"][1]


def d(key, dtype="minecraft:magic"):
    return dmg(DAMAGE[key], dtype)


def track(tag):
    return [f'execute as @e[tag=rpg.shot,limit=1] at @s run function rpg:class/hunter/track {{tag:"rpg.a_{tag}"}}', "return 1"]


def scale_damage(factor):
    """Lines run as an arrow: damage *= factor."""
    return ["execute store result score #a rpg.tmp run data get entity @s damage 100",
            f"execute store result entity @s damage double {0.01 * factor:.4f} run scoreboard players get #a rpg.tmp"]


def build(h):
    fn = h["fn"]
    sk = "class/skill/hunter"

    # ================= Ranger (Explosive Arrow is in classes.py)
    fn(f"{sk}/piercing_shot", ["execute as @e[tag=rpg.shot] run function rpg:hunter/pierce_arrow",
                               "playsound minecraft:item.crossbow.quick_charge_3 player @a ~ ~ ~ 1 1.4", "return 1"])
    fn("hunter/pierce_arrow", ["data modify entity @s PierceLevel set value 5b", *scale_damage(1.5), "tag @s add rpg.trail"])
    fn(f"{sk}/grapple", track("grapple"))
    impact("grapple", [
        "execute unless entity @e[tag=rpg.caster] run return 0",
        "execute at @e[tag=rpg.caster,limit=1] run particle minecraft:cloud ~ ~0.5 ~ 0.3 0.2 0.3 0.02 10",
        "execute if block ~ ~ ~ #rpg:passable if block ~ ~1 ~ #rpg:passable run tp @e[tag=rpg.caster,limit=1] ~ ~ ~",
        "execute unless block ~ ~ ~ #rpg:passable positioned ~ ~1 ~ if block ~ ~ ~ #rpg:passable run tp @e[tag=rpg.caster,limit=1] ~ ~ ~",
        "execute unless block ~ ~1 ~ #rpg:passable positioned ~ ~-1 ~ if block ~ ~ ~ #rpg:passable run tp @e[tag=rpg.caster,limit=1] ~ ~ ~",
        "effect give @e[tag=rpg.caster,limit=1] minecraft:slow_falling 2 0 true",
        'particle minecraft:item{item:"minecraft:lead"} ~ ~0.5 ~ 0.3 0.3 0.3 0.1 12',
        "playsound minecraft:entity.leash_knot.place player @a ~ ~ ~ 1 0.8",
        "playsound minecraft:entity.breeze.wind_burst player @a ~ ~ ~ 0.6 1.6",
    ])
    fn(f"{sk}/wind_arrows", ["function rpg:class/dur {base:10}", *timer_start("wind_arrows"),
                             'function rpg:fx/ring {p:"minecraft:cloud"}',
                             "playsound minecraft:entity.breeze.idle_air player @a ~ ~ ~ 1 1.2", "return 1"])
    timer("wind_arrows", 10, ["particle minecraft:small_gust ~ ~1 ~ 0.3 0.4 0.3 0 1"])
    fn("hunter/wind_arrow_on", [
        "data merge entity @s {NoGravity:1b}", "tag @s add rpg.windarrow", "scoreboard players set @s rpg.life 0",
        *[line for i in range(3) for line in (
            f"execute store result score #m rpg.tmp run data get entity @s Motion[{i}] 1000",
            f"execute store result entity @s Motion[{i}] double 0.0015 run scoreboard players get #m rpg.tmp")],
    ])
    fn("kit/wind_arrow", [
        "execute if data entity @s {inGround:1b} run return run tag @s remove rpg.windarrow",
        "scoreboard players add @s rpg.life 1",
        "execute if score @s rpg.life matches 100.. run kill @s",
    ])

    # ================= Trapper
    fn(f"{sk}/poison_arrow", track("poison"))
    impact("poison", [
        f"execute as {NEAREST} run function rpg:hunter/poisoned",
        "particle minecraft:item_slime ~ ~0.5 ~ 0.3 0.3 0.3 0.05 12",
        "playsound minecraft:entity.slime.squish_small player @a ~ ~ ~ 1 0.8",
    ])
    # venom is a magic damage timer rather than Poison, so it works on undead too
    fn("hunter/poisoned", [*mob_timer_start("venom", 120), "effect give @s minecraft:weakness 6 0",
                           "particle minecraft:entity_effect{color:[0.3,0.6,0.1,1.0]} ~ ~1 ~ 0.3 0.5 0.3 1 15"])
    mob_timer("venom", 20, [d("venom"), "execute if entity @e[tag=rpg.caster] run " + hit(),
                            "particle minecraft:item_slime ~ ~1 ~ 0.2 0.4 0.2 0.02 6"])
    fn(f"{sk}/net_arrow", track("net"))
    impact("net", [
        d("net"),
        "execute if entity @e[tag=rpg.caster] as @e[type=#rpg:targets,distance=..4] run function rpg:hunter/netted",
        'particle minecraft:item{item:"minecraft:cobweb"} ~ ~1 ~ 2 0.6 2 0.05 60',
        "playsound minecraft:block.cobweb.place player @a ~ ~ ~ 1 0.6",
        "playsound minecraft:entity.fishing_bobber.throw player @a ~ ~ ~ 1 0.5",
    ])
    fn("hunter/netted", [hit(), "effect give @s minecraft:slowness 3 9", "effect give @s minecraft:jump_boost 3 128 true",
                         'particle minecraft:item{item:"minecraft:cobweb"} ~ ~1 ~ 0.3 0.4 0.3 0.02 8'])
    fn(f"{sk}/caltrop_dash", ["function rpg:class/dur {base:3}", *timer_start("caltrops"),
                              "function rpg:hunter/caltrop_speed with storage rpg:tmp",
                              "playsound minecraft:entity.breeze.jump player @a ~ ~ ~ 1 1.4", "return 1"])
    fn("hunter/caltrop_speed", ["$effect give @s minecraft:speed $(d) 2 true"])
    timer("caltrops", 6, zone_spawn("caltrop", 100) + ["particle minecraft:crit ~ ~0.2 ~ 0.3 0.05 0.3 0 6"])
    zone("caltrop", 10, [d("caltrop", "minecraft:player_attack"),
                         "execute if entity @e[tag=rpg.caster] as @e[type=#rpg:targets,distance=..1.3] run function rpg:hunter/spiked"],
         vis=["particle minecraft:crit ~ ~0.1 ~ 0.3 0 0.3 0 1"])
    fn("hunter/spiked", [hit(), "effect give @s minecraft:slowness 2 2"])
    fn(f"{sk}/predator_instinct", ["function rpg:class/dur {base:15}", "function rpg:hunter/instinct with storage rpg:tmp",
                                   "playsound minecraft:entity.wolf.howl player @a ~ ~ ~ 0.6 1.2", "return 1"])
    fn("hunter/instinct", ["$effect give @s minecraft:night_vision $(d) 0 true", "$effect give @s minecraft:speed $(d) 0 true",
                           "$effect give @e[type=#rpg:hostiles,distance=..32] minecraft:glowing $(d) 0 true"])

    # ================= Beastmaster
    fn(f"{sk}/hawk_talon", track("hawk"))
    impact("hawk", [f"execute as {NEAREST} run function rpg:hunter/hawk_mark",
                    "playsound minecraft:entity.parrot.fly player @a ~ ~ ~ 1 0.6"])
    fn("hunter/hawk_mark", mob_timer_start("hawk", 12))
    mob_timer("hawk", 2, ['particle minecraft:item{item:"minecraft:feather"} ~ ~2.5 ~ 0.3 0.6 0.3 0.05 4'],
              end=[d("hawk", "minecraft:player_attack"), "execute if entity @e[tag=rpg.caster] run " + hit(),
                   "effect give @s minecraft:blindness 3 0", "effect give @s minecraft:slowness 2 1",
                   'particle minecraft:item{item:"minecraft:feather"} ~ ~1 ~ 0.4 0.5 0.4 0.1 25',
                   "playsound minecraft:entity.phantom.swoop player @a ~ ~ ~ 1 1.4",
                   "playsound minecraft:entity.parrot.hurt player @a ~ ~ ~ 1 0.6"])
    fn(f"{sk}/feral_roar", [
        d("roar", "minecraft:player_attack"),
        "execute as @e[type=#rpg:targets,distance=..6] at @s run function rpg:hunter/roared",
        "scoreboard players operation #oid rpg.tmp = @s rpg.id",
        "execute as @e[type=minecraft:wolf,tag=rpg.pet] if score @s rpg.oid = #oid rpg.tmp run effect give @s minecraft:strength 10 1",
        'function rpg:fx/ring {p:"minecraft:sonic_boom"}',
        "playsound minecraft:entity.wolf.growl player @a ~ ~ ~ 1 0.6",
        "playsound minecraft:entity.ravager.roar player @a ~ ~ ~ 0.6 1.4", "return 1",
    ])
    fn("hunter/roared", [
        hit(), "effect give @s minecraft:weakness 5 0",
        "execute facing entity @e[tag=rpg.caster,limit=1] feet rotated ~ 0 positioned ^ ^ ^-2 if block ~ ~ ~ #rpg:passable if block ~ ~1 ~ #rpg:passable run tp @s ~ ~ ~",
        "particle minecraft:angry_villager ~ ~1.8 ~ 0.2 0.2 0.2 0 2",
    ])
    start = dash_step(fn, "hunter/pounce_step", steps_extra=["particle minecraft:poof ~ ~0.5 ~ 0.1 0.1 0.1 0 1"])
    fn(f"{sk}/pounce", ["scoreboard players set #steps rpg.tmp 16", "function rpg:class/range_scale", *start, *dash_end(),
                        "scoreboard players operation #oid rpg.tmp = @s rpg.id",
                        "execute at @s as @e[type=minecraft:wolf,tag=rpg.pet] if score @s rpg.oid = #oid rpg.tmp run tp @s ~ ~ ~",
                        "execute at @s run particle minecraft:cloud ~ ~0.3 ~ 0.5 0.1 0.5 0.02 15",
                        "playsound minecraft:entity.wolf.ambient player @a ~ ~ ~ 1 1.4",
                        "playsound minecraft:entity.breeze.jump player @a ~ ~ ~ 1 0.9", "return 1"])
    ph, pd = buff_where("pack_health")[0], buff_where("pack_fury")[0]
    fn(f"{sk}/call_pack", [
        f"function rpg:class/dur {{base:{PET_LIFE}}}",
        "scoreboard players operation #oid rpg.tmp = @s rpg.id",
        "execute as @e[type=minecraft:wolf,tag=rpg.pet] if score @s rpg.oid = #oid rpg.tmp run kill @s",
        "scoreboard players set #k rpg.tmp 0", "scoreboard players set #j rpg.tmp 0",
        f"execute {cond(*ph[:3])} run scoreboard players operation #k rpg.tmp = @s rpg.rk{ph[3]}",
        f"execute {cond(*pd[:3])} run scoreboard players operation #j rpg.tmp = @s rpg.rk{pd[3]}",
        f"scoreboard players set #h rpg.tmp {fx_amount('pack_health')}", "scoreboard players operation #k rpg.tmp *= #h rpg.tmp",
        f"scoreboard players set #h rpg.tmp {fx_amount('pack_fury')}", "scoreboard players operation #j rpg.tmp *= #h rpg.tmp",
        "execute store result storage rpg:tmp pet.hp int 1 run scoreboard players get #k rpg.tmp",
        "execute store result storage rpg:tmp pet.dmg int 1 run scoreboard players get #j rpg.tmp",
        "function rpg:hunter/wolf", "function rpg:hunter/wolf",
        "execute if score #rank rpg.tmp matches 4.. run function rpg:hunter/wolf",
        "particle minecraft:poof ~ ~0.5 ~ 1 0.3 1 0.02 30",
        "playsound minecraft:entity.wolf.howl player @a ~ ~ ~ 1 1", "return 1",
    ])
    fn("hunter/wolf", [
        'summon minecraft:wolf ~ ~ ~ {Tags:["rpg.pet","rpg.pnew"],CollarColor:5b,PersistenceRequired:1b}',
        "data modify entity @n[type=minecraft:wolf,tag=rpg.pnew] Owner set from entity @s UUID",
        "scoreboard players operation @n[type=minecraft:wolf,tag=rpg.pnew] rpg.oid = @s rpg.id",
        "scoreboard players operation @n[type=minecraft:wolf,tag=rpg.pnew] rpg.life = #dur rpg.tmp",
        "scoreboard players operation @n[type=minecraft:wolf,tag=rpg.pnew] rpg.life *= #20 rpg.const",
        "execute as @n[type=minecraft:wolf,tag=rpg.pnew] run function rpg:hunter/wolf_attr with storage rpg:tmp pet",
        "tag @e[type=minecraft:wolf,tag=rpg.pnew] remove rpg.pnew",
    ])
    fn("hunter/wolf_attr", ["$attribute @s minecraft:max_health modifier add rpg:pack $(hp) add_value",
                            "$attribute @s minecraft:attack_damage modifier add rpg:pack $(dmg) add_value",
                            "effect give @s minecraft:instant_health 1 10 true"])
    fn("kit/pet_tick", [
        "scoreboard players remove @s rpg.life 1",
        "execute if score @s rpg.life matches ..0 at @s run particle minecraft:poof ~ ~0.5 ~ 0.3 0.3 0.3 0.02 15",
        # a stranger's UUID first, so the owner isn't sent a "Wolf died" message
        "execute if score @s rpg.life matches ..0 run data modify entity @s Owner set value [I;0,0,0,1]",
        "execute if score @s rpg.life matches ..0 at @s run tp @s ~ -1000 ~",
        "execute if score @s rpg.life matches ..0 run kill @s",
    ])

    # ================= Marksman (Rain of Arrows is in classes.py)
    fn(f"{sk}/headshot", ["execute as @e[tag=rpg.shot,limit=1] run function rpg:hunter/headshot_arrow",
                          "playsound minecraft:item.crossbow.shoot player @a ~ ~ ~ 1 0.5", "return 1"])
    fn("hunter/headshot_arrow", [*scale_damage(1.5), "execute store result score @s rpg.tmp run data get entity @s damage 100",
                                 f"scoreboard players set @s rpg.fxt {HEADSHOT_TICKS}", "tag @s add rpg.growing", "tag @s add rpg.trail"])
    fn("hunter/grow", [  # as a headshot arrow in flight: damage += launch damage * 7%
        "execute if data entity @s {inGround:1b} run return run tag @s remove rpg.growing",
        "scoreboard players remove @s rpg.fxt 1",
        "execute if score @s rpg.fxt matches ..0 run return run tag @s remove rpg.growing",
        "execute store result score #a rpg.tmp run data get entity @s damage 100",
        "scoreboard players operation #g rpg.tmp = @s rpg.tmp",
        f"scoreboard players set #k rpg.tmp {HEADSHOT_PER_TICK}", "scoreboard players operation #g rpg.tmp *= #k rpg.tmp",
        "scoreboard players operation #g rpg.tmp /= #100 rpg.const",
        "scoreboard players operation #a rpg.tmp += #g rpg.tmp",
        "execute store result entity @s damage double 0.01 run scoreboard players get #a rpg.tmp",
        "particle minecraft:enchanted_hit ~ ~ ~ 0 0 0 0 1",
    ])
    fn(f"{sk}/eagle_leap", ["function rpg:class/dur {base:6}", "effect give @s minecraft:levitation 1 9 true",
                            "function rpg:hunter/glide with storage rpg:tmp",
                            "particle minecraft:cloud ~ ~0.3 ~ 0.6 0.1 0.6 0.05 25",
                            "playsound minecraft:entity.phantom.flap player @a ~ ~ ~ 1 0.8",
                            "playsound minecraft:entity.breeze.jump player @a ~ ~ ~ 1 0.7", "return 1"])
    fn("hunter/glide", ["$effect give @s minecraft:slow_falling $(d) 0 true"])
    fn(f"{sk}/deadeye", ["function rpg:class/dur {base:8}", *timer_start("deadeye"),
                         'function rpg:fx/ring {p:"minecraft:enchanted_hit"}',
                         "playsound minecraft:item.spyglass.use player @a ~ ~ ~ 1 0.6", "return 1"])
    timer("deadeye", 10, ["particle minecraft:enchanted_hit ~ ~1.6 ~ 0.3 0.2 0.3 0 2"])
    fn("hunter/deadeye_arrow", ["data modify entity @s PierceLevel set value 3b", "data modify entity @s crit set value 1b",
                                *scale_damage(1.5), "tag @s add rpg.trail"])

    # ================= Shadow Stalker
    fn(f"{sk}/assassinate", [
        'execute if entity @s[nbt={active_effects:[{id:"minecraft:invisibility"}]}] as @e[tag=rpg.shot] run function rpg:hunter/assassin_arrow {f:3}',
        'execute unless entity @s[nbt={active_effects:[{id:"minecraft:invisibility"}]}] as @e[tag=rpg.shot] run function rpg:hunter/assassin_arrow {f:2}',
        "playsound minecraft:entity.arrow.shoot player @a ~ ~ ~ 1 0.5", "return 1",
    ])
    fn("hunter/assassin_arrow", ["execute store result score #a rpg.tmp run data get entity @s damage 100",
                                 "$execute store result entity @s damage double 0.0$(f) run scoreboard players get #a rpg.tmp",
                                 "data modify entity @s crit set value 1b", "tag @s add rpg.trail"])
    fn(f"{sk}/smoke_bomb", [
        d("smoke", "minecraft:player_attack"),
        "execute as @e[type=#rpg:targets,distance=..5] run function rpg:hunter/smoked",
        "effect give @s minecraft:invisibility 3 0 true",
        "particle minecraft:campfire_cosy_smoke ~ ~0.5 ~ 2 0.5 2 0.02 60",
        "particle minecraft:large_smoke ~ ~1 ~ 2 1 2 0.05 80",
        "playsound minecraft:entity.generic.extinguish_fire player @a ~ ~ ~ 1 0.6",
        "playsound minecraft:entity.firework_rocket.blast player @a ~ ~ ~ 0.6 0.5", "return 1",
    ])
    fn("hunter/smoked", [hit(), "effect give @s minecraft:blindness 4 0", "effect give @s minecraft:slowness 4 1"])
    fn(f"{sk}/shadow_step", [
        "function rpg:class/find_target {range:40}",
        'execute unless entity @e[tag=rpg.target] run return run function rpg:class/msg {text:"No monster in sight",color:"gray"}',
        "execute as @e[tag=rpg.target] at @s rotated ~ 0 positioned ^ ^ ^-1.5 if block ~ ~ ~ #rpg:passable if block ~ ~1 ~ #rpg:passable run tag @s add rpg.ok",
        'execute unless entity @e[tag=rpg.ok] run tag @e[tag=rpg.target] remove rpg.target',
        'execute unless entity @e[tag=rpg.ok] run return run function rpg:class/msg {text:"No room behind it",color:"gray"}',
        "particle minecraft:squid_ink ~ ~1 ~ 0.3 0.6 0.3 0.05 20",
        "execute as @e[tag=rpg.ok] at @s rotated ~ 0 positioned ^ ^ ^-1.5 run tp @e[tag=rpg.caster,limit=1] ~ ~ ~ facing entity @s eyes",
        "tag @e[tag=rpg.ok] remove rpg.ok", "tag @e[tag=rpg.target] remove rpg.target",
        "execute at @s run particle minecraft:squid_ink ~ ~1 ~ 0.3 0.6 0.3 0.05 20",
        "execute at @s run playsound minecraft:entity.enderman.teleport player @a ~ ~ ~ 0.7 1.6", "return 1",
    ])
    fn(f"{sk}/vanish", ["function rpg:class/dur {base:6}", "function rpg:hunter/vanish_on with storage rpg:tmp",
                        "particle minecraft:large_smoke ~ ~1 ~ 0.4 0.8 0.4 0.03 40",
                        "playsound minecraft:entity.illusioner.mirror_move player @a ~ ~ ~ 1 1", "return 1"])
    fn("hunter/vanish_on", ["$effect give @s minecraft:invisibility $(d) 0 true", "$effect give @s minecraft:speed $(d) 1 true"])

    # ================= Wild Warden
    fn(f"{sk}/vine_grasp", track("vine"))
    impact("vine", [f"execute as {NEAREST} run function rpg:hunter/vined",
                    "playsound minecraft:block.vine.place player @a ~ ~ ~ 1 0.6"])
    fn("hunter/vined", [*mob_timer_start("vine", 50), "effect give @s minecraft:slowness 3 9",
                        'particle minecraft:item{item:"minecraft:vine"} ~ ~0.5 ~ 0.3 0.5 0.3 0.05 20'])
    mob_timer("vine", 20, [d("vine"), "execute if entity @e[tag=rpg.caster] run " + hit(), "effect give @s minecraft:slowness 2 9",
                           'particle minecraft:item{item:"minecraft:vine"} ~ ~0.5 ~ 0.3 0.5 0.3 0.05 12',
                           "playsound minecraft:block.vine.step player @a ~ ~ ~ 1 0.6"])
    fn(f"{sk}/spore_arrow", track("spore"))
    impact("spore", [*zone_spawn("spores", 100, owner="@s rpg.oid"),
                     "playsound minecraft:block.spore_blossom.break player @a ~ ~ ~ 1 0.6"])
    zone("spores", 20, [d("spore"), "execute if entity @e[tag=rpg.caster] as @e[type=#rpg:targets,distance=..3.5] run function rpg:hunter/spored"],
         vis=["particle minecraft:spore_blossom_air ~ ~1 ~ 2 0.8 2 0 3", "particle minecraft:crimson_spore ~ ~0.6 ~ 2 0.5 2 0 4"])
    fn("hunter/spored", [hit(), "effect give @s minecraft:poison 2 0", "effect give @s minecraft:nausea 4 0"])
    fn(f"{sk}/rootwalk", [
        'summon minecraft:marker ~ ~ ~ {Tags:["rpg.dash"]}',
        "scoreboard players set #moved rpg.tmp 0", "scoreboard players set #steps rpg.tmp 32",
        "function rpg:class/range_scale",
        "execute positioned ~ ~0.1 ~ positioned ^ ^ ^0.5 run function rpg:class/skill/mage/blink_step",
        "execute if score #moved rpg.tmp matches ..1 run kill @e[type=minecraft:marker,tag=rpg.dash]",
        'execute if score #moved rpg.tmp matches ..1 run return run function rpg:class/msg {text:"Nowhere to go",color:"gray"}',
        'particle minecraft:block{block_state:"minecraft:rooted_dirt"} ~ ~0.3 ~ 0.4 0.2 0.4 0 40',
        "execute at @n[type=minecraft:marker,tag=rpg.dash] run tp @s ~ ~ ~",
        "kill @e[type=minecraft:marker,tag=rpg.dash]",
        d("rootwalk", "minecraft:player_attack"),
        "execute at @s as @e[type=#rpg:targets,distance=..3] run function rpg:hunter/tossed",
        'execute at @s run particle minecraft:block{block_state:"minecraft:rooted_dirt"} ~ ~0.3 ~ 1.2 0.3 1.2 0 60',
        "execute at @s run playsound minecraft:block.rooted_dirt.break player @a ~ ~ ~ 1 0.6",
        "execute at @s run playsound minecraft:entity.warden.dig player @a ~ ~ ~ 0.4 1.4", "return 1",
    ])
    fn("hunter/tossed", [hit(), "effect give @s minecraft:levitation 1 4"])
    fn(f"{sk}/natures_blessing", ["function rpg:class/dur {base:10}",
                                  "execute as @a[distance=..6] run function rpg:hunter/blessed with storage rpg:tmp",
                                  'function rpg:fx/ring {p:"minecraft:happy_villager"}',
                                  "particle minecraft:cherry_leaves ~ ~2 ~ 2 1 2 0 40",
                                  "playsound minecraft:block.azalea.place player @a ~ ~ ~ 1 0.8", "return 1"])
    fn("hunter/blessed", ["$effect give @s minecraft:regeneration $(d) 1", "$effect give @s minecraft:resistance $(d) 0",
                          "particle minecraft:happy_villager ~ ~1 ~ 0.3 0.5 0.3 0 8"])

    # ---- shot modifiers (as the player, before the empowered skill): Wind Arrows, Deadeye; headshot growth
    fn("kit/shot_mods", [
        "execute if score @s rpg.t_wind_arrows matches 1.. as @e[tag=rpg.shot] run function rpg:hunter/wind_arrow_on",
        "execute if score @s rpg.t_deadeye matches 1.. as @e[tag=rpg.shot] run function rpg:hunter/deadeye_arrow",
    ])
    fn("hunter/fx_tick", ["execute as @e[type=#minecraft:arrows,tag=rpg.growing] at @s run function rpg:hunter/grow"])
