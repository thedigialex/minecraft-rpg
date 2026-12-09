"""Sky Mount creatures: an invisible happy ghast carries the rider, item displays draw the creature.

Each creature = a body model and two wing models (hinge at the model origin, so they can flap).
Boxes are in model pixels relative to the model centre; heads point to -z (the display's facing).
"""
import json
import os

SCALE = 2.0                       # display scale: 1 model pixel = 1/8 block
BIG_SCALE = 2.6                   # dragons
BODY_Y = 1.9                      # body centre above the ghast's feet (rider sits just above)
GHAST_SCALE = 0.6
# A happy ghast seats passengers in order: front, right, back, left, 1.7 blocks out at scale 1 (EntityTypes).
# The rider takes the front seat and the creature's anchor the right one.
SEAT_Y = 4 * GHAST_SCALE
SEAT_REACH = 1.7 * GHAST_SCALE
SEAT_FWD = 0.3                    # creature drawn this far ahead of the rider, so they sit behind the shoulders
HINGE_PX = (4.96, 2, 2)           # wing shoulder from the body centre: sideways, up, forward (model pixels)
DRAGON_SADDLE_PX = 5.5            # top of a dragon's saddle above its body centre
FLAP_DEG = 28
FLAP_TICKS = 10
CLASS_CREATURE = {"warrior": "griffin", "mage": "drake", "hunter": "hawk"}

PALETTE = {
    "tawny": (176, 120, 56), "tawny_d": (130, 84, 36), "white": (236, 232, 222), "white_d": (196, 190, 178),
    "gold": (232, 184, 48), "beak": (240, 190, 60), "black": (24, 20, 20), "red": (170, 34, 40), "red_l": (210, 60, 60),
    "steel": (170, 176, 186),
    "purple": (96, 52, 150), "purple_d": (64, 32, 104), "lavender": (176, 140, 220), "magenta": (190, 80, 200),
    "membrane": (140, 70, 170), "cyan": (60, 230, 255), "horn": (230, 210, 150),
    "brown": (120, 80, 44), "brown_d": (84, 54, 28), "brown_l": (164, 116, 70), "cream": (238, 226, 196),
    "amber": (240, 170, 30), "talon": (230, 190, 70), "leather": (140, 92, 50), "tipdark": (50, 38, 30),
}
DRAGON_COLORS = {  # variant -> (main, dark, belly, membrane, eyes)
    "red": ((176, 36, 30), (104, 18, 20), (236, 168, 72), (206, 76, 44), (255, 214, 60)),
    "green": ((62, 128, 54), (30, 72, 34), (196, 206, 98), (104, 158, 70), (230, 255, 90)),
    "white": ((226, 234, 240), (138, 166, 192), (184, 222, 242), (168, 208, 236), (70, 200, 255)),
}
for _v, _cols in DRAGON_COLORS.items():
    for _role, _rgb in zip(("main", "dark", "belly", "memb", "eye"), _cols):
        PALETTE[f"d{_v}_{_role}"] = _rgb
COLOR_INDEX = {name: i for i, name in enumerate(PALETTE)}


def part_offsets(big):
    """Display scale and each part's offset from the anchor (left, up, forward), in blocks: placed around the rider,
    who sits SEAT_REACH ahead of the ghast while the anchor sits SEAT_REACH to its right."""
    s = BIG_SCALE if big else SCALE
    cy = (SEAT_Y + 0.1 - DRAGON_SADDLE_PX * s / 16) if big else BODY_Y
    hx, hy, hz = (v * s / 16 for v in HINGE_PX)
    up, x, z = cy - SEAT_Y, SEAT_REACH, SEAT_REACH + SEAT_FWD
    return s, {"body": (x, up, z), "wing_r": (x - hx, up + hy, z + hz), "wing_l": (x + hx, up + hy, z + hz)}


def sym(x0, y0, z0, x1, y1, z1, c):
    """A box and its mirror across x = 0."""
    return [(x0, y0, z0, x1, y1, z1, c), (-x1, y0, z0, -x0, y1, z1, c)]


