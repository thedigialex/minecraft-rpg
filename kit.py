"""Shared machinery for class skills: timed zones, player and monster timers, beams, dashes, arrow impacts,
the "something hit me" hook, and the passive-buff hooks (power, cooldown, refunds, mana, arrow damage, kills).

Conventions: a skill runs as the caster (tagged rpg.caster) with #pow (power %), #rank and #oid unset.
Anything that acts later stores the caster's id in rpg.oid and the power in a score, and finds the caster
again with find_caster() so damage is credited to them.
"""
from classes import BUFF_CODES, CLASSES
from talents import SKILL_CODES, cond

ZONES, TIMERS, MOB_TIMERS, BEAMS, IMPACTS = {}, {}, {}, {}, {}


def find_caster():
    return "execute as @e[type=#rpg:casters] if score @s rpg.id = #oid rpg.tmp run tag @s add rpg.caster"


def every(score, n):
    """Lines that return 0 unless `score` is a multiple of n."""
    if n <= 1:
        return []
    return [f"scoreboard players operation #m rpg.tmp = {score}", f"scoreboard players operation #m rpg.tmp %= #{n} rpg.const",
            "execute unless score #m rpg.tmp matches 0 run return 0"]


def dmg(base, dtype="minecraft:magic"):
    return f'function rpg:class/set_damage {{base:{base},type:"{dtype}"}}'


def hit():
    return "function rpg:class/hit with storage rpg:tmp"


def zone(kind, every_n, body, end=(), vis=()):
    """A marker zone: vis runs every tick; body runs every `every_n` ticks at the marker with the caster tagged
    and #pow restored; end runs (at the marker) when it expires."""
    ZONES[kind] = (every_n, list(body), list(end), list(vis))


def zone_spawn(kind, life=None, owner="@s rpg.id"):
    """Lines (at the spot) that start a zone. life: ticks, or None to use #dur seconds. owner: the score holding
    the caster's id (an arrow's tracking marker passes "@s rpg.oid")."""
    life_line = (f"scoreboard players set @n[type=minecraft:marker,tag=rpg.znew] rpg.life {life}" if life else
                 "scoreboard players operation @n[type=minecraft:marker,tag=rpg.znew] rpg.life = #dur rpg.tmp")
    lines = [f'summon minecraft:marker ~ ~ ~ {{Tags:["rpg.zone","rpg.z_{kind}","rpg.znew"]}}',
             f"scoreboard players operation @n[type=minecraft:marker,tag=rpg.znew] rpg.oid = {owner}",
             "scoreboard players operation @n[type=minecraft:marker,tag=rpg.znew] rpg.tmp = #pow rpg.tmp",
             life_line]
    if not life:
        lines.append("scoreboard players operation @n[type=minecraft:marker,tag=rpg.znew] rpg.life *= #20 rpg.const")
    return lines + ["tag @e[type=minecraft:marker,tag=rpg.znew] remove rpg.znew"]


def timer(name, every_n, body, end=(), start=()):
    """A per-player timer rpg.t_<name> (ticks). body runs every `every_n` ticks as the player, tagged rpg.caster,
    with #pow from rpg.tp_<name>."""
    TIMERS[name] = (every_n, list(body), list(end), list(start))


def timer_start(name, ticks=None):
    """Lines (as the caster) that start a player timer; ticks None = #dur seconds."""
    if ticks:
        set_t = f"scoreboard players set @s rpg.t_{name} {ticks}"
        return [set_t, f"scoreboard players operation @s rpg.tp_{name} = #pow rpg.tmp"]
    return [f"scoreboard players operation @s rpg.t_{name} = #dur rpg.tmp", f"scoreboard players operation @s rpg.t_{name} *= #20 rpg.const",
            f"scoreboard players operation @s rpg.tp_{name} = #pow rpg.tmp"]


def mob_timer(name, every_n, body, end=()):
    """A timer on a monster: rpg.d_<name> ticks, power rpg.dp_<name>, caster id rpg.oid."""
    MOB_TIMERS[name] = (every_n, list(body), list(end))


def mob_timer_start(name, ticks):
    """Lines run as the monster (caster tagged) that start a monster timer."""
    return [f"scoreboard players set @s rpg.d_{name} {ticks}", f"scoreboard players operation @s rpg.dp_{name} = #pow rpg.tmp",
            "scoreboard players operation @s rpg.oid = @e[tag=rpg.caster,limit=1] rpg.id"]


def beam(name, particle):
    """kit/beam/<name>: from the current position toward @e[tag=rpg.beamto] (eyes), drawing particles."""
    BEAMS[name] = particle
    return f"function rpg:kit/beam/{name}"


def impact(tag, body):
    """Effect where a tracked arrow (class/hunter/track {tag:"rpg.a_<tag>"}) lands, run at the landing spot."""
    IMPACTS[tag] = list(body)


