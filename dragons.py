"""Dragon lairs: three wyrms, weaker than the Ender Dragon, each sleeping on a gold hoard in a domed cave.

Fire (red) in badlands and stony mountains, Blight (green) in jungles and swamps, Frost (white) in snowy peaks.
A wyrm wakes when someone walks into its cave (great.py's boss spot and boss bar), rises off its hoard and circles
the chamber, swoops at whoever is nearest, breathes, and lands now and then to bite and tail-swipe. The hoard
chest always holds its egg, which hatches a dragon mount of the same colour (nursery.py, mounts.py).

The boss is an invisible NoAI ravager moved by teleport (scores: rpg.dst state, rpg.dtm ticks in it, rpg.dang
orbit angle, rpg.dcy which move is next, rpg.datk ticks to the next ground attack, rpg.dhx/dhy/dhz its hoard
and rpg.dsx/dsy/dsz a swoop's target, all x10). Item displays draw it, tied to it by rpg.oid = its rpg.bsn.
"""
import great
import mounts
from structures import item, table, pool, TOME

VARIANTS = {
    "red": {"name": "Vharzul the Ember Wyrm", "color": "red", "bar": "red", "breath": "fire",
            "awake": "rises from its burning hoard", "rage": "Vharzul's scales blaze white-hot!",
            "biomes": ["badlands", "eroded_badlands", "wooded_badlands", "stony_peaks", "windswept_hills",
                       "windswept_gravelly_hills"]},
    "green": {"name": "Sythrax the Blight Wyrm", "color": "dark_green", "bar": "green", "breath": "poison",
              "awake": "uncoils from its rotting hoard", "rage": "Sythrax spits venom in a frenzy!",
              "biomes": ["jungle", "bamboo_jungle", "sparse_jungle", "swamp", "mangrove_swamp"]},
    "white": {"name": "Ysolde the Frost Wyrm", "color": "aqua", "bar": "white", "breath": "frost",
              "awake": "shakes the ice from its wings", "rage": "Ysolde's breath freezes the air itself!",
              "biomes": ["snowy_slopes", "frozen_peaks", "jagged_peaks", "ice_spikes", "snowy_plains", "grove"]},
}
LEVEL, HP = 60, 210             # about 700 health at level 60
BOSS_SCALE = 3.2                # display scale of the boss's parts
BODY_UP = 1.8                   # body centre above the ravager's feet: its claws touch the floor when it lands
HEAD = (3.5, 3.8)               # mouth: up from the feet, forward (blocks)
CIRCLE_R, CIRCLE_H = 9, 8       # orbit around the hoard: radius, height above it
SPEED = (0.55, 0.75)            # blocks per tick while circling, normal / enraged
TURN = (3, 4)                   # orbit degrees per tick
SWOOP_SPEED = (0.9, 1.1)
CIRCLE_T = (140, 100)           # ticks circling before the next swoop or landing
GROUND_T = (170, 130)           # ticks on the ground
ATTACK_T = (30, 22)             # ticks between bites / tail swipes on the ground
LEASH = 26                      # players this close to the hoard keep it fighting
SWOOP_HIT, BITE, TAIL = 10, 12, 8
BREATH_STEPS = 24               # 0.8 blocks each
MOUNT_BREATH_CD, MOUNT_BREATH_DMG = 50, 16.0
OBJS = ["rpg.dst", "rpg.dtm", "rpg.dang", "rpg.dcy", "rpg.datk", "rpg.dbcd",
        "rpg.dhx", "rpg.dhy", "rpg.dhz", "rpg.dsx", "rpg.dsy", "rpg.dsz"]
FX = {  # breath particles per step
    "red": ["particle minecraft:flame ~ ~ ~ 0.35 0.35 0.35 0.03 6", "particle minecraft:large_smoke ~ ~ ~ 0.3 0.3 0.3 0.01 1"],
    "green": ["particle minecraft:dust{color:[0.45,0.8,0.2],scale:2.2} ~ ~ ~ 0.4 0.4 0.4 0 6",
              "particle minecraft:spore_blossom_air ~ ~ ~ 0.3 0.3 0.3 0 2"],
    "white": ["particle minecraft:snowflake ~ ~ ~ 0.35 0.35 0.35 0.03 6",
              "particle minecraft:dust{color:[0.8,0.95,1.0],scale:2.2} ~ ~ ~ 0.4 0.4 0.4 0 3"],
}
PLAYER_HIT = {  # a breath that reaches a player; the wyrm is tagged rpg.wme
    "red": ["damage @s 10 minecraft:dragon_breath by @n[tag=rpg.wme]"],
    "green": ["damage @s 6 minecraft:dragon_breath by @n[tag=rpg.wme]", "effect give @s minecraft:poison 6 1",
              'summon minecraft:area_effect_cloud ~ ~ ~ {Radius:2.5f,RadiusPerTick:-0.01f,Duration:120,'
              'potion_contents:{custom_color:4031026,custom_effects:[{id:"minecraft:poison",amplifier:0b,duration:60}]}}'],
    "white": ["damage @s 6 minecraft:dragon_breath by @n[tag=rpg.wme]", "effect give @s minecraft:slowness 4 2",
              "effect give @s minecraft:freezing 6 0"],
}
MOB_HIT = {  # your dragon's breath on a mob (after class/hit_once)
    "red": ["data merge entity @s {Fire:100s}"],
    "green": ["effect give @s minecraft:poison 5 1"],
    "white": ["effect give @s minecraft:slowness 4 2", "effect give @s minecraft:freezing 5 0"],
}