def rot_of(b):
    """A box's rotation as (axis, angle, origin), or None. Boxes may carry (axis, angle[, origin]) as an 8th item;
    Java models allow one axis and -45..45 in 22.5 steps, and the origin defaults to the box centre."""
    if len(b) < 8:
        return None
    x0, y0, z0, x1, y1, z1 = b[:6]
    return b[7][0], b[7][1], (b[7][2] if len(b[7]) > 2 else ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))


def mirror_box(b):
    x0, y0, z0, x1, y1, z1, c = b[:7]
    out = (-x1, y0, z0, -x0, y1, z1, c)
    r = rot_of(b)
    if r:  # turns about y or z run the other way in the mirror
        out += ((r[0], r[1] if r[0] == "x" else -r[1], (-r[2][0], r[2][1], r[2][2])),)
    return out


def rsym(x0, y0, z0, x1, y1, z1, c, rot=None):
    """sym() for a box that may be rotated."""
    b = (x0, y0, z0, x1, y1, z1, c) + ((rot,) if rot else ())
    return [b, mirror_box(b)]


# Flying poses: legs tucked back, heads up, tails streaming behind. Fierce faces come from small eyes
# under a brow ridge slanting down toward the beak or snout.
GRIFFIN = {
    "body": [
        (-4.5, -3.5, -6, 4.5, 3.8, 9, "tawny"),
        *sym(3.8, -3, 3, 5, 3, 9, "tawny"),                         # lion haunches
        (-5, -4.2, -10, 5, 4.2, -5, "white"),                      # feathered chest
        (-4.2, -5, -9.5, 4.2, -3.8, -5.5, "white_d"),
        (-3, 0, -13, 3, 6.5, -8.5, "white", ("x", 22.5, (0, 3, -8.5))),   # neck
        (-3.2, 3.5, -11, 3.2, 8, -9.5, "white_d"),                 # nape ruff
        (-2.8, 4.5, -17, 2.8, 10, -11.5, "white"),                 # head
        (-1.6, 5.5, -19.5, 1.6, 8.6, -16.8, "beak"),
        (-1.2, 4.6, -21, 1.2, 8, -19.5, "beak"),
        (-0.9, 3.6, -21.2, 0.9, 4.8, -20.2, "tipdark"),            # hooked tip
        (-1.2, 4.6, -19.3, 1.2, 5.6, -17, "beak"),                 # lower beak
        *sym(2.8, 7.4, -15.4, 2.9, 8.3, -14.3, "gold"), *sym(2.85, 7.5, -15.1, 2.95, 8.2, -14.7, "black"),
        *rsym(2, 8.3, -16.2, 3.05, 9.1, -13.6, "white_d", ("x", -22.5)),   # brow
        *rsym(1.4, 9.5, -12.5, 2.6, 10.5, -9, "white_d", ("x", -22.5)),    # ear tufts, swept back
        *rsym(1.2, -6.5, -8.5, 3.4, -3.2, -6, "white_d", ("x", -22.5, (2.3, -3.5, -7.2))),   # eagle legs
        *sym(1.1, -8.2, -6.6, 3.5, -6.4, -3.6, "talon"), *sym(1.3, -8.4, -3.8, 3.3, -7.6, -3, "black"),
        *rsym(1.8, -6.5, 4.5, 4.4, -2, 8.5, "tawny_d", ("x", -22.5, (3.1, -2, 6.5))),       # lion legs
        *sym(1.8, -7.6, 7.4, 4.4, -6, 11, "tawny_d"), *sym(1.9, -7.7, 10.8, 4.3, -6.6, 11.5, "tipdark"),
        (-1.1, 0.2, 9, 1.1, 2.4, 16, "tawny", ("x", -22.5, (0, 1.3, 9))),  # tail
        (-0.9, 3.1, 15.3, 0.9, 4.9, 20, "tawny"), (-1.6, 2.6, 19.5, 1.6, 5.4, 23, "tawny_d"),
        (-5, 3.8, -0.6, 5, 4.8, 6.4, "red"),                       # war saddle, behind the shoulders
        *sym(4.95, 2.8, -0.6, 5.15, 4, 6.4, "gold"),
        (-1.5, 4.8, -0.8, 1.5, 5.8, 0, "gold"), (-3, 4.8, 5.8, 3, 5.6, 6.6, "red_l"),
    ],
    "wing": [
        (0, -1, -5, 8, 1.5, 6, "tawny"),
        (8, -0.75, -4, 15, 1.25, 7, "white_d"),
        (4, -0.9, 6, 15, 1.1, 9, "white_d"),                       # trailing feathers
        (15, -0.5, -3, 23, 1, 1, "white"),                          # splayed primaries
        (15, -0.5, 1.4, 22, 1, 4.4, "white"),
        (15, -0.5, 4.8, 20, 1, 7.8, "white_d"),
        (0, -1.2, -6, 16, 1.6, -4, "gold"),                         # leading edge
    ],
}

