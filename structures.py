"""World structures: RPG landmarks, living camps, danger spots and small nature dressing.

Each structure is a one-piece jigsaw structure whose pool holds a few seeded variants. Templates are built in
Python (Tpl) and written as gzipped NBT. 26.x templates use palette keys `id` / `properties`.
"""
import gzip
import json
import math
import os
import random
import struct

DATA_VERSION = 5136  # 26.4 world_version

# ---------------------------------------------------------------- NBT


class Byte(int):
    pass


class Float(float):
    pass


def _tag(v):
    if isinstance(v, (bool, Byte)):
        return 1
    if isinstance(v, int):
        return 3
    if isinstance(v, Float):
        return 5
    if isinstance(v, float):
        return 6
    if isinstance(v, str):
        return 8
    if isinstance(v, (list, tuple)):
        return 9
    if isinstance(v, dict):
        return 10
    raise TypeError(v)


def _payload(out, v):
    t = _tag(v)
    if t == 1:
        out += struct.pack(">b", int(v))
    elif t == 3:
        out += struct.pack(">i", v)
    elif t == 5:
        out += struct.pack(">f", v)
    elif t == 6:
        out += struct.pack(">d", v)
    elif t == 8:
        b = v.encode("utf-8")
        out += struct.pack(">H", len(b)) + b
    elif t == 9:
        out.append(_tag(v[0]) if v else 0)
        out += struct.pack(">i", len(v))
        for x in v:
            _payload(out, x)
    else:
        for k, x in v.items():
            out.append(_tag(x))
            _payload(out, k)
            _payload(out, x)
        out.append(0)


def nbt_file(root):
    out = bytearray([10])
    _payload(out, "")
    _payload(out, root)
    return gzip.compress(bytes(out), mtime=0)


# ---------------------------------------------------------------- templates

def parse_block(s):
    name, _, rest = s.partition("[")
    name = name if ":" in name else "minecraft:" + name
    props = dict(p.split("=") for p in rest.rstrip("]").split(",")) if rest else {}
    return name, props


class Tpl:
    def __init__(self, seed=0):
        self.blocks, self.ents = {}, []
        self.r = random.Random(seed)

    def set(self, x, y, z, block, nbt=None):
        self.blocks[(x, y, z)] = (block, nbt)

    def fill(self, x1, y1, z1, x2, y2, z2, block, hollow=False):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for y in range(min(y1, y2), max(y1, y2) + 1):
                for z in range(min(z1, z2), max(z1, z2) + 1):
                    edge = x in (x1, x2) or y in (y1, y2) or z in (z1, z2)
                    if hollow and not edge:
                        self.set(x, y, z, "air")
                    else:
                        self.set(x, y, z, block() if callable(block) else block)

    def pick(self, *opts):
        return lambda: self.r.choice(opts)

    def chest(self, x, y, z, loot, facing="north", kind="chest"):
        state = f"{kind}[facing={facing}]"
        self.set(x, y, z, state, {"id": f"minecraft:{kind}", "LootTable": f"rpg:chests/{loot}"})

    def spawner(self, x, y, z, mob):
        self.set(x, y, z, "spawner", {"id": "minecraft:mob_spawner", "SpawnData": {"entity": {"id": f"minecraft:{mob}"}}})

    def mob(self, x, y, z, eid, yaw=0.0, **nbt):
        self.ents.append((x, y, z, {"id": f"minecraft:{eid}", "PersistenceRequired": Byte(1),
                                    "Rotation": [Float(yaw), Float(0.0)], **nbt}))

    def villager(self, x, y, z, job, vtype="plains"):
        self.mob(x, y, z, "villager", VillagerData={"profession": f"minecraft:{job}", "level": 1, "type": f"minecraft:{vtype}"},
                 Xp=1)  # any XP keeps the job, or it re-picks from the nearest workstation

    def display(self, x, y, z, yaw, **equip):
        """An armor stand showing gear (head/chest/legs/feet/mainhand)."""
        eq = {slot: {"id": f"minecraft:{item}", "count": 1} for slot, item in equip.items()}
        self.ents.append((x, y, z, {"id": "minecraft:armor_stand", "ShowArms": Byte(1), "Rotation": [Float(yaw), Float(0.0)],
                                    "equipment": eq}))

    def bed(self, x, y, z, facing, color="red"):
        dx, dz = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}[facing]
        self.set(x, y, z, f"{color}_bed[facing={facing},part=foot]")
        self.set(x + dx, y, z + dz, f"{color}_bed[facing={facing},part=head]")

    def door(self, x, y, z, facing, wood="oak"):
        self.set(x, y, z, f"{wood}_door[facing={facing},half=lower,hinge=left]")
        self.set(x, y + 1, z, f"{wood}_door[facing={facing},half=upper,hinge=left]")

    def gable_roof(self, x1, x2, z1, z2, y, stairs, slab, fill, gx=None):
        """A roof along x: rows of stairs climb from both z edges to a slab ridge; the gable walls at x = gx get `fill`."""
        gx = gx or (x1 + 1, x2 - 1)
        lo, hi, level = z1, z2, y
        while lo < hi:
            for x in range(x1, x2 + 1):
                self.set(x, level, lo, f"{stairs}[facing=south,half=bottom]")
                self.set(x, level, hi, f"{stairs}[facing=north,half=bottom]")
            for z in range(lo + 1, hi):
                for x in gx:
                    self.set(x, level, z, fill)
            lo, hi, level = lo + 1, hi - 1, level + 1
        if lo == hi:
            for x in range(x1, x2 + 1):
                self.set(x, level, lo, f"{slab}[type=bottom]")

    def disc(self, cx, cz, r, y, block):
        for x in range(cx - r, cx + r + 1):
            for z in range(cz - r, cz + r + 1):
                if (x - cx) ** 2 + (z - cz) ** 2 <= r * r + r:
                    self.set(x, y, z, block() if callable(block) else block)

    def nbt(self, valid=None):
        if not self.blocks:
            raise ValueError("empty template")
        mx = max(p[0] for p in self.blocks) + 1
        my = max(p[1] for p in self.blocks) + 1
        mz = max(p[2] for p in self.blocks) + 1
        palette, index, blocks = [], {}, []
        for (x, y, z), (state, nbt) in sorted(self.blocks.items()):
            if state not in index:
                name, props = parse_block(state)
                if valid:
                    valid(name, props)
                index[state] = len(palette)
                palette.append({"id": name, **({"properties": props} if props else {})})
            b = {"pos": [x, y, z], "state": index[state]}
            if nbt:
                b["nbt"] = nbt
            blocks.append(b)
        ents = [{"pos": [x + 0.5, float(y), z + 0.5], "blockPos": [x, y, z], "nbt": e} for x, y, z, e in self.ents]
        return nbt_file({"DataVersion": DATA_VERSION, "size": [mx, my, mz], "palette": palette,
                         "blocks": blocks, "entities": ents})


