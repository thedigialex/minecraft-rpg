"""Nursery: eggs, the Incubator, hatchlings that grow up, and mount charms.

Dinosaur and Sky Mount eggs hatch in an Incubator kept warm with fuel. The hatchling is a pet (pets.py) with
a growth stage in its record: it follows you, doesn't fight, and grows while its belly is full. Fed babies become
juveniles, then adults. A grown dinosaur is an ordinary pet; a grown Sky Mount leaves the pet system and its charm
becomes a Mount Charm that calls it to ride (whoever holds the charm can call it). Old Sky Horns still work.

Incubator: an interaction (tag rpg.incu; scores rpg.ikind = egg kind, rpg.iheat = seconds of fuel, rpg.iprog =
seconds warmed, rpg.oid = who put the egg in) with a barrier for collision, an item display for the nest, one
for the egg and a text display for the status line. Babies: the pet wolf brain carries tag rpg.pbaby; an
interaction tagged rpg.pfeed (same rpg.pser) is moved onto it every tick so a click with food feeds it instead
of the wolf.
"""
import math

import dinos
import mounts
from classes import CASTABLE, CLASSES, JOB_LEVELS

KINDS = {  # kind -> (index, name, diet, egg colours: shell, spots)
    "raptor": (1, "Raptor", "meat", "green", "stripe"),
    "triceratops": (2, "Triceratops", "plants", "tan", "brown_d"),
    "stegosaurus": (3, "Stegosaurus", "plants", "olive", "plate"),
    "trex": (4, "T-Rex", "meat", "brown", "black"),
    "griffin": (5, "Griffin", "meat", "white", "gold"),
    "drake": (6, "Drake", "meat", "purple", "cyan"),
    "hawk": (7, "Hawk", "meat", "cream", "brown"),
    "dragon_red": (8, "Ember Dragon", "meat", "egg_red", "egg_red_s"),
    "dragon_green": (9, "Blight Dragon", "meat", "egg_green", "egg_green_s"),
    "dragon_white": (10, "Frost Dragon", "meat", "egg_white", "egg_white_s"),
}
MOUNT_KINDS = ("griffin", "drake", "hawk", "dragon_red", "dragon_green", "dragon_white")
HARNESS = {"griffin": "red_harness", "drake": "purple_harness", "hawk": "lime_harness",
           "dragon_red": "red_harness", "dragon_green": "green_harness", "dragon_white": "white_harness"}
BREATH = {"dragon_red": "fire", "dragon_green": "poison", "dragon_white": "frost"}
HATCH_SECS = 600                    # seconds an egg must stay warm
MAX_HEAT = 1200
FUEL = [("coal_block", 600), ("blaze_rod", 150), ("dried_kelp_block", 120), ("coal", 60), ("charcoal", 60)]
GROW_EVERY = 100                    # ticks between growth steps
GROW_JUV, GROW_ADULT = 180, 420     # growth steps: 15 and 35 minutes of being fed
FOOD, FULL_MAX = 24, 72             # one item = 2 minutes of growing; a full belly lasts 6
HUNGRY_NAG = 6                      # growth steps between "hungry" reminders
MEAT = [f"{p}{m}" for m in ("beef", "porkchop", "mutton", "chicken", "rabbit", "cod", "salmon") for p in ("", "cooked_")]
PLANTS = ["wheat", "carrot", "potato", "beetroot", "apple", "melon_slice", "sweet_berries", "glow_berries", "hay_block"]
DINO_STAGE = {1: ("baby", 0.35, 0.45), 2: ("juv", 0.65, 0.75)}   # stage -> (leg context, model factor, brain factor)
MOUNT_STAGE = {1: (0.45, 0.5), 2: (0.8, 0.8)}                    # stage -> (display scale, wolf scale)
WOLF_ATTACH = dinos.ATTACH["wolf"]
INCU_EGG_Y = 0.73                   # egg display height in the nest

PALETTE = {
    "green": (92, 140, 62), "stripe": (48, 70, 30), "tan": (196, 168, 118), "brown_d": (84, 60, 40),
    "olive": (112, 122, 74), "plate": (198, 92, 52), "brown": (122, 88, 58), "black": (30, 26, 24),
    "white": (236, 232, 222), "gold": (232, 184, 48), "purple": (96, 52, 150), "cyan": (60, 230, 255),
    "cream": (238, 226, 196), "stone": (110, 108, 104), "stone_d": (74, 72, 70), "ember": (255, 128, 30),
    "hay": (214, 178, 70), "hay_d": (168, 132, 44), "copper": (196, 108, 72), "fossil": (200, 190, 160),
    "fossil_d": (140, 128, 100),
    "egg_red": (150, 30, 26), "egg_red_s": (255, 170, 40), "egg_green": (52, 104, 46), "egg_green_s": (200, 222, 80),
    "egg_white": (222, 232, 240), "egg_white_s": (90, 170, 230),
}
COLOR_INDEX = {n: i for i, n in enumerate(PALETTE)}


def kind_name(k):
    return KINDS[k][1]


def quat_y(deg):
    h = math.radians(deg) / 2
    return f"[0f,{math.sin(h):.4f}f,0f,{math.cos(h):.4f}f]"


def fl(v):
    return f"{v:.4f}".rstrip("0").rstrip(".") + "f"


# ---------------------------------------------------------------- per-stage body NBT and sizes
def mount_body_nbt(c, stage):
    m, b = MOUNT_STAGE[stage]
    body = mounts.CREATURES[c]["body"]
    ty = -WOLF_ATTACH * b + -min(bx[1] for bx in body) * m / 16
    return ('{Tags:[],teleport_duration:2,view_range:3f,item_display:"none",'
            f'item:{{id:"minecraft:paper",count:1,components:{{"minecraft:item_model":"rpg:mount_{c}_body"}}}},'
            f'transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,{fl(ty)},0f],'
            f'scale:[{fl(m)},{fl(m)},{fl(m)}]}}}}'), ty


FOLD_DEG, STRETCH_DEG = 75, 30     # a hatchling's wing turned back this far: folded, and stretched out now and then


def wing_tf(c, stage, side, back):
    """A hatchling's wing: the flying wing turned back along its body by `back` degrees."""
    m, _ = MOUNT_STAGE[stage]
    _, ty = mount_body_nbt(c, stage)
    sx = 1 if side == "r" else -1
    t = (-sx * 4.96 * m / 16, ty + 2 * m / 16, -2 * m / 16)   # display +x is the creature's left
    return (f'{{left_rotation:{quat_y(-back * sx)},right_rotation:[0f,0f,0f,1f],'
            f'translation:[{fl(t[0])},{fl(t[1])},{fl(t[2])}],scale:[{fl(m)},{fl(m)},{fl(m)}]}}')


def mount_wing(c, stage, side):
    return (f'summon minecraft:item_display ~ ~ ~ {{Tags:["rpg.pextra","rpg.ally","rpg.pnew","rpg.pw_{c}_{stage}_{side}"],'
            'teleport_duration:2,view_range:3f,item_display:"none",'
            f'item:{{id:"minecraft:paper",count:1,components:{{"minecraft:item_model":"rpg:mount_{c}_wing_{side}"}}}},'
            f'transformation:{wing_tf(c, stage, side, FOLD_DEG)}}}')


def stage_entry(k, stage):
    """What a hatchling's record needs at this stage: body NBT, brain scale, leg context, click box."""
    if k in MOUNT_KINDS:
        m, b = MOUNT_STAGE[stage]
        body = mounts.CREATURES[k]["body"]
        h = (max(bx[4] for bx in body) - min(bx[1] for bx in body)) * m / 16
        length = (max(bx[5] for bx in body) - min(bx[2] for bx in body)) * m / 16
        nbt, _ = mount_body_nbt(k, stage)
        extra = ""
    else:
        ctx, mf, bf = DINO_STAGE[stage]
        d = dinos.SPECIES[k]
        ms = d["scale"] * mf
        boxes = dinos.icon_boxes(k)
        h = max(bx[4] for bx in boxes) * ms / 16
        length = (max(bx[5] for bx in boxes) - min(bx[2] for bx in boxes)) * ms / 16
        b = d["pet_scale"] * bf
        nbt = dinos.part_nbt(k, ctx, "body", [])
        extra = f',lctx:"{ctx}"'
    iw = max(0.7, min(3.0, length * 0.8))
    ih = max(0.6, min(3.5, h + 0.1))
    return f"{{nbt:{nbt},bscale:{b:.3f}d,iw:{iw:.2f}f,ih:{ih:.2f}f{extra}}}"


