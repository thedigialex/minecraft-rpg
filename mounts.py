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


GRIFFIN = {
    "body": [
        (-5, -4, -8, 5, 4, 9, "tawny"),
        (-5.5, -4.5, -11, 5.5, 4.5, -7, "white"),                 # feathered chest
        (-3, 2, -15, 3, 9, -9, "white"),                         # head
        (-1, 3, -18, 1, 7, -15, "beak"),
        (-1, 3, -19, 1, 5, -18, "black"),
        *sym(3, 6, -13.5, 3.3, 7, -12, "black"),                  # eyes
        *sym(1.5, 9, -11, 3, 12, -10, "white_d"),                 # ear tufts
        *sym(1, -10, -9, 4, -4, -6, "white_d"),                   # front legs
        *sym(0.5, -11, -10.5, 4.5, -10, -5.5, "talon"),
        *sym(1, -10, 4, 4, -4, 8, "tawny_d"),                     # back legs
        *sym(0.5, -11, 3.5, 4.5, -10, 8.5, "tawny_d"),
        (-1, 0, 9, 1, 2, 18, "tawny"),                           # tail
        (-2, -1, 18, 2, 3, 22, "tawny_d"),
        (-5.5, 4, -3, 5.5, 5, 4, "red"),                         # war saddle
        (-5.6, 3, -3, -5.4, 4.2, 4, "gold"), (5.4, 3, -3, 5.6, 4.2, 4, "gold"),
    ],
    "wing": [
        (0, -1, -5, 8, 1.5, 6, "tawny"),
        (8, -0.75, -4, 16, 1.25, 7, "white_d"),
        (16, -0.5, -3, 22, 1, 8, "white"),
        (20, -0.5, 6, 23, 1, 10, "white"),
        (0, -1.2, -6, 16, 1.6, -4, "gold"),                       # leading edge
    ],
}

DRAKE = {
    "body": [
        (-5, -4, -8, 5, 4, 9, "purple"),
        (-4, -5, -7, 4, -4, 8, "lavender"),                       # belly plates
        (-2, 1, -13, 2, 6, -8, "purple"),                         # neck
        (-3, 5, -19, 3, 10, -12, "purple"),                       # head
        (-2, 5, -23, 2, 8, -19, "purple_d"),                      # snout
        *sym(1, 8, -22.5, 1.6, 8.6, -21.5, "black"),               # nostrils
        *sym(3, 7.5, -17, 3.3, 9, -15, "cyan"),                   # glowing eyes
        *sym(1.5, 10, -14, 3, 14, -12.5, "horn"),                 # horns
        *sym(2, 13, -15, 3, 15, -14, "horn"),
        (-1, 4, -6, 1, 6.5, -4, "magenta"), (-1, 4, 0, 1, 6, 2, "magenta"), (-1, 4, 6, 1, 6.5, 8, "magenta"),
        *sym(1, -9, -6, 4, -4, -3, "purple_d"),                   # legs
        *sym(1, -9, 4, 4, -4, 7, "purple_d"),
        (-2, -1, 9, 2, 2, 16, "purple"),                          # tail
        (-1, -1, 16, 1, 1, 22, "purple_d"),
        (-2.5, -1.5, 22, 2.5, 1.5, 24, "magenta"),
        (-5.5, 4, -2, 5.5, 5, 4, "lavender"),                     # arcane cushion
        (-5.6, 4.4, -2.1, 5.6, 5.1, -1.6, "gold"), (-5.6, 4.4, 3.6, 5.6, 5.1, 4.1, "gold"),
    ],
    "wing": [
        (0, -0.5, -6, 22, 1, -4.5, "purple_d"),                   # arm bone
        (0, -0.25, -4.5, 20, 0.5, 6, "membrane"),
        (6, -0.4, -4.5, 7, 0.6, 9, "purple_d"),                   # fingers
        (13, -0.4, -4.5, 14, 0.6, 8, "purple_d"),
        (20, -0.4, -6, 21, 0.6, 6, "purple_d"),
        (7, -0.25, 6, 13, 0.5, 8, "membrane"),
        (22, -0.5, -7, 24, 1, -5, "horn"),                        # claw
    ],
}

HAWK = {
    "body": [
        (-5, -4, -8, 5, 4, 7, "brown"),
        (-4, -5, -7, 4, -3, 5, "cream"),                          # pale belly
        (-3, 1, -14, 3, 8, -8, "brown"),                          # head
        (-3.2, 1, -14.2, 3.2, 4, -10, "cream"),                   # pale throat
        (-1, 2, -17, 1, 6, -14, "beak"),
        (-1, 1, -18, 1, 3, -16, "tipdark"),                       # hooked tip
        *sym(3, 5, -12.5, 3.3, 6.5, -11, "amber"),
        *sym(3.05, 5.4, -12, 3.35, 6.1, -11.5, "black"),
        (-5, -1, 7, 5, 1, 12, "brown_l"),                         # tail fan
        (-6, -1, 12, 6, 1, 17, "brown_l"),
        (-6, -1.1, 15, 6, 1.1, 16, "tipdark"),
        *sym(1, -9, -2, 3, -4, 1, "talon"),                       # legs
        *sym(0.5, -10, -4, 3.5, -9, 1, "talon"),
        (-5.5, 4, -3, 5.5, 5, 3, "leather"),                      # leather saddle
        (-0.5, 4.8, -3.1, 0.5, 5.3, 3.1, "brown_d"),
    ],
    "wing": [
        (0, -1, -5, 8, 1.5, 5, "brown"),
        (8, -0.75, -5, 16, 1.25, 6, "brown_l"),
        (16, -0.5, -4, 24, 1, 7, "brown"),
        (16, -0.6, 5, 24, 1.1, 8, "tipdark"),                     # dark feather tips
        (8, -0.85, 4, 16, 1.35, 7, "brown_d"),
        (0, -1.2, -6, 18, 1.6, -4, "cream"),                      # leading edge
    ],
}
CREATURES = {"griffin": GRIFFIN, "drake": DRAKE, "hawk": HAWK}


def mirror(boxes):
    return [(-x1, y0, z0, -x0, y1, z1, c) for (x0, y0, z0, x1, y1, z1, c) in boxes]


def parts(creature):
    d = CREATURES[creature]
    return {"body": d["body"], "wing_r": d["wing"], "wing_l": mirror(d["wing"])}


def cell_uv(color):
    i = COLOR_INDEX[color]
    return [(i % 8) * 2, (i // 8) * 2, (i % 8) * 2 + 2, (i // 8) * 2 + 2]


def model_json(boxes, texture):
    els = []
    for x0, y0, z0, x1, y1, z1, c in boxes:
        uv = cell_uv(c)
        els.append({"from": [x0 + 8, y0 + 8, z0 + 8], "to": [x1 + 8, y1 + 8, z1 + 8],
                    "faces": {f: {"uv": uv, "texture": "#p"} for f in ("north", "south", "east", "west", "up", "down")}})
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
            for x0, y0, z0, x1, y1, z1, c in boxes:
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