# ---------------------------------------------------------------- the structures
# Coordinates: x east, z south, y up; y 0 is the ground layer (the structure starts one block into the ground).

def warrior_shrine(t):
    c, r = 5, 5
    t.disc(c, c, r, 0, t.pick("stone_bricks", "stone_bricks", "cracked_stone_bricks", "mossy_stone_bricks"))
    t.disc(c, c, 1, 0, "polished_andesite")
    for y in range(1, 6):
        t.disc(c, c, r, y, "air")
    banner = t.r.choice(["red", "orange", "white"])
    for dx, dz, face in ((0, -4, "north"), (0, 4, "south"), (-4, 0, "west"), (4, 0, "east")):
        x, z = c + dx, c + dz
        t.fill(x, 1, z, x, 3, z, "stone_brick_wall")
        t.set(x, 4, z, "lantern[hanging=false]")
    for dx, dz, face in ((-3, -3, "north"), (3, 3, "south")):
        t.set(c + dx, 1, c + dz, f"{banner}_banner[rotation={0 if face == 'south' else 8}]")
    t.display(c, 1, c, 0.0, head="iron_helmet", chest="iron_chestplate", legs="iron_leggings", feet="iron_boots", mainhand="iron_sword")
    t.chest(c, 1, c - 2, "warrior_shrine", facing="south")
    t.set(c - 2, 1, c - 2, "anvil[facing=east]")
    t.set(c + 2, 1, c - 2, "grindstone[face=floor,facing=north]")


def mage_shrine(t):
    c, r = 4, 4
    t.disc(c, c, r, 0, t.pick("purpur_block", "purpur_block", "amethyst_block", "calcite"))
    for y in range(1, 6):
        t.disc(c, c, r, y, "air")
    t.set(c, 0, c, "amethyst_block")
    t.set(c, 1, c, "enchanting_table")
    for dx, dz in ((-3, -3), (3, -3), (-3, 3), (3, 3)):
        t.fill(c + dx, 1, c + dz, c + dx, 2, c + dz, "bookshelf")
        t.set(c + dx, 3, c + dz, "end_rod[facing=up]")
    for dx, dz in ((0, -4), (0, 4), (-4, 0), (4, 0)):
        if t.r.random() < 0.8:
            t.set(c + dx, 1, c + dz, "amethyst_cluster[facing=up]")
    t.chest(c, 1, c + 2, "mage_shrine", facing="north")
    t.set(c - 2, 1, c, "lectern[facing=east]")
    t.set(c + 2, 1, c, "brewing_stand")


def hunter_shrine(t):
    c = 4
    for x in range(9):
        for z in range(9):
            t.set(x, 0, z, t.r.choice(["coarse_dirt", "podzol", "grass_block", "grass_block"]))
            for y in range(1, 6):
                t.set(x, y, z, "air")
    t.fill(c, 1, c, c, 3, c, "stripped_spruce_log[axis=y]")
    t.set(c, 4, c, "carved_pumpkin[facing=south]")
    t.set(c, 2, c + 1, "spruce_trapdoor[facing=south,half=top,open=true]")
    for dx, dz in ((-3, -2), (3, -2)):
        t.set(c + dx, 1, c + dz, "hay_block[axis=y]")
        t.set(c + dx, 2, c + dz, "target")
    t.set(c - 2, 1, c + 2, "fletching_table")
    t.set(c + 2, 1, c + 2, "campfire[lit=false,facing=north]")
    t.display(c + 2, 1, c - 1, 180.0, head="leather_helmet", chest="leather_chestplate", legs="leather_leggings",
              feet="leather_boots", mainhand="bow")
    t.chest(c - 2, 1, c - 1, "hunter_shrine", facing="east")


def ancient_ruins(t):
    w = 13
    brick = t.pick("stone_bricks", "mossy_stone_bricks", "cracked_stone_bricks", "mossy_cobblestone")
    for x in range(w):
        for z in range(w):
            if t.r.random() < 0.85:
                t.set(x, 0, z, brick())
    for x in range(w):
        for z in range(w):
            edge = x in (0, w - 1) or z in (0, w - 1)
            top = t.r.randint(1, 5) if edge else 6
            for y in range(1, 7):
                t.set(x, y, z, brick() if edge and y <= top and (x, z) not in ((6, 0), (6, 12)) else "air")
    for x, z in ((3, 3), (9, 3), (3, 9), (9, 9)):
        h = t.r.randint(1, 4)
        t.fill(x, 1, z, x, h, z, "chiseled_stone_bricks" if h > 3 else "stone_bricks")
    t.fill(5, 1, 5, 7, 1, 7, "chiseled_stone_bricks")
    t.chest(6, 2, 6, "ancient_ruins", facing="south")
    t.set(6, 2, 5, "soul_lantern[hanging=false]")
    for _ in range(4):
        t.set(t.r.randint(1, 11), 1, t.r.randint(1, 11), "cobweb")