def dash_step(fn, name, steps_extra=(), stop=(), flat=True):
    """A stepping dash: moves marker rpg.dash forward 0.5 per step through passable blocks. Returns start lines
    to put in the skill (#steps must already be set); the caster is moved to the marker by dash_end()."""
    fn(name, [
        "execute unless block ~ ~ ~ #rpg:passable run return 0",
        "execute unless block ~ ~1 ~ #rpg:passable run return 0",
        *stop,
        "tp @n[type=minecraft:marker,tag=rpg.dash] ~ ~ ~",
        "scoreboard players add #moved rpg.tmp 1",
        *steps_extra,
        "scoreboard players remove #steps rpg.tmp 1",
        f"execute if score #steps rpg.tmp matches 1.. positioned ^ ^ ^0.5 run function rpg:{name}",
    ])
    rot = "rotated ~ 0 " if flat else ""
    return ['summon minecraft:marker ~ ~ ~ {Tags:["rpg.dash"]}', "scoreboard players set #moved rpg.tmp 0",
            f"execute {rot}positioned ~ ~0.1 ~ positioned ^ ^ ^0.5 run function rpg:{name}"]


def dash_end():
    return ["execute at @n[type=minecraft:marker,tag=rpg.dash] run tp @s ~ ~ ~",
            "kill @e[type=minecraft:marker,tag=rpg.dash]", "tag @e[tag=rpg.hit] remove rpg.hit"]


def fx_hooks():
    """(class, tier, path index, code, hook, amount) for every passive with an fx hook."""
    out = []
    for c in CLASSES.values():
        for code, (t, j) in BUFF_CODES.items():
            for pi, p in enumerate(c["paths"][t], start=1):
                b = p["buffs"][j]
                if b["fx"]:
                    out.append((c, t, pi, code, b["fx"][0], b["fx"][1]))
    return out