def bid(v):
    return f"dragon_{v}"


# ---------------------------------------------------------------- the lair (41 x 41, dome over a sunken floor)

LAIR_W, C, FLOOR = 41, 20, 5    # template y FLOOR is the ground level
OUT_R, OUT_H, IN_R, IN_H = 20.5, 22, 17, 18.5
MATS = {
    "red": {"rock": ("stone", "stone", "andesite", "blackstone", "basalt[axis=y]", "terracotta", "red_terracotta"),
            "floor": ("blackstone", "blackstone", "basalt[axis=y]", "coarse_dirt", "magma_block"),
            "pillar": "basalt[axis=y]", "light": "magma_block"},
    "green": {"rock": ("stone", "mossy_cobblestone", "cobblestone", "moss_block", "tuff", "mossy_stone_bricks"),
              "floor": ("mud", "moss_block", "mossy_cobblestone", "rooted_dirt", "moss_block"),
              "pillar": "mossy_cobblestone", "light": "verdant_froglight"},
    "white": {"rock": ("packed_ice", "snow_block", "stone", "packed_ice", "calcite"),
              "floor": ("packed_ice", "snow_block", "snow_block", "blue_ice"),
              "pillar": "packed_ice", "light": "sea_lantern"},
}


def lair(t, v):
    m = MATS[v]
    rock, floor = t.pick(*m["rock"]), t.pick(*m["floor"])
    for x in range(LAIR_W):
        for z in range(LAIR_W):
            rr = (x - C) ** 2 + (z - C) ** 2
            if rr > OUT_R ** 2:
                continue
            bump = t.r.uniform(-1.6, 0.6)   # a craggy outside
            for y in range(FLOOR):
                t.set(x, y, z, rock())
            t.set(x, FLOOR, z, floor() if rr < IN_R ** 2 else rock())
            for y in range(FLOOR + 1, FLOOR + OUT_H + 2):
                dy = y - FLOOR
                if rr / IN_R ** 2 + dy * dy / IN_H ** 2 <= 1:
                    t.set(x, y, z, "air")
                elif rr / (OUT_R + bump) ** 2 + dy * dy / (OUT_H + bump) ** 2 <= 1:
                    t.set(x, y, z, rock())

    # the way in, from the south
    for z in range(C + 13, LAIR_W):
        for x in range(C - 2, C + 3):
            t.set(x, FLOOR, z, floor())
            for y in range(FLOOR + 1, FLOOR + (6 if abs(x - C) <= 1 else 5)):
                t.set(x, y, z, "air")
    for z in (C + 16, LAIR_W - 2):
        for y in range(FLOOR + 1, FLOOR + 5):
            t.set(C - 3, y, z, m["pillar"])
            t.set(C + 3, y, z, m["pillar"])

    # the hoard: a heap of gold against the north wall, smaller heaps beside it
    def heap(cx, cz, r, top):
        for x in range(cx - r, cx + r + 1):
            for z in range(cz - r, cz + r + 1):
                d = ((x - cx) ** 2 + (z - cz) ** 2) ** 0.5
                h = round(top - d * top / (r + 0.5))
                for y in range(FLOOR + 1, FLOOR + 1 + max(0, h)):
                    t.set(x, y, z, t.r.choice(("gold_block", "raw_gold_block", "raw_gold_block", "gold_block", "raw_iron_block")))
                if h <= 0 and d <= r + 0.5 and t.r.random() < 0.5:
                    t.set(x, FLOOR + 1, z, "light_weighted_pressure_plate")   # coins
    heap(C, C - 10, 5, 4)
    heap(C - 9, C - 6, 3, 2)
    heap(C + 9, C - 6, 3, 2)
    t.chest(C, FLOOR + 5, C - 10, f"dragon_hoard_{v}", facing="south")
    t.chest(C - 9, FLOOR + 3, C - 6, "dragon_treasure", facing="east")
    t.chest(C + 9, FLOOR + 3, C - 6, "dragon_treasure", facing="west")

    # bones of whoever came before, pillars, light
    for _ in range(14):
        x, z = C + t.r.randint(-13, 13), C + t.r.randint(-4, 13)
        if (x - C) ** 2 + (z - C) ** 2 < 14 ** 2 and t.blocks.get((x, FLOOR + 1, z), ("air",))[0] == "air":
            t.set(x, FLOOR + 1, z, t.r.choice(("bone_block[axis=x]", "bone_block[axis=z]", "skeleton_skull[rotation=3]",
                                               "bone_block[axis=y]")))
    for a, b in ((-12, -2), (12, -2), (-10, 8), (10, 8)):
        x, z = C + a, C + b
        top = FLOOR + 3 + t.r.randint(0, 3)
        for y in range(FLOOR + 1, top + 1):
            t.set(x, y, z, m["pillar"])
        ceil = next(y for y in range(top + 1, FLOOR + OUT_H + 2) if t.blocks[(x, y, z)][0] != "air")
        for y in range(ceil - 2 - t.r.randint(0, 3), ceil):   # a spike hanging over the pillar
            t.set(x, y, z, m["pillar"])
    lights = [(C + dx, FLOOR + 1 + h, C + dz) for dx, dz, h in
              ((-16, 0, 2), (16, 0, 2), (0, -16, 6), (-11, -11, 4), (11, -11, 4), (-11, 11, 3), (11, 11, 3), (0, 0, 17))]
    for x, y, z in lights:
        for dy in range(-1, 2):  # into the shell, whatever its exact surface
            if t.blocks.get((x, y + dy, z), ("air",))[0] != "air":
                t.set(x, y + dy, z, m["light"])
    if v == "red":
        for x0, z0 in ((C - 13, C + 3), (C + 12, C + 3)):
            t.fill(x0, FLOOR, z0, x0 + 1, FLOOR, z0 + 2, "lava[level=0]")
    elif v == "green":
        for x0, z0 in ((C - 13, C + 3), (C + 11, C + 3)):
            t.fill(x0, FLOOR, z0, x0 + 2, FLOOR, z0 + 2, "water[level=0]")
            t.set(x0 + 1, FLOOR + 1, z0 + 1, "lily_pad")
    great.boss_spot(t, C, FLOOR + 1, C, bid(v))


