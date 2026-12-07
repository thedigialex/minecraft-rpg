"""Draws the placeholder sprite sheets (art/icons_16.png, art/golems.png).

    python placeholder_art.py [out_dir] [path/to/vanilla/copper_golem.png]

Drafts go to art_draft/; the real sheets in art/ are edited in Pixel Studio and sliced by build.py.
"""
import math
import os
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUTLINE = (30, 24, 38)

PAL = {
    "G": (110, 110, 126), "w": (196, 196, 210), "W": (244, 244, 250),
    "b": (92, 58, 30), "B": (139, 90, 43), "n": (184, 131, 74),
    "e": (46, 107, 42), "E": (79, 168, 58), "l": (155, 224, 92),
    "y": (176, 128, 20), "Y": (232, 184, 48), "h": (255, 240, 154),
    "u": (35, 69, 143), "U": (59, 120, 216), "c": (143, 208, 255),
    "r": (143, 32, 32), "R": (216, 58, 58), "p": (255, 154, 138),
    "v": (75, 43, 125), "V": (138, 74, 216), "m": (212, 168, 255),
    "o": (200, 100, 30), "k": OUTLINE, "s": (236, 194, 152), "S": (200, 150, 110),
}


class Icon:
    def __init__(self):
        self.px = {}

    def put(self, x, y, c):
        if 0 <= x < 16 and 0 <= y < 16:
            self.px[(x, y)] = c

    def grid(self, rows):
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    self.put(x, y, ch)

    def diag(self, x0, y0, x1, y1, a, b):
        """2px handle from (x0,y0) up-right to (x1,y1): a on the left, b on the right."""
        n = x1 - x0
        for i in range(n + 1):
            self.put(x0 + i, y0 - i, a)
            self.put(x0 + i + 1, y0 - i, b)

    def image(self):
        img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        for (x, y), ch in self.px.items():
            img.putpixel((x, y), PAL[ch] + (255,))
        for x in range(16):
            for y in range(16):
                if (x, y) in self.px:
                    continue
                if any((x + dx, y + dy) in self.px and self.px[(x + dx, y + dy)] != "k"
                       for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    img.putpixel((x, y), OUTLINE + (255,))
        return img


def mining():
    i = Icon()
    i.diag(2, 13, 9, 6, "n", "B")
    i.grid(["................",
            "................",
            "....wwwwwww.....",
            "...GGGGGGGwww...",
            "..........GGww..",
            "...........GGw..",
            "............Gw..",
            "............Gw..",
            "............Gw..",
            "............Gw..",
            "............Gw..",
            "............G..."])
    return i


def woodcutting():
    i = Icon()
    for x in range(16):
        for y in range(16):
            d = math.hypot(x - 8.5, y - 4.5)
            if d <= 4.2 and x + y <= 12:
                i.put(x, y, "W" if d > 3.2 else ("w" if d > 1.8 else "G"))
    i.diag(2, 13, 11, 4, "n", "B")
    i.put(12, 2, "B"); i.put(11, 2, "n")
    return i


def excavation():
    i = Icon()
    i.diag(2, 13, 7, 8, "n", "B")
    for x in range(16):
        for y in range(16):
            dx, dy = x - 11, y - 4
            if abs(dx - dy) <= 4 and abs(dx + dy) <= 2:
                c = "W" if dx + dy <= -2 and abs(dx - dy) <= 2 else ("w" if dx + dy <= 0 else "G")
                i.put(x, y, c)
    return i


def farming():
    i = Icon()
    for x0, top in ((3, 2), (7, 1), (11, 2)):
        for y in range(top, top + 6):
            i.put(x0, y, "h" if (y - top) % 2 == 0 else "Y")
            i.put(x0 + 1, y, "Y" if (y - top) % 2 == 0 else "y")
    for y in range(7, 15):
        i.put(7, y, "E"); i.put(8, y, "e")
    for x, y in ((4, 8), (5, 9), (6, 10), (11, 8), (10, 9), (9, 10), (6, 12), (5, 13), (9, 12), (10, 13)):
        i.put(x, y, "E")
    for x in range(6, 10):
        i.put(x, 11, "o")
    return i


def fishing():
    i = Icon()
    for x in range(16):
        for y in range(16):
            if ((x - 8.5) / 5.2) ** 2 + ((y - 8) / 3.1) ** 2 <= 1:
                i.put(x, y, "c" if y >= 9 else ("u" if y <= 5 else "U"))
    for x, y in ((1, 5), (1, 6), (2, 6), (2, 7), (3, 7), (3, 8), (2, 9), (3, 9), (1, 10), (2, 10), (1, 11)):
        i.put(x, y, "U")
    for x in (7, 8, 9):
        i.put(x, 4, "u")
    i.put(11, 9, "u"); i.put(10, 10, "u")
    i.put(12, 7, "k")
    return i


def combat():
    i = Icon()
    for k in range(7):
        i.put(6 + k, 8 - k, "W")
        i.put(7 + k, 8 - k, "w")
        i.put(7 + k, 9 - k, "G")
    i.put(14, 1, "w")
    for x, y in ((3, 7), (4, 8), (5, 9), (6, 10), (7, 11)):
        i.put(x, y, "Y")
    i.put(4, 7, "h")
    for x, y in ((4, 10), (3, 11), (4, 11), (3, 12)):
        i.put(x, y, "B")
    i.put(2, 13, "Y")
    return i


def warrior():
    i = Icon()
    mask = set()
    for y in range(2, 14):
        half = 5 if y <= 8 else max(0, 5 - (y - 8))
        for x in range(8 - half, 8 + half):
            mask.add((x, y))
    for (x, y) in mask:
        edge = any((x + dx, y + dy) not in mask for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if edge:
            i.put(x, y, "w" if x < 8 else "G")
        else:
            i.put(x, y, "R" if x < 8 else "r")
    for y in range(4, 11):
        i.put(7, y, "h"); i.put(8, y, "Y")
    for x in range(5, 11):
        i.put(x, 6, "Y" if x != 7 else "h")
    return i


def mage():
    i = Icon()
    for y in range(1, 12):
        half = (y - 1) * 0.42 + 0.5
        cx = 8.5 + max(0, 4 - y) * 0.5
        for x in range(16):
            if abs(x + 0.5 - cx) <= half:
                i.put(x, y, "m" if x + 0.5 < cx - half + 1.2 else ("v" if x + 0.5 > cx + half - 1.2 else "V"))
    for x in range(1, 15):
        i.put(x, 12, "V" if 2 <= x <= 12 else "v")
    for x in range(2, 14):
        i.put(x, 13, "v")
    for x in range(4, 13):
        i.put(x, 10, "Y"); i.put(x, 11, "y")
    for x, y in ((8, 5), (7, 6), (8, 6), (9, 6), (8, 7)):
        i.put(x, y, "h")
    return i


def hunter():
    i = Icon()
    for y in range(1, 15):
        bulge = round(5 * math.sin(math.pi * (y - 1) / 13))
        i.put(5 + bulge, y, "B")
        i.put(4 + bulge, y, "n")
    for y in (7, 8):
        i.put(9, y, "b"); i.put(10, y, "b")
    for y in range(2, 14):
        i.put(4, y, "W")
    for x in range(3, 13):
        i.put(x, 7, "n")
    i.put(13, 6, "w"); i.put(13, 7, "W"); i.put(13, 8, "w"); i.put(14, 7, "w")
    for x in (1, 2, 3):
        i.put(x, 6, "R"); i.put(x, 8, "R")
    return i


def staff():
    i = Icon()
    i.diag(2, 13, 9, 6, "n", "B")
    for x in range(16):
        for y in range(16):
            d = (x - 12) ** 2 + (y - 3) ** 2
            if d <= 5:
                i.put(x, y, "m" if x + y <= 13 else ("v" if x + y >= 17 else "V"))
    i.put(11, 2, "W")
    for x, y in ((10, 5), (11, 6), (9, 4), (12, 6), (10, 6)):
        i.put(x, y, "Y")
    return i


def wand(shaft, gem, tip="orb"):
    """A staff recolour: shaft (light, dark) palette keys, gem (light, mid, dark) RGB; tip orb / crystal / prong."""
    PAL["1"], PAL["2"], PAL["3"] = gem
    i = Icon()
    i.diag(2, 13, 9, 6, *shaft)
    if tip == "orb":
        for x in range(16):
            for y in range(16):
                d = (x - 12) ** 2 + (y - 3) ** 2
                if d <= 5:
                    i.put(x, y, "1" if x + y <= 13 else ("3" if x + y >= 17 else "2"))
        i.put(11, 2, "W")
    elif tip == "crystal":
        for x, y, c in ((13, 0, "1"), (12, 1, "1"), (13, 1, "2"), (11, 2, "1"), (12, 2, "2"), (13, 2, "3"), (11, 3, "2"),
                        (12, 3, "3"), (10, 4, "2"), (11, 4, "3"), (14, 1, "3"), (14, 2, "3")):
            i.put(x, y, c)
    else:  # prong: two horns holding a small gem
        for x, y in ((10, 2), (10, 3), (13, 5), (14, 5), (9, 1), (15, 6)):
            i.put(x, y, shaft[0])
        for x, y, c in ((12, 3, "1"), (11, 4, "2"), (12, 4, "3"), (13, 3, "2")):
            i.put(x, y, c)
    for x, y in ((10, 5), (11, 6), (9, 4)):
        i.put(x, y, "Y")
    return i


WAND_LOOKS = {
    "copper": (("o", "b"), ((255, 196, 150), (226, 122, 70), (150, 70, 40)), "orb"),
    "golden": (("Y", "y"), ((255, 248, 180), (240, 200, 60), (170, 120, 20)), "orb"),
    "diamond": (("w", "G"), ((220, 255, 255), (90, 220, 220), (30, 140, 150)), "crystal"),
    "archmage": (("v", "k"), ((240, 200, 255), (170, 90, 240), (80, 30, 130)), "crystal"),
    "ember": (("r", "k"), ((255, 230, 120), (255, 140, 30), (190, 50, 20)), "prong"),
    "frost": (("c", "u"), ((240, 255, 255), (150, 220, 255), (70, 140, 220)), "crystal"),
    "storm": (("G", "k"), ((255, 255, 200), (250, 230, 80), (200, 160, 20)), "prong"),
    "void": (("k", "v"), ((230, 170, 255), (130, 40, 200), (40, 10, 70)), "orb"),
    "bone": (("W", "w"), ((120, 255, 220), (30, 160, 140), (20, 80, 80)), "prong"),
}


def minion(color, dark):
    """Tiny copper golem: lightning-rod antenna, big nose, boxy body."""
    PAL["H"], PAL["D"] = color, dark
    PAL["L"] = tuple(min(255, c + 60) for c in color)
    i = Icon()
    i.grid(["................",
            ".......LH.......",
            ".......HD.......",
            ".......HD.......",
            "...LLLLHHHHHH...",
            "...LHHHHHHHHD...",
            "...HckHHHHckD...",
            "...HHHHLDHHHD...",
            "...HHHHLDHHHD...",
            "...DDDDLDDDDD...",
            ".....LHHHHD.....",
            "....DLHHHHDD....",
            "....D.HHHH.D....",
            ".....HHDDHH.....",
            ".....DD..DD.....",
            "................"])
    return i


TIER_COLORS = {"copper": ((200, 110, 70), (120, 60, 40)), "iron": ((200, 200, 205), (120, 120, 130)),
               "gold": ((240, 200, 60), (160, 120, 30)), "diamond": ((90, 220, 220), (40, 130, 140)),
               "netherite": ((90, 76, 84), (44, 34, 40))}


def emblem(light, mid, dark):
    """Gold medallion with a class-coloured gem."""
    PAL["1"], PAL["2"], PAL["3"] = light, mid, dark
    i = Icon()
    i.grid(["................",
            "......hYYh......",
            "....hYYYYYYy....",
            "...YYy....yYy...",
            "..hYy.1122.yYy..",
            "..YY.112222.Yy..",
            ".hYy.122223.yYy.",
            ".YYy.222233.yYy.",
            ".YYy.222333.yYy.",
            ".hYy.223333.yYy.",
            "..YY..2333..Yy..",
            "..yYy..33..yYy..",
            "...yYy....yYy...",
            "....yYYYYYYy....",
            "......yyyy......",
            "................"])
    return i


def seal(tier):
    """Wax seal on a ribbon: red for the first job, dark purple for the second."""
    PAL["4"], PAL["5"], PAL["6"] = ((236, 90, 80), (190, 40, 40), (120, 20, 30)) if tier == 1 else \
        ((180, 110, 230), (110, 50, 170), (60, 20, 100))
    i = Icon()
    i.grid(["................",
            ".....444455.....",
            "...44555555566..",
            "..4455566555566.",
            "..4556YYYY65566.",
            ".44556YhhY655566",
            ".45556YhYY655566",
            ".45556YYYy655566",
            ".455556Yy6555566",
            "..45555666555566",
            "..4455555555566.",
            "...44555555566..",
            "....UUu666uUU...",
            "...UUu.....uUU..",
            "..UUu.......uUU.",
            "................"])
    return i


CLASS_GEMS = {"warrior": ((255, 130, 120), (216, 58, 58), (143, 32, 32)),
              "mage": ((212, 168, 255), (138, 74, 216), (75, 43, 125)),
              "hunter": ((155, 224, 92), (79, 168, 58), (46, 107, 42))}

ICON_ORDER = ["skill/mining", "skill/woodcutting", "skill/excavation", "skill/farming",
              "skill/fishing", "skill/combat", "class/warrior", "class/mage",
              "class/hunter", "staff", "minion/copper", "minion/iron", "minion/gold", "minion/diamond",
              "minion/netherite", "emblem/warrior", "emblem/mage", "emblem/hunter", "seal/1", "seal/2",
              *[f"wand/{w}" for w in WAND_LOOKS]]
DRAW = {"skill/mining": mining, "skill/woodcutting": woodcutting, "skill/excavation": excavation,
        "skill/farming": farming, "skill/fishing": fishing, "skill/combat": combat,
        "class/warrior": warrior, "class/mage": mage, "class/hunter": hunter, "staff": staff}


def icon_sheet():
    sheet = Image.new("RGBA", (128, 16 * math.ceil(len(ICON_ORDER) / 8)), (0, 0, 0, 0))
    for n, name in enumerate(ICON_ORDER):
        kind, _, key = name.partition("/")
        if kind == "minion":
            img = minion(*TIER_COLORS[key]).image()
        elif kind == "emblem":
            img = emblem(*CLASS_GEMS[key]).image()
        elif kind == "seal":
            img = seal(int(key)).image()
        elif kind == "wand":
            img = wand(*WAND_LOOKS[key]).image()
        else:
            img = DRAW[name]().image()
        sheet.paste(img, ((n % 8) * 16, (n // 8) * 16))
    return sheet


# ---------------- copper golem tiers: gradient-remap the vanilla copper texture
GOLEM_RAMPS = {
    "iron": [(52, 54, 60), (100, 102, 110), (150, 152, 160), (200, 202, 210), (240, 242, 248)],
    "gold": [(96, 58, 8), (160, 108, 18), (214, 166, 36), (246, 208, 74), (255, 242, 150)],
    "diamond": [(14, 70, 78), (28, 128, 132), (64, 192, 188), (124, 232, 222), (200, 255, 248)],
}


def ramp(colors, t):
    t = max(0.0, min(1.0, t)) * (len(colors) - 1)
    i = min(int(t), len(colors) - 2)
    f = t - i
    return tuple(round(a + (b - a) * f) for a, b in zip(colors[i], colors[i + 1]))


def golem_sheet(base_texture):
    """copper | iron | gold | diamond, 64x64 each, from the vanilla copper_golem.png."""
    base = Image.open(base_texture).convert("RGBA")
    lum = {}
    for x in range(base.width):
        for y in range(base.height):
            r, g, b, a = base.getpixel((x, y))
            if a:
                lum[(x, y)] = 0.299 * r + 0.587 * g + 0.114 * b
    lo, hi = min(lum.values()), max(lum.values())
    sheet = Image.new("RGBA", (base.width * 4, base.height), (0, 0, 0, 0))
    sheet.paste(base, (0, 0))
    for n, tier in enumerate(("iron", "gold", "diamond"), start=1):
        img = Image.new("RGBA", base.size, (0, 0, 0, 0))
        for (x, y), v in lum.items():
            img.putpixel((x, y), ramp(GOLEM_RAMPS[tier], (v - lo) / (hi - lo)) + (base.getpixel((x, y))[3],))
        sheet.paste(img, (n * base.width, 0))
    return sheet


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "art_draft")
    os.makedirs(out, exist_ok=True)
    sheets = [("icons_16", icon_sheet())]
    if len(sys.argv) > 2:  # path to the vanilla copper_golem.png
        sheets.append(("golems", golem_sheet(sys.argv[2])))
    for name, img in sheets:
        img.save(os.path.join(out, f"{name}.png"))
        img.resize((img.width * 8, img.height * 8), Image.NEAREST).save(os.path.join(out, f"{name}_preview.png"))
        Image.new("RGBA", img.size, (0, 0, 0, 0)).save(os.path.join(out, f"{name}_blank.png"))
    print("drafts in", out)