DRAKE = {
    "body": [
        (-4.5, -3.5, -7, 4.5, 3.8, 8, "purple"),
        (-4.8, -3.8, -9, 4.8, 3.5, -5, "purple"),                  # chest
        *[(-3.6, -4.4, z, 3.6, -3.4, z + 2.6, "lavender") for z in (-8.5, -5.5, -2.5, 0.5, 3.5)],  # belly plates
        (-2.4, -0.5, -13, 2.4, 4, -7.5, "purple", ("x", 22.5, (0, 1.7, -7.5))),   # neck
        (-2, 3.6, -16, 2, 7.6, -11.5, "purple", ("x", 22.5, (0, 5.6, -11.5))),
        (-0.5, 3.5, -7.5, 0.5, 5, -6, "magenta"),
        (-2.8, 6.5, -20, 2.8, 11, -15, "purple"),                  # head
        (-2.1, 6.6, -24, 2.1, 9.6, -20, "purple_d"),               # snout
        (-2.2, 5.2, -23.5, 2.2, 6.6, -16, "purple_d"),             # jaw
        (-2, 6.4, -23.6, 2, 6.7, -16.5, "red"),
        *[b for z in (-23.2, -21.8, -20.4, -19) for b in sym(1.7, 6.2, z, 2.15, 6.9, z + 0.5, "white")],
        (-1.4, 5.9, -24, 1.4, 6.8, -23.6, "white"),                # fangs
        *sym(0.8, 9.6, -23.6, 1.4, 9.7, -22.8, "black"),            # nostrils
        *sym(2.8, 9, -18.6, 2.9, 9.7, -17.2, "cyan"),               # glowing eyes
        *rsym(1.9, 9.7, -19.6, 3, 10.6, -16.4, "purple_d", ("x", -22.5)),
        *rsym(1.4, 10.2, -16.5, 2.6, 11.4, -9.5, "horn", ("x", -22.5, (2, 10.8, -16))),     # swept-back horns
        *rsym(2.4, 9.2, -15.5, 3.2, 10, -11, "horn", ("x", -22.5, (2.8, 9.6, -15.5))),
        *sym(2.8, 7.2, -16, 3.6, 7.8, -14.2, "horn"),
        *rsym(1.2, -6.5, -6.5, 3.2, -3, -4, "purple_d", ("x", -22.5, (2.2, -3.3, -5.2))),   # legs, tucked
        *sym(1, -8, -5.8, 3.4, -6.4, -3.2, "purple_d"), *sym(1.1, -8.2, -6.4, 3.3, -7.4, -5.6, "horn"),   # toes forward
        *rsym(1.8, -6.5, 3.5, 4.2, -2, 7.5, "purple_d", ("x", -22.5, (3, -2, 5.5))),
        *sym(1.8, -7.6, 4.4, 4.2, -6, 8, "purple_d"), *sym(1.9, -7.8, 3.8, 4.1, -7, 4.6, "horn"),
        (-2, -1, 8, 2, 2.4, 14, "purple"), (-1.5, -0.6, 14, 1.5, 1.8, 19, "purple"),       # tail
        (-1, -0.2, 19, 1, 1.2, 23, "purple_d"), (-2.6, -0.1, 21.5, 2.6, 1.1, 24, "magenta"),
        (-0.4, 2.4, 9, 0.4, 3.4, 10.4, "magenta"), (-0.35, 1.8, 14.5, 0.35, 2.7, 15.7, "magenta"),
        (-0.3, 1.2, 19.3, 0.3, 2, 20.3, "magenta"),
        (-5, 3.8, 0.4, 5, 4.8, 6.4, "lavender"),                   # arcane cushion
        (-5.1, 4.2, 0.3, 5.1, 4.9, 0.8, "gold"), (-5.1, 4.2, 6, 5.1, 4.9, 6.5, "gold"),
    ],
    "wing": [
        (0, -0.5, -6, 22, 1, -4.5, "purple_d"),                   # arm bone
        (0, -0.25, -4.5, 20, 0.5, 6, "membrane"),
        (6, -0.4, -4.5, 7, 0.6, 9, "purple_d"),                   # fingers
        (13, -0.4, -4.5, 14, 0.6, 8, "purple_d"),
        (20, -0.4, -6, 21, 0.6, 6, "purple_d"),
        (7, -0.25, 6, 13, 0.5, 8, "membrane"),
        (14, -0.25, 6, 20, 0.5, 7, "membrane"),
        (22, -0.5, -7, 24, 1, -5, "horn"),                        # claw
    ],
}

