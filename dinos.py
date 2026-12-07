"""Dinosaurs: box-model creatures drawn by item displays riding an invisible vanilla mob.

Wild ones ride a zoglin (raptor: attacks anything), a polar bear (triceratops, stegosaurus: fight back when hit)
or a ravager (T-Rex). Tamed ones are pets (pets.py): the same displays ride the pet wolf. Every part is a passenger,
so it moves with the brain for free; each tick the brain turns its passengers to its facing and swings the legs
while it walks. Legs are separate displays hinged at the hip. Models: ground-origin, heads toward -z (a display
shows the model's -z side in the direction it faces), in model pixels.
"""
import json
import math
import os
import shutil
import sys

from classes import CASTABLE
from mounts import rsym, sym

PALETTE = {
    "green": (92, 140, 62), "green_d": (62, 100, 42), "stripe": (48, 70, 30), "cream": (232, 222, 192),
    "white": (242, 240, 232), "black": (22, 20, 20), "orange": (226, 132, 48), "tan": (196, 168, 118),
    "tan_d": (150, 124, 84), "brown": (122, 88, 58), "brown_d": (84, 60, 40), "grey_d": (86, 86, 80),
    "olive": (112, 122, 74), "olive_d": (80, 90, 52), "plate": (198, 92, 52), "red": (170, 48, 40),
    "teal": (54, 120, 124), "teal_d": (36, 84, 90), "yellow": (232, 196, 60), "pink": (196, 104, 110),
}
COLOR_INDEX = {n: i for i, n in enumerate(PALETTE)}

# brain mob: (passenger height at scale 1, measured in-game)
ATTACH = {"wolf": 0.81875, "zoglin": 1.49375, "polar_bear": 1.4, "ravager": 2.2625}
SWING_DEG = 24

# Leg models hang from the hip at (0, 0, 0); the feet reach y = -hip height. Theropod legs bend like a bird's:
# thigh angled forward from the hip, shin back from the knee, then a near-upright foot bone.
RAPTOR_LEG = [(-1.3, -4.2, -1.6, 1.3, 0.8, 1.6, "green", ("x", 22.5, (0, 0, 0))),
              (-1.35, -2.5, 1.1, 1.35, 0.6, 2, "teal", ("x", 22.5, (0, 0, 0))),
              (-0.75, -7, -2.3, 0.75, -3.6, -0.9, "green_d", ("x", -22.5, (0, -3.9, -1.6))),
              (-0.65, -7.6, -1, 0.65, -6.4, 0.2, "green_d"), (-1.1, -8, -2.6, 1.1, -7.4, 0.4, "green_d"),
              (-1, -8, -3.2, -0.4, -7.6, -2.6, "black"), (0.4, -8, -3.2, 1, -7.6, -2.6, "black"),
              (-0.2, -7.4, -3, 0.2, -6.4, -2.2, "black", ("x", -22.5))]
REX_LEG = [(-1.9, -5.4, -2.4, 1.9, 1.2, 2.6, "brown", ("x", 22.5, (0, 0, 0))),
           (-1.1, -9, -2.8, 1.1, -4.6, -1.2, "brown_d", ("x", -22.5, (0, -5, -2))),
           (-0.9, -9.5, -1.3, 0.9, -8.3, 0.4, "brown_d"), (-1.6, -10, -3.6, 1.6, -9.2, 0.6, "brown_d"),
           *[(x, -10, -4.5, x + 0.6, -9.3, -3.6, "black") for x in (-1.4, -0.3, 0.8)]]
TRIKE_LEG = [(-1.8, -3.2, -1.9, 1.8, 1, 1.9, "tan"), (-1.5, -5.3, -1.6, 1.5, -3, 1.6, "tan_d"),
             (-1.9, -6, -2.1, 1.9, -5.2, 1.8, "brown_d"),
             *[(x, -6, -2.5, x + 0.7, -5.3, -2.1, "cream") for x in (-1.6, -0.35, 0.9)]]
STEGO_FRONT = [(-1.3, -2.3, -1.3, 1.3, 0.8, 1.3, "olive"), (-1.15, -3.9, -1.15, 1.15, -2.3, 1.15, "olive_d"),
               (-1.5, -4.5, -1.6, 1.5, -3.9, 1.5, "grey_d"),
               *[(x, -4.5, -1.95, x + 0.6, -4, -1.6, "cream") for x in (-1.3, -0.3, 0.7)]]
STEGO_BACK = [(-1.7, -3.5, -1.8, 1.7, 1, 1.8, "olive"), (-1.4, -6.3, -1.4, 1.4, -3.5, 1.4, "olive_d"),
              (-1.8, -7, -2, 1.8, -6.3, 1.7, "grey_d"),
              *[(x, -7, -2.35, x + 0.6, -6.4, -2, "cream") for x in (-1.4, -0.3, 0.8)]]


def plates():
    """Two staggered rows of stegosaurus plates following the arched back, biggest over the hips."""
    out = []
    spine = [(-7.5, 7.2, 1.8), (-4.8, 9, 2.6), (-2.2, 11.3, 3.6), (0.6, 12.5, 4.4), (3.3, 13.6, 4.8),
             (6, 13.2, 4.3), (8.8, 11.6, 3.4), (11.8, 10.4, 2.6), (14.8, 9.6, 1.8)]
    for i, (z, y, h) in enumerate(spine):
        x = 0.7 if i % 2 else -0.7
        h *= 1.35
        L = 1.4 + h * 0.45
        out += [(x - 0.4, y - 0.5, z - L * 0.4, x + 0.4, y + h * 0.35, z + L * 0.4, "plate"),
                (x - 0.38, y + h * 0.35, z - L / 2, x + 0.38, y + h * 0.7, z + L / 2, "plate"),
                (x - 0.35, y + h * 0.7, z - L * 0.25, x + 0.35, y + h, z + L * 0.25, "red")]
    return out