# ---------------------------------------------------------------- resource pack
def cell_uv(color):
    i = COLOR_INDEX[color]
    return [(i % 8) * 2, (i // 8) * 2, (i % 8) * 2 + 2, (i // 8) * 2 + 2]


def model_json(boxes, display=None):
    """Boxes in plain model coordinates (0..16, floor at y = 0)."""
    m = {"textures": {"p": "rpg:item/nursery_palette", "particle": "rpg:item/nursery_palette"},
         "elements": [{"from": [x0, y0, z0], "to": [x1, y1, z1],
                       "faces": {f: {"uv": cell_uv(c), "texture": "#p"} for f in ("north", "south", "east", "west", "up", "down")}}
                      for x0, y0, z0, x1, y1, z1, c in boxes]}
    if display:
        m["display"] = display
    return m


def egg_boxes(shell, spot):
    out = [(5.5, 0, 5.5, 10.5, 1, 10.5, shell), (4.5, 1, 4.5, 11.5, 6, 11.5, shell),
           (5, 6, 5, 11, 8.5, 11, shell), (6, 8.5, 6, 10, 10, 10, shell)]
    for x0, y0, z0, x1, y1, z1 in ((4.4, 2, 6, 4.5, 3.2, 7.2), (11.5, 3.5, 8, 11.6, 4.7, 9.4), (7, 4, 4.4, 8.2, 5, 4.5),
                                   (9, 1.6, 11.5, 10.2, 2.6, 11.6), (4.9, 6.5, 9, 5, 7.6, 10), (8.5, 7, 4.9, 9.6, 8, 5),
                                   (7, 10, 7.2, 8.4, 10.1, 8.4), (11, 6.8, 6, 11.1, 7.8, 7)):
        out.append((x0, y0, z0, x1, y1, z1, spot))
    return out


EGG_DISPLAY = {"gui": {"rotation": [20, 45, 0], "translation": [0, 2, 0], "scale": [1, 1, 1]},
               "ground": {"translation": [0, 2, 0], "scale": [0.5, 0.5, 0.5]},
               "thirdperson_righthand": {"rotation": [0, 0, 0], "translation": [0, 2, 1], "scale": [0.5, 0.5, 0.5]},
               "firstperson_righthand": {"rotation": [0, 45, 0], "translation": [0, 2, 0], "scale": [0.5, 0.5, 0.5]},
               "fixed": {"scale": [1, 1, 1]}}
INCUBATOR = [
    (0, 0, 0, 16, 4, 16, "stone"), (0.5, 4, 0.5, 15.5, 4.6, 15.5, "stone_d"),
    *[(3, 1, -0.05, 13, 3, 0, "ember"), (3, 1, 16, 13, 3, 16.05, "ember"),
      (-0.05, 1, 3, 0, 3, 13, "ember"), (16, 1, 3, 16.05, 3, 13, "ember")],
    (1, 4.6, 1, 15, 7.5, 3, "hay"), (1, 4.6, 13, 15, 7.5, 15, "hay"), (1, 4.6, 3, 3, 7.5, 13, "hay"),
    (13, 4.6, 3, 15, 7.5, 13, "hay"), (3, 4.6, 3, 13, 5.2, 13, "hay_d"),
    *[(x, 4, z, x + 1.5, 12, z + 1.5, "copper") for x in (0, 14.5) for z in (0, 14.5)],
    (0, 12, 0, 16, 12.8, 1.5, "copper"), (0, 12, 14.5, 16, 12.8, 16, "copper"),
    (0, 12, 1.5, 1.5, 12.8, 14.5, "copper"), (14.5, 12, 1.5, 16, 12.8, 14.5, "copper"),
]
INCU_DISPLAY = {"gui": {"rotation": [30, 225, 0], "scale": [0.625, 0.625, 0.625]},
                "ground": {"translation": [0, 3, 0], "scale": [0.25, 0.25, 0.25]},
                "thirdperson_righthand": {"rotation": [75, 45, 0], "translation": [0, 2.5, 0], "scale": [0.375, 0.375, 0.375]},
                "firstperson_righthand": {"rotation": [0, 45, 0], "scale": [0.4, 0.4, 0.4]}, "fixed": {"scale": [0.5, 0.5, 0.5]}}


def palette_texture():
    import random
    from PIL import Image
    rnd = random.Random(23)
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    for name, rgb in PALETTE.items():
        i = COLOR_INDEX[name]
        cx, cy = (i % 8) * 4, (i // 8) * 4
        for y in range(4):
            for x in range(4):
                d = rnd.randint(-8, 8)
                img.putpixel((cx + x, cy + y), tuple(max(0, min(255, v + d)) for v in rgb) + (255,))
    return img


def write_resourcepack(rp):
    import json
    import os
    tex = os.path.join(rp, "assets", "rpg", "textures", "item")
    os.makedirs(tex, exist_ok=True)
    palette_texture().save(os.path.join(tex, "nursery_palette.png"))

    def write(name, model):
        for rel, obj in ((f"models/item/{name}.json", model),
                         (f"items/{name}.json", {"model": {"type": "minecraft:model", "model": f"rpg:item/{name}"}})):
            out = os.path.join(rp, "assets", "rpg", rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(obj, fh, separators=(",", ":"))
    for k, (_, _, _, shell, spot) in KINDS.items():
        write(f"egg_{k}", model_json(egg_boxes(shell, spot), EGG_DISPLAY))
    write("egg_fossil", model_json(egg_boxes("fossil", "fossil_d"), EGG_DISPLAY))
    write("incubator", model_json(INCUBATOR, INCU_DISPLAY))
    for c in MOUNT_KINDS:  # charm icons: the body alone, sized to fit a slot
        body = mounts.CREATURES[c]["body"]
        m = mounts.model_json(body, "rpg:item/mount_palette")
        lo = [min(b[i] for b in body) for i in range(3)]
        hi = [max(b[i + 3] for b in body) for i in range(3)]
        g = round(15 / max(h - lo_ for lo_, h in zip(lo, hi)), 3)
        cy = (lo[1] + hi[1]) / 2
        m["display"] = {"gui": {"rotation": [20, 135, 0], "translation": [0, round(-cy * g, 2), 0], "scale": [g, g, g]},
                        "ground": {"scale": [g * 0.5] * 3}, "fixed": {"scale": [g, g, g]},
                        "thirdperson_righthand": {"rotation": [0, 90, 0], "scale": [g * 0.6] * 3},
                        "firstperson_righthand": {"rotation": [0, 90, 0], "scale": [g * 0.6] * 3}}
        write(f"mount_{c}_icon", m)


# ---------------------------------------------------------------- data pack
def build(h):
    fn, js, snbt = h["fn"], h["js"], h["snbt"]
    objs = ["rpg.ikind", "rpg.iheat", "rpg.iprog", "rpg.nhung", "rpg.msel", "rpg.mmig", "rpg.nrec", "rpg.mcm",
            *[f"rpg.m_{c}" for c in MOUNT_KINDS]]
    say = lambda text, color="gray": "tellraw @s " + snbt({"text": f"[RPG] {text}", "color": color})  # noqa: E731
    clicker = "@a[tag=rpg.clicker,limit=1]"
    tell_clicker = lambda text, color="gray": f"tellraw {clicker} " + snbt({"text": f"[RPG] {text}", "color": color})  # noqa: E731
    stages = ",".join(f"{k}_{s}:{stage_entry(k, s)}" for k in KINDS for s in (1, 2))
    fn("nurse/load", [*[f"scoreboard objectives add {o} dummy" for o in objs],
                      f"data modify storage rpg:nurse s set value {{{stages}}}"])
    fn("nurse/uninstall", [
        "execute as @e[type=minecraft:interaction,tag=rpg.incu] at @s run function rpg:nurse/incu_remove",
        "kill @e[type=minecraft:interaction,tag=rpg.pfeed]",
        *[f"scoreboard objectives remove {o}" for o in objs], "data remove storage rpg:nurse s"])

    # ---------------- items: eggs, incubator, food tags

    def egg(k):
        return {"minecraft:item_model": f"rpg:egg_{k}", "minecraft:item_name": {"text": f"{kind_name(k)} Egg", "color": "green"},
                "minecraft:custom_data": {"rpg_egg": True, "rpg_degg": k}, "minecraft:max_stack_size": 16,
                "minecraft:lore": [{"text": "Hatch it in a warm Incubator.", "color": "gray", "italic": False}]}
    for c in MOUNT_KINDS:
        js(f"data/rpg/loot_table/items/mount_egg_{c}.json", {"type": "minecraft:command", "pools": [{"rolls": 1, "entries": [
            {"type": "minecraft:item", "name": "minecraft:paper", "modifier": {"type": "minecraft:set_components", "components": egg(c)}}]}]})
    egg_table = {k: (f"mount_egg_{k}" if k in MOUNT_KINDS else f"dino_egg_{k}") for k in KINDS}

    incu = {"minecraft:item_model": "rpg:incubator", "minecraft:item_name": {"text": "Incubator", "color": "gold"},
            "minecraft:custom_data": {"rpg_incu": True}, "minecraft:max_stack_size": 1,
            "minecraft:lore": [{"text": "Right-click to set it down in front of you.", "color": "gray", "italic": False},
                               {"text": "Put an egg in, then keep it fueled: coal, charcoal,", "color": "gray", "italic": False},
                               {"text": "blaze rods, dried kelp or coal blocks.", "color": "gray", "italic": False},
                               {"text": "Sneak + hit it, or sneak + right-click with an empty hand, to pick it up.", "color": "dark_gray", "italic": False}],
            **CASTABLE}
    js("data/rpg/recipe/incubator.json", {
        "type": "minecraft:crafting_shaped", "category": "misc", "pattern": ["GGG", "CFC", "HHH"],
        "key": {"G": "minecraft:glass", "C": "minecraft:copper_ingot", "F": "minecraft:campfire", "H": "minecraft:hay_block"},
        "result": {"id": "minecraft:paper", "components": incu}})
    js("data/rpg/loot_table/items/incubator.json", {"type": "minecraft:command", "pools": [{"rolls": 1, "entries": [
        {"type": "minecraft:item", "name": "minecraft:paper", "modifier": {"type": "minecraft:set_components", "components": incu}}]}]})
    h["recipes"].append("rpg:incubator")
    js("data/rpg/tags/item/baby_meat.json", {"values": [f"minecraft:{i}" for i in MEAT]})
    js("data/rpg/tags/item/baby_plants.json", {"values": [f"minecraft:{i}" for i in PLANTS]})
    js("data/rpg/tags/item/incubator_fuel.json", {"values": [f"minecraft:{i}" for i, _ in FUEL]})
    fn("admin/give_nursery", ["loot give @s loot rpg:items/incubator", *[f"loot give @s loot rpg:items/{egg_table[k]}" for k in KINDS],
                              "give @s minecraft:coal 32", "give @s minecraft:beef 32", "give @s minecraft:wheat 32",
                              *[f"loot give @s loot rpg:items/mount_charm_{c}" for c in MOUNT_KINDS]])

    # mount eggs in vanilla chests (structure chests get theirs in structures.py)
    h.setdefault("chest_extra", {})
    for table, c, pct in (("pillager_outpost", "griffin", 6), ("woodland_mansion", "griffin", 10),
                          ("bastion_treasure", "drake", 10), ("end_city_treasure", "drake", 8), ("nether_bridge", "drake", 5),
                          ("jungle_temple", "hawk", 8), ("village/village_fletcher", "hawk", 6)):
        h["chest_extra"].setdefault(table, []).append(
            ({"type": "minecraft:loot_table", "value": f"rpg:items/mount_egg_{c}"}, pct))

    # ---------------- clicks on incubators and hatchlings
    js("data/rpg/advancement/nurse/click.json", {
        "criteria": {"click": {"trigger": "minecraft:player_interacted_with_entity", "conditions": {
            "entity": {"type": "minecraft:entity_properties", "entity": "this",
                       "predicate": {"minecraft:entity_type": "minecraft:interaction"}}}}},
        "rewards": {"function": "rpg:nurse/on_click"}})
    fn("nurse/on_click", [
        "advancement revoke @s only rpg:nurse/click",
        "tag @s add rpg.clicker",
        "execute as @e[type=minecraft:interaction,tag=rpg.incu,distance=..8] if data entity @s interaction at @s run function rpg:nurse/incu_check",
        "execute as @e[type=minecraft:interaction,tag=rpg.pfeed,distance=..8] if data entity @s interaction at @s run function rpg:nurse/feed_check",
        "tag @s remove rpg.clicker",
    ])
    fn("nurse/incu_check", ["execute on target unless entity @s[tag=rpg.clicker] run return 0",
                            "data remove entity @s interaction", "function rpg:nurse/incu_click"])
    fn("nurse/feed_check", ["execute on target unless entity @s[tag=rpg.clicker] run return 0",
                            "data remove entity @s interaction", "function rpg:nurse/feed_click"])

    # ---------------- placing and picking up the incubator
    js("data/rpg/advancement/nurse/place.json", {
        "criteria": {"use": {"trigger": "minecraft:using_item", "conditions": {
            "item": {"predicates": {"minecraft:custom_data": "{rpg_incu:1b}"}}}}},
        "rewards": {"function": "rpg:nurse/on_place"}})
    fn("nurse/on_place", [
        "advancement revoke @s only rpg:nurse/place",
        "execute if score @s rpg.tuse matches 1.. run return run scoreboard players set @s rpg.tuse 3",
        "scoreboard players set @s rpg.tuse 3",
        "execute rotated ~ 0 positioned ^ ^ ^2 align xyz run function rpg:nurse/place",
    ])
    no = lambda text: "tellraw @s " + snbt({"text": f"[RPG] {text}", "color": "red"})  # noqa: E731
    fn("nurse/place", [  # as the player, at the block where it goes
        "execute if block ~ ~-1 ~ #rpg:way_clear run return run " + no("An incubator needs solid ground in front of you."),
        "execute unless block ~ ~ ~ #rpg:way_clear run return run " + no("Not enough room in front of you."),
        "execute unless block ~ ~1 ~ #rpg:way_clear run return run " + no("Not enough room in front of you."),
        "execute if entity @e[type=minecraft:interaction,tag=rpg.incu,distance=..0.9] run return run " + no("There's already an incubator there."),
        "execute unless entity @s[gamemode=creative] run clear @s *[minecraft:custom_data~{rpg_incu:1b}] 1",
        "setblock ~ ~ ~ minecraft:barrier",
        'summon minecraft:interaction ~0.5 ~ ~0.5 {Tags:["rpg.incu"],width:1.05f,height:1.05f,response:1b}',
        'summon minecraft:item_display ~0.5 ~ ~0.5 {Tags:["rpg.incub"],item_display:"none",view_range:2f,'
        'item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"rpg:incubator"}},'
        'transformation:{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0.5f,0f],scale:[1f,1f,1f]}}',
        'summon minecraft:item_display ~0.5 ~ ~0.5 {Tags:["rpg.incue"],item_display:"none",view_range:2f,'
        f'transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,{INCU_EGG_Y}f,0f],scale:[0.8f,0.8f,0.8f]}}}}',
        'summon minecraft:text_display ~0.5 ~1.25 ~0.5 {Tags:["rpg.incut"],billboard:"center",view_range:0.5f,'
        'background:1073741824,text:{text:"Incubator",color:"gray"}}',
        "playsound minecraft:block.copper.place block @a[distance=..16] ~ ~ ~ 1 1",
        "tellraw @s " + snbt([{"text": "Incubator set down. ", "color": "gold"},
                              {"text": "Right-click it with an egg, then with fuel (coal, charcoal, blaze rods, dried kelp blocks or coal blocks) "
                                       "to keep it warm. The egg only develops while it's warm.", "color": "gray"}]),
    ])
    fn("nurse/incu_remove", [  # as the interaction, at it: take the whole thing down
        "kill @e[type=minecraft:item_display,tag=rpg.incub,distance=..0.6]",
        "kill @e[type=minecraft:item_display,tag=rpg.incue,distance=..1.2]",
        "kill @e[type=minecraft:text_display,tag=rpg.incut,distance=..1.6]",
        "execute if block ~ ~ ~ minecraft:barrier run setblock ~ ~ ~ minecraft:air",
        "kill @s",
    ])
    fn("nurse/incu_hit", [  # as the interaction: sneak + punch picks it up, a plain punch explains how
        "data remove entity @s attack",
        "execute on attacker run tag @s add rpg.clicker",
        f"execute if entity {clicker} unless entity @a[tag=rpg.clicker,predicate=rpg:sneaking] run "
        + tell_clicker("Sneak and hit the incubator (or sneak + right-click with an empty hand) to pick it up."),
        "execute if entity @a[tag=rpg.clicker,predicate=rpg:sneaking] run function rpg:nurse/incu_pickup",
        "tag @a remove rpg.clicker",
    ])
    fn("nurse/incu_pickup", [  # as the interaction
        *[f"execute if score @s rpg.ikind matches {i} run loot give {clicker} loot rpg:items/{egg_table[k]}"
          for k, (i, *_) in KINDS.items()],
        f"loot give {clicker} loot rpg:items/incubator",
        "playsound minecraft:entity.item.pickup block @a[distance=..16] ~ ~ ~ 1 1",
        "function rpg:nurse/incu_remove",
    ])

    # ---------------- using the incubator: egg in, fuel in, or show status
    degg = 'components."minecraft:custom_data".rpg_degg'
    fuel_lines = []
    for item, secs in FUEL:
        fuel_lines.append(f"execute if score #fu rpg.tmp matches 0 if items entity {clicker} weapon.mainhand minecraft:{item} "
                          f"run scoreboard players set #fu rpg.tmp {secs}")
    fn("nurse/incu_click", [  # as the interaction, at it
        "execute if entity @a[tag=rpg.clicker,limit=1,predicate=rpg:sneaking] unless items entity @a[tag=rpg.clicker,limit=1] "
        "weapon.mainhand * run return run function rpg:nurse/incu_pickup",
        f"execute if items entity {clicker} weapon.mainhand *[minecraft:custom_data~{{rpg_egg:1b}}] run return run function rpg:nurse/egg_in",
        f"execute if items entity {clicker} weapon.mainhand #rpg:incubator_fuel run return run function rpg:nurse/fuel_in",
        "function rpg:nurse/status",
    ])
    fn("nurse/egg_in", [
        "execute if score @s rpg.ikind matches 1.. run return run " + tell_clicker("This incubator is already warming an egg."),
        f"data modify storage rpg:tmp de.sp set from entity {clicker} SelectedItem.{degg}",
        'execute if data storage rpg:tmp de{sp:"random"} run function rpg:dino/roll_egg',
        *[f'execute if data storage rpg:tmp de{{sp:"{k}"}} run scoreboard players set @s rpg.ikind {i}' for k, (i, *_) in KINDS.items()],
        "execute unless score @s rpg.ikind matches 1.. run return 0",
        f"execute as {clicker} unless entity @s[gamemode=creative] run item modify entity @s weapon.mainhand "
        '{type:"minecraft:set_count",count:-1,add:true}',
        "scoreboard players set @s rpg.iprog 0",
        f"scoreboard players operation @s rpg.oid = {clicker} rpg.id",
        *[f'execute if score @s rpg.ikind matches {i} run item replace entity @n[type=minecraft:item_display,tag=rpg.incue,distance=..1.2] '
          f'contents with minecraft:paper[minecraft:item_model="rpg:egg_{k}"]' for k, (i, *_) in KINDS.items()],
        "playsound minecraft:block.sniffer_egg.plop block @a[distance=..16] ~ ~ ~ 1 1",
        "execute unless score @s rpg.iheat matches 1.. run " + tell_clicker(
            "The egg is in. It's cold, though: right-click with fuel to warm it up.", "yellow"),
        "execute if score @s rpg.iheat matches 1.. run " + tell_clicker(
            f"The egg is in and warming. Keep the incubator fueled: it hatches after {HATCH_SECS // 60} warm minutes.", "green"),
        "function rpg:nurse/label",
    ])
    fn("nurse/fuel_in", [
        f"execute if score @s rpg.iheat matches {MAX_HEAT - 30}.. run return run " + tell_clicker("It's as warm as it can get."),
        "scoreboard players set #fu rpg.tmp 0", *fuel_lines,
        "scoreboard players operation @s rpg.iheat += #fu rpg.tmp",
        f"execute if score @s rpg.iheat matches {MAX_HEAT + 1}.. run scoreboard players set @s rpg.iheat {MAX_HEAT}",
        f"execute as {clicker} unless entity @s[gamemode=creative] run item modify entity @s weapon.mainhand "
        '{type:"minecraft:set_count",count:-1,add:true}',
        "particle minecraft:flame ~ ~0.4 ~ 0.3 0.1 0.3 0.02 8",
        "playsound minecraft:item.firecharge.use block @a[distance=..16] ~ ~ ~ 0.6 1.4",
        "function rpg:nurse/label",
    ])
    fn("nurse/status", [  # the label says it all; nudge the player toward the next step
        "function rpg:nurse/label",
        "execute unless score @s rpg.ikind matches 1.. run " + tell_clicker("Right-click with a dinosaur or Sky Mount egg to start incubating."),
        "execute if score @s rpg.ikind matches 1.. unless score @s rpg.iheat matches 1.. run " + tell_clicker(
            "The egg is cold. Right-click with coal, charcoal, blaze rods, dried kelp blocks or coal blocks.", "yellow"),
    ])

    # ---------------- every second: burn fuel, warm the egg, update the label
    fn("nurse/incu_sec", [  # as each incubator, at it
        "scoreboard players set #w rpg.tmp 0",
        "execute if score @s rpg.iheat matches 1.. run scoreboard players set #w rpg.tmp 1",
        "execute if score #w rpg.tmp matches 1 run scoreboard players remove @s rpg.iheat 1",
        "execute if score #w rpg.tmp matches 1 if score @s rpg.ikind matches 1.. run scoreboard players add @s rpg.iprog 1",
        "execute if score #w rpg.tmp matches 1 run particle minecraft:small_flame ~ ~0.2 ~ 0.3 0.05 0.3 0 1",
        "execute if score #w rpg.tmp matches 0 if score @s rpg.ikind matches 1.. run particle minecraft:snowflake ~ ~0.8 ~ 0.2 0.1 0.2 0 1",
        f"execute if score @s rpg.iprog matches {HATCH_SECS}.. run function rpg:nurse/hatch",
        "function rpg:nurse/label",
    ])
    fn("nurse/label", [  # as the incubator
        "scoreboard players operation #m rpg.tmp = @s rpg.iheat",
        "scoreboard players set #k rpg.tmp 60",
        "scoreboard players operation #m rpg.tmp /= #k rpg.tmp",
        "scoreboard players operation #s rpg.tmp = @s rpg.iheat",
        "scoreboard players operation #s rpg.tmp %= #k rpg.tmp",
        "scoreboard players operation #p rpg.tmp = @s rpg.iprog",
        "scoreboard players operation #p rpg.tmp *= #100 rpg.const",
        f"scoreboard players set #k rpg.tmp {HATCH_SECS}",
        "scoreboard players operation #p rpg.tmp /= #k rpg.tmp",
        "execute store result storage rpg:tmp il.m int 1 run scoreboard players get #m rpg.tmp",
        "execute store result storage rpg:tmp il.s int 1 run scoreboard players get #s rpg.tmp",
        "execute store result storage rpg:tmp il.p int 1 run scoreboard players get #p rpg.tmp",
        'data modify storage rpg:tmp il.z set value ""',
        'execute if score #s rpg.tmp matches ..9 run data modify storage rpg:tmp il.z set value "0"',
        *[f'execute if score @s rpg.ikind matches {i} run data modify storage rpg:tmp il.n set value "{kind_name(k)} Egg"'
          for k, (i, *_) in KINDS.items()],
        'execute unless score @s rpg.ikind matches 1.. run data modify storage rpg:tmp il.n set value "Incubator: empty"',
        "execute unless score @s rpg.ikind matches 1.. run return run function rpg:nurse/label_empty with storage rpg:tmp il",
        "execute if score @s rpg.iheat matches 1.. run return run function rpg:nurse/label_warm with storage rpg:tmp il",
        "function rpg:nurse/label_cold with storage rpg:tmp il",
    ])
    tdisp = "@n[type=minecraft:text_display,tag=rpg.incut,distance=..1.6]"
    fn("nurse/label_empty", [f"$data modify entity {tdisp} text set value "
                             '[{text:"$(n)",color:"gray"},{text:"\\n☀ warm $(m):$(z)$(s)",color:"gold"}]',
                             "execute unless score @s rpg.iheat matches 1.. run data modify entity "
                             f'{tdisp} text set value {{text:"Incubator: empty",color:"gray"}}'])
    fn("nurse/label_warm", [f"$data modify entity {tdisp} text set value "
                            '[{text:"$(n)  ",color:"white"},{text:"$(p)%",color:"yellow"},{text:"\\n☀ warm $(m):$(z)$(s)",color:"gold"}]'])
    fn("nurse/label_cold", [f"$data modify entity {tdisp} text set value "
                            '[{text:"$(n)  ",color:"white"},{text:"$(p)%",color:"yellow"},{text:"\\n❄ cold: add fuel",color:"aqua"}]'])

    # ---------------- hatching: a baby's record, its charm pops out of the nest
    cl = [{"text": "Right-click: summon or put away", "color": "gray", "italic": False},
          {"text": "Sneak + right-click: how it's growing", "color": "dark_gray", "italic": False},
          {"text": "Feed it so it grows up.", "color": "dark_gray", "italic": False}]
    charm = ('{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"$(egg)",'
             '"minecraft:item_name":[{text:"Baby ",color:"gold"},{translate:"$(tkey)",fallback:"$(fb)",color:"gold"}],'
             '"minecraft:custom_data":{rpg_charm:1b,rpg_pet:$(uid)},"minecraft:max_stack_size":1,'
             f'"minecraft:enchantment_glint_override":true,"minecraft:lore":{snbt(cl)},'
             + ",".join(f'"{k}":{snbt(v)}' for k, v in CASTABLE.items()) + "}}")
    fn("nurse/drop_charm", ["$summon minecraft:item ~ ~0.9 ~ {PickupDelay:10s,Motion:[0d,0.25d,0d],Item:" + charm + "}"])
    fn("nurse/hatch", [  # as the incubator, at it
        *[f"execute if score @s rpg.ikind matches {i} run function rpg:nurse/record/{k}" for k, (i, *_) in KINDS.items()],
        "function rpg:nurse/drop_charm with storage rpg:tmp pt",
        "scoreboard players operation #oid rpg.tmp = @s rpg.oid",
        "execute as @a if score @s rpg.id = #oid rpg.tmp run function rpg:nurse/hatch_msg with storage rpg:tmp pt",
        "scoreboard players set @s rpg.ikind 0", "scoreboard players set @s rpg.iprog 0",
        "item replace entity @n[type=minecraft:item_display,tag=rpg.incue,distance=..1.2] contents with minecraft:air",
        'particle minecraft:item{item:"minecraft:sniffer_egg"} ~ ~1 ~ 0.3 0.3 0.3 0.1 20',
        "particle minecraft:happy_villager ~ ~1 ~ 0.4 0.4 0.4 0 10",
        "playsound minecraft:block.sniffer_egg.hatch block @a[distance=..24] ~ ~ ~ 1 1",
    ])
    for k, (i, name, diet, *_) in KINDS.items():
        lines = ["data modify storage rpg:tmp pt set value {lvl:1,xp:0,hp:0f,fainted:0b,at:0,off:0,out:0,stage:1,grow:0,"
                 f'full:{FOOD},diet:"{diet}",kind:"{k}"}}',
                 "scoreboard players add #pu rpg.const 1",
                 "execute store result storage rpg:tmp pt.uid int 1 run scoreboard players get #pu rpg.const"]
        if k in MOUNT_KINDS:
            mrec = {"type": "minecraft:item_display", "name": k, "mount": True, "tkey": f"rpg.mount.{k}", "fb": name,
                    "egg": f"rpg:mount_{k}_icon", "bscale": 0.5, "bhp": 200, "bdmg": 10}
            lines += [f"data modify storage rpg:tmp pt merge value {snbt(mrec)}",
                      f"data modify storage rpg:tmp pt.nbt set value {mount_body_nbt(k, 1)[0]}"]
        else:
            lines.append(f"function rpg:dino/record/{k}")
        lines.append("data modify storage rpg:pets all append from storage rpg:tmp pt")
        fn(f"nurse/record/{k}", lines)
    fn("nurse/hatch_msg", [  # as the owner, with the new record
        "$tellraw @s " + snbt([{"text": "✦ An egg hatched! ", "color": "green", "bold": True},
                               {"text": "A baby ", "color": "gray", "bold": False}, {"text": "$(fb)", "color": "white", "bold": False},
                               {"text": " popped out of the incubator with its charm. Summon it and feed it ", "color": "gray", "bold": False},
                               {"text": "($(diet))", "color": "yellow", "bold": False},
                               {"text": " to make it grow.", "color": "gray", "bold": False}]),
        "recipe give @s rpg:royal_jelly"])

    # ---------------- summoning a hatchling (called from pet/summon)
    fn("nurse/prep", ["$data modify storage rpg:tmp pr merge from storage rpg:nurse s.$(kind)_$(stage)"])
    for c in MOUNT_KINDS:
        for s in (1, 2):
            fn(f"nurse/wings/{c}_{s}", [mount_wing(c, s, "r"), mount_wing(c, s, "l")])
    fn("nurse/baby_setup", [  # as the new pet wolf, at it, with the record
        "tag @s add rpg.pbaby",
        "data merge entity @s {Invulnerable:1b}",
        '$summon minecraft:interaction ~ ~ ~ {Tags:["rpg.pfeed","rpg.ally","rpg.pnew"],width:$(iw)f,height:$(ih)f,response:1b}',
        "execute if data storage rpg:tmp pr.mount run function rpg:nurse/wings_for with storage rpg:tmp pr",
        "execute as @e[type=minecraft:item_display,tag=rpg.pextra,tag=rpg.pnew] run ride @s mount @n[type=minecraft:wolf,tag=rpg.pnew]",
        "scoreboard players set @s rpg.nhung 0",
    ])
    fn("nurse/wings_for", ["$function rpg:nurse/wings/$(kind)_$(stage)", "tag @s add rpg.pwing"])
    # now and then a winged hatchling stretches its wings out and folds them again
    fn("nurse/flutter", [  # as the hatchling, every 10 ticks
        "execute if entity @s[tag=rpg.pflut] run return run function rpg:nurse/fold_wings",
        "execute unless predicate rpg:nurse_flutter run return 0",
        "tag @s add rpg.pflut",
        "execute on passengers if entity @s[tag=rpg.pextra] run function rpg:nurse/wing_open",
        "playsound minecraft:entity.parrot.fly neutral @a[distance=..12] ~ ~ ~ 0.6 1.3",
    ])
    fn("nurse/fold_wings", ["tag @s remove rpg.pflut", "execute on passengers if entity @s[tag=rpg.pextra] run function rpg:nurse/wing_fold"])
    for name, back, dur in (("open", STRETCH_DEG, 4), ("fold", FOLD_DEG, 8)):
        fn(f"nurse/wing_{name}", [f"execute if entity @s[tag=rpg.pw_{c}_{s}_{side}] run data merge entity @s "
                                  f"{{start_interpolation:0,interpolation_duration:{dur},transformation:{wing_tf(c, s, side, back)}}}"
                                  for c in MOUNT_KINDS for s in (1, 2) for side in "rl"])
    js("data/rpg/predicate/nurse_flutter.json", {"type": "minecraft:random_chance", "chance": 0.06})
    # no distance limit: a hatchling that teleports to catch up with you used to leave its box behind for good
    fn("nurse/follow", [  # as a hatchling's brain, every tick: keep its click box on it, or make a new one
        "scoreboard players operation #ps rpg.tmp = @s rpg.pser",
        "scoreboard players set #fd rpg.tmp 0",
        "execute as @e[type=minecraft:interaction,tag=rpg.pfeed] if score @s rpg.pser = #ps rpg.tmp run function rpg:nurse/follow_tp",
        "execute if score #fd rpg.tmp matches 0 run function rpg:nurse/refeed",
    ])
    fn("nurse/follow_tp", ["tp @s ~ ~ ~", "scoreboard players set #fd rpg.tmp 1"])
    fn("nurse/refeed", ["execute store result storage rpg:tmp rf.uid int 1 run scoreboard players get @s rpg.puid",
                        "function rpg:nurse/refeed_rec with storage rpg:tmp rf"])
    fn("nurse/refeed_rec", ["$execute unless data storage rpg:pets all[{uid:$(uid)}].stage run return 0",
                            "$data modify storage rpg:tmp rf2 set from storage rpg:pets all[{uid:$(uid)}]",
                            "function rpg:nurse/refeed_size with storage rpg:tmp rf2"])
    fn("nurse/refeed_size", ["$data modify storage rpg:tmp rf3 set from storage rpg:nurse s.$(kind)_$(stage)",
                             "function rpg:nurse/refeed_make with storage rpg:tmp rf3"])
    fn("nurse/refeed_make", [
        '$summon minecraft:interaction ~ ~ ~ {Tags:["rpg.pfeed","rpg.ally","rpg.fnew"],width:$(iw)f,height:$(ih)f,response:1b}',
        *[f"scoreboard players operation @n[type=minecraft:interaction,tag=rpg.fnew] {o} = @s {o}" for o in ("rpg.puid", "rpg.pser", "rpg.oid")],
        "tag @e[type=minecraft:interaction,tag=rpg.fnew] remove rpg.fnew",
    ])
    fn("nurse/unfeed", [  # as a hatchling's brain, when it's removed
        "scoreboard players operation #ps rpg.tmp = @s rpg.pser",
        "execute as @e[type=minecraft:interaction,tag=rpg.pfeed,distance=..8] if score @s rpg.pser = #ps rpg.tmp run kill @s",
    ])

    # ---------------- feeding
    fn("nurse/feed_click", [  # as the click box, at it
        "execute store result storage rpg:tmp nf.uid int 1 run scoreboard players get @s rpg.puid",
        "function rpg:nurse/feed with storage rpg:tmp nf",
    ])
    fn("nurse/feed", [  # $(uid)
        "$execute unless data storage rpg:pets all[{uid:$(uid)}] run return 0",
        "$data modify storage rpg:tmp nr set from storage rpg:pets all[{uid:$(uid)}]",
        "scoreboard players set #ok rpg.tmp 0",
        f'execute if data storage rpg:tmp nr{{diet:"meat"}} if items entity {clicker} weapon.mainhand #rpg:baby_meat run scoreboard players set #ok rpg.tmp 1',
        f'execute if data storage rpg:tmp nr{{diet:"plants"}} if items entity {clicker} weapon.mainhand #rpg:baby_plants run scoreboard players set #ok rpg.tmp 1',
        f"execute if score #ok rpg.tmp matches 0 as {clicker} run return run function rpg:nurse/info_show_nr",
        "execute store result score #f rpg.tmp run data get storage rpg:tmp nr.full",
        f"execute if score #f rpg.tmp matches {FULL_MAX - FOOD // 2}.. run return run title {clicker} actionbar "
        + snbt({"text": "It's full. Feed it again in a little while.", "color": "gray"}),
        f"scoreboard players add #f rpg.tmp {FOOD}",
        f"execute if score #f rpg.tmp matches {FULL_MAX + 1}.. run scoreboard players set #f rpg.tmp {FULL_MAX}",
        "$execute store result storage rpg:pets all[{uid:$(uid)}].full int 1 run scoreboard players get #f rpg.tmp",
        "execute store result storage rpg:tmp nr.full int 1 run scoreboard players get #f rpg.tmp",
        f"execute as {clicker} unless entity @s[gamemode=creative] run item modify entity @s weapon.mainhand "
        '{type:"minecraft:set_count",count:-1,add:true}',
        "particle minecraft:heart ~ ~0.6 ~ 0.3 0.3 0.3 0 4",
        "playsound minecraft:entity.generic.eat neutral @a[distance=..16] ~ ~ ~ 0.8 1.4",
        f"execute as {clicker} run function rpg:nurse/info_bar",
    ])
    # "how is it doing": growth %, stage, belly; nr = the record
    fn("nurse/info_calc", [
        "execute store result score #g rpg.tmp run data get storage rpg:tmp nr.grow",
        "scoreboard players operation #g rpg.tmp *= #100 rpg.const",
        f"scoreboard players set #k rpg.tmp {GROW_ADULT}",
        "scoreboard players operation #g rpg.tmp /= #k rpg.tmp",
        "execute store result storage rpg:tmp nr.pct int 1 run scoreboard players get #g rpg.tmp",
        "execute store result score #f rpg.tmp run data get storage rpg:tmp nr.full",
        f"scoreboard players add #f rpg.tmp {FOOD - 1}",
        f"scoreboard players set #k rpg.tmp {FOOD}",
        "scoreboard players operation #f rpg.tmp /= #k rpg.tmp",
        "execute store result storage rpg:tmp nr.bel int 1 run scoreboard players get #f rpg.tmp",
        f"data modify storage rpg:tmp nr.belmax set value {FULL_MAX // FOOD}",
        'data modify storage rpg:tmp nr.st set value "Baby"',
        'execute if data storage rpg:tmp nr{stage:2} run data modify storage rpg:tmp nr.st set value "Juvenile"',
    ])
    fn("nurse/info_bar", ["function rpg:nurse/info_calc", "function rpg:nurse/info_bar_show with storage rpg:tmp nr"])
    fn("nurse/info_bar_show", ["$title @s actionbar " + snbt([
        {"text": "$(st) ", "color": "gold"}, {"translate": "$(tkey)", "fallback": "$(fb)", "color": "gold"},
        {"text": "   grown $(pct)%", "color": "yellow"}, {"text": "   belly $(bel)/$(belmax)", "color": "white"}])])
    fn("nurse/info", ["data modify storage rpg:tmp nr set from storage rpg:tmp pr", "function rpg:nurse/info_show_nr"])
    fn("nurse/info_show_nr", ["function rpg:nurse/info_calc", "function rpg:nurse/info_show with storage rpg:tmp nr"])
    fn("nurse/info_show", ["$tellraw @s " + snbt([
        {"text": "✦ $(st) ", "color": "gold"}, {"translate": "$(tkey)", "fallback": "$(fb)", "color": "gold", "bold": True},
        {"text": "  grown $(pct)%  ·  belly $(bel)/$(belmax)\n", "color": "yellow", "bold": False},
        {"text": "   Eats $(diet). It grows while its belly isn't empty and it's out with you.", "color": "gray", "bold": False}])])

    # ---------------- growing, every GROW_EVERY ticks for each hatchling that's out
    fn("nurse/grow", [  # as a hatchling's brain, at it
        "scoreboard players operation #oid rpg.tmp = @s rpg.oid",
        "execute store result storage rpg:tmp ng.uid int 1 run scoreboard players get @s rpg.puid",
        "function rpg:nurse/grow_rec with storage rpg:tmp ng",
    ])
    fn("nurse/grow_rec", [  # $(uid)
        "$execute unless data storage rpg:pets all[{uid:$(uid)}] run return 0",
        "$execute store result score #f rpg.tmp run data get storage rpg:pets all[{uid:$(uid)}].full",
        "$execute store result score #g rpg.tmp run data get storage rpg:pets all[{uid:$(uid)}].grow",
        "$execute store result score #st rpg.tmp run data get storage rpg:pets all[{uid:$(uid)}].stage",
        "$execute if score #f rpg.tmp matches ..0 run return run function rpg:nurse/hungry {uid:$(uid)}",
        "scoreboard players remove #f rpg.tmp 1",
        "scoreboard players add #g rpg.tmp 1",
        "$execute store result storage rpg:pets all[{uid:$(uid)}].full int 1 run scoreboard players get #f rpg.tmp",
        "$execute store result storage rpg:pets all[{uid:$(uid)}].grow int 1 run scoreboard players get #g rpg.tmp",
        "scoreboard players set @s rpg.nhung 0",
        f"$execute if score #st rpg.tmp matches 1 if score #g rpg.tmp matches {GROW_JUV}.. run return run function rpg:nurse/stage_up {{uid:$(uid)}}",
        f"$execute if score #st rpg.tmp matches 2 if score #g rpg.tmp matches {GROW_ADULT}.. run return run function rpg:nurse/grown {{uid:$(uid)}}",
    ])
    fn("nurse/hungry", [  # as the brain, $(uid)
        "particle minecraft:smoke ~ ~0.8 ~ 0.2 0.2 0.2 0.01 4",
        "playsound minecraft:entity.wolf.whine neutral @a[distance=..12] ~ ~ ~ 0.5 1.6",
        "scoreboard players add @s rpg.nhung 1",
        f"execute if score @s rpg.nhung matches {HUNGRY_NAG}.. run scoreboard players set @s rpg.nhung 0",
        "$execute if score @s rpg.nhung matches 1 as @a if score @s rpg.id = #oid rpg.tmp run function rpg:nurse/hungry_msg with storage rpg:pets all[{uid:$(uid)}]",
    ])
    fn("nurse/hungry_msg", ["$title @s actionbar " + snbt([
        {"text": "Your baby ", "color": "yellow"}, {"translate": "$(tkey)", "fallback": "$(fb)", "color": "gold"},
        {"text": " is hungry: feed it $(diet) so it keeps growing.", "color": "yellow"}])])
    fn("nurse/stage_up", [  # as the brain, $(uid): baby -> juvenile
        "$data modify storage rpg:pets all[{uid:$(uid)}].stage set value 2",
        "particle minecraft:happy_villager ~ ~0.8 ~ 0.5 0.5 0.5 0 15",
        "playsound minecraft:entity.player.levelup neutral @a[distance=..16] ~ ~ ~ 0.6 1.8",
        "$execute as @a if score @s rpg.id = #oid rpg.tmp at @s run function rpg:nurse/stage_msg with storage rpg:pets all[{uid:$(uid)}]",
        "$execute as @a if score @s rpg.id = #oid rpg.tmp at @s run function rpg:pet/resummon {uid:$(uid)}",
    ])
    fn("nurse/stage_msg", ["$tellraw @s " + snbt([
        {"text": "✦ Your ", "color": "gold"}, {"translate": "$(tkey)", "fallback": "$(fb)", "color": "gold"},
        {"text": " is growing up! ", "color": "gold"}, {"text": "It's a juvenile now. Keep feeding it.", "color": "gray"}])])
    fn("nurse/grown", [  # as the brain, $(uid)
        "particle minecraft:totem_of_undying ~ ~1 ~ 0.6 0.6 0.6 0.2 40",
        "playsound minecraft:ui.toast.challenge_complete neutral @a[distance=..16] ~ ~ ~ 0.8 1.2",
        "$execute if data storage rpg:pets all[{uid:$(uid),mount:1b}] run return run function rpg:nurse/grown_mount {uid:$(uid)}",
        "$data remove storage rpg:pets all[{uid:$(uid)}].stage",
        "$execute as @a if score @s rpg.id = #oid rpg.tmp at @s run function rpg:nurse/grown_msg with storage rpg:pets all[{uid:$(uid)}]",
        "$execute as @a if score @s rpg.id = #oid rpg.tmp at @s run function rpg:pet/resummon {uid:$(uid)}",
    ])
    fn("nurse/grown_msg", ["$tellraw @s " + snbt([
        {"text": "✦ Your ", "color": "gold", "bold": True}, {"translate": "$(tkey)", "fallback": "$(fb)", "color": "gold", "bold": True},
        {"text": " is fully grown! ", "color": "gold", "bold": True},
        {"text": "It fights beside you now, and levels up like any pet.", "color": "gray", "bold": False}])])
    fn("nurse/grown_mount", [  # as the brain, $(uid): the mount leaves the pet system; its charm becomes a Mount Charm
        "$data modify storage rpg:tmp ngm set from storage rpg:pets all[{uid:$(uid)}]",
        "$data remove storage rpg:pets all[{uid:$(uid)}]",
        "execute as @a if score @s rpg.id = #oid rpg.tmp run function rpg:nurse/grant with storage rpg:tmp ngm",
        "function rpg:pet/remove",
    ])
    fn("nurse/grant", [  # as the owner, with the old record
        "$scoreboard players set @s rpg.m_$(kind) 1",
        "$execute unless score @s rpg.msel matches 1.. run function rpg:nurse/select_$(kind)",
        "$clear @s *[minecraft:custom_data~{rpg_pet:$(uid)}]",
        "scoreboard players reset @s rpg.puid",
        "$loot give @s loot rpg:items/mount_charm_$(kind)",
        "$tellraw @s " + snbt([{"text": "✦ Your $(fb) is fully grown! ", "color": "aqua", "bold": True},
                               {"text": "It's ready to carry you. Its charm is now a ", "color": "gray", "bold": False},
                               {"text": "Mount Charm", "color": "aqua", "bold": False},
                               {"text": ": right-click it to call your mount and climb on, and again to send it away.",
                                "color": "gray", "bold": False}]),
    ])

    # ---------------- every tick / every 10 ticks
    fn("nurse/tick", [
        "scoreboard players add #nsec rpg.tmp 1",
        "execute if score #nsec rpg.tmp matches 20.. run function rpg:nurse/sec",
    ])
    fn("nurse/sec", [
        "scoreboard players set #nsec rpg.tmp 0",
        "execute as @e[type=minecraft:interaction,tag=rpg.incu] at @s run function rpg:nurse/incu_sec",
        "scoreboard players add #ngrow rpg.tmp 20",
        f"execute if score #ngrow rpg.tmp matches {GROW_EVERY}.. run function rpg:nurse/grow_all",
    ])
    fn("nurse/grow_all", ["scoreboard players set #ngrow rpg.tmp 0",
                          "execute as @e[type=minecraft:wolf,tag=rpg.pbaby] at @s run function rpg:nurse/grow"])
    fn("nurse/slow", [  # click boxes or folded wings whose hatchling is gone; punched incubators
        "execute as @e[type=minecraft:interaction,tag=rpg.incu] if data entity @s attack at @s run function rpg:nurse/incu_hit",
        "execute as @e[type=minecraft:interaction,tag=rpg.pfeed] at @s run function rpg:nurse/orphan_feed",
        "execute as @e[type=minecraft:item_display,tag=rpg.pextra] run function rpg:nurse/orphan_extra",
        "execute as @e[type=minecraft:wolf,tag=rpg.pbaby,tag=rpg.pwing] at @s run function rpg:nurse/flutter",
    ])
    fn("nurse/orphan_feed", ["scoreboard players operation #ps rpg.tmp = @s rpg.pser",
                             "scoreboard players set #r rpg.tmp 0",
                             "execute as @e[type=minecraft:wolf,tag=rpg.pbaby,distance=..6] if score @s rpg.pser = #ps rpg.tmp run scoreboard players set #r rpg.tmp 1",
                             "execute unless score #r rpg.tmp matches 1 run kill @s"])
    fn("nurse/orphan_extra", ["scoreboard players set #r rpg.tmp 0",
                              "execute store success score #r rpg.tmp on vehicle if entity @s[tag=rpg.pbrain]",
                              "execute unless score #r rpg.tmp matches 1 run kill @s"])
    fn("nurse/player_slow", [
        "execute unless score @s rpg.mmig matches 1 run function rpg:nurse/migrate",
        "execute unless score @s rpg.nrec matches 1 if items entity @s container.* *[minecraft:custom_data~{rpg_egg:1b}] run function rpg:nurse/first_egg",
        "execute unless score @s rpg.mcm matches 1 run function rpg:nurse/charm_migrate",
    ])
    # mounts raised before charms replaced the Sky Horn get a charm each, once
    fn("nurse/charm_migrate", [
        "scoreboard players set @s rpg.mcm 1",
        *[f"execute if score @s rpg.m_{c} matches 1 run loot give @s loot rpg:items/mount_charm_{c}" for c in MOUNT_KINDS],
        "execute if score @s rpg.m_griffin matches 1 run return run function rpg:nurse/charm_migrate_msg",
        "execute if score @s rpg.m_drake matches 1 run return run function rpg:nurse/charm_migrate_msg",
        "execute if score @s rpg.m_hawk matches 1 run return run function rpg:nurse/charm_migrate_msg",
    ])
    fn("nurse/charm_migrate_msg", ["tellraw @s " + snbt([
        {"text": "[RPG] ", "color": "aqua"},
        {"text": "Your mounts now come from Mount Charms: you got one for each mount you've raised. "
                 "Right-click a charm to call that mount.", "color": "gray"}])])
    fn("nurse/first_egg", [
        "scoreboard players set @s rpg.nrec 1",
        "recipe give @s rpg:incubator",
        "tellraw @s " + snbt([{"text": "✦ You found an egg! ", "color": "green", "bold": True},
                              {"text": "Craft an ", "color": "gray", "bold": False}, {"text": "Incubator", "color": "gold", "bold": False},
                              {"text": " (3 glass / copper ingot, campfire, copper ingot / 3 hay bales), set it down, put the egg in and keep "
                                       "it fueled until it hatches.", "color": "gray", "bold": False}]),
    ])
    # players who already rode their class mount keep it: it's theirs, raised or not
    fn("nurse/migrate", [
        "scoreboard players set @s rpg.mmig 1",
        *[f"execute if score @s rpg.class matches {c['id']} if score @s rpg.clvl matches {JOB_LEVELS[2]}.. run function rpg:nurse/grant_old "
          f'{{kind:"{mounts.CLASS_CREATURE[cname]}"}}' for cname, c in CLASSES.items()],
    ])
    fn("nurse/grant_old", ["$scoreboard players set @s rpg.m_$(kind) 1", "$function rpg:nurse/select_$(kind)"])
    for i, c in enumerate(MOUNT_KINDS, 1):
        fn(f"nurse/select_{c}", [f"scoreboard players set @s rpg.msel {i}"])

    # ---------------- Mount Charms: right-click calls that mount, again sends it away
    for c in MOUNT_KINDS:
        js(f"data/rpg/loot_table/items/mount_charm_{c}.json", {"type": "minecraft:command", "pools": [{"rolls": 1, "entries": [
            {"type": "minecraft:item", "name": "minecraft:paper", "modifier": {"type": "minecraft:set_components", "components": {
                "minecraft:item_model": f"rpg:mount_{c}_icon",
                "minecraft:item_name": {"text": f"{kind_name(c)} Charm", "color": "aqua"},
                "minecraft:custom_data": {"rpg_token": True, "rpg_mcharm": True, "rpg_mount": c},
                "minecraft:max_stack_size": 1, "minecraft:enchantment_glint_override": True,
                "minecraft:rarity": "rare",
                "minecraft:lore": [{"text": t, "color": "gray", "italic": False} for t in (
                    f"Your grown {kind_name(c).lower()}.", "Right-click: call it and climb on,", "or send it away.",
                    *([f"While riding it: right-click to breathe {BREATH[c]}."] if c in BREATH else []))],
                **CASTABLE}}}]}]})
    fn("nurse/charm_read", [  # as the player, $(slot) holds a Mount Charm
        *[f'$execute if items entity @s $(slot) *[minecraft:custom_data~{{rpg_mount:"{c}"}}] run return run function rpg:nurse/charm_call_{c}'
          for c in MOUNT_KINDS]])
    for c in MOUNT_KINDS:
        fn(f"nurse/charm_call_{c}", [
            # sneaking would get you off, so a click while riding your dragon is its breath (dragons.py)
            *([f"execute if function rpg:dragon/riding_{c[7:]} run return run function rpg:dragon/mbreath_{c[7:]}"]
              if c in BREATH else []),
            'execute if score @s rpg.cdw matches 1.. run return run function rpg:class/msg {text:"Your mount needs a moment",color:"gray"}',
            "scoreboard players set @s rpg.cdw 100",
            f"function rpg:class/mount/summon {mounts.summon_args(c, HARNESS[c])}",
        ])

    # ---------------- old Sky Horns (no longer craftable) still call your chosen mount
    fn("nurse/horn", [  # as the player (right-clicked a Sky Horn / old Sky Whistle)
        "scoreboard players set #n rpg.tmp 0",
        *[f"execute if score @s rpg.m_{c} matches 1 run scoreboard players add #n rpg.tmp 1" for c in MOUNT_KINDS],
        "execute if score #n rpg.tmp matches 0 run return run " + say(
            "You haven't raised a Sky Mount yet. Find a griffin, drake or hawk egg, hatch it in an Incubator and feed the baby "
            "until it's grown.", "yellow"),
        "execute if predicate rpg:sneaking run return run function rpg:nurse/horn_cycle",
        "function rpg:nurse/horn_fix",
        'execute if score @s rpg.cdw matches 1.. run return run function rpg:class/msg {text:"Your mount needs a moment",color:"gray"}',
        "scoreboard players set @s rpg.cdw 100",
        *[f"execute if score @s rpg.msel matches {i} run return run function rpg:class/mount/summon {mounts.summon_args(c, HARNESS[c])}"
          for i, c in enumerate(MOUNT_KINDS, 1)],
    ])
    fn("nurse/horn_fix", [  # make sure the horn calls a mount you have
        *[f"execute if score @s rpg.msel matches {i} if score @s rpg.m_{c} matches 1 run return 0" for i, c in enumerate(MOUNT_KINDS, 1)],
        *[f"execute if score @s rpg.m_{c} matches 1 run return run scoreboard players set @s rpg.msel {i}" for i, c in enumerate(MOUNT_KINDS, 1)],
    ])
    fn("nurse/horn_cycle", [
        "function rpg:nurse/horn_fix",
        "scoreboard players set #i rpg.tmp 0",
        "function rpg:nurse/horn_step",
        *[f"execute if score @s rpg.msel matches {i} run tellraw @s "
          + snbt([{"text": "[RPG] Your Sky Horn now calls your ", "color": "gray"}, {"text": kind_name(c), "color": "aqua"}, "."])
          for i, c in enumerate(MOUNT_KINDS, 1)],
        "playsound minecraft:item.goat_horn.sound.0 player @s ~ ~ ~ 0.3 1.6",
    ])
    fn("nurse/horn_step", [
        "scoreboard players add #i rpg.tmp 1",
        f"execute if score #i rpg.tmp matches {len(MOUNT_KINDS) + 1}.. run return 0",
        "scoreboard players add @s rpg.msel 1",
        f"execute if score @s rpg.msel matches {len(MOUNT_KINDS) + 1}.. run scoreboard players set @s rpg.msel 1",
        *[f"execute if score @s rpg.msel matches {i} if score @s rpg.m_{c} matches 1 run return 0" for i, c in enumerate(MOUNT_KINDS, 1)],
        "function rpg:nurse/horn_step",
    ])
    # testing shortcuts
    fn("admin/hatch_now", ["execute as @e[type=minecraft:interaction,tag=rpg.incu,distance=..6,sort=nearest,limit=1] "
                           f"if score @s rpg.ikind matches 1.. run scoreboard players set @s rpg.iprog {HATCH_SECS - 3}",
                           "execute as @e[type=minecraft:interaction,tag=rpg.incu,distance=..6,sort=nearest,limit=1] "
                           "unless score @s rpg.iheat matches 5.. run scoreboard players set @s rpg.iheat 5"])
    fn("admin/grow_now", ["scoreboard players operation #ps rpg.tmp = @s rpg.pser",
                          "execute as @e[type=minecraft:wolf,tag=rpg.pbaby,distance=..32] if score @s rpg.pser = #ps rpg.tmp "
                          "run function rpg:nurse/grow_skip"])
    fn("nurse/grow_skip", ["execute store result storage rpg:tmp ng.uid int 1 run scoreboard players get @s rpg.puid",
                           "function rpg:nurse/grow_skip_rec with storage rpg:tmp ng"])
    fn("nurse/grow_skip_rec", [
        "$execute store result score #st rpg.tmp run data get storage rpg:pets all[{uid:$(uid)}].stage",
        f"$execute if score #st rpg.tmp matches 1 run data modify storage rpg:pets all[{{uid:$(uid)}}].grow set value {GROW_JUV - 1}",
        f"$execute if score #st rpg.tmp matches 2 run data modify storage rpg:pets all[{{uid:$(uid)}}].grow set value {GROW_ADULT - 1}",
        f"$data modify storage rpg:pets all[{{uid:$(uid)}}].full set value {FOOD}",
        f"scoreboard players set #ngrow rpg.tmp {GROW_EVERY - 20}",
    ])