HAWK = {
    "body": [
        (-4.5, -3.5, -7, 4.5, 3.8, 6, "brown"),
        (-4.2, -4.5, -9, 4.2, 3, -5, "cream"),                     # pale chest
        (-3.2, -4.6, -5, 3.2, -3.4, 3, "cream"),
        (-2.8, 1.5, -13.5, 2.8, 7.5, -8, "brown"),                 # head
        (-2.3, 7.5, -13, 2.3, 8.3, -8.8, "brown_d"),
        (-2.9, 1.4, -13.6, 2.9, 3.8, -9.5, "cream"),               # throat
        *sym(2.85, 3, -12.5, 2.95, 5.6, -11.5, "brown_d"),          # cheek stripe
        (-1.3, 3.6, -15.5, 1.3, 6.2, -13.5, "beak"),
        (-1.35, 5.6, -14.4, 1.35, 6.3, -13.4, "gold"),
        (-0.9, 2.6, -16.8, 0.9, 5.6, -15.5, "beak"),
        (-0.7, 2.2, -17, 0.7, 3.2, -16, "tipdark"),                # hooked tip
        *sym(2.8, 5, -12.6, 2.9, 6.2, -11.2, "amber"), *sym(2.85, 5.2, -12.3, 2.95, 6, -11.7, "black"),
        *rsym(1.8, 6.2, -13.4, 3, 7, -10.6, "brown_d", ("x", -22.5)),   # brow
        (-4.5, -1, 6, 4.5, 1, 11, "brown_l"),                      # tail fan
        (-5.5, -0.9, 11, 5.5, 0.9, 16.5, "brown_l"),
        (-4.6, -1.05, 8.5, 4.6, 1.05, 9.3, "brown_d"), (-5.6, -1, 14.8, 5.6, 1, 15.8, "tipdark"),
        *sym(1, -5.5, -1, 3, -3, 2, "cream"),                       # feathered legs, talons tucked back
        *sym(1.1, -6.5, 1.5, 2.9, -5.3, 5, "talon"), *sym(1.2, -6.8, 4.8, 2.8, -5.8, 5.6, "black"),
        (-5, 3.8, -0.6, 5, 4.8, 5.4, "leather"),                   # leather saddle
        (-0.5, 4.6, -0.7, 0.5, 5.1, 5.5, "brown_d"),
    ],
    "wing": [
        (0, -1, -5, 8, 1.5, 5, "brown"),
        (8, -0.75, -5, 15, 1.25, 6, "brown_l"),
        (4, -0.85, 5, 15, 1.35, 8, "brown_d"),                     # trailing feathers
        (15, -0.5, -4, 24, 1, -0.5, "brown"), (22.5, -0.55, -4, 24, 1.05, -0.5, "tipdark"),   # splayed primaries
        (15, -0.5, -0.2, 23, 1, 3.2, "brown"), (21.5, -0.55, -0.2, 23, 1.05, 3.2, "tipdark"),
        (15, -0.5, 3.5, 21, 1, 6.8, "brown"), (19.5, -0.55, 3.5, 21, 1.05, 6.8, "tipdark"),
        (0, -1.2, -6, 18, 1.6, -4, "cream"),                       # leading edge
    ],
}