def hunters_lodge(t):
    # yard
    for x in range(13):
        for z in range(9):
            t.set(x, 0, z, t.r.choice(["grass_block", "grass_block", "coarse_dirt", "dirt_path"]))
            for y in range(1, 9):
                t.set(x, y, z, "air")
    # cabin x1..7, z1..7
    t.fill(1, 0, 1, 7, 0, 7, "spruce_planks")
    t.fill(1, 1, 1, 7, 3, 7, "spruce_planks", hollow=True)
    t.fill(2, 1, 2, 6, 3, 6, "air")
    for x, z in ((1, 1), (7, 1), (1, 7), (7, 7)):
        t.fill(x, 1, z, x, 3, z, "spruce_log[axis=y]")
    t.gable_roof(0, 8, 0, 8, 4, "spruce_stairs", "spruce_slab", "spruce_planks")
    t.fill(2, 4, 2, 6, 4, 6, "air")
    t.fill(1, 4, 2, 1, 4, 6, "spruce_planks")
    t.fill(7, 4, 2, 7, 4, 6, "spruce_planks")
    t.fill(1, 4, 1, 7, 4, 1, "spruce_planks")  # close the gap under the roof overhang
    t.fill(1, 4, 7, 7, 4, 7, "spruce_planks")
    t.door(7, 1, 4, "east", "spruce")
    t.set(4, 2, 1, "glass_pane")
    t.set(4, 2, 7, "glass_pane")
    t.bed(2, 1, 2, "south", "brown")
    t.set(6, 1, 2, "smoker[facing=west]")
    t.set(6, 1, 6, "fletching_table")
    t.chest(2, 1, 6, "camp", facing="east", kind="barrel")
    t.set(4, 1, 4, "red_carpet")
    t.set(3, 3, 4, "lantern[hanging=true]")
    t.villager(4, 1, 4, "fletcher", "taiga")
    # campfire yard
    t.set(10, 1, 4, "campfire[lit=true,facing=north]")
    t.fill(9, 1, 2, 11, 1, 2, "stripped_spruce_log[axis=x]")
    t.fill(9, 1, 6, 11, 1, 6, "stripped_spruce_log[axis=x]")
    t.set(12, 1, 1, "spruce_fence")
    t.set(12, 2, 1, "lantern[hanging=false]")
    t.mob(11, 1, 4, "wolf")


def wizard_tower(t):
    c, r, top = 3, 3, 13
    stone = t.pick("deepslate_bricks", "deepslate_bricks", "cracked_deepslate_bricks", "polished_deepslate")
    for y in range(0, top + 1):
        for x in range(7):
            for z in range(7):
                d = (x - c) ** 2 + (z - c) ** 2
                if d > r * r + r:
                    continue
                ring = d > (r - 1) ** 2 + (r - 1)
                if y in (0, 5, 9, top) or ring:
                    t.set(x, y, z, stone() if ring or y == 0 else "polished_deepslate")
                else:
                    t.set(x, y, z, "air")
    # battlement
    for x in range(7):
        for z in range(7):
            d = (x - c) ** 2 + (z - c) ** 2
            if r * r - r < d <= r * r + r and (x + z) % 2 == 0:
                t.set(x, top + 1, z, "deepslate_brick_wall")
    # ladder on the inner east wall, holes in the floors
    for y in range(1, top):
        t.set(5, y, 3, "ladder[facing=west]")
    t.door(3, 1, 0, "north", "dark_oak")
    for y, (x, z) in ((2, (0, 3)), (7, (6, 2)), (7, (0, 3)), (11, (3, 6)), (11, (0, 3))):
        t.set(x, y, z, "purple_stained_glass_pane")
    # ground floor: the wizard's study
    t.set(1, 1, 2, "lectern[facing=east]")
    t.set(1, 1, 4, "brewing_stand")
    t.set(3, 1, 5, "bookshelf")
    t.set(2, 4, 3, "lantern[hanging=true]")
    t.villager(3, 1, 3, "librarian")
    # middle floor: enchanting
    t.set(3, 6, 3, "enchanting_table")
    for x, z in ((1, 2), (1, 3), (1, 4), (3, 5), (2, 5)):
        t.set(x, 6, z, "bookshelf")
    t.set(4, 8, 3, "lantern[hanging=true]")
    # top floor: the hoard
    t.chest(1, 10, 3, "wizard_tower", facing="east")
    t.set(3, 10, 5, "cauldron")
    t.set(3, 10, 1, "amethyst_cluster[facing=up]")
    t.set(3, 12, 3, "lantern[hanging=true]")
    t.set(3, 14, 3, "end_rod[facing=up]")