def frill():
    o = (0, 7, -5.5)
    r = ("x", 22.5, o)
    out = [(-7, 7, -6, 7, 17, -5, "orange", r), (-4, 10, -6.2, 4, 15, -6, "red", r),
           (-6.5, 16.2, -6.2, 6.5, 17.2, -4.8, "brown_d", r)]
    out += rsym(6.2, 7, -6.2, 7.2, 17.2, -4.8, "brown_d", r)
    out += [(-0.6, 17.2, -5.8, 0.6, 18.4, -5.2, "cream", r)]
    for x in (2.6, 5.2):
        out += rsym(x - 0.6, 17.2, -5.8, x + 0.6, 18.2, -5.2, "cream", r)
    out += rsym(7.2, 13, -5.8, 8.2, 14.2, -5.2, "cream", r) + rsym(7.2, 9.5, -5.8, 8, 10.6, -5.2, "cream", r)
    return out


SPECIES = {
    "raptor": {
        "name": "Raptor", "scale": 1.5, "brain": ("zoglin", 0.65), "pet_scale": 1.1, "hp": 20, "dmg": 5, "speed": 0.38,
        "gait": 4, "sound": ("minecraft:entity.fox.screech", 1.6),
        "body": [
            (-2.3, 7.2, -4.5, 2.3, 11, 3.5, "green"), (-2.5, 7.5, 0, 2.5, 11.2, 4, "green"),
            (-2, 6.6, -5, 2, 9.5, -2, "green"), (-1.8, 6.5, -4.5, 1.8, 6.8, 2.5, "cream"),
            *[(-2.6, 10.3, z, 2.6, 11.3, z + 0.9, "stripe") for z in (-3, -0.5, 2)],
            (-0.4, 11, -4, 0.4, 11.8, 3, "teal_d"),
            (-1.2, 9.3, -9, 1.2, 11.8, -3.5, "green", ("x", 22.5, (0, 10.5, -3.5))),   # neck
            (-1.8, 11.3, -12, 1.8, 14.3, -7.5, "green"),                                # head, tapering
            (-1.4, 11.6, -15, 1.4, 13.8, -12, "green"), (-1, 11.8, -16.5, 1, 13.3, -15, "green"),
            (-1.3, 10.6, -15.8, 1.3, 11.6, -8, "green_d"),                              # jaw
            *[b for z in (-16, -15, -14, -13) for b in sym(0.9, 11.1, z, 1.35, 11.7, z + 0.5, "white")],
            (-0.8, 11.1, -16.6, 0.8, 11.7, -16.4, "white"),
            *sym(1.8, 12.9, -10.6, 1.9, 13.6, -9.9, "yellow"), *sym(1.85, 12.95, -10.45, 1.95, 13.5, -10.2, "black"),
            *rsym(1.3, 13.6, -11.6, 2, 14.3, -9.2, "green_d", ("x", -22.5)),            # brow
            *sym(0.5, 13, -16.55, 0.9, 13.3, -16.45, "black"),
            (-0.4, 14.1, -9.5, 0.4, 14.9, -6, "teal"), (-0.35, 13.8, -6.5, 0.35, 14.6, -4, "teal_d", ("x", -22.5)),
            *rsym(1.9, 7.6, -5.4, 2.6, 9.8, -4.4, "green", ("x", 22.5)),                # arms, folded
            *sym(1.9, 7.2, -7.6, 2.5, 7.9, -4.8, "green"), *sym(2.5, 7, -7.4, 2.8, 8, -4.6, "teal"),
            *sym(2, 6.5, -8.2, 2.4, 7.4, -7.6, "black"),
            (-1.8, 8.4, 3.5, 1.8, 10.8, 8, "green"), (-1.9, 10.5, 5.5, 1.9, 10.9, 6.4, "stripe"),   # stiff tail
            (-1.3, 8.8, 8, 1.3, 10.4, 13, "green"), (-1.4, 10.1, 10, 1.4, 10.5, 10.9, "stripe"),
            (-0.9, 9.1, 13, 0.9, 10.1, 18, "green_d"), (-1.6, 9.35, 15, 1.6, 9.85, 21, "teal"),
        ],
        "legs": [((1.8, 8, 1.5), RAPTOR_LEG, 0), ((-1.8, 8, 1.5), RAPTOR_LEG, 1)],
    },
    "triceratops": {
        "name": "Triceratops", "scale": 2.2, "brain": ("polar_bear", 1.3), "pet_scale": 2.0, "hp": 60, "dmg": 7,
        "speed": 0.25, "gait": 6, "sound": ("minecraft:entity.hoglin.ambient", 0.6),
        "body": [
            (-4.8, 5, -5, 4.8, 12.5, 8, "tan"), (-4.3, 12.5, -1, 4.3, 13.6, 7, "tan"),
            (-4.3, 4.6, -4, 4.3, 5.1, 7, "cream"),
            *[(-4.9, 9.5, z, 4.9, 12.6, z + 1.1, "tan_d") for z in (-2, 1, 4)],
            *[(-4.4, 13.5, z, 4.4, 13.7, z + 1.1, "tan_d") for z in (0.5, 3.5)],
            (-3.3, 4.5, -11, 3.3, 10, -5, "tan"),                                        # head, held low
            (-2.6, 4.5, -14, 2.6, 8.8, -11, "tan"), (-1.8, 4.6, -16, 1.8, 7.4, -14, "tan"),
            (-1.1, 4.8, -17.5, 1.1, 6.9, -16, "grey_d"), (-0.8, 4.2, -17.6, 0.8, 4.9, -16.8, "grey_d"),
            (-1.3, 3.8, -16.5, 1.3, 4.8, -13, "grey_d"),
            (-0.5, 7.4, -15.6, 0.5, 9.2, -14.6, "cream", ("x", -22.5)),                  # nose horn
            *rsym(1.4, 9.5, -11, 2.6, 10.8, -9.4, "cream"),
            *rsym(1.6, 9.8, -18.5, 2.4, 10.6, -11, "white", ("x", 22.5, (2, 10.2, -11))),   # brow horns
            *rsym(1.75, 9.95, -19.5, 2.25, 10.45, -18.5, "tan_d", ("x", 22.5, (2, 10.2, -11))),
            *sym(3.3, 7.7, -9.7, 3.4, 8.5, -8.9, "black"), *sym(3.35, 8.15, -9.6, 3.45, 8.4, -9.35, "white"),
            *sym(2.6, 8.5, -10.2, 3.5, 9.2, -8.4, "tan_d"),
            *rsym(3.2, 5, -9.5, 4.2, 6, -8.5, "cream", ("y", -22.5)),                    # cheek horns
            *frill(),
            (-2.4, 7.5, 8, 2.4, 10.8, 13, "tan"), (-2.5, 10.4, 9.5, 2.5, 10.9, 10.6, "tan_d"),
            (-1.6, 7.3, 13, 1.6, 9.6, 17.5, "tan"), (-0.9, 7, 17.5, 0.9, 8.6, 21, "tan_d"),
        ],
        "legs": [((3.5, 6, -3.5), TRIKE_LEG, 0), ((-3.5, 6, -3.5), TRIKE_LEG, 1),
                 ((3.5, 6, 5), TRIKE_LEG, 1), ((-3.5, 6, 5), TRIKE_LEG, 0)],
    },
    "stegosaurus": {
        "name": "Stegosaurus", "scale": 2.2, "brain": ("polar_bear", 1.25), "pet_scale": 2.0, "hp": 50, "dmg": 6,
        "speed": 0.25, "gait": 6, "sound": ("minecraft:entity.cow.ambient", 0.5),
        "body": [
            (-3.4, 4, -5.5, 3.4, 9, -1, "olive"), (-3.8, 4.8, -2, 3.8, 11.5, 3, "olive"),
            (-3.9, 6, 2, 3.9, 13, 7.5, "olive"), (-3.2, 13, 2.5, 3.2, 13.8, 6.5, "olive"),
            (-3.2, 3.8, -5.2, 3.2, 4.2, -1.2, "cream"), (-3.5, 4.6, -1.8, 3.5, 5, 2.8, "cream"),
            (-3.6, 5.8, 2.2, 3.6, 6.2, 7.2, "cream"),
            *[(-4, 10, z, 4, 12, z + 1, "olive_d") for z in (3, 5.5)],
            (-1.6, 4.2, -9, 1.6, 7.4, -5, "olive"),                                      # neck, low
            (-1.6, 3.2, -12.5, 1.6, 6, -8.5, "olive"), (-1.1, 3.3, -15, 1.1, 5.2, -12.5, "olive_d"),
            (-0.7, 3.4, -15.7, 0.7, 4.6, -15, "grey_d"),
            *sym(1.6, 4.9, -11.4, 1.7, 5.5, -10.8, "black"), *sym(1.2, 5.5, -11.8, 1.75, 5.9, -10.4, "olive_d"),
            *plates(),
            (-2.2, 8, 7, 2.2, 11.8, 12, "olive"), (-1.5, 8.5, 12, 1.5, 10.8, 16.5, "olive"),
            (-0.9, 8.6, 16.5, 0.9, 10, 21, "olive_d"),
            *rsym(0.8, 9, 18.2, 4.8, 9.6, 18.8, "cream", ("z", 22.5, (0.8, 9.3, 18.5))),   # tail spikes
            *rsym(0.6, 8.9, 20, 4.2, 9.5, 20.6, "cream", ("z", 22.5, (0.6, 9.2, 20.3))),
        ],
        "legs": [((2.8, 4.5, -3), STEGO_FRONT, 0), ((-2.8, 4.5, -3), STEGO_FRONT, 1),
                 ((3, 7, 4.5), STEGO_BACK, 1), ((-3, 7, 4.5), STEGO_BACK, 0)],
    },
    "trex": {
        "name": "T-Rex", "scale": 3.2, "brain": ("ravager", 1.4), "pet_scale": 2.8, "hp": 150, "dmg": 12,
        "speed": 0.3, "gait": 7, "sound": ("minecraft:entity.ravager.roar", 0.6), "boss": True,
        "body": [
            (-3.2, 9, -5, 3.2, 15, 4, "brown"), (-3.4, 9.5, 0, 3.4, 15.5, 5, "brown"),
            (-2.8, 7.8, -6, 2.8, 12.5, -2, "brown"),
            (-2.9, 8.7, -5.5, 2.9, 9.2, 3, "cream"), (-2.6, 7.6, -5.8, 2.6, 8, -2.2, "cream"),
            *[(-3.5, 14, z, 3.5, 15.6, z + 1, "brown_d") for z in (-3, -0.5, 2)],
            *[(-0.5, 15.5, z, 0.5, 16.1, z + 0.8, "brown_d") for z in (-3, -1, 1, 3)],
            (-2.2, 11.5, -10, 2.2, 15.5, -4, "brown", ("x", 22.5, (0, 13.5, -4))),      # neck
            (-2.9, 14.4, -16, 2.9, 19, -9, "brown"),                                    # head
            (-2.4, 14.4, -20, 2.4, 18, -16, "brown"), (-2, 14.5, -21, 2, 17.2, -20, "brown"),
            (-3.1, 14.5, -11.5, 3.1, 18, -8.5, "brown"),
            (-1.2, 17.95, -19.5, 1.2, 18.3, -16.5, "brown_d"),
            (-2.7, 12.6, -20.5, 2.7, 14, -9.5, "brown_d"),                              # jaw
            (-2.5, 14, -20, 2.5, 14.4, -10, "pink"),
            *[b for z in (-20.3, -18.8, -17.3, -15.8, -14.3, -12.8) for b in sym(2, 13.7, z, 2.45, 14.4, z + 0.6, "white")],
            (-1.6, 13.7, -21.05, 1.6, 14.4, -20.6, "white"),
            *sym(2.9, 17, -13.6, 3, 17.8, -12.8, "yellow"), *sym(2.95, 17.1, -13.4, 3.05, 17.7, -13.1, "black"),
            *rsym(2.1, 17.8, -15.2, 3.15, 18.8, -12.2, "brown_d", ("x", -22.5)),       # brow
            *sym(2.3, 18.7, -12.6, 3, 19.4, -11.6, "brown_d"),
            *sym(1, 16.6, -21.06, 1.6, 17, -20.95, "black"),
            *rsym(2.6, 9.2, -6.2, 3.4, 11.4, -5, "brown", ("x", 22.5)),                 # tiny arms
            *sym(2.7, 8.6, -8.2, 3.3, 9.4, -6, "brown_d"), *sym(2.75, 8, -8.8, 3.25, 8.8, -8.2, "black"),
            (-2.7, 10.3, 5, 2.7, 14.5, 10, "brown"), (-2.8, 14, 6.5, 2.8, 14.6, 7.5, "brown_d"),   # tail
            (-2, 10.6, 10, 2, 13.6, 15, "brown"), (-2.1, 13.1, 11.5, 2.1, 13.7, 12.5, "brown_d"),
            (-1.4, 10.8, 15, 1.4, 12.8, 19.5, "brown"), (-1.5, 12.4, 16.5, 1.5, 12.9, 17.3, "brown_d"),
            (-0.9, 11, 19.5, 0.9, 12.2, 23, "brown_d"), (-0.5, 11.2, 23, 0.5, 11.9, 24, "brown_d"),
        ],
        "legs": [((2.5, 10, 2), REX_LEG, 0), ((-2.5, 10, 2), REX_LEG, 1)],
    },
}
WILD_ROLL = [("raptor", 40), ("triceratops", 25), ("stegosaurus", 30), ("trex", 5)]
EGG_ROLL = [("raptor", 40), ("triceratops", 28), ("stegosaurus", 27), ("trex", 5)]
SPAWN_EVERY = 20          # slow cycles (10 ticks each): a spawn try every 10 s
SPAWN_PCT = 35
SPAWN_CAP = 4             # wild dinosaurs within 80 blocks of the player
DESPAWN_RANGE = 96
BIOMES = ("#minecraft:is_jungle", "#minecraft:is_savanna", "#minecraft:is_badlands")
EGG_DROP = {"raptor": 0.06, "triceratops": 0.08, "stegosaurus": 0.08}