def dragon(v, saddle=True):
    """A four-legged dragon: heavier than the drake, spined, with a bladed tail. The boss uses it without the saddle."""
    m, d, b, w, e = (f"d{v}_{r}" for r in ("main", "dark", "belly", "memb", "eye"))
    body = [
        (-5, -4, -7, 5, 4.5, 7, m),                               # torso
        (-5.5, -4.5, -10, 5.5, 4, -5, m),                          # chest
        *[(-4, -5, z, 4, -4, z + 2.6, b) for z in (-9.5, -6.5, -3.5, -0.5, 2.5)],   # belly plates
        (-3, -0.5, -14, 3, 4.5, -9, m, ("x", 22.5, (0, 2, -9))),   # neck
        (-2.6, 3, -17.5, 2.6, 7.5, -13, m, ("x", 22.5, (0, 5.2, -13))),
        (-2, 0.5, -13.5, 2, 2.5, -9.5, b, ("x", 22.5, (0, 2, -9))),   # throat
        (-3.2, 6, -21, 3.2, 11, -16.5, m),                          # head
        (-2.4, 6.4, -24, 2.4, 9.6, -21, m),                         # snout
        (-2.6, 4.6, -23.8, 2.6, 6.4, -17, d),                       # jaw
        (-2.3, 6.3, -23.6, 2.3, 6.6, -17.5, "red"),
        *[bx for z in (-23.2, -21.6, -20) for bx in sym(1.9, 6, z, 2.4, 6.9, z + 0.5, "white")],   # teeth
        *sym(0.9, 9.6, -23.6, 1.6, 9.7, -22.6, "black"),             # nostrils
        *sym(3.2, 9, -19.6, 3.3, 9.9, -18, e),                       # eyes
        *rsym(2.2, 9.8, -20.4, 3.3, 10.8, -17.2, d, ("x", -22.5)),   # brow
        *rsym(1.6, 10.4, -18.5, 2.8, 11.8, -10, "horn", ("x", -22.5, (2.2, 11, -18.5))),   # long horns
        *rsym(2.8, 8.8, -17.5, 3.8, 9.8, -13, "horn", ("x", -22.5, (3.3, 9.3, -17.5))),
        *sym(3.2, 6.6, -19, 4.2, 7.4, -17, "horn"),                  # cheek spikes
        *[(-0.6, 4.5, z, 0.6, 6.2, z + 1.6, d) for z in ((-4, -0.5, 3, 6.5) if not saddle else (-8.5, 7))],   # back spines
        (-0.5, 7.4, -15.5, 0.5, 8.8, -14, d), (-0.5, 4.4, -11.5, 0.5, 5.8, -10, d),
        *rsym(1.6, -7, -8, 4, -3, -4.8, d, ("x", -22.5, (2.8, -3.2, -6.4))),    # forelegs, tucked
        *sym(1.4, -8.6, -7.6, 4.2, -7, -4.4, d), *sym(1.6, -8.9, -8.4, 4, -8, -7.4, "horn"),
        *rsym(2.4, -7, 2.5, 5.4, -1, 7, d, ("x", -22.5, (3.9, -1, 4.8))),        # haunches
        *sym(2.2, -8.6, 3.6, 5.4, -7, 8.2, d), *sym(2.4, -8.9, 2.8, 5.2, -8, 3.8, "horn"),
        (-2.6, -1, 7, 2.6, 3, 13, m), (-2, -0.6, 13, 2, 2.4, 18, m),   # tail
        (-1.3, -0.2, 18, 1.3, 1.7, 22, d),
        (-3, 0, 20.5, 3, 1.2, 24, w), (-0.5, 1.2, 21, 0.5, 2.6, 23.5, d),   # tail blade
        *[(-0.5, h, z, 0.5, h + 1.4, z + 1.4, d) for h, z in ((3, 9), (2.4, 14.5), (1.7, 19))],
    ]
    if saddle:
        body += [(-5.6, 4.5, -2.6, 5.6, 5.5, 4.4, "leather"),     # riding saddle behind the shoulders
                 *sym(5.5, 2.6, -2.6, 5.7, 4.6, 4.4, "gold"),
                 (-1.6, 5.5, -2.8, 1.6, 6.5, -2, "gold"), (-3.2, 5.5, 3.8, 3.2, 6.3, 4.6, "leather"),
                 *sym(5.6, -1, 0, 5.8, 2.6, 1, "brown_d")]          # straps
    wing = [
        (0, -0.6, -6.5, 23, 1, -4.8, d),                            # arm bone
        (0, -0.25, -4.8, 21.5, 0.5, 8, w),                          # membrane
        (7, -0.4, -4.8, 8, 0.6, 11.5, d),                           # fingers
        (14, -0.4, -4.8, 15, 0.6, 10.5, d),
        (21, -0.4, -4.8, 22, 0.6, 8.5, d),
        (8, -0.25, 8, 14, 0.5, 11, w), (15, -0.25, 8, 21, 0.5, 9.5, w),
        (1, -0.25, 8, 7, 0.5, 10, w),
        (22, -0.5, -7.5, 24, 1, -5.5, "horn"),                      # thumb claw
        (0, -1, -6.5, 4, 1.4, -2, m),                                # shoulder
    ]
    return {"body": body, "wing": wing}