def merchant_stalls(t):
    for x in range(13):
        for z in range(9):
            t.set(x, 0, z, t.r.choice(["dirt_path", "dirt_path", "grass_block", "coarse_dirt"]))
            for y in range(1, 5):
                t.set(x, y, z, "air")
    colors = [("red", "white"), ("blue", "white"), ("yellow", "lime"), ("orange", "white")]
    stock = [("hay_block[axis=y]", "pumpkin", "farmer"), ("iron_block", "anvil[facing=north]", "armorer"),
             ("barrel[facing=up]", "melon", "butcher"), ("bookshelf", "lectern[facing=south]", "cartographer")]
    t.r.shuffle(stock)
    for i, x0 in enumerate((1, 8)):
        a, b = t.r.choice(colors)
        for x in range(x0, x0 + 4):
            for z in range(1, 5):
                t.set(x, 3, z, f"{a if (x + z) % 2 else b}_wool")
        for x, z in ((x0, 1), (x0 + 3, 1), (x0, 4), (x0 + 3, 4)):
            t.fill(x, 1, z, x, 2, z, "oak_fence")
        goods, prop, job = stock[i]
        t.set(x0 + 1, 1, 4, goods)
        t.set(x0 + 2, 1, 4, prop)
        t.villager(x0 + 1, 1, 2, job)
    t.chest(6, 1, 1, "market", facing="south", kind="barrel")
    t.set(6, 1, 7, "oak_fence")
    t.set(6, 2, 7, "bell[attachment=floor,facing=north]")
    t.mob(6, 1, 5, "cat")