def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".") + "f"


def transformation(t, s, angle=0.0):
    h = math.radians(angle) / 2
    return (f"{{left_rotation:[{f(math.sin(h))},0f,0f,{f(math.cos(h))}],right_rotation:[0f,0f,0f,1f],"
            f"translation:[{f(t[0])},{f(t[1])},{f(t[2])}],scale:[{f(s)},{f(s)},{f(s)}]}}")


def attach(sp, ctx):
    d = SPECIES[sp]
    if ctx == "pet":
        return ATTACH["wolf"] * d["pet_scale"]
    mob, scale = d["brain"]
    return ATTACH[mob] * scale


def leg_pose(sp, ctx, i, angle):
    d = SPECIES[sp]
    k = d["scale"] / 16
    (hx, hy, hz), _, _ = d["legs"][i]
    return transformation((hx * k, hy * k - attach(sp, ctx), hz * k), d["scale"], angle)


def part_nbt(sp, ctx, part, tags):
    d = SPECIES[sp]
    tr = transformation((0, -attach(sp, ctx), 0), d["scale"]) if part == "body" else leg_pose(sp, ctx, int(part[3:]), 0)
    tag_list = ",".join(f'"{t}"' for t in tags)
    model = f"rpg:dino_{sp}_{part}"
    return (f'{{Tags:[{tag_list}],teleport_duration:2,view_range:3f,item_display:"none",'
            f'item:{{id:"minecraft:paper",count:1,components:{{"minecraft:item_model":"{model}"}}}},'
            f'transformation:{tr}}}')


