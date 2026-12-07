"""Short animations: display entities that play keyframes and then remove themselves, and particle shapes.

Each animated entity has tags rpg.fx + rpg.fx_<kind>; rpg.fxt counts its age in ticks. A keyframe merges a
new transformation that the client interpolates to. Keyframes start at age 2: one set on the spawn tick
would have nothing to interpolate from.
"""
import math

RGB = {"red": (1, 0.25, 0.2), "light_purple": (0.8, 0.35, 1), "green": (0.3, 0.9, 0.3), "gold": (1, 0.75, 0.15),
       "aqua": (0.3, 0.9, 1), "gray": (0.75, 0.75, 0.75), "yellow": (1, 0.95, 0.3)}

# kind -> (keyframes [(age, ticks, translation xyz, scale, y-rotation degrees, extra commands)], age it is removed)
KINDS = {
    "rise": ([(2, 6, (0, 0.3, 0), 1.1, 0, []),
              (8, 24, (0, 1.2, 0), 1.0, 0, []),
              (32, 6, (0, 1.4, 0), 0, 0, [])], 39),
    "spin": ([(2, 10, (0, 0.3, 0), 0.9, 120, []),
              (12, 10, (0, 0.5, 0), 0.9, 240, []),
              (22, 10, (0, 0.7, 0), 0.9, 360, []),
              (32, 10, (0, 0.85, 0), 1.0, 480, []),
              (42, 8, (0, 1.0, 0), 1.2, 600, []),
              (50, 5, (0, 1.0, 0), 0, 720, ["particle minecraft:end_rod ~ ~1 ~ 0 0 0 0.15 30",
                                           "particle minecraft:firework ~ ~1 ~ 0 0 0 0.1 15",
                                           "playsound minecraft:block.amethyst_block.chime master @a[distance=..16] ~ ~ ~ 1 1.4"])], 56),
    "drop": ([(2, 8, (0, -0.9, 0), 0.25, 120, []),
              (10, 2, (0, -0.9, 0), 0, 120, [])], 13),
    "zzz": ([(2, 30, (0.25, 0.7, 0), 0.6, 0, []),
             (32, 6, (0.3, 0.8, 0), 0, 0, [])], 39),
    "fade": ([], 8),
    "num": ([(1, 4, (0, 0.5, 0), 0.9, 0, []),
             (5, 16, (0, 1.1, 0), 0.7, 0, []),
             (21, 4, (0, 1.2, 0), 0, 0, [])], 26),
}

# what a minion seems to drop into its barrel (cycles for variety; the real loot is still the station's loot table)
STATION_ITEMS = {
    "mining": ["cobblestone", "coal", "raw_iron"], "lumber": ["oak_log", "stick", "apple"],
    "farming": ["wheat", "carrot", "potato"], "fishing": ["cod", "salmon", "string"],
    "digging": ["dirt", "gravel", "flint"], "hunting": ["bone", "rotten_flesh", "string"],
}
SHOW_RANGE = 24   # only animate stations a player is near


def transform(t=(0, 0, 0), scale=1.0, yaw=0.0):
    h = math.radians(yaw) / 2
    return (f"{{left_rotation:[0f,{math.sin(h):.4f}f,0f,{math.cos(h):.4f}f],right_rotation:[0f,0f,0f,1f],"
            f"translation:[{t[0]}f,{t[1]}f,{t[2]}f],scale:[{scale}f,{scale}f,{scale}f]}}")


def dust(color, size=1.2):
    r, g, b = RGB.get(color, (1, 1, 1))
    return f"minecraft:dust{{color:[{r}f,{g}f,{b}f],scale:{size}f}}"