def homestead(t):
    W, D = 16, 13
    for x in range(W):
        for z in range(D):
            t.set(x, 0, z, "grass_block")
            for y in range(1, 8):
                t.set(x, y, z, "air")
    # farmhouse x0..6, z0..6
    t.fill(0, 0, 0, 6, 0, 6, "cobblestone")
    t.fill(0, 1, 0, 6, 3, 6, "oak_planks", hollow=True)
    t.fill(1, 1, 1, 5, 3, 5, "air")
    for x, z in ((0, 0), (6, 0), (0, 6), (6, 6)):
        t.fill(x, 1, z, x, 3, z, "oak_log[axis=y]")
    t.gable_roof(0, 6, 0, 6, 4, "dark_oak_stairs", "dark_oak_slab", "oak_planks", gx=(0, 6))
    t.door(3, 1, 6, "south")
    t.set(0, 2, 3, "glass_pane")
    t.set(6, 2, 3, "glass_pane")
    t.bed(1, 1, 1, "south", "yellow")
    t.set(5, 1, 1, "crafting_table")
    t.set(5, 1, 2, "furnace[facing=west]")
    t.chest(5, 1, 4, "homestead", facing="west")
    t.set(3, 3, 3, "lantern[hanging=true]")
    t.set(4, 1, 7, "composter[level=3]")
    t.villager(3, 1, 3, "farmer")
    # crops x8..14, z0..6 with a water channel
    crops = t.pick("wheat[age=7]", "wheat[age=5]", "carrots[age=7]", "potatoes[age=6]", "beetroots[age=3]")
    for x in range(8, 15):
        for z in range(0, 7):
            if z == 3:
                t.set(x, 0, z, "water[level=0]")
            else:
                t.set(x, 0, z, "farmland[moisture=7]")
                t.set(x, 1, z, crops())
    # animal pen x8..14, z8..12
    for x in range(8, 15):
        for z in range(8, 13):
            if x in (8, 14) or z in (8, 12):
                t.set(x, 1, z, "oak_fence")
    t.set(11, 1, 8, "oak_fence_gate[facing=north]")
    t.set(13, 1, 11, "hay_block[axis=y]")
    for i, animal in enumerate(("cow", "cow", "sheep", "sheep", "chicken", "chicken")):
        t.mob(9 + i % 4, 1, 9 + i // 4 * 2, animal)


def bandit_camp(t):
    W = 13
    for x in range(W):
        for z in range(W):
            t.set(x, 0, z, t.r.choice(["coarse_dirt", "dirt_path", "grass_block", "rooted_dirt"]))
            for y in range(1, 5):
                t.set(x, y, z, "air")
    wool = t.r.choice(["brown", "gray", "black"])
    for x0, z0 in ((1, 1), (8, 1), (1, 8)):
        for x in range(x0, x0 + 4):
            t.set(x, 1, z0, f"{wool}_wool")
            t.set(x, 2, z0 + 1, f"{wool}_wool")
            t.set(x, 1, z0 + 2, f"{wool}_wool")
        t.set(x0, 1, z0 + 1, "white_carpet")
    t.set(6, 1, 6, "campfire[lit=true,facing=north]")
    t.fill(5, 1, 8, 7, 1, 8, "dark_oak_log[axis=x]")
    t.chest(10, 1, 10, "bandit_camp", facing="west")
    t.set(11, 1, 10, "barrel[facing=up]")
    t.set(10, 1, 11, "fletching_table")
    t.fill(12, 1, 7, 12, 2, 7, "dark_oak_fence")
    t.set(12, 3, 7, "white_banner[rotation=4]")
    for x, z, mob in ((4, 6, "pillager"), (8, 6, "pillager"), (6, 4, "pillager"), (9, 9, "vindicator")):
        t.mob(x, 1, z, mob, yaw=float(t.r.randint(0, 3) * 90), equipment={
            "mainhand": {"id": "minecraft:crossbow" if mob == "pillager" else "minecraft:iron_axe", "count": 1}})


def graveyard(t):
    W, D = 13, 11
    for x in range(W):
        for z in range(D):
            t.set(x, 0, z, t.r.choice(["podzol", "coarse_dirt", "grass_block", "grass_block"]))
            for y in range(1, 6):
                t.set(x, y, z, "air")
            if x in (0, W - 1) or z in (0, D - 1):
                t.set(x, 1, z, "dark_oak_fence")
    t.set(6, 1, D - 1, "dark_oak_fence_gate[facing=south]")
    for x in (2, 5, 8):
        for z in (4, 7):
            stone = t.r.choice(["stone_brick_wall", "mossy_stone_brick_wall", "cobblestone_wall", "mossy_cobblestone_wall"])
            t.set(x, 1, z, stone)
            t.set(x, 0, z + 1, "coarse_dirt")
            if t.r.random() < 0.4:
                t.set(x + 1, 1, z, t.r.choice(["dead_bush", "wither_rose", "cobweb"]))
    for x, z in ((1, 1), (11, 9)):
        t.set(x, 2, z, "soul_lantern[hanging=false]")
    # crypt x8..12, z0..3
    t.fill(8, 0, 0, 12, 4, 3, "mossy_stone_bricks", hollow=True)
    t.fill(9, 1, 1, 11, 3, 2, "air")
    t.set(10, 1, 3, "air")
    t.set(10, 2, 3, "air")
    t.set(12, 2, 1, "iron_bars")
    t.spawner(9, 1, 1, t.r.choice(["zombie", "skeleton"]))
    t.chest(11, 1, 1, "graveyard", facing="west")
    t.set(10, 3, 2, "cobweb")


def monster_den(t):
    c = 4
    rock = t.pick("stone", "mossy_cobblestone", "andesite", "cobblestone", "tuff")
    for x in range(9):
        for z in range(9):
            for y in range(0, 6):
                d = (x - c) ** 2 + (y * 1.3) ** 2 + (z - c) ** 2
                if d <= 4.6 ** 2:
                    t.set(x, y, z, rock() if d > 3.2 ** 2 or y == 0 else "air")
    for z in range(c + 1, 9):
        t.set(c, 1, z, "air")
        t.set(c, 2, z, "air")
    t.spawner(c, 1, c, t.r.choice(["spider", "cave_spider", "skeleton"]))
    t.chest(c - 2, 1, c, "monster_den", facing="east")
    t.set(c + 2, 1, c, "bone_block[axis=y]")
    for x, y, z in ((c - 1, 3, c - 1), (c + 1, 2, c - 1), (c + 1, 3, c + 1)):
        t.set(x, y, z, "cobweb")


def fallen_log(t):
    wood = t.r.choice(["oak", "birch", "spruce", "dark_oak"])
    n = t.r.randint(4, 6)
    for x in range(n):
        t.set(x, 1, 1, f"{wood}_log[axis=x]")
        if t.r.random() < 0.5:
            t.set(x, 2, 1, t.r.choice(["moss_carpet", "brown_mushroom", "red_mushroom"]))
    t.set(0, 1, 2, "fern")
    t.set(n - 1, 1, 0, "short_grass")


def standing_stones(t):
    c = 4
    stone = t.pick("stone", "andesite", "mossy_cobblestone", "cobblestone")
    for i in range(t.r.randint(5, 7)):
        ang = i * 6.283 / 6 + t.r.random() * 0.3
        x, z = c + round(3 * math.cos(ang)), c + round(3 * math.sin(ang))
        h = t.r.randint(1, 3)
        t.fill(x, 1, z, x, h, z, stone)
        if t.r.random() < 0.4:
            t.set(x, h + 1, z, "moss_carpet")
    t.set(c, 1, c, "chiseled_stone_bricks")
    t.set(c, 2, c, "lantern[hanging=false]")


def rest_spot(t):
    t.set(2, 1, 2, "campfire[lit=true,facing=north]")
    t.fill(1, 1, 0, 3, 1, 0, "stripped_oak_log[axis=x]")
    t.fill(0, 1, 1, 0, 1, 3, "stripped_oak_log[axis=z]")
    t.chest(4, 1, 3, "rest_spot", facing="west", kind="barrel")
    t.set(4, 1, 0, "oak_fence")
    t.set(4, 2, 0, "lantern[hanging=false]")


def well(t):
    t.fill(0, 0, 0, 3, 0, 3, "cobblestone")
    t.fill(1, 0, 1, 2, 0, 2, "water[level=0]")
    for x in range(4):
        for z in range(4):
            if x in (0, 3) or z in (0, 3):
                t.set(x, 1, z, "cobblestone_wall" if (x in (0, 3)) != (z in (0, 3)) else "cobblestone")
    for x, z in ((0, 0), (3, 0), (0, 3), (3, 3)):
        t.fill(x, 2, z, x, 3, z, "oak_fence")
    t.fill(0, 4, 0, 3, 4, 3, "oak_slab[type=bottom]")
    t.set(1, 3, 1, "iron_chain[axis=y]")


WAYSTONE_STYLES = [  # (floor blocks, dais, obelisk, trim)
    (("stone_bricks", "mossy_stone_bricks", "cracked_stone_bricks"), "polished_andesite", "stone_bricks", "stone_brick"),
    (("deepslate_bricks", "cracked_deepslate_bricks", "deepslate_tiles"), "polished_deepslate", "deepslate_bricks", "deepslate_brick"),
    (("stone_bricks", "mossy_stone_bricks", "mossy_cobblestone"), "polished_diorite", "stone_bricks", "mossy_stone_brick"),
]


def waystone(t):
    """A 9x9 shrine: a round stone floor, a raised dais with steps, a tall obelisk crowned with light and four
    soul-lantern posts. The obelisk is the click point."""
    floor, dais, stone, trim = WAYSTONE_STYLES[t.r.randrange(len(WAYSTONE_STYLES))]
    c = 4
    for x in range(9):
        for z in range(9):
            d = ((x - c) ** 2 + (z - c) ** 2) ** 0.5
            if d <= 4.4:
                t.set(x, 0, z, t.r.choice(floor))
            if d <= 2.4:
                t.set(x, 1, z, dais)
    for x, z, f in ((c, 1, "south"), (c, 7, "north"), (1, c, "east"), (7, c, "west")):
        t.set(x, 1, z, f"{trim}_stairs[facing={f},half=bottom]")
    t.set(c, 2, c, "chiseled_stone_bricks")
    t.set(c, 3, c, stone)
    t.set(c, 4, c, "lodestone")
    t.set(c, 5, c, stone)
    t.set(c, 6, c, "chiseled_stone_bricks")
    t.set(c, 7, c, "sea_lantern")
    t.set(c, 8, c, "end_rod[facing=up]")
    for dx, dz, f in ((0, -1, "south"), (0, 1, "north"), (-1, 0, "east"), (1, 0, "west")):
        t.set(c + dx, 6, c + dz, f"{trim}_stairs[facing={f},half=top]")
    for x, z in ((1, 1), (7, 1), (1, 7), (7, 7)):
        t.fill(x, 1, z, x, 2, z, f"{trim}_wall")
        t.set(x, 3, z, "soul_lantern[hanging=false]")
    t.ents.append((c, 2, c, {"id": "minecraft:interaction", "width": Float(1.3), "height": Float(6.0), "response": Byte(1),
                             "Tags": ["rpg.waystone", "rpg.ws2"]}))  # right-click: discover / travel (comforts.py)
    for _ in range(6):
        x, z = t.r.randrange(9), t.r.randrange(9)
        if (x, 1, z) not in t.blocks and t.blocks.get((x, 0, z)):
            t.set(x, 1, z, "moss_carpet")


# name -> (builder, variants, group, biome tag, start depth, terrain adaptation, spawn overrides)
DANGER_MONSTERS = {"bandit_camp": [("pillager", 4), ("vindicator", 1)],
                   "graveyard": [("zombie", 4), ("skeleton", 3), ("zombie_villager", 1)]}
STRUCTURES = {
    "warrior_shrine": (warrior_shrine, 3, "landmarks", "land", -1, "beard_thin"),
    "mage_shrine": (mage_shrine, 3, "landmarks", "land", -1, "beard_thin"),
    "hunter_shrine": (hunter_shrine, 3, "landmarks", "wooded", -1, "beard_thin"),
    "ancient_ruins": (ancient_ruins, 3, "landmarks", "land", -2, "beard_box"),
    "hunters_lodge": (hunters_lodge, 2, "camps", "wooded", -1, "beard_thin"),
    "wizard_tower": (wizard_tower, 2, "camps", "land", -1, "beard_box"),
    "merchant_stalls": (merchant_stalls, 3, "camps", "open", -1, "beard_thin"),
    "homestead": (homestead, 2, "camps", "open", -1, "beard_thin"),
    "bandit_camp": (bandit_camp, 3, "danger", "land", -1, "beard_thin"),
    "graveyard": (graveyard, 3, "danger", "land", -1, "beard_thin"),
    "monster_den": (monster_den, 3, "danger", "land", -2, "beard_box"),
    "fallen_log": (fallen_log, 6, "dressing", "wooded", -1, "none"),
    "standing_stones": (standing_stones, 4, "dressing", "land", -1, "none"),
    "rest_spot": (rest_spot, 2, "dressing", "land", -1, "beard_thin"),
    "well": (well, 2, "dressing", "open", -1, "beard_thin"),
    "waystone": (waystone, 3, "waystones", "land", -1, "beard_thin"),
}
PROCESSORS = {"ancient_ruins": "rpg:ruin_decay"}  # name -> processor list
DIG_SITES = {"ancient_ruins": 3}   # name -> suspicious blocks per template (loot: extras.py)
DIGGABLE = {"sand", "red_sand", "gravel", "coarse_dirt", "dirt_path", "podzol", "dirt", "rooted_dirt", "mud", "snow_block"}


def dig_sites(t, name, n):
    """Swap n exposed, supported floor blocks for suspicious sand or gravel; stone floors if there's no soil."""
    def open_above(x, y, z):
        a = t.blocks.get((x, y + 1, z))
        return a is None or a[0] == "air"

    def held(x, y, z):
        b = t.blocks.get((x, y - 1, z))
        return y == 0 or (b is not None and b[0] != "air")
    spots = sorted(p for p, (st, nbt) in t.blocks.items()
                   if nbt is None and st.split("[")[0] in DIGGABLE and open_above(*p) and held(*p))
    if not spots:
        spots = sorted(p for p, (st, nbt) in t.blocks.items()
                       if nbt is None and st.split("[")[0] in ("stone_bricks", "cracked_stone_bricks", "mossy_stone_bricks",
                                                              "cobblestone", "deepslate_tiles", "deepslate_bricks")
                       and open_above(*p) and held(*p) and p[1] > 0)
    for p in t.r.sample(spots, min(n, len(spots))):
        sand = t.blocks[p][0].split("[")[0] in ("sand", "red_sand")
        t.set(*p, "suspicious_sand" if sand else "suspicious_gravel",
              {"id": "minecraft:brushable_block", "LootTable": f"rpg:archaeology/{name}"})
# group -> (spacing, separation in chunks, salt); about one RPG structure every ~300 blocks, dressing every ~150
GROUPS = {"landmarks": (34, 12, 70114513), "camps": (32, 11, 70114527), "danger": (30, 10, 70114539),
          "dressing": (10, 4, 70114541), "waystones": (28, 14, 70114597)}   # waystones: ~450 apart, never under ~220
PLACEMENTS = {}   # group -> a placement other than random_spread (castle.py)
DRY = set()       # structures whose blocks are never waterlogged where they replace underground water (castle.py)
BIOMES = {
    "wooded": ["forest", "birch_forest", "old_growth_birch_forest", "dark_forest", "flower_forest", "taiga", "snowy_taiga",
               "old_growth_pine_taiga", "old_growth_spruce_taiga", "windswept_forest", "cherry_grove", "dappled_forest",
               "pale_garden", "grove", "sparse_jungle"],
    "open": ["plains", "sunflower_plains", "meadow", "savanna", "savanna_plateau", "snowy_plains", "flower_forest",
             "cherry_grove"],
}
BIOMES["land"] = sorted(set(BIOMES["wooded"] + BIOMES["open"] + ["desert", "badlands", "wooded_badlands", "swamp",
                                                                   "windswept_hills", "windswept_savanna", "jungle"]))


def item(name, lo=1, hi=1, w=10):
    e = {"type": "minecraft:item", "name": f"minecraft:{name}", "weight": w}
    if hi > 1:
        e["modifier"] = {"type": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": lo, "max": hi}}
    return e


def table(name, w=10):
    return {"type": "minecraft:loot_table", "value": f"rpg:items/{name}", "weight": w}


def pool(entries, rolls=1, chance=None):
    p = {"rolls": rolls, "entries": entries}
    if chance:
        p["condition"] = {"type": "minecraft:random_chance", "chance": chance}
    return p


TOME = pool([table("tome")], chance=0.06)
ELEMENTAL_WAND = pool([table(f"wand_{w}") for w in ("ember", "frost", "storm", "void", "bone")], chance=0.15)
LOOT = {
    "warrior_shrine": [pool([item("iron_ingot", 2, 6), item("bread", 2, 5), item("shield", w=4), item("iron_sword", w=3),
                             item("iron_chestplate", w=2), item("golden_apple", w=1)], {"type": "minecraft:uniform", "min": 3, "max": 5}),
                       pool([table("emblem_warrior")], chance=0.35), pool([table("lore_arms")], chance=0.3), TOME,
                       pool([table("mount_egg_griffin")], chance=0.12)],
    "mage_shrine": [pool([item("lapis_lazuli", 3, 9), item("amethyst_shard", 2, 6), item("book", 1, 3), item("experience_bottle", 2, 5),
                          item("glowstone_dust", 2, 6), item("ender_pearl", w=2)], {"type": "minecraft:uniform", "min": 3, "max": 5}),
                    pool([table("emblem_mage")], chance=0.35), pool([table("lore_seals")], chance=0.3), TOME, ELEMENTAL_WAND,
                    pool([table("mount_egg_drake")], chance=0.12)],
    "hunter_shrine": [pool([item("arrow", 8, 20), item("leather", 2, 6), item("string", 2, 6), item("rabbit_hide", 1, 3),
                            item("cooked_rabbit", 1, 3), item("spectral_arrow", 2, 6, w=3)], {"type": "minecraft:uniform", "min": 3, "max": 5}),
                      pool([table("emblem_hunter")], chance=0.35), pool([table("lore_arms")], chance=0.3), TOME,
                      pool([table("mount_egg_hawk")], chance=0.12)],
    "ancient_ruins": [pool([item("gold_ingot", 2, 6), item("emerald", 2, 5), item("diamond", 1, 2, w=3), item("netherite_scrap", w=1),
                            item("golden_apple", w=2), item("name_tag", w=3), item("saddle", w=3)], {"type": "minecraft:uniform", "min": 3, "max": 6}),
                      pool([table("lore_arms"), table("lore_seals"), table("lore_golems"), table("lore_stations")], chance=0.6),
                      pool([table(f"seal_{c}_1") for c in ("warrior", "mage", "hunter")], chance=0.08), ELEMENTAL_WAND,
                      pool([table("tome")], chance=0.12), pool([table("dino_egg_random")], chance=0.25),
                      pool([table("mount_egg_griffin"), table("mount_egg_drake"), table("mount_egg_hawk")], chance=0.1)],
    "camp": [pool([item("bread", 2, 5), item("cooked_beef", 1, 3), item("arrow", 4, 12), item("leather", 1, 4), item("torch", 4, 10),
                   item("emerald", 1, 3, w=4)], {"type": "minecraft:uniform", "min": 2, "max": 4}),
             pool([table("mount_egg_hawk")], chance=0.05)],
    "wizard_tower": [pool([item("lapis_lazuli", 4, 12), item("experience_bottle", 3, 8), item("ender_pearl", 1, 2, w=5),
                           item("blaze_powder", 1, 3, w=5), item("amethyst_shard", 2, 6), item("diamond", w=2)],
                          {"type": "minecraft:uniform", "min": 3, "max": 6}),
                     pool([table("lore_seals"), table("lore_stations")], chance=0.5), pool([table("seal_mage_1")], chance=0.1), TOME,
                     ELEMENTAL_WAND, pool([table("wand_diamond", 3), table("wand_golden", 7)], chance=0.15),
                     pool([table("mount_egg_drake")], chance=0.1)],
    "market": [pool([item("emerald", 2, 6), item("apple", 2, 6), item("bread", 2, 5), item("paper", 3, 8), item("leather", 1, 4)],
                    {"type": "minecraft:uniform", "min": 2, "max": 4})],
    "homestead": [pool([item("wheat", 4, 12), item("carrot", 2, 6), item("potato", 2, 6), item("egg", 1, 4), item("bone_meal", 3, 8),
                        item("bread", 2, 4)], {"type": "minecraft:uniform", "min": 3, "max": 5}),
                  pool([table("lore_golems")], chance=0.2)],
    "bandit_camp": [pool([item("emerald", 3, 9), item("crossbow", w=4), item("iron_ingot", 2, 6), item("gold_ingot", 1, 4),
                          item("saddle", w=2), item("arrow", 6, 16), item("iron_axe", w=3)], {"type": "minecraft:uniform", "min": 3, "max": 6}),
                    pool([table("emblem_warrior"), table("emblem_mage"), table("emblem_hunter")], chance=0.2), TOME,
                    pool([table("mount_egg_griffin")], chance=0.06)],
    "graveyard": [pool([item("bone", 3, 9), item("rotten_flesh", 2, 6), item("gold_nugget", 3, 9), item("candle", 1, 3),
                        item("golden_apple", w=2), item("name_tag", w=2)], {"type": "minecraft:uniform", "min": 3, "max": 5}),
                  pool([table("lore_golems")], chance=0.25), TOME],
    "monster_den": [pool([item("string", 3, 9), item("spider_eye", 1, 3), item("bone", 2, 6), item("iron_ingot", 1, 4),
                          item("diamond", w=2), item("gunpowder", 2, 5)], {"type": "minecraft:uniform", "min": 3, "max": 5}),
                    pool([table("lore_stations")], chance=0.25), TOME],
    "rest_spot": [pool([item("bread", 1, 3), item("torch", 2, 6), item("coal", 2, 5), item("cooked_cod", 1, 2), item("apple", 1, 3)],
                       {"type": "minecraft:uniform", "min": 1, "max": 3})],
}


def build(h):
    js, gen = h["js"], h.get("gen")
    blocks = None
    if gen:
        with open(os.path.join(gen, "reports", "blocks.json"), encoding="utf-8") as f:
            blocks = json.load(f)

    def valid(name, props):
        if blocks is None:
            return
        if name not in blocks:
            raise ValueError(f"structures: unknown block {name}")
        known = blocks[name].get("properties", {})
        for k, v in props.items():
            if k not in known or v not in known[k]:
                raise ValueError(f"structures: bad state {name}[{k}={v}] (allowed: {known.get(k)})")

    def biome_ok(b):
        return not gen or os.path.exists(os.path.join(gen, "data", "minecraft", "worldgen", "biome", f"{b}.json"))

    for tag, biomes in BIOMES.items():
        js(f"data/rpg/tags/worldgen/biome/{tag}.json", {"values": [f"minecraft:{b}" for b in biomes if biome_ok(b)]})

    for name, (builder, variants, group, biome, depth, adapt) in STRUCTURES.items():
        elements = []
        for v in range(variants):
            t = Tpl(seed=f"{name}/{v}")
            builder(t)
            if name in DIG_SITES:
                dig_sites(t, name, DIG_SITES[name])
            path = os.path.join(h["dp"], "data", "rpg", "structure", name, f"{v}.nbt")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(t.nbt(valid))
            element = {"element_type": "minecraft:single_pool_element", "location": f"rpg:{name}/{v}",
                       "processors": PROCESSORS.get(name, {"processors": []}), "projection": "rigid"}
            if name in DRY:
                element["override_liquid_settings"] = "ignore_waterlogging"
            elements.append({"weight": 1, "element": element})
        js(f"data/rpg/worldgen/template_pool/{name}.json", {"elements": elements, "fallback": "minecraft:empty"})
        spawns = {}
        if name in DANGER_MONSTERS:
            spawns = {"monster": {"bounding_box": "piece", "spawns": [
                {"type": f"minecraft:{m}", "count": 1, "weight": w} for m, w in DANGER_MONSTERS[name]]}}
        js(f"data/rpg/worldgen/structure/{name}.json", {
            "type": "minecraft:jigsaw", "biomes": f"#rpg:{biome}", "max_distance_from_center": 32,
            "project_start_to_heightmap": "WORLD_SURFACE_WG", "size": 1, "spawn_overrides": spawns,
            "start_height": {"absolute": depth}, "start_pool": f"rpg:{name}", "step": "surface_structures",
            "terrain_adaptation": adapt, "use_expansion_hack": False})

    for group, (spacing, sep, salt) in GROUPS.items():
        placement = PLACEMENTS.get(group) or {"type": "minecraft:random_spread", "salt": salt, "separation": sep, "spacing": spacing}
        if group in ("camps", "landmarks", "great"):
            placement["exclusion_zone"] = {"chunk_count": 4, "other_set": "minecraft:villages"}
        js(f"data/rpg/worldgen/structure_set/{group}.json", {
            "placement": placement,
            "structures": [{"structure": f"rpg:{n}", "weight": 1} for n, s in STRUCTURES.items() if s[2] == group]})

    js("data/rpg/worldgen/processor_list/ruin_decay.json", {"processors": [
        {"processor_type": "minecraft:block_rot", "integrity": 0.8, "rottable_blocks": "#rpg:ruin_rot"},
        {"processor_type": "minecraft:rule", "rules": [
            {"input_predicate": {"predicate_type": "minecraft:random_block_match", "block": "minecraft:stone_bricks", "probability": 0.3},
             "location_predicate": {"predicate_type": "minecraft:always_true"}, "output_state": "minecraft:mossy_stone_bricks"}]}]})
    js("data/rpg/tags/block/ruin_rot.json", {"values": [f"minecraft:{b}" for b in (
        "stone_bricks", "mossy_stone_bricks", "cracked_stone_bricks", "mossy_cobblestone", "chiseled_stone_bricks")]})

    for name, pools in LOOT.items():
        js(f"data/rpg/loot_table/chests/{name}.json", {"type": "minecraft:chest", "pools": pools})