# ---------------------------------------------------------------- resource pack
def cell_uv(color):
    i = COLOR_INDEX[color]
    return [(i % 8) * 2, (i // 8) * 2, (i % 8) * 2 + 2, (i // 8) * 2 + 2]


# Blockbench coordinates ("bb"): what you see in Blockbench. The model's centre sits on the floor grid at
# (8, 0, 8), head toward -z (north); a leg's hip is at (8, 0, 8) and the leg hangs below the floor.
# A display draws its item around (8, 8, 8), so every model is lifted by 8 on the way into the pack.
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "dino_models")
LIFT = 8


def model_json(boxes, display=None):
    els = []
    for b in boxes:
        x0, y0, z0, x1, y1, z1, c = b[:7]
        el = {"from": [x0 + 8, y0, z0 + 8], "to": [x1 + 8, y1, z1 + 8],
              "faces": {fc: {"uv": cell_uv(c), "texture": "#p"} for fc in ("north", "south", "east", "west", "up", "down")}}
        if len(b) > 7:  # (axis, angle[, origin]); Java allows -45..45 in 22.5 steps
            axis, ang = b[7][0], b[7][1]
            o = b[7][2] if len(b[7]) > 2 else ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
            el["rotation"] = {"angle": ang, "axis": axis, "origin": [o[0] + 8, o[1], o[2] + 8]}
        els.append(el)
    m = {"textures": {"p": "rpg:item/dino_palette", "particle": "rpg:item/dino_palette"}, "elements": els}
    if display:
        m["display"] = display
    return m


def parts(sp):
    d = SPECIES[sp]
    return [("body", d["body"], (0, 0, 0))] + [(f"leg{i}", leg, hip) for i, (hip, leg, _) in enumerate(d["legs"])]


def shifted(b, hx, hy, hz):
    x0, y0, z0, x1, y1, z1, c = b[:7]
    out = (x0 + hx, y0 + hy, z0 + hz, x1 + hx, y1 + hy, z1 + hz, c)
    if len(b) > 7:
        o = b[7][2] if len(b[7]) > 2 else ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        out += ((b[7][0], b[7][1], (o[0] + hx, o[1] + hy, o[2] + hz)),)
    return out


def icon_boxes(sp):
    return [shifted(b, hx, hy, hz) for _, boxes, (hx, hy, hz) in parts(sp) for b in boxes]


def custom_model(sp, part, rp):
    """Your Blockbench model for this part, in bb coordinates, with its textures copied into the pack."""
    path = os.path.join(ART, f"{sp}_{part}.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        m = json.load(fh)
    if "elements" not in m:
        raise SystemExit(f"{path}: no elements (export it from Blockbench as a Java Block/Item model)")
    size = m.pop("texture_size", None)
    if size:  # uvs in texture pixels -> the 0-16 space the merged icon needs
        sx, sy = 16 / size[0], 16 / size[1]
        for el in m["elements"]:
            for face in el.get("faces", {}).values():
                if "uv" in face:
                    u0, v0, u1, v1 = face["uv"]
                    face["uv"] = [u0 * sx, v0 * sy, u1 * sx, v1 * sy]
    for key, ref in list(m.get("textures", {}).items()):
        if ref.startswith("#"):
            continue
        name = ref.replace("\\", "/").rsplit("/", 1)[-1].split(":")[-1]
        if name.endswith(".png"):
            name = name[:-4]
        if name == "dino_palette":
            m["textures"][key] = "rpg:item/dino_palette"
            continue
        src = next((p for p in (os.path.join(ART, "textures", name + ".png"), os.path.join(ART, name + ".png"))
                    if os.path.exists(p)), None)
        if src is None:
            if ":" in ref or "/" in ref:
                continue  # a vanilla texture such as minecraft:block/stone
            raise SystemExit(f"{path}: texture '{ref}' not found; put {name}.png in {ART} or its textures folder")
        out = os.path.join(rp, "assets", "rpg", "textures", "item", "dino")
        os.makedirs(out, exist_ok=True)
        for ext in (".png", ".png.mcmeta"):
            if os.path.exists(src[:-4] + ext):
                shutil.copyfile(src[:-4] + ext, os.path.join(out, name + ext))
        m["textures"][key] = f"rpg:item/dino/{name}"
    m.pop("display", None)
    m.pop("groups", None)
    return m


def moved(m, dx, dy, dz):
    m = json.loads(json.dumps(m))
    for el in m["elements"]:
        for k in ("from", "to"):
            el[k] = [el[k][0] + dx, el[k][1] + dy, el[k][2] + dz]
        if "rotation" in el and "origin" in el["rotation"]:
            o = el["rotation"]["origin"]
            el["rotation"]["origin"] = [o[0] + dx, o[1] + dy, o[2] + dz]
    return m


def check_range(m, name):
    for el in m["elements"]:
        for v in el["from"] + el["to"]:
            if not -16 <= v <= 32:
                raise SystemExit(f"dinosaur model {name} is too big: Minecraft only draws -16..32 in each direction "
                                 f"(in Blockbench: -16..32 sideways, -24..24 up/down). Make it smaller; "
                                 f"the species 'scale' in dinos.py sets its in-game size.")


def merged(models):
    """One model from several (the charm icon): texture keys renamed per part so they can't collide."""
    out = {"textures": {}, "elements": []}
    for j, m in enumerate(models):
        tex = m.get("textures", {})
        for k, ref in tex.items():
            if k == "particle":
                out["textures"].setdefault("particle", ref if not ref.startswith("#") else tex.get(ref[1:], ref))
                continue
            out["textures"][f"{j}_{k}"] = f"#{j}_{ref[1:]}" if ref.startswith("#") else ref
        for el in m["elements"]:
            el = dict(el, faces={fc: dict(face, texture=f"#{j}_{face['texture'][1:]}") if "texture" in face else face
                                 for fc, face in el.get("faces", {}).items()})
            out["elements"].append(el)
    return out


def icon_display(els):
    lo = [min(e["from"][i] for e in els) for i in range(3)]
    hi = [max(e["to"][i] for e in els) for i in range(3)]
    size = max(h - l for l, h in zip(lo, hi))
    g = round(15 / size, 3)
    c = [(l + h) / 2 for l, h in zip(lo, hi)]
    gui = {"rotation": [20, 135, 0], "translation": [0, round(-c[1] * g, 2), 0], "scale": [g, g, g]}
    hand = {"rotation": [0, 90, 0], "translation": [0, 2, 0], "scale": [g * 0.6] * 3}
    return {"gui": gui, "ground": {"translation": [0, 2, 0], "scale": [g * 0.5] * 3},
            "thirdperson_righthand": hand, "firstperson_righthand": hand, "fixed": {"scale": [g, g, g]}}


def palette_texture():
    import random
    from PIL import Image
    rnd = random.Random(11)
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    for name, rgb in PALETTE.items():
        i = COLOR_INDEX[name]
        cx, cy = (i % 8) * 4, (i // 8) * 4
        for y in range(4):
            for x in range(4):
                d = rnd.randint(-9, 9)
                img.putpixel((cx + x, cy + y), tuple(max(0, min(255, v + d)) for v in rgb) + (255,))
    return img


def write_resourcepack(rp):
    tex = os.path.join(rp, "assets", "rpg", "textures", "item")
    os.makedirs(tex, exist_ok=True)
    palette_texture().save(os.path.join(tex, "dino_palette.png"))

    def write(name, model):
        for rel, obj in ((f"models/item/{name}.json", model),
                         (f"items/{name}.json", {"model": {"type": "minecraft:model", "model": f"rpg:item/{name}"}})):
            out = os.path.join(rp, "assets", "rpg", rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(obj, fh, separators=(",", ":"))
    custom = []
    for sp in SPECIES:
        placed = []
        for part, boxes, (hx, hy, hz) in parts(sp):
            m = custom_model(sp, part, rp)
            if m:
                custom.append(f"{sp}_{part}")
            else:
                m = model_json(boxes)
            out = moved(m, 0, LIFT, 0)
            check_range(out, f"{sp}_{part}")
            write(f"dino_{sp}_{part}", out)
            placed.append(moved(m, hx, hy, hz))
        icon = merged(placed)
        icon["display"] = icon_display(icon["elements"])
        write(f"dino_{sp}_icon", moved(icon, 0, LIFT, 0))
    if custom:
        print("custom dinosaur models: " + ", ".join(custom))


def write_starters(folder):
    """The code-drawn models as Blockbench files to start editing from, laid out like a resource pack
    (assets/rpg/...) because that's how Blockbench finds a model's texture."""
    shutil.rmtree(folder, ignore_errors=True)
    models = os.path.join(folder, "assets", "rpg", "models", "item")
    tex = os.path.join(folder, "assets", "rpg", "textures", "item")
    os.makedirs(models)
    os.makedirs(tex)
    palette_texture().save(os.path.join(tex, "dino_palette.png"))
    for sp in SPECIES:
        for part, boxes, _ in parts(sp):
            with open(os.path.join(models, f"{sp}_{part}.json"), "w", encoding="utf-8", newline="\n") as fh:
                json.dump(model_json(boxes), fh, indent=1)
    print(f"starter models in {models}")


def preview(path):
    """Side views of every species at its in-game size (1 block = 32 px)."""
    from PIL import Image, ImageDraw
    px = 32
    img = Image.new("RGB", (8 * px * len(SPECIES), 5 * px), (40, 44, 52))
    dr = ImageDraw.Draw(img)
    for col, (sp, d) in enumerate(SPECIES.items()):
        k = d["scale"] / 16 * px
        ox, oy = col * 8 * px + 4 * px, 5 * px - 4
        for x0, y0, z0, x1, y1, z1, c in sorted((b[:7] for b in icon_boxes(sp)), key=lambda b: b[0]):
            dr.rectangle([ox + z0 * k, oy - y1 * k, ox + z1 * k, oy - y0 * k], fill=PALETTE[c], outline=(0, 0, 0))
        dr.text((col * 8 * px + 6, 6), d["name"], fill=(255, 255, 255))
    img.save(path)


# ---------------------------------------------------------------- data pack
def build(h):
    fn, js, snbt = h["fn"], h["js"], h["snbt"]
    objs = ("rpg.dstep", "rpg.dph")
    fn("dino/load", [*[f"scoreboard objectives add {o} dummy" for o in objs],
                     'bossbar add rpg:trex {"text":"T-Rex","color":"red","bold":true}', "bossbar set rpg:trex color red",
                     "bossbar set rpg:trex style notched_10", f"bossbar set rpg:trex max {SPECIES['trex']['hp']}"])
    fn("dino/uninstall", ["execute as @e[tag=rpg.dwild] run function rpg:dino/remove",
                          "kill @e[type=minecraft:item_display,tag=rpg.dpart]", "bossbar remove rpg:trex",
                          *[f"scoreboard objectives remove {o}" for o in objs]])
    fn("dino/remove", ["execute on passengers run kill @s", "tp @s ~ -400 ~", "kill @s"])

    def egg_components(sp):
        name = SPECIES[sp]["name"] + " Egg" if sp != "random" else "Fossilized Egg"
        lore = ("Right-click to hatch a baby " + SPECIES[sp]["name"] + ".") if sp != "random" else \
            "Something stirs inside. Right-click to hatch it."
        return {"minecraft:item_model": "minecraft:sniffer_egg", "minecraft:item_name": {"text": name, "color": "green"},
                "minecraft:custom_data": {"rpg_egg": True, "rpg_degg": sp}, "minecraft:max_stack_size": 16,
                "minecraft:lore": [{"text": lore, "color": "gray", "italic": False}], **CASTABLE}
    for sp in [*SPECIES, "random"]:
        js(f"data/rpg/loot_table/items/dino_egg_{sp}.json", {"type": "minecraft:command", "pools": [{"rolls": 1, "entries": [
            {"type": "minecraft:item", "name": "minecraft:paper",
             "modifier": {"type": "minecraft:set_components", "components": egg_components(sp)}}]}]})
    fn("admin/give_dino_eggs", [f"loot give @s loot rpg:items/dino_egg_{sp}" for sp in SPECIES])

    def item(name, lo, hi):
        e = {"type": "minecraft:item", "name": f"minecraft:{name}"}
        if hi > 1:
            e["modifier"] = {"type": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": lo, "max": hi}}
        return e
    drops = {"raptor": [("bone", 1, 2), ("chicken", 1, 2)], "triceratops": [("bone", 2, 4), ("beef", 2, 4), ("leather", 1, 3)],
             "stegosaurus": [("bone", 2, 4), ("beef", 2, 4)], "trex": [("bone", 5, 9), ("beef", 4, 8), ("emerald", 3, 6)]}
    for sp, items in drops.items():
        pools = [{"rolls": 1, "entries": [item(*i)]} for i in items]
        egg = {"rolls": 1, "entries": [{"type": "minecraft:loot_table", "value": f"rpg:items/dino_egg_{sp}"}]}
        if sp in EGG_DROP:
            egg["condition"] = {"type": "minecraft:random_chance", "chance": EGG_DROP[sp]}
        js(f"data/rpg/loot_table/entities/dino_{sp}.json", {"type": "minecraft:entity", "pools": pools + [egg]})

    # ---- summoning: wild (at the spot) and pet parts (at the pet wolf, tagged rpg.pnew)
    invis = 'active_effects:[{id:"minecraft:invisibility",duration:-1,amplifier:0b,show_particles:0b,show_icon:0b}]'
    for sp, d in SPECIES.items():
        mob, scale = d["brain"]
        tags = f'"rpg.dino","rpg.dwild","rpg.d_{sp}","rpg.dnew"'
        brain = (f'summon minecraft:{mob} ~ ~ ~ {{Tags:[{tags}],DeathLootTable:"rpg:entities/dino_{sp}",{invis},'
                 f'attributes:[{{id:"minecraft:scale",base:{scale}}},{{id:"minecraft:max_health",base:{d["hp"]}}},'
                 f'{{id:"minecraft:attack_damage",base:{d["dmg"]}}},{{id:"minecraft:movement_speed",base:{d["speed"]}}}],'
                 f'Health:{d["hp"]}f}}')
        parts = ["body", *[f"leg{i}" for i in range(len(d["legs"]))]]
        lines = [brain]
        for p in parts:
            ptags = ["rpg.dpart", "rpg.dnewp"] + (["rpg.dleg", f"rpg.dl{p[3:]}"] if p != "body" else [])
            lines.append("summon minecraft:item_display ~ ~ ~ " + part_nbt(sp, "wild", p, ptags))
        lines += ["execute as @e[type=minecraft:item_display,tag=rpg.dnewp] run ride @s mount @n[tag=rpg.dnew]",
                  "tag @e[tag=rpg.dnewp] remove rpg.dnewp", "tag @e[tag=rpg.dnew] remove rpg.dnew"]
        fn(f"dino/spawn_one/{sp}", lines)
        fn(f"dino/legs/pet_{sp}", [
            *["summon minecraft:item_display ~ ~ ~ " + part_nbt(sp, "pet", f"leg{i}", ["rpg.dpart", "rpg.dleg", f"rpg.dl{i}", "rpg.ally", "rpg.pnew"])
              for i in range(len(d["legs"]))],
            "tag @n[type=minecraft:wolf,tag=rpg.pnew] add rpg.dino", f"tag @n[type=minecraft:wolf,tag=rpg.pnew] add rpg.dp_{sp}"])
        # the record a tamed or hatched one gets (merged into storage rpg:tmp pt)
        rec = {"type": "minecraft:item_display", "name": sp, "dino": sp, "tkey": f"rpg.dino.{sp}", "fb": d["name"],
               "egg": f"rpg:dino_{sp}_icon", "bscale": d["pet_scale"], "bhp": min(d["hp"] * 10, 1000), "bdmg": d["dmg"] * 10}
        fn(f"dino/record/{sp}", [
            f"data modify storage rpg:tmp pt merge value {snbt(rec)}",
            f"data modify storage rpg:tmp pt.nbt set value {part_nbt(sp, 'pet', 'body', [])}",
        ])
        # gait: two poses swing opposite pairs of legs, rest when standing still
        for ctx in ("wild", "pet"):
            for ph in (0, 1, 2):
                pose = []
                for i, (_, _, group) in enumerate(d["legs"]):
                    ang = 0 if ph == 0 else (SWING_DEG if (ph == 1) == (group == 0) else -SWING_DEG)
                    pose.append(f"execute on passengers if entity @s[tag=rpg.dl{i}] run data merge entity @s "
                                f"{{start_interpolation:0,interpolation_duration:{d['gait']},transformation:{leg_pose(sp, ctx, i, ang)}}}")
                fn(f"dino/pose/{ctx}_{sp}_{ph}", pose)
            fn(f"dino/gait/{ctx}_{sp}", [
                "execute store result score #mx rpg.tmp run data get entity @s Motion[0] 1000",
                "execute store result score #mz rpg.tmp run data get entity @s Motion[2] 1000",
                "scoreboard players operation #mx rpg.tmp *= #mx rpg.tmp",
                "scoreboard players operation #mz rpg.tmp *= #mz rpg.tmp",
                "scoreboard players operation #mx rpg.tmp += #mz rpg.tmp",
                f"execute if score #mx rpg.tmp matches ..30 if score @s rpg.dph matches 1.. run function rpg:dino/pose/{ctx}_{sp}_0",
                "execute if score #mx rpg.tmp matches ..30 run return run scoreboard players set @s rpg.dph 0",
                "scoreboard players add @s rpg.dstep 1",
                f"execute if score @s rpg.dstep matches ..{d['gait'] - 1} if score @s rpg.dph matches 1.. run return 0",
                "scoreboard players set @s rpg.dstep 0",
                "execute if score @s rpg.dph matches 1 run return run function rpg:dino/step_b",
                f"function rpg:dino/pose/{ctx}_{sp}_1",
                "scoreboard players set @s rpg.dph 1",
            ])
    step_b = []
    for sp in SPECIES:
        step_b.append(f"execute if entity @s[tag=rpg.dwild,tag=rpg.d_{sp}] run function rpg:dino/pose/wild_{sp}_2")
        step_b.append(f"execute if entity @s[tag=rpg.ally,tag=rpg.dp_{sp}] run function rpg:dino/pose/pet_{sp}_2")
    fn("dino/step_b", [*step_b, "scoreboard players set @s rpg.dph 2"])
    fn("dino/pet_gait", [f"execute if entity @s[tag=rpg.dp_{sp}] run return run function rpg:dino/gait/pet_{sp}" for sp in SPECIES])
    fn("dino/pet_legs", ["$function rpg:dino/legs/pet_$(dino)"])
    fn("dino/record_of", [f"execute if entity @s[tag=rpg.d_{sp}] run return run function rpg:dino/record/{sp}" for sp in SPECIES])

    # ---- every tick: wild brains
    fn("dino/tick", ["execute as @e[tag=rpg.dwild] at @s run function rpg:dino/wild_tick"])
    fn("dino/wild_tick", [
        "execute if data entity @s {Health:0.0f} run return run function rpg:dino/die",
        "execute rotated ~ 0 on passengers run rotate @s facing ^ ^ ^8",
        *[f"execute if entity @s[tag=rpg.d_{sp}] run return run function rpg:dino/gait/wild_{sp}" for sp in SPECIES],
    ])
    fn("dino/die", ["execute on passengers run kill @s", "particle minecraft:poof ~ ~1 ~ 0.8 0.8 0.8 0.05 25",
                    "tag @s remove rpg.dwild"])

    # ---- every 10 ticks: tidy up, despawn, boss bar, ambient sounds, spawning
    roll_lines = []
    acc = 0
    for sp, w in WILD_ROLL:
        acc += w
        roll_lines.append(f"execute if score #r rpg.tmp matches ..{acc} run return run data modify storage rpg:tmp dsp.sp set value \"{sp}\"")
    fn("dino/roll_wild", roll_lines)
    fn("dino/slow", [
        "execute as @e[type=minecraft:item_display,tag=rpg.dpart] run function rpg:dino/orphan",
        f"execute as @e[tag=rpg.dwild] at @s unless entity @a[distance=..{DESPAWN_RANGE}] run function rpg:dino/remove",
        "bossbar set rpg:trex players",
        "execute as @e[tag=rpg.dwild,tag=rpg.d_trex,limit=1] at @s run function rpg:dino/bossbar",
        *[f"execute as @e[tag=rpg.dwild,tag=rpg.d_{sp}] at @s if predicate rpg:dino_chatter run playsound {d['sound'][0]} hostile @a[distance=..40] ~ ~ ~ "
          f"{2 if d.get('boss') else 1} {d['sound'][1]}" for sp, d in SPECIES.items()],
        "scoreboard players add #dspawn rpg.tmp 1",
        f"execute if score #dspawn rpg.tmp matches {SPAWN_EVERY}.. run function rpg:dino/spawn_round",
    ])
    js("data/rpg/predicate/dino_chatter.json", {"type": "minecraft:random_chance", "chance": 0.03})
    fn("dino/orphan", ["scoreboard players set #r rpg.tmp 0", "execute store success score #r rpg.tmp on vehicle if entity @s[tag=rpg.dino]",
                       "execute unless score #r rpg.tmp matches 1 run kill @s"])
    fn("dino/bossbar", ["bossbar set rpg:trex players @a[distance=..48]",
                        "execute store result bossbar rpg:trex value run data get entity @s Health"])
    fn("dino/spawn_round", ["scoreboard players set #dspawn rpg.tmp 0",
                            "execute as @a[gamemode=!spectator,gamemode=!creative] at @s run function rpg:dino/spawn_try"])
    fn("dino/spawn_try", [
        "scoreboard players set #ok rpg.tmp 0",
        *[f"execute if biome ~ ~ ~ {b} run scoreboard players set #ok rpg.tmp 1" for b in BIOMES],
        "execute unless score #ok rpg.tmp matches 1 run return 0",
        "execute store result score #n rpg.tmp if entity @e[tag=rpg.dwild,distance=..80]",
        f"execute if score #n rpg.tmp matches {SPAWN_CAP}.. run return 0",
        "execute store result score #r rpg.tmp run random value 1..100",
        f"execute if score #r rpg.tmp matches {SPAWN_PCT + 1}.. run return 0",
        "execute store result score #r rpg.tmp run random value 1..100",
        "function rpg:dino/roll_wild",
        'execute if data storage rpg:tmp dsp{sp:"trex"} if entity @e[tag=rpg.d_trex,distance=..200] run data modify storage rpg:tmp dsp.sp set value "raptor"',
        "execute store result storage rpg:tmp dsp.x int 1 run random value 20..40",
        "execute store result storage rpg:tmp dsp.z int 1 run random value -40..40",
        "execute store result score #r rpg.tmp run random value 0..1",
        "execute if score #r rpg.tmp matches 1 store result storage rpg:tmp dsp.x int -1 run data get storage rpg:tmp dsp.x",
        "execute store result score #r rpg.tmp run random value 0..1",
        "execute if score #r rpg.tmp matches 1 run function rpg:dino/swap_xz",
        "function rpg:dino/spawn_at with storage rpg:tmp dsp",
    ])
    fn("dino/swap_xz", ["data modify storage rpg:tmp dsp.t set from storage rpg:tmp dsp.x",
                        "data modify storage rpg:tmp dsp.x set from storage rpg:tmp dsp.z",
                        "data modify storage rpg:tmp dsp.z set from storage rpg:tmp dsp.t"])
    fn("dino/spawn_at", ["$execute positioned ~$(x) ~ ~$(z) positioned over motion_blocking_no_leaves run function rpg:dino/spawn_here/$(sp)"])
    for sp, d in SPECIES.items():
        pack = {"raptor": 3, "triceratops": 2, "stegosaurus": 2, "trex": 1}[sp]
        lines = ["execute if block ~ ~-1 ~ #minecraft:replaceable run return 0",
                 "execute unless block ~ ~ ~ #minecraft:replaceable run return 0",
                 f"function rpg:dino/spawn_one/{sp}"]
        for extra in range(1, pack):
            lines.append(f"execute if predicate rpg:dino_pack positioned ~{extra * 2} ~ ~{extra} positioned over motion_blocking_no_leaves "
                         f"run function rpg:dino/spawn_one/{sp}")
        fn(f"dino/spawn_here/{sp}", lines)
    js("data/rpg/predicate/dino_pack.json", {"type": "minecraft:random_chance", "chance": 0.6})
    fn("admin/spawn_dino", ["$execute positioned ^ ^ ^6 positioned over motion_blocking_no_leaves run function rpg:dino/spawn_one/$(sp)"])

    # ---- eggs: right-click to hatch a pet
    js("data/rpg/advancement/dino/egg.json", {
        "criteria": {"use": {"trigger": "minecraft:using_item", "conditions": {
            "item": {"predicates": {"minecraft:custom_data": "{rpg_egg:1b}"}}}}},
        "rewards": {"function": "rpg:dino/egg_use"}})
    hatch_roll, acc = [], 0
    for sp, w in EGG_ROLL:
        acc += w
        hatch_roll.append(f'execute if score #r rpg.tmp matches ..{acc} run return run data modify storage rpg:tmp de.sp set value "{sp}"')
    fn("dino/roll_egg", ["execute store result score #r rpg.tmp run random value 1..100", *hatch_roll])
    egg_path = 'components."minecraft:custom_data".rpg_degg'
    fn("dino/egg_use", [
        "advancement revoke @s only rpg:dino/egg",
        "execute if score @s rpg.tuse matches 1.. run return run scoreboard players set @s rpg.tuse 3",
        "scoreboard players set @s rpg.tuse 3",
        f"execute if items entity @s weapon.mainhand *[minecraft:custom_data~{{rpg_egg:1b}}] run data modify storage rpg:tmp de.sp set from entity @s SelectedItem.{egg_path}",
        f"execute unless items entity @s weapon.mainhand *[minecraft:custom_data~{{rpg_egg:1b}}] run data modify storage rpg:tmp de.sp set from entity @s equipment.offhand.{egg_path}",
        'execute if data storage rpg:tmp de{sp:"random"} run function rpg:dino/roll_egg',
        "execute unless entity @s[gamemode=creative] run clear @s *[minecraft:custom_data~{rpg_egg:1b}] 1",
        "function rpg:dino/hatch with storage rpg:tmp de",
    ])
    fn("dino/hatch", [  # as the player, $(sp)
        "data modify storage rpg:tmp pt set value {lvl:1,xp:0,hp:0f,fainted:0b,at:0,off:0,out:0}",
        "scoreboard players add #pu rpg.const 1",
        "execute store result storage rpg:tmp pt.uid int 1 run scoreboard players get #pu rpg.const",
        "$function rpg:dino/record/$(sp)",
        "data modify storage rpg:pets all append from storage rpg:tmp pt",
        "function rpg:pet/give_charm with storage rpg:tmp pt",
        "recipe give @s rpg:royal_jelly",
        "particle minecraft:item{item:\"minecraft:sniffer_egg\"} ~ ~1.2 ~ 0.3 0.3 0.3 0.1 20",
        "playsound minecraft:block.sniffer_egg.hatch player @a[distance=..16] ~ ~ ~ 1 1",
        "function rpg:dino/hatch_msg with storage rpg:tmp pt",
    ])
    fn("dino/hatch_msg", ["$tellraw @s " + snbt([
        {"text": "✦ It hatched! ", "color": "green", "bold": True},
        {"text": "A baby ", "color": "gray", "bold": False}, {"text": "$(fb)", "color": "white", "bold": False},
        {"text": " is bound to a Pet Charm: right-click the charm to summon it.", "color": "gray", "bold": False}])])


if __name__ == "__main__":
    # python dinos.py starter  -> art/dino_models/starter/ (Blockbench files of the current models)
    if sys.argv[1:] == ["starter"]:
        write_starters(os.path.join(ART, "starter"))
    else:
        print("usage: python dinos.py starter")