def build(h):
    fn = h["fn"]
    fn("fx/tick", ["execute as @e[tag=rpg.fx] run function rpg:fx/age"])
    fn("fx/age", ["scoreboard players add @s rpg.fxt 1",
                  *[f"execute if entity @s[tag=rpg.fx_{k}] run return run function rpg:fx/kf/{k}" for k in KINDS]])
    for kind, (frames, end) in KINDS.items():
        lines = [f"execute if score @s rpg.fxt matches {end}.. run return run kill @s"]
        for age, ticks, t, scale, yaw, extra in frames:
            lines.append(f"execute if score @s rpg.fxt matches {age} run data merge entity @s "
                         f"{{start_interpolation:0,interpolation_duration:{ticks},transformation:{transform(t, scale, yaw)}}}")
            lines += [f"execute if score @s rpg.fxt matches {age} at @s run {c}" for c in extra]
        fn(f"fx/kf/{kind}", lines)

    start = transform(scale=0.3)
    # $(text) floats up from $(y) blocks above the current position
    fn("fx/text", ['$summon minecraft:text_display ~ ~$(y) ~ {Tags:["rpg.fx","rpg.fx_rise"],billboard:"center",'
                   'text:{text:"$(text)",color:"$(color)",bold:true},background:0,shadow:1b,'
                   'brightness:{sky:15,block:15},transformation:' + start + '}'])
    # an item model spins and rises above the current position, then bursts
    fn("fx/spin", ['$summon minecraft:item_display ~ ~2.4 ~ {Tags:["rpg.fx","rpg.fx_spin"],billboard:"fixed",'
                   'brightness:{sky:15,block:15},item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"$(model)",'
                   '"minecraft:enchantment_glint_override":true}},transformation:' + transform(scale=0.1) + '}'])
    fn("fx/drop", ['$summon minecraft:item_display ~ ~1.3 ~ {Tags:["rpg.fx","rpg.fx_drop"],'
                   'item:{id:"minecraft:$(item)",count:1},transformation:' + transform(scale=0.4) + '}'])
    fn("fx/zzz", ['summon minecraft:text_display ~ ~1.1 ~ {Tags:["rpg.fx","rpg.fx_zzz"],billboard:"center",'
                  'text:{text:"z",color:"aqua",bold:true},background:0,brightness:{sky:15,block:15},'
                  'transformation:' + transform(scale=0.25) + '}'])

    # $(p) particles fly outward in a flat ring from the feet
    ring = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        x, z = math.cos(a), math.sin(a)
        ring.append(f"$particle $(p) ~{0.4 * x:.3f} ~0.15 ~{0.4 * z:.3f} {x:.3f} 0 {z:.3f} 0.25 0")
    fn("fx/ring", ring)
    # two strands of $(p) particles wind up around the body
    helix = []
    for strand in (0, math.pi):
        for i in range(20):
            a = strand + 4 * math.pi * i / 20
            helix.append(f"$particle $(p) ~{0.7 * math.cos(a):.3f} ~{0.12 * i:.2f} ~{0.7 * math.sin(a):.3f} 0 0 0 0 1")
    fn("fx/helix", helix)

    # minions, as the station marker
    drop = []
    for sid, items in STATION_ITEMS.items():
        for i, item in enumerate(items):
            drop.append(f'execute if entity @s[tag=rpg.st_{sid}] if score #fxi rpg.tmp matches {i} run return run function rpg:fx/drop {{item:"{item}"}}')
    fn("fx/minion_drop", [
        f"execute unless entity @a[distance=..{SHOW_RANGE}] run return 0",
        "scoreboard players add #fxi rpg.tmp 1",
        "execute if score #fxi rpg.tmp matches 3.. run scoreboard players set #fxi rpg.tmp 0",
        *drop,
    ])
    fn("fx/minion_zzz", [
        f"execute unless entity @a[distance=..{SHOW_RANGE}] run return 0",
        "scoreboard players operation #sid rpg.tmp = @s rpg.sid",
        "execute as @e[type=minecraft:copper_golem,tag=rpg.minion,distance=..3] if score @s rpg.sid = #sid rpg.tmp at @s run function rpg:fx/zzz",
    ])