def builder(v):
    return lambda t: lair(t, v)


# ---------------------------------------------------------------- loot

BOOK = great.BOOK


def hoard(v):
    return [pool([table(f"mount_egg_dragon_{v}")]),
            great.some(item("gold_ingot", 6, 16), item("gold_block", 1, 3, w=4), item("raw_gold", 4, 10), item("diamond", 1, 3, w=4),
                       item("emerald", 3, 8), item("golden_apple", 1, 2, w=3), item("enchanted_golden_apple", w=1), lo=5, hi=8),
            pool([BOOK], rolls=2, chance=0.7), pool([table("tome")], chance=0.3)]


TREASURE = [great.some(item("gold_nugget", 6, 18), item("gold_ingot", 2, 6), item("golden_carrot", 2, 6), item("golden_horse_armor", w=3),
                       item("clock", w=3), item("emerald", 2, 5), item("bone", 2, 6), lo=3, hi=6), TOME]
SCALE_MAIL = {"red": ("Emberscale Mail", "red", ["Still warm, and it always will be."], {"fire_protection": 4}),
              "green": ("Blightscale Mail", "dark_green", ["Green scales that weep a little."], {"thorns": 3}),
              "white": ("Frostscale Mail", "aqua", ["Cold as the wyrm that wore it."], {"projectile_protection": 4})}
FANG = {"red": ("diamond_sword", "Emberfang", "red", ["A tooth the size of a blade."], {"sharpness": 5, "fire_aspect": 2}),
        "green": ("bow", "Blightstring", "dark_green", ["Strung with wyrm sinew."], {"power": 5, "punch": 1}),
        "white": ("diamond_axe", "Rimefang", "aqua", ["Frost creeps along the edge."], {"sharpness": 5, "efficiency": 4})}


def boss_loot(v):
    name, color, lore, extra = SCALE_MAIL[v]
    base, fname, fcolor, flore, fench = FANG[v]
    return [pool([great.relic("diamond_chestplate", name, color, lore, great.ench(protection=4, unbreaking=3, **extra))]),
            pool([great.relic(base, fname, fcolor, flore, great.ench(unbreaking=3, **fench))], chance=0.5),
            great.some(item("gold_block", 2, 5), item("diamond", 2, 5), item("experience_bottle", 6, 12), lo=2, hi=3),
            pool(great.SEALS, chance=0.3), pool([table(f"mount_egg_dragon_{v}")], chance=0.25)]