def build(h):
    """Runs after every skill module has registered its zones, timers, beams and impacts."""
    fn = h["fn"]
    hooks = fx_hooks()
    objs = ["dtk minecraft.custom:minecraft.damage_taken", "dab minecraft.custom:minecraft.damage_absorbed", "sidx dummy"]
    objs += [f"t_{n} dummy" for n in TIMERS] + [f"tp_{n} dummy" for n in TIMERS]
    objs += [f"d_{n} dummy" for n in MOB_TIMERS] + [f"dp_{n} dummy" for n in MOB_TIMERS]
    fn("kit/load", [f"scoreboard objectives add rpg.{o}" for o in objs] +
       [f"scoreboard players set #{n} rpg.const {n}" for n in (4, 5, 8, 15, 30, 40)])
    fn("kit/uninstall", ["kill @e[type=minecraft:marker,tag=rpg.zone]", "kill @e[type=minecraft:item_display,tag=rpg.spirit]",
                         "execute as @e[type=minecraft:wolf,tag=rpg.pet] run data modify entity @s Owner set value [I;0,0,0,1]",
                         "kill @e[type=minecraft:wolf,tag=rpg.pet]",
                         *[f"scoreboard objectives remove rpg.{o.split()[0]}" for o in objs]])

    # ---- zones
    zt = ["scoreboard players remove @s rpg.life 1"]
    zt += [f"execute if entity @s[tag=rpg.z_{k}] run function rpg:kit/z/{k}" for k in ZONES]
    zt.append("execute if score @s rpg.life matches ..0 run function rpg:kit/zone_end")
    fn("kit/zone", zt)
    fn("kit/zone_end", [f"execute if entity @s[tag=rpg.z_{k}] run function rpg:kit/z/{k}_end" for k, z in ZONES.items() if z[2]]
       + ["kill @s"])
    for k, (n, body, end, vis) in ZONES.items():
        fn(f"kit/z/{k}", [*vis, *every("@s rpg.life", n), "scoreboard players operation #pow rpg.tmp = @s rpg.tmp",
                          "scoreboard players operation #oid rpg.tmp = @s rpg.oid", find_caster(), *body,
                          "tag @e[tag=rpg.caster] remove rpg.caster"])
        if end:
            fn(f"kit/z/{k}_end", end)

    # ---- player timers
    tick = []
    for k, (n, body, end, _) in TIMERS.items():
        tick.append(f"execute if score @s rpg.t_{k} matches 1.. run function rpg:kit/t/{k}")
        lines = [f"scoreboard players remove @s rpg.t_{k} 1"]
        if end:
            lines.append(f"execute if score @s rpg.t_{k} matches 0 run function rpg:kit/t/{k}_end")
            fn(f"kit/t/{k}_end", end)
        if body:
            lines += [*every(f"@s rpg.t_{k}", n), f"scoreboard players operation #pow rpg.tmp = @s rpg.tp_{k}",
                      "tag @s add rpg.caster", *body, "tag @s remove rpg.caster"]
        fn(f"kit/t/{k}", lines)
    tick += ["execute if score @s rpg.dtk matches 1.. run function rpg:kit/hurt",
             "execute if score @s rpg.dab matches 1.. run function rpg:kit/hurt"]
    fn("kit/tick", tick)

    # ---- monster timers (once per tick, world)
    fx = ["execute as @e[type=minecraft:marker,tag=rpg.zone] at @s run function rpg:kit/zone"]
    for k, (n, body, end) in MOB_TIMERS.items():
        fx.append(f"execute as @e[type=#rpg:targets,scores={{rpg.d_{k}=1..}}] at @s run function rpg:kit/d/{k}")
        lines = [f"scoreboard players remove @s rpg.d_{k} 1"]
        if end:
            lines.append(f"execute if score @s rpg.d_{k} matches 0 run function rpg:kit/d/{k}_end")
            fn(f"kit/d/{k}_end", [f"scoreboard players operation #pow rpg.tmp = @s rpg.dp_{k}",
                                  "scoreboard players operation #oid rpg.tmp = @s rpg.oid", find_caster(), *end,
                                  "tag @e[tag=rpg.caster] remove rpg.caster"])
        if body:
            lines += [*every(f"@s rpg.d_{k}", n), f"scoreboard players operation #pow rpg.tmp = @s rpg.dp_{k}",
                      "scoreboard players operation #oid rpg.tmp = @s rpg.oid", find_caster(), *body,
                      "tag @e[tag=rpg.caster] remove rpg.caster"]
        fn(f"kit/d/{k}", lines)
    fx += ["execute as @e[type=minecraft:wolf,tag=rpg.pet] run function rpg:kit/pet_tick",
           "execute as @e[type=minecraft:item_display,tag=rpg.spirit] at @s run function rpg:kit/spirit_tick",
           "execute as @e[type=#minecraft:arrows,tag=rpg.windarrow] run function rpg:kit/wind_arrow"]
    fn("kit/fx_tick", fx)

    # ---- beams
    for k, particle in BEAMS.items():
        fn(f"kit/beam/{k}", ["scoreboard players set #bs rpg.tmp 64",
                             f"execute facing entity @e[tag=rpg.beamto,limit=1] eyes run function rpg:kit/beam/{k}_s"])
        fn(f"kit/beam/{k}_s", [
            f"particle {particle} ~ ~ ~ 0.02 0.02 0.02 0 1",
            "execute positioned ~-0.5 ~-1 ~-0.5 if entity @e[tag=rpg.beamto,dx=0,dy=1,dz=0] run return 0",
            "scoreboard players remove #bs rpg.tmp 1",
            f"execute if score #bs rpg.tmp matches 1.. positioned ^ ^ ^0.5 run function rpg:kit/beam/{k}_s",
        ])

    # ---- arrow impacts (called from class/fx/impact as the tracking marker)
    fn("kit/impact", [f"execute if entity @s[tag=rpg.a_{k}] run function rpg:kit/a/{k}" for k in IMPACTS])
    for k, body in IMPACTS.items():
        fn(f"kit/a/{k}", ["scoreboard players operation #pow rpg.tmp = @s rpg.tmp", "scoreboard players operation #oid rpg.tmp = @s rpg.oid",
                          find_caster(), *body, "tag @e[tag=rpg.caster] remove rpg.caster"])

    # ---- something hit me: frozen / scorched attackers (Frost Armor, Prism Shield)
    fn("kit/hurt", ["scoreboard players set @s rpg.dtk 0", "scoreboard players set @s rpg.dab 0",
                    "tag @s add rpg.caster",
                    "execute if score @s rpg.t_frost_armor matches 1.. on attacker run function rpg:kit/back/frost",
                    "execute if score @s rpg.t_prism_shield matches 1.. on attacker run function rpg:kit/back/prism",
                    "tag @s remove rpg.caster"])
    fn("kit/back/frost", ["effect give @s minecraft:slowness 3 2", "data merge entity @s {TicksFrozen:160}",
                          "damage @s 2 minecraft:freeze by @e[tag=rpg.caster,limit=1]",
                          "particle minecraft:snowflake ~ ~1 ~ 0.3 0.5 0.3 0.02 20"])
    fn("kit/back/prism", ["damage @s 3 minecraft:magic by @e[tag=rpg.caster,limit=1]", "data merge entity @s {Fire:60s}",
                          "particle minecraft:end_rod ~ ~1 ~ 0.3 0.5 0.3 0.05 15"])

    # ---- passive hooks
    def per(hook):
        return [(c, t, pi, code, amt) for c, t, pi, code, k, amt in hooks if k == hook]

    def scaled(score, c, t, pi, code, amt, sign):
        """score *= (100 sign amt*rank) / 100 when the player has that passive."""
        pre = f"execute {cond(c, t, pi)} if score @s rpg.rk{code} matches 1.. run "
        return [pre + f"scoreboard players operation #k rpg.tmp = @s rpg.rk{code}",
                pre + f"scoreboard players set #j rpg.tmp {amt}",
                pre + "scoreboard players operation #k rpg.tmp *= #j rpg.tmp",
                pre + "scoreboard players operation #j rpg.tmp = #k rpg.tmp",
                pre + "scoreboard players set #k rpg.tmp 100",
                pre + f"scoreboard players operation #k rpg.tmp {sign}= #j rpg.tmp",
                pre + f"scoreboard players operation {score} rpg.tmp *= #k rpg.tmp",
                pre + f"scoreboard players operation {score} rpg.tmp /= #100 rpg.const"]
    fn("kit/power_mods", sum((scaled("#pow", *x, "+") for x in per("power")), []))
    fn("kit/cd_mods", sum((scaled("#c", *x, "-") for x in per("cd")), []))
    after = ["execute if score @s rpg.t_overcharge matches 1.. run function rpg:kit/half_back"]
    for c, t, pi, code, amt in per("refund"):
        after.append(f"execute {cond(c, t, pi)} if score @s rpg.rk{code} matches 1.. run function rpg:kit/refund_roll {{code:{code},per:{amt}}}")
    after.append("execute if score @s rpg.mana > @s rpg.mana_max run scoreboard players operation @s rpg.mana = @s rpg.mana_max")
    fn("kit/after_cast", after)
    fn("kit/half_back", ["scoreboard players operation #h rpg.tmp = #cost rpg.tmp", "scoreboard players operation #h rpg.tmp /= #2 rpg.const",
                         "scoreboard players operation @s rpg.mana += #h rpg.tmp"])
    fn("kit/refund_roll", ["$scoreboard players operation #k rpg.tmp = @s rpg.rk$(code)",
                           "$scoreboard players set #j rpg.tmp $(per)", "scoreboard players operation #k rpg.tmp *= #j rpg.tmp",
                           "execute store result score #r rpg.tmp run random value 1..100",
                           "execute if score #r rpg.tmp > #k rpg.tmp run return 0",
                           "scoreboard players operation @s rpg.mana += #cost rpg.tmp",
                           "particle minecraft:flame ~ ~1.2 ~ 0.3 0.4 0.3 0.02 12",
                           'function rpg:fx/text {text:"Free cast!",color:"gold",y:2.1}'])
    ab = ["scoreboard players set #ad rpg.tmp 0"]
    for c, t, pi, code, amt in per("arrow"):
        pre = f"execute {cond(c, t, pi)} run "
        ab += [pre + f"scoreboard players operation #k rpg.tmp = @s rpg.rk{code}", pre + f"scoreboard players set #j rpg.tmp {amt}",
               pre + "scoreboard players operation #k rpg.tmp *= #j rpg.tmp", pre + "scoreboard players operation #ad rpg.tmp += #k rpg.tmp"]
    fn("talent/arrow_bonus", ab)
    rg = []
    for c, t, pi, code, amt in per("regen"):
        pre = f"execute {cond(c, t, pi)} if score @s rpg.rk{code} matches 1.. run "
        rg += [pre + f"scoreboard players operation #k rpg.tmp = @s rpg.rk{code}", pre + "scoreboard players add #k rpg.tmp 1",
               pre + "scoreboard players operation #k rpg.tmp /= #2 rpg.const", pre + "scoreboard players operation #r rpg.tmp += #k rpg.tmp"]
    fn("kit/regen", rg)
    kl = []
    for c, t, pi, code, amt in per("kill_mana"):
        pre = f"execute {cond(c, t, pi)} if score @s rpg.rk{code} matches 1.. run "
        kl += [pre + f"scoreboard players operation #k rpg.tmp = @s rpg.rk{code}", pre + f"scoreboard players set #j rpg.tmp {amt}",
               pre + "scoreboard players operation #k rpg.tmp *= #j rpg.tmp", pre + "scoreboard players operation @s rpg.mana += #k rpg.tmp",
               pre + "particle minecraft:soul ~ ~1 ~ 0.3 0.4 0.3 0.02 6"]
    kl.append("execute if score @s rpg.mana > @s rpg.mana_max run scoreboard players operation @s rpg.mana = @s rpg.mana_max")
    fn("kit/on_kill", kl)
    fn("kit/cd_tick", [f"execute if score @s rpg.cd{k} matches 1.. run scoreboard players remove @s rpg.cd{k} 1"
                       for k in sorted(SKILL_CODES)])
