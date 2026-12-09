"""Sky Mount creatures: an invisible happy ghast carries the rider, item displays draw the creature.

Each creature = a body model and two wing models (hinge at the model origin, so they can flap).
Boxes are in model pixels relative to the model centre; heads point to -z (the display's facing).
"""
import json
import os

SCALE = 2.0                       # display scale: 1 model pixel = 1/8 block
BODY_Y = 1.9                      # body centre above the ghast's feet (rider sits just above)
WING_POS = (0.62, 2.15, 0.25)     # shoulder: sideways, up, forward (blocks)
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
COLOR_INDEX = {name: i for i, name in enumerate(PALETTE)}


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
        (-5, 3.8, -3, 5, 4.8, 4, "red"),                           # war saddle
        *sym(4.95, 2.8, -3, 5.15, 4, 4, "gold"),
        (-1.5, 4.8, -3.2, 1.5, 5.8, -2.4, "gold"), (-3, 4.8, 3.4, 3, 5.6, 4.2, "red_l"),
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
        (-5, 3.8, -2, 5, 4.8, 4, "lavender"),                      # arcane cushion
        (-5.1, 4.2, -2.1, 5.1, 4.9, -1.6, "gold"), (-5.1, 4.2, 3.6, 5.1, 4.9, 4.1, "gold"),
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
        (-5, 3.8, -3, 5, 4.8, 3, "leather"),                       # leather saddle
        (-0.5, 4.6, -3.1, 0.5, 5.1, 3.1, "brown_d"),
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
CREATURES = {"griffin": GRIFFIN, "drake": DRAKE, "hawk": HAWK}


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


def preview(path):
    """Side, top and front orthographic views of every creature (body + wings at their offsets)."""
    from PIL import Image, ImageDraw
    px = 12                        # screen pixels per model pixel
    k = SCALE / 16                 # model pixel -> block
    views = [("side", 2, 1, 0), ("top", 2, 0, 1), ("front", 0, 1, 2)]  # (name, screen-x axis, screen-y axis, depth axis)
    w, h = 64 * px, 48 * px
    img = Image.new("RGB", (w * 3, h * len(CREATURES)), (40, 44, 52))
    dr = ImageDraw.Draw(img)
    for row, creature in enumerate(CREATURES):
        world = []
        for part, boxes in parts(creature).items():
            ox, oy, oz = 0.0, 0.0, 0.0
            if part != "body":
                side = WING_POS[0] if part == "wing_r" else -WING_POS[0]
                ox, oy, oz = side, WING_POS[1] - BODY_Y, -WING_POS[2]
            for x0, y0, z0, x1, y1, z1, c in (b[:7] for b in boxes):
                world.append(((x0 * k + ox, y0 * k + oy, z0 * k + oz), (x1 * k + ox, y1 * k + oy, z1 * k + oz), c))
        for col, (name, ax, ay, ad) in enumerate(views):
            cx, cy = col * w + w // 2, row * h + h // 2
            for lo, hi, c in sorted(world, key=lambda b: -b[1][ad] if name != "top" else b[1][1]):
                if name == "top":
                    pass
                x0, x1 = lo[ax] * 8 * px, hi[ax] * 8 * px
                y0, y1 = lo[ay] * 8 * px, hi[ay] * 8 * px
                if name in ("side", "front"):
                    y0, y1 = -y1, -y0
                dr.rectangle([cx + x0, cy + y0, cx + x1, cy + y1], fill=PALETTE[c], outline=(0, 0, 0))
            dr.text((col * w + 6, row * h + 6), f"{creature} {name}", fill=(255, 255, 255))
    img.save(path)