# ---------------------------------------------------------------- registration (before structures/great build)

def register(s):
    for v, d in VARIANTS.items():
        s.STRUCTURES[f"dragon_lair_{v}"] = (builder(v), 2, "lairs", f"lair_{v}", -(FLOOR + 1), "beard_box")
        s.BIOMES[f"lair_{v}"] = d["biomes"]
        s.LOOT[f"dragon_hoard_{v}"] = hoard(v)
        great.BOSSES[bid(v)] = {
            "name": d["name"], "color": d["color"], "bar": d["bar"], "mob": "ravager", "hp": HP, "armor": 10, "scale": 1.5,
            "wake": 18, "cd": 6, "cd2": 4, "gear": {}, "awake": d["awake"], "rage": d["rage"],
            "add": "", "adds": 0, "phase": [], "phase_adds": 0,
            "ability": [f"function rpg:dragon/breath_{v}"],
            "tags": ["rpg.wyrm", "rpg.wnew"], "glow": False,
            "nbt": 'NoAI:1b,Silent:1b,active_effects:[{id:"minecraft:invisibility",duration:-1,amplifier:0b,show_particles:0b},'
                   '{id:"minecraft:fire_resistance",duration:-1,amplifier:0b,show_particles:0b}],',
            "on_spawn": ["execute as @e[tag=rpg.wnew] at @s run function rpg:dragon/init"],
            "tick": f"rpg:dragon/t_{v}",
        }
        great.BOSS_LEVEL[bid(v)] = LEVEL
        great.BOSS_LOOT[bid(v)] = boss_loot(v)
    s.LOOT["dragon_treasure"] = TREASURE
    s.GROUPS["lairs"] = (44, 18, 70114571)  # about one lair every ~700 blocks where its biome is


# ---------------------------------------------------------------- resource pack: the boss's saddle-less body

def write_resourcepack(rp):
    import json
    import os
    for v in mounts.DRAGONS:
        name = f"dragon_{v}_body"
        for rel, obj in ((f"models/item/{name}.json", mounts.model_json(mounts.dragon(v, saddle=False)["body"], "rpg:item/mount_palette")),
                         (f"items/{name}.json", {"model": {"type": "minecraft:model", "model": f"rpg:item/{name}"}})):
            out = os.path.join(rp, "assets", "rpg", rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "w", encoding="utf-8", newline="\n") as f:
                json.dump(obj, f, indent=1)


# ---------------------------------------------------------------- data pack