DRAGONS = ("red", "green", "white")
CREATURES = {"griffin": GRIFFIN, "drake": DRAKE, "hawk": HAWK, **{f"dragon_{v}": dragon(v) for v in DRAGONS}}
BIG = {f"dragon_{v}" for v in DRAGONS}                    # drawn at BIG_SCALE, fly faster, breathe
SPEED, BIG_SPEED = 0.1, 0.14                                # flying_speed; a happy ghast's own is 0.05


def summon_args(c, harness):
    """Arguments for class/mount/summon."""
    big = c in BIG
    return f'{{harness:"{harness}",creature:"{c}",speed:{BIG_SPEED if big else SPEED},big:{int(big)}}}'


def mirror(boxes):
    return [mirror_box(b) for b in boxes]


def parts(creature):
    d = CREATURES[creature]
    return {"body": d["body"], "wing_r": d["wing"], "wing_l": mirror(d["wing"])}


def cell_uv(color):
    i = COLOR_INDEX[color]
    return [(i % 8) * 2, (i // 8) * 2, (i % 8) * 2 + 2, (i // 8) * 2 + 2]


def model_json(boxes, texture):
    els = []
    for b in boxes:
        x0, y0, z0, x1, y1, z1, c = b[:7]
        uv = cell_uv(c)
        el = {"from": [x0 + 8, y0 + 8, z0 + 8], "to": [x1 + 8, y1 + 8, z1 + 8],
              "faces": {f: {"uv": uv, "texture": "#p"} for f in ("north", "south", "east", "west", "up", "down")}}
        r = rot_of(b)
        if r:
            el["rotation"] = {"angle": r[1], "axis": r[0], "origin": [r[2][0] + 8, r[2][1] + 8, r[2][2] + 8]}
        els.append(el)
    return {"textures": {"p": texture, "particle": texture}, "elements": els}


def palette_texture():
    import random
    from PIL import Image
    rnd = random.Random(7)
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
    """Models, item definitions and the palette texture; returns nothing."""
    from PIL import Image
    tex_dir = os.path.join(rp, "assets", "rpg", "textures", "item")
    os.makedirs(tex_dir, exist_ok=True)
    palette_texture().save(os.path.join(tex_dir, "mount_palette.png"))
    for creature in CREATURES:
        for part, boxes in parts(creature).items():
            name = f"mount_{creature}_{part}"
            for rel, obj in ((f"models/item/{name}.json", model_json(boxes, "rpg:item/mount_palette")),
                             (f"items/{name}.json", {"model": {"type": "minecraft:model", "model": f"rpg:item/{name}"}})):
                out = os.path.join(rp, "assets", "rpg", rel)
                os.makedirs(os.path.dirname(out), exist_ok=True)
                with open(out, "w", encoding="utf-8", newline="\n") as f:
                    json.dump(obj, f, indent=1)
    # the ghast's harness draws nothing: the creature is the display entities
    eq = os.path.join(rp, "assets", "rpg", "equipment", "mount_hidden.json")
    os.makedirs(os.path.dirname(eq), exist_ok=True)
    with open(eq, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"layers": {"happy_ghast_body": [{"texture": "rpg:mount_hidden"}]}}, f, indent=2)
    hidden = os.path.join(rp, "assets", "rpg", "textures", "entity", "equipment", "happy_ghast_body", "mount_hidden.png")
    os.makedirs(os.path.dirname(hidden), exist_ok=True)
    Image.new("RGBA", (128, 128), (0, 0, 0, 0)).save(hidden)