def build(h):
    fn = h["fn"]
    hx, hy, hz = (c * BOSS_SCALE / 16 for c in mounts.HINGE_PX)
    def players(r, extra=""):
        return f"@a[distance=..{r},gamemode=!spectator,gamemode=!creative{extra}]"
    me = "@n[tag=rpg.wme]"

    def tf(angle=0.0, s=BOSS_SCALE):
        import math
        half = math.radians(angle) / 2
        return (f"{{left_rotation:[0f,0f,{math.sin(half):.4f}f,{math.cos(half):.4f}f],right_rotation:[0f,0f,0f,1f],"
                f"translation:[0f,0f,0f],scale:[{s}f,{s}f,{s}f]}}")

    fn("dragon/load", [f"scoreboard objectives add {o} dummy" for o in OBJS])
    fn("dragon/uninstall", ["kill @e[type=minecraft:item_display,tag=rpg.wpart]", *[f"scoreboard objectives remove {o}" for o in OBJS]])
    fn("dragon/tick", [
        "scoreboard players remove @a[scores={rpg.dbcd=1..}] rpg.dbcd 1",
        "execute unless entity @e[type=minecraft:item_display,tag=rpg.wpart,limit=1] run return 0",
        "scoreboard players add #dflap rpg.tmp 1",
        "execute if score #dflap rpg.tmp matches 8.. run function rpg:dragon/flap",
        # parts whose wyrm died (or went out of reach) crumble
        "scoreboard players add @e[type=minecraft:item_display,tag=rpg.wpart] rpg.life 1",
        "execute as @e[type=minecraft:item_display,tag=rpg.wbody,scores={rpg.life=4..}] at @s run function rpg:dragon/fall",
        "kill @e[type=minecraft:item_display,tag=rpg.wpart,scores={rpg.life=4..}]",
    ])
    fn("dragon/flap", [
        "scoreboard players set #dflap rpg.tmp 0",
        "scoreboard players add #dfdir rpg.tmp 1",
        "execute if score #dfdir rpg.tmp matches 2.. run scoreboard players set #dfdir rpg.tmp 0",
        *[f"execute if score #dfdir rpg.tmp matches {d} as @e[type=minecraft:item_display,tag=rpg.wwing_{side}] run data merge entity @s "
          f"{{start_interpolation:0,transformation:{tf(a if side == 'r' else -a)}}}"
          for d, a in ((0, 32), (1, -22)) for side in ("r", "l")],
    ])
    fn("dragon/fall", [
        "particle minecraft:explosion_emitter ~ ~1 ~ 0 0 0 0 1",
        "particle minecraft:large_smoke ~ ~1 ~ 2 1.5 2 0.05 60",
        "playsound minecraft:entity.ender_dragon.growl hostile @a[distance=..64] ~ ~ ~ 2 0.6",
    ])

    # ---- waking: remember the hoard, rise off it
    fn("dragon/init", [
        "tag @s remove rpg.wnew",
        *[f"execute store result score @s rpg.dh{a} run data get entity @s Pos[{i}] 10" for i, a in enumerate("xyz")],
        "scoreboard players set @s rpg.dst 4", "scoreboard players set @s rpg.dtm 0",
        "scoreboard players set @s rpg.dang 0", "scoreboard players set @s rpg.dcy 0",
        "playsound minecraft:entity.ender_dragon.growl hostile @a[distance=..48] ~ ~ ~ 2 0.9",
    ])

    # ---- every tick, as the wyrm
    for v in VARIANTS:
        fn(f"dragon/t_{v}", ["function rpg:dragon/fly",
                             "execute at @s run function rpg:dragon/place",
                             f"execute if score #dfound rpg.tmp matches 0 at @s run function rpg:dragon/parts_{v}"])
    fn("dragon/fly", [
        # a wyrm that never recorded its hoard makes wherever it is now its home
        "execute unless score @s rpg.dhy matches -2147483648.. run function rpg:dragon/init",
        "scoreboard players add @s rpg.dtm 1",
        "execute if data entity @s {HurtTime:10s} run playsound minecraft:entity.ender_dragon.hurt hostile @a[distance=..48] ~ ~ ~ 1.5 1.1",
        *[f"execute store result storage rpg:tmp dg.{a} double 0.1 run scoreboard players get @s rpg.dh{a}" for a in "xyz"],
        "data modify storage rpg:tmp dh set from storage rpg:tmp dg",
        "scoreboard players set #pn rpg.tmp 0",
        "function rpg:dragon/count_near with storage rpg:tmp dh",
        "scoreboard players set #ph rpg.tmp 0",
        "execute if entity @s[tag=rpg.bph2] run scoreboard players set #ph rpg.tmp 1",
        "execute if score @s rpg.dst matches 0 run return run function rpg:dragon/st_circle",
        "execute if score @s rpg.dst matches 1 run return run function rpg:dragon/st_swoop",
        "execute if score @s rpg.dst matches 2 run return run function rpg:dragon/st_land",
        "execute if score @s rpg.dst matches 3 run return run function rpg:dragon/st_ground",
        "function rpg:dragon/st_rise",
    ])
    fn("dragon/count_near", [f"$execute positioned $(x) $(y) $(z) store result score #pn rpg.tmp if entity {players(LEASH)}"])
    # fly toward a point: $(x) $(y) $(z), turned $(a) degrees and moved $(r) out and $(h) up; $(sp) blocks this tick
    fn("dragon/goto", [
        '$execute positioned $(x) $(y) $(z) rotated $(a) 0 positioned ^ ^$(h) ^$(r) run summon minecraft:marker ~ ~ ~ {Tags:["rpg.wgoal"]}',
        "$execute store success score #arr rpg.tmp if entity @n[type=minecraft:marker,tag=rpg.wgoal,distance=..$(sp)]",
        "execute if score #arr rpg.tmp matches 1 at @n[type=minecraft:marker,tag=rpg.wgoal] run tp @s ~ ~ ~",
        "$execute if score #arr rpg.tmp matches 0 facing entity @n[type=minecraft:marker,tag=rpg.wgoal] feet run tp @s ^ ^ ^$(sp) ~ ~",
        "kill @e[type=minecraft:marker,tag=rpg.wgoal]",
    ])

    def go(a="0", h=0, r=0, sp=0.5, src="dg"):
        out = []
        if src != "dg":
            out += [f"execute store result storage rpg:tmp dg.{a_} double 0.1 run scoreboard players get @s rpg.ds{a_}" for a_ in "xyz"]
        out += [f"data modify storage rpg:tmp dg.h set value {h}", f"data modify storage rpg:tmp dg.r set value {r}"]
        if a == "0":
            out.append("data modify storage rpg:tmp dg.a set value 0")
        else:
            out.append(f"execute store result storage rpg:tmp dg.a int 1 run scoreboard players get @s {a}")
        if isinstance(sp, tuple):
            out += [f"data modify storage rpg:tmp dg.sp set value {sp[0]}",
                    f"execute if score #ph rpg.tmp matches 1 run data modify storage rpg:tmp dg.sp set value {sp[1]}"]
        else:
            out.append(f"data modify storage rpg:tmp dg.sp set value {sp}")
        return out + ["function rpg:dragon/goto with storage rpg:tmp dg"]

    def state(n):
        return [f"scoreboard players set @s rpg.dst {n}", "scoreboard players set @s rpg.dtm 0"]

    fn("dragon/st_circle", [
        f"scoreboard players add @s rpg.dang {TURN[0]}",
        f"execute if score #ph rpg.tmp matches 1 run scoreboard players add @s rpg.dang {TURN[1] - TURN[0]}",
        "execute if score @s rpg.dang matches 360.. run scoreboard players remove @s rpg.dang 360",
        *go("rpg.dang", CIRCLE_H, CIRCLE_R, SPEED),
        "execute if score #pn rpg.tmp matches 0 if score @s rpg.dtm matches 200.. run return run function rpg:dragon/to_land",
        f"execute if score #ph rpg.tmp matches 0 if score @s rpg.dtm matches {CIRCLE_T[0]}.. if score #pn rpg.tmp matches 1.. run function rpg:dragon/next",
        f"execute if score #ph rpg.tmp matches 1 if score @s rpg.dtm matches {CIRCLE_T[1]}.. if score #pn rpg.tmp matches 1.. run function rpg:dragon/next",
    ])
    fn("dragon/next", [  # swoop, swoop, land
        "scoreboard players add @s rpg.dcy 1",
        "execute if score @s rpg.dcy matches 3.. run return run function rpg:dragon/to_land",
        "function rpg:dragon/to_swoop",
    ])
    fn("dragon/to_land", ["scoreboard players set @s rpg.dcy 0", *state(2)])
    fn("dragon/to_swoop", [
        "tag @s add rpg.wme",
        "scoreboard players set #sw rpg.tmp 0",
        "function rpg:dragon/swoop_pick with storage rpg:tmp dh",
        "tag @s remove rpg.wme",
        "execute if score #sw rpg.tmp matches 0 run return run scoreboard players set @s rpg.dtm 0",
        *state(1),
        "playsound minecraft:entity.ender_dragon.growl hostile @a[distance=..48] ~ ~ ~ 2 1.3",
    ])
    fn("dragon/swoop_pick", [f"$execute positioned $(x) $(y) $(z) as @p[distance=..{LEASH},gamemode=!spectator,gamemode=!creative] "
                             "run function rpg:dragon/swoop_mark"])
    fn("dragon/swoop_mark", [  # as the target player
        "scoreboard players set #sw rpg.tmp 1",
        *[f"execute store result score {me} rpg.ds{a} run data get entity @s Pos[{i}] 10" for i, a in enumerate("xyz")],
        "title @s actionbar " + h["snbt"]({"text": "The wyrm dives at you!", "color": "red"}),
    ])
    fn("dragon/st_swoop", [
        *go(sp=SWOOP_SPEED, src="ds"),
        "tag @s add rpg.wme",
        f"execute positioned ~ ~1.5 ~ as {players(3.5, ',tag=!rpg.whit')} run function rpg:dragon/swoop_hit",
        "tag @s remove rpg.wme",
        "execute if score #arr rpg.tmp matches 1 run return run function rpg:dragon/swoop_end",
        "execute if score @s rpg.dtm matches 60.. run function rpg:dragon/swoop_end",
    ])
    fn("dragon/swoop_hit", ["tag @s add rpg.whit", f"damage @s {SWOOP_HIT} minecraft:mob_attack by {me}",
                            "particle minecraft:sweep_attack ~ ~1 ~ 0.4 0.4 0.4 0 3"])
    fn("dragon/swoop_end", ["tag @a remove rpg.whit", *state(0),
                            "playsound minecraft:entity.ender_dragon.flap hostile @a[distance=..48] ~ ~ ~ 2 0.8"])
    fn("dragon/st_land", [
        *go(h=0.0, sp=0.45),
        "execute if score @s rpg.dtm matches 200.. run function rpg:dragon/tp_home with storage rpg:tmp dh",
        "execute if score #arr rpg.tmp matches 1 run function rpg:dragon/landed",
        "execute if score @s rpg.dtm matches 200.. run function rpg:dragon/landed",
    ])
    fn("dragon/tp_home", ["$tp @s $(x) $(y) $(z)"])
    fn("dragon/landed", [
        *state(3), f"scoreboard players set @s rpg.datk {ATTACK_T[0]}",
        "particle minecraft:explosion ~ ~0.5 ~ 2 0.2 2 0 6",
        "particle minecraft:cloud ~ ~0.3 ~ 3 0.1 3 0.05 40",
        "playsound minecraft:entity.ravager.stunned hostile @a[distance=..48] ~ ~ ~ 1.5 0.6",
    ])
    fn("dragon/st_ground", [
        "execute facing entity @p[distance=..20,gamemode=!spectator,gamemode=!creative] feet run rotate @s ~ 0",
        "scoreboard players remove @s rpg.datk 1",
        "execute if score @s rpg.datk matches ..0 run function rpg:dragon/attack",
        f"execute if score #ph rpg.tmp matches 0 if score @s rpg.dtm matches {GROUND_T[0]}.. run function rpg:dragon/take_off",
        f"execute if score #ph rpg.tmp matches 1 if score @s rpg.dtm matches {GROUND_T[1]}.. run function rpg:dragon/take_off",
        "execute if score #pn rpg.tmp matches 0 run scoreboard players set @s rpg.dtm 0",   # nobody here: stay on the hoard
    ])
    fn("dragon/attack", [  # a bite at whoever is in front, a tail swipe at whoever is behind
        f"scoreboard players set @s rpg.datk {ATTACK_T[0]}",
        f"execute if score #ph rpg.tmp matches 1 run scoreboard players set @s rpg.datk {ATTACK_T[1]}",
        "tag @s add rpg.wme",
        f"execute rotated ~ 0 positioned ^ ^1 ^4 if entity {players(3.2)} run function rpg:dragon/bite",
        f"execute rotated ~ 0 positioned ^ ^1 ^-5 if entity {players(3.8)} run function rpg:dragon/tail",
        "tag @s remove rpg.wme",
    ])
    fn("dragon/bite", [f"execute as {players(3.2)} run damage @s {BITE} minecraft:mob_attack by {me}",
                       "particle minecraft:crit ~ ~1 ~ 1 0.5 1 0.3 20",
                       "playsound minecraft:entity.ravager.attack hostile @a[distance=..32] ~ ~ ~ 1.5 0.6"])
    fn("dragon/tail", [f"execute as {players(3.8)} run damage @s {TAIL} minecraft:mob_attack by {me}",
                       "particle minecraft:sweep_attack ~ ~1 ~ 1.5 0.3 1.5 0 6",
                       "playsound minecraft:entity.player.attack.sweep hostile @a[distance=..32] ~ ~ ~ 1.5 0.5"])
    fn("dragon/take_off", [*state(4), "particle minecraft:cloud ~ ~0.3 ~ 3 0.1 3 0.1 40",
                           "playsound minecraft:entity.ender_dragon.flap hostile @a[distance=..48] ~ ~ ~ 2 0.7"])
    fn("dragon/st_rise", [
        *go(h=CIRCLE_H, sp=0.4),
        "execute if score #arr rpg.tmp matches 1 run function rpg:dragon/risen",
        "execute if score @s rpg.dtm matches 60.. run function rpg:dragon/risen",
    ])
    fn("dragon/risen", state(0))

    # ---- the drawn wyrm
    fn("dragon/place", [  # as the wyrm, at it
        "scoreboard players operation #oid rpg.tmp = @s rpg.bsn",
        "scoreboard players set #dfound rpg.tmp 0",
        f"execute rotated ~ 0 positioned ^ ^{BODY_UP} ^ as @e[type=minecraft:item_display,tag=rpg.wbody,distance=..32] "
        "if score @s rpg.oid = #oid rpg.tmp run function rpg:dragon/place_part",
        f"execute rotated ~ 0 positioned ^-{hx:.3f} ^{BODY_UP + hy:.3f} ^{hz:.3f} as @e[type=minecraft:item_display,tag=rpg.wwing_r,distance=..32] "
        "if score @s rpg.oid = #oid rpg.tmp run function rpg:dragon/place_part",
        f"execute rotated ~ 0 positioned ^{hx:.3f} ^{BODY_UP + hy:.3f} ^{hz:.3f} as @e[type=minecraft:item_display,tag=rpg.wwing_l,distance=..32] "
        "if score @s rpg.oid = #oid rpg.tmp run function rpg:dragon/place_part",
    ])
    fn("dragon/place_part", ["tp @s ~ ~ ~ ~ ~", "scoreboard players set @s rpg.life 0", "scoreboard players set #dfound rpg.tmp 1"])
    for v in VARIANTS:
        fn(f"dragon/parts_{v}", [  # as the wyrm: draw it (on waking, or again if its parts were lost)
            *[f'summon minecraft:item_display ~ ~{BODY_UP} ~ {{Tags:["rpg.wpart","rpg.w{p}","rpg.wnewp"],teleport_duration:3,'
              f'interpolation_duration:8,view_range:4f,item:{{id:"minecraft:paper",count:1,components:{{"minecraft:item_model":"{model}"}}}},'
              f"transformation:{tf()}}}"
              for p, model in (("body", f"rpg:dragon_{v}_body"), ("wing_r", f"rpg:mount_dragon_{v}_wing_r"),
                               ("wing_l", f"rpg:mount_dragon_{v}_wing_l"))],
            "scoreboard players operation @e[type=minecraft:item_display,tag=rpg.wnewp] rpg.oid = @s rpg.bsn",
            "scoreboard players set @e[type=minecraft:item_display,tag=rpg.wnewp] rpg.life 0",
            "tag @e[type=minecraft:item_display,tag=rpg.wnewp] remove rpg.wnewp",
            "function rpg:dragon/place",
        ])

    # ---- breath: the wyrm's (its ability, every few seconds) and your dragon's (Mount Charm while riding)
    for v, d in VARIANTS.items():
        fn(f"dragon/breath_{v}", [  # as the wyrm, at it
            "execute unless entity @p[distance=..30,gamemode=!spectator,gamemode=!creative] run return 0",
            "tag @s add rpg.wme",
            f"scoreboard players set #steps rpg.tmp {BREATH_STEPS}",
            f"execute rotated ~ 0 positioned ^ ^{HEAD[0]} ^{HEAD[1]} facing entity @p[distance=..30,gamemode=!spectator,gamemode=!creative] eyes "
            f"run function rpg:dragon/bray_{v}",
            "tag @s remove rpg.wme",
            "tag @a remove rpg.whit",
            "playsound minecraft:entity.ender_dragon.shoot hostile @a[distance=..48] ~ ~ ~ 2 0.7",
        ])
        fn(f"dragon/bray_{v}", [
            "execute unless block ~ ~ ~ #rpg:passable run return 0",
            *FX[v],
            f"execute as {players(1.8, ',tag=!rpg.whit')} at @s run function rpg:dragon/bhit_{v}",
            "scoreboard players remove #steps rpg.tmp 1",
            f"execute if score #steps rpg.tmp matches 1.. positioned ^ ^ ^0.8 run function rpg:dragon/bray_{v}",
        ])
        fn(f"dragon/bhit_{v}", ["tag @s add rpg.whit", *PLAYER_HIT[v]])

        fn(f"dragon/riding_{v}", [f"execute on vehicle if entity @s[tag=rpg.mc_dragon_{v}] run return 1", "return 0"])
        fn(f"dragon/mbreath_{v}", [  # as the rider
            'execute if score @s rpg.dbcd matches 1.. run return run function rpg:class/msg {text:"Your dragon is catching its breath",color:"gray"}',
            f"scoreboard players set @s rpg.dbcd {MOUNT_BREATH_CD}",
            "tag @s add rpg.caster",
            f"data modify storage rpg:tmp amt set value {MOUNT_BREATH_DMG}f",
            'data modify storage rpg:tmp type set value "minecraft:dragon_breath"',
            "scoreboard players set #steps rpg.tmp 20",
            f"execute anchored eyes positioned ^ ^-0.3 ^3 run function rpg:dragon/mray_{v}",
            "tag @e[tag=rpg.hit] remove rpg.hit",
            "tag @s remove rpg.caster",
            "playsound minecraft:entity.ender_dragon.shoot player @a[distance=..32] ~ ~ ~ 1.2 1.1",
            "return 1",
        ])
        fn(f"dragon/mray_{v}", [
            "execute unless block ~ ~ ~ #rpg:passable run return 0",
            *FX[v],
            f"execute as @e[type=#rpg:targets,tag=!rpg.hit,distance=..2] run function rpg:dragon/mhit_{v}",
            "scoreboard players remove #steps rpg.tmp 1",
            f"execute if score #steps rpg.tmp matches 1.. positioned ^ ^ ^0.8 run function rpg:dragon/mray_{v}",
        ])
        fn(f"dragon/mhit_{v}", ["execute if entity @s[tag=rpg.ally] run return 0", "function rpg:class/hit_once", *MOB_HIT[v]])

    fn("admin/dragon", ["$execute positioned ^ ^ ^6 run function rpg:boss/spawn_dragon_$(v)"])
