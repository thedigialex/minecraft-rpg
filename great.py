"""Great structures: a ruined castle keep, an underground crypt, an arcane academy and a bandit fortress.

Each is a single large template placed by structures.py (great.register adds them), and each holds a boss spot:
an invisible interaction that wakes a named mini-boss with a boss bar when a player comes near.
"""
import json

import mob_levels
from structures import Float, item, table, pool, TOME, ELEMENTAL_WAND

FACE = {(0, -1): "north", (0, 1): "south", (1, 0): "east", (-1, 0): "west"}


def gear(**slots):
    return {s: {"id": f"minecraft:{i}", "count": 1} for s, i in slots.items()}


def guard(t, x, y, z, mob, **slots):
    # mobs placed from a template get no equipment of their own, so archers need their bow
    t.mob(x, y, z, mob, equipment=gear(**slots))


def boss_spot(t, x, y, z, bid):
    t.ents.append((x, y, z, {"id": "minecraft:interaction", "width": Float(0.1), "height": Float(0.1),
                             "Tags": ["rpg.bspot", f"rpg.bs_{bid}"]}))


def clear(t, w, d, h, ground):
    for x in range(w):
        for z in range(d):
            t.set(x, 0, z, ground())
            for y in range(1, h + 1):
                t.set(x, y, z, "air")


def disc_cells(cx, cz, r):
    for x in range(cx - r, cx + r + 1):
        for z in range(cz - r, cz + r + 1):
            d = (x - cx) ** 2 + (z - cz) ** 2
            if d <= r * r + r:
                yield x, z, d <= (r - 1) ** 2 + (r - 1)


def round_tower(t, cx, cz, r, top, floors, wall, floor="spruce_planks", crenel="stone_brick_wall", ladder_side=1):
    """Round tower from y0 to `top`; inner floors at y0 and `floors`; a ladder runs up the -z (side 1) or +z (side -1) wall."""
    for x, z, inner in disc_cells(cx, cz, r):
        for y in range(top + 1):
            t.set(x, y, z, (floor if y == 0 or y in floors else "air") if inner else wall(y))
        if crenel and not inner and (x + z) % 2 == 0:
            t.set(x, top + 1, z, crenel)
    lz = cz - ladder_side * (r - 1)
    for y in range(1, max(floors) + 1):
        t.set(cx, y, lz, f"ladder[facing={'south' if ladder_side == 1 else 'north'}]")


def perimeter(x1, z1, x2, z2):
    for x in range(x1, x2 + 1):
        for z in range(z1, z2 + 1):
            if x in (x1, x2) or z in (z1, z2):
                yield x, z


# ---------------------------------------------------------------- castle keep (35 x 35)

def castle_keep(t):
    W = 35
    stone = t.pick("stone_bricks", "stone_bricks", "stone_bricks", "cracked_stone_bricks", "mossy_stone_bricks")
    rubble = t.pick("cobblestone", "mossy_cobblestone", "gravel", "andesite")
    clear(t, W, W, 21, t.pick("grass_block", "grass_block", "coarse_dirt", "gravel"))
    towers = [(3, 3), (31, 3), (3, 31), (31, 31)]

    # curtain walls: two thick, walkway on top at y6, crenels on the outer line
    for x in range(3, 32):
        for z in range(3, 32):
            outer, inner = x in (3, 31) or z in (3, 31), x in (4, 30) or z in (4, 30)
            if (outer or inner) and not any((x - a) ** 2 + (z - b) ** 2 <= 12 for a, b in towers):
                t.fill(x, 1, z, x, 6, z, stone)
                if outer and (x + z) % 2 == 0:
                    t.set(x, 7, z, "stone_brick_wall")
    for (x1, z1, x2, z2), (rx1, rz1, rx2, rz2) in (((3, 12, 4, 14), (5, 11, 6, 15)), ((20, 3, 22, 4), (19, 5, 23, 6)),
                                                   ((30, 22, 31, 23), (28, 21, 29, 24))):
        t.fill(x1, 4, z1, x2, 7, z2, "air")  # breaches, with rubble fallen inward
        for x in range(rx1, rx2 + 1):
            for z in range(rz1, rz2 + 1):
                if t.r.random() < 0.6:
                    t.set(x, 1, z, rubble())

    # gatehouse: two square towers and a passage with a raised portcullis
    for gx in (13, 19):
        t.fill(gx, 1, 29, gx + 2, 9, 33, stone)
        for x, z in perimeter(gx, 29, gx + 2, 33):
            if (x + z) % 2 == 0:
                t.set(x, 10, z, "stone_brick_wall")
        for y in (3, 6):
            t.set(gx + 1, y, 33, "air")
    t.fill(16, 1, 29, 18, 4, 33, "air")
    t.fill(16, 4, 31, 18, 4, 31, "iron_bars")
    for i in range(6):  # steps up to the wall walk
        if i:
            t.fill(23 + i, 1, 29, 23 + i, i, 29, stone)
        t.set(23 + i, 1 + i, 29, "stone_brick_stairs[facing=east,half=bottom]")

    for cx, cz in towers:
        sx, sz = (1 if cx < 17 else -1), (1 if cz < 17 else -1)
        round_tower(t, cx, cz, 3, 11, (6, 11), lambda y: stone(), ladder_side=sz)
        t.fill(cx + 2 * sx, 1, cz + 2 * sz, cx + 2 * sx, 2, cz + 2 * sz, "air")
        for x, z in ((cx + 3 * sx, cz), (cx + 3 * sx, cz + sz), (cx, cz + 3 * sz), (cx + sx, cz + 3 * sz)):
            t.fill(x, 7, z, x, 8, z, "air")  # doorways onto the wall walk
        guard(t, cx, 12, cz, "skeleton", head="chainmail_helmet", mainhand="bow")

    # the keep: three floors and a roof
    kx1, kx2, kz1, kz2 = 9, 25, 6, 18
    t.fill(kx1, 0, kz1, kx2, 0, kz2, "polished_andesite")
    for y in range(1, 17):
        for x in range(kx1, kx2 + 1):
            for z in range(kz1, kz2 + 1):
                edge = x in (kx1, kx2) or z in (kz1, kz2)
                if y == 16 or (edge and not (x in (kx1, kx2) and z in (kz1, kz2))):
                    t.set(x, y, z, stone())
                elif edge:
                    t.set(x, y, z, "chiseled_stone_bricks")
                else:
                    t.set(x, y, z, "spruce_planks" if y in (6, 11) else "air")
    for x, z in perimeter(kx1, kz1, kx2, kz2):
        if (x + z) % 2 == 0:
            t.set(x, 17, z, "stone_brick_wall")
    t.fill(16, 1, kz2, 18, 3, kz2, "air")
    for y in (3, 8, 13):
        win = "iron_bars" if y == 3 else "glass_pane"
        for x in (12, 22):
            t.set(x, y, kz1, win)
            t.set(x, y, kz2, win)
        for x in (15, 19):
            t.set(x, y, kz1, win)
        for z in (9, 12, 15):
            t.set(kx1, y, z, win)
            t.set(kx2, y, z, win)
    for y in range(1, 17):
        t.set(10, y, 7, "ladder[facing=east]")

    # ground floor: the throne room
    t.fill(14, 1, 7, 20, 1, 8, "polished_andesite")
    t.set(17, 2, 7, "dark_oak_stairs[facing=north,half=bottom]")
    t.set(16, 2, 7, "stone_brick_slab[type=bottom]")
    t.set(18, 2, 7, "stone_brick_slab[type=bottom]")
    for x in (15, 19):
        t.set(x, 4, 7, "red_wall_banner[facing=south]")
    t.fill(17, 1, 9, 17, 1, 17, "red_carpet")
    for z in (9, 12, 15):
        for x in (12, 22):
            t.fill(x, 1, z, x, 5, z, "stone_bricks")
    t.set(14, 5, 12, "soul_lantern[hanging=true]")
    t.set(20, 5, 12, "soul_lantern[hanging=true]")
    boss_spot(t, 17, 1, 11, "castle")
    guard(t, 13, 1, 16, "skeleton", head="iron_helmet", mainhand="bow")
    guard(t, 21, 1, 16, "skeleton", head="iron_helmet", mainhand="bow")

    # first floor: barracks
    for x in (13, 15, 19, 21, 23):
        t.bed(x, 7, 8, "north", "red")
    for x in (12, 14):
        t.display(x, 7, 16, 0.0, head="iron_helmet", chest="iron_chestplate", legs="iron_leggings", feet="iron_boots")
    t.chest(24, 7, 16, "castle_barracks", facing="west")
    t.set(17, 10, 12, "lantern[hanging=true]")
    guard(t, 18, 7, 13, "zombie", head="iron_helmet")

    # second floor: the treasury behind bars
    t.fill(11, 12, 10, 23, 14, 10, "iron_bars")
    t.fill(17, 12, 10, 17, 13, 10, "air")
    t.chest(15, 12, 7, "castle_treasury", facing="south")
    t.chest(19, 12, 7, "castle_treasury", facing="south")
    for x in (13, 17, 21):
        t.set(x, 12, 7, "gold_block")
    t.set(17, 15, 13, "lantern[hanging=true]")
    guard(t, 17, 12, 14, "skeleton", head="iron_helmet", mainhand="bow")
    t.fill(17, 17, 12, 17, 19, 12, "spruce_fence")
    t.set(17, 20, 12, "red_banner[rotation=0]")

    # courtyard: path, well, smithy, training dummies, guards
    for z in list(range(19, 23)) + list(range(26, 35)):
        t.set(17, 0, z, rubble() if t.r.random() < 0.3 else "cobblestone")
    t.fill(16, 0, 23, 18, 0, 25, "cobblestone")
    t.fill(10, 0, 23, 12, 0, 25, "cobblestone")
    t.set(11, 0, 24, "water[level=0]")
    for x, z in perimeter(10, 23, 12, 25):
        t.set(x, 1, z, "cobblestone_wall")
    t.fill(24, 0, 20, 28, 0, 23, "cobblestone")
    t.set(25, 1, 20, "blast_furnace[facing=south]")
    t.set(26, 1, 20, "smithing_table")
    t.set(25, 1, 22, "anvil[facing=east]")
    t.set(27, 1, 22, "grindstone[face=floor,facing=north]")
    for x in (24, 28):
        for z in (20, 23):
            t.fill(x, 1, z, x, 3, z, "spruce_fence")
    t.fill(24, 4, 20, 28, 4, 23, "spruce_slab[type=bottom]")
    for z in (21, 24, 27):
        t.display(6, 1, z, 270.0, head="leather_helmet", chest="leather_chestplate")
    for x, z in ((9, 27), (22, 26), (13, 21)):
        guard(t, x, 1, z, "skeleton", head="chainmail_helmet", mainhand="bow")


# ---------------------------------------------------------------- crypt (31 x 31, 11 blocks deep)

CRYPT_DEPTH = 11  # template y of the surface ground layer


def crypt(t):
    S = CRYPT_DEPTH
    wall = t.pick("deepslate_bricks", "deepslate_bricks", "cracked_deepslate_bricks", "deepslate_tiles")
    floor = t.pick("deepslate_tiles", "deepslate_tiles", "cracked_deepslate_tiles", "polished_deepslate")
    rooms = [  # interior x1, z1, x2, z2, height
        (11, 11, 19, 19, 5),  # entry hall around the spiral stair
        (5, 1, 25, 7, 6),     # the lich's sanctum
        (14, 8, 16, 10, 4),
        (9, 23, 21, 29, 4),   # library of the dead
        (14, 20, 16, 22, 4),
        (1, 9, 6, 21, 4),     # ossuary
        (7, 14, 10, 16, 4),
        (24, 9, 29, 21, 4),   # tomb hall
        (20, 14, 23, 16, 4),
    ]
    for x1, z1, x2, z2, h in rooms:
        t.fill(x1 - 1, 0, z1 - 1, x2 + 1, h + 1, z2 + 1, wall)
    for x1, z1, x2, z2, h in rooms:  # carve after every shell so corridors open into the rooms
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                t.set(x, 0, z, floor())
                for y in range(1, h + 1):
                    t.set(x, y, z, "air")
    for x1, z1, x2, z2, h in rooms[2::2] + [rooms[1]]:
        for _ in range(3):
            t.set(t.r.randint(x1, x2), h, t.r.randint(z1, z2), "cobweb")

    # mausoleum foundation and the spiral stair down through it
    t.fill(10, 7, 10, 20, S, 20, "stone_bricks")
    ring = [(14, 16), (14, 15), (14, 14), (15, 14), (16, 14), (16, 15), (16, 16), (15, 16)]
    for x, z in ring:
        t.fill(x, 6, z, x, S, z, "air")
    t.fill(15, 1, 15, 15, S, 15, "polished_deepslate")
    for i in range(S - 1):
        x, z = ring[i % 8]
        px, pz = (14, 17) if i == 0 else ring[(i - 1) % 8]
        t.set(x, S - 1 - i, z, f"deepslate_brick_stairs[facing={FACE[(px - x, pz - z)]},half=bottom]")

    # the mausoleum on the surface
    for x in range(11, 20):
        for z in range(11, 20):
            if (x, z) not in ring and (x, z) != (15, 15):
                t.set(x, S, z, "polished_andesite")
    for y in range(S + 1, S + 6):
        for x, z in perimeter(11, 11, 19, 19):
            t.set(x, y, z, "polished_andesite" if x in (11, 19) and z in (11, 19) else "stone_bricks")
        t.fill(12, y, 12, 18, y, 18, "air")
    t.fill(11, S + 6, 11, 19, S + 6, 19, "stone_bricks")
    t.fill(12, S + 7, 12, 18, S + 7, 18, "stone_brick_slab[type=bottom]")
    t.fill(14, S + 1, 19, 16, S + 3, 19, "air")
    for x, z in ((11, 15), (19, 15), (15, 11)):
        t.set(x, S + 3, z, "iron_bars")
    for x, z in perimeter(13, 13, 17, 17):
        if (x, z) != (14, 17):
            t.set(x, S + 1, z, "iron_bars")
    t.set(15, S + 5, 15, "soul_lantern[hanging=true]")
    for x, z in ((12, 12), (18, 12), (12, 18), (18, 18)):
        t.set(x, S + 1, z, "candle[candles=3,lit=false]")
    for x in (13, 17):
        t.fill(x, S + 1, 20, x, S + 2, 20, "stone_brick_wall")
        t.set(x, S + 3, 20, "soul_lantern[hanging=false]")

    # entry hall
    for x, z in ((12, 12), (18, 12), (12, 18), (18, 18)):
        t.set(x, 1, z, "soul_campfire[lit=true]")
    guard(t, 12, 1, 15, "skeleton", head="iron_helmet", mainhand="bow")
    guard(t, 18, 1, 15, "skeleton", head="iron_helmet", mainhand="bow")

    # sanctum: braziers, pillars, the vault dais
    for x, z in ((6, 2), (24, 2), (6, 6), (24, 6)):
        t.set(x, 1, z, "soul_soil")
        t.set(x, 2, z, "soul_fire")
    for x, z in ((9, 2), (21, 2), (9, 6), (21, 6), (12, 6), (18, 6)):
        t.fill(x, 1, z, x, 6, z, "polished_deepslate")
    t.fill(12, 1, 1, 18, 1, 3, "polished_blackstone_bricks")
    t.chest(14, 2, 1, "crypt_vault", facing="south")
    t.chest(16, 2, 1, "crypt_vault", facing="south")
    t.set(15, 2, 1, "crying_obsidian")
    t.set(13, 2, 1, "gold_block")
    t.set(17, 2, 1, "gold_block")
    boss_spot(t, 15, 1, 5, "crypt")

    # library of the dead
    for x in range(9, 22):
        if x not in (14, 15, 16):
            t.fill(x, 1, 23, x, 3, 23, "bookshelf")
        t.fill(x, 1, 29, x, 3, 29, "bookshelf")
    t.set(12, 1, 26, "lectern[facing=south]")
    t.set(18, 1, 26, "lectern[facing=south]")
    t.chest(21, 1, 26, "crypt_tomb", facing="west")
    t.spawner(15, 1, 27, "stray")

    # ossuary: bone niches along the west wall
    for z in range(10, 21, 2):
        t.set(1, 1, z, "bone_block[axis=y]")
        t.set(1, 2, z, "skeleton_skull[rotation=12]")
        t.set(1, 3, z, "bone_block[axis=y]")
    for z in (11, 15, 19):
        t.set(6, 1, z, "candle[candles=2,lit=false]")
    t.spawner(4, 1, 15, "skeleton")
    t.chest(2, 1, 20, "crypt_tomb", facing="east")

    # tomb hall: sarcophagi
    for z in (10, 13, 17, 19):
        t.fill(26, 1, z, 27, 1, z + 1, "polished_blackstone_bricks")
        t.fill(26, 2, z, 27, 2, z + 1, "polished_blackstone_slab[type=bottom]")
    t.spawner(29, 1, 15, "zombie")
    t.chest(29, 1, 21, "crypt_tomb", facing="west")


# ---------------------------------------------------------------- arcane academy (33 x 29)

def arcane_academy(t):
    clear(t, 33, 29, 26, t.pick("grass_block", "grass_block", "grass_block", "moss_block", "coarse_dirt"))
    deep = t.pick("deepslate_bricks", "deepslate_bricks", "cracked_deepslate_bricks")
    pane = "purple_stained_glass_pane"

    # stone terrace, with the hidden archive inside it
    t.fill(1, 1, 1, 21, 3, 13, deep)
    t.fill(1, 4, 1, 21, 4, 13, "polished_deepslate")
    t.fill(3, 4, 3, 19, 4, 11, "dark_oak_planks")
    t.fill(6, 0, 4, 16, 0, 10, "deepslate_tiles")
    t.fill(6, 1, 4, 16, 3, 10, "air")
    for i, z in enumerate((14, 15, 16)):
        y = 3 - i
        if y > 1:
            t.fill(9, 1, z, 13, y - 1, z, deep)
        t.fill(9, y, z, 13, y, z, "deepslate_brick_stairs[facing=north,half=bottom]")

    # library hall
    for y in range(5, 14):
        for x, z in perimeter(2, 2, 20, 12):
            post = (x in (2, 6, 11, 16, 20) and z in (2, 12)) or (x in (2, 20) and z == 7)
            t.set(x, y, z, "stripped_dark_oak_log[axis=y]" if post else "polished_deepslate" if y in (5, 13) else "calcite")
    for y in range(7, 11):
        for x in (4, 8, 9, 13, 14, 18):
            t.set(x, y, 2, pane)
        for x in (4, 8, 14, 18):
            t.set(x, y, 12, pane)
        for z in (4, 5, 9, 10):
            t.set(2, y, z, pane)
            t.set(20, y, z, pane)
    t.fill(10, 5, 12, 12, 7, 12, "air")
    t.gable_roof(1, 21, 1, 13, 14, "deepslate_tile_stairs", "deepslate_tile_slab", "calcite")
    t.fill(2, 14, 2, 20, 14, 2, "polished_deepslate")
    t.fill(2, 14, 12, 20, 14, 12, "polished_deepslate")
    t.fill(11, 5, 4, 11, 5, 11, "purple_carpet")
    for x in (4, 5, 7, 8, 14, 15, 17, 18):
        for z in (4, 5, 6, 8, 9, 10):
            t.fill(x, 5, z, x, 7, z, "bookshelf")
    t.set(11, 5, 3, "enchanting_table")
    t.set(10, 5, 4, "lectern[facing=south]")
    t.set(12, 5, 4, "lectern[facing=south]")
    for x in (6, 16):
        t.set(x, 12, 7, "lantern[hanging=true]")
        t.fill(x, 13, 7, x, 19, 7, "iron_chain[axis=y]")
    for _ in range(6):
        t.set(t.r.randint(3, 19), t.r.randint(10, 13), t.r.choice((3, 11)), "cobweb")
    boss_spot(t, 11, 5, 8, "academy")
    t.mob(6, 5, 7, "witch")
    t.mob(16, 5, 7, "witch")

    # hidden archive: a trapdoor in the library floor
    t.set(16, 4, 10, "dark_oak_trapdoor[facing=north,half=top,open=false]")
    for y in range(1, 4):
        t.set(16, y, 10, "ladder[facing=north]")
    t.chest(7, 1, 5, "academy_archive", facing="east")
    t.chest(7, 1, 9, "academy_archive", facing="east")
    for x in range(9, 15):
        t.fill(x, 1, 4, x, 3, 4, "bookshelf")
    t.set(11, 1, 7, "lectern[facing=west]")
    t.set(13, 1, 7, "candle[candles=4,lit=true]")
    t.set(15, 1, 5, "brewing_stand")

    # observatory tower with a glass dome
    round_tower(t, 27, 7, 4, 20, (5, 10, 15, 20), lambda y: "calcite" if y % 5 == 0 else "stone_bricks",
                floor="dark_oak_planks", crenel=None)
    t.fill(27, 1, 11, 27, 2, 11, "air")
    for y in (3, 8, 13, 18):
        t.set(23, y, 7, pane)
        t.set(31, y, 7, pane)
        if y > 3:
            t.set(27, y, 11, pane)
    for x in range(23, 32):
        for z in range(3, 12):
            for y in range(21, 26):
                d = (x - 27) ** 2 + (z - 7) ** 2 + (y - 20) ** 2
                if d <= 20:
                    t.set(x, y, z, "light_blue_stained_glass" if d >= 11 else "air")
    t.set(27, 21, 7, "end_rod[facing=up]")
    t.chest(25, 21, 7, "academy_lab", facing="east")
    t.set(29, 21, 7, "lectern[facing=west]")
    t.set(27, 21, 9, "amethyst_cluster[facing=up]")
    t.set(25, 6, 7, "brewing_stand")
    t.set(29, 6, 7, "cauldron")
    t.fill(24, 11, 6, 24, 12, 8, "bookshelf")
    t.bed(29, 16, 7, "west", "purple")

    # alchemy wing
    for y in range(1, 5):
        for x, z in perimeter(22, 16, 30, 24):
            t.set(x, y, z, "dark_oak_log[axis=y]" if x in (22, 30) and z in (16, 24) else "calcite")
    t.fill(23, 0, 17, 29, 0, 23, "dark_oak_planks")
    t.fill(22, 5, 16, 30, 5, 24, "dark_oak_planks")
    t.door(22, 1, 20, "west", "dark_oak")
    for x, y, z in ((26, 2, 16), (26, 2, 24), (30, 2, 20)):
        t.set(x, y, z, "glass_pane")
    t.set(24, 1, 17, "brewing_stand")
    t.set(28, 1, 17, "brewing_stand")
    t.set(25, 1, 17, "water_cauldron[level=3]")
    t.set(27, 1, 17, "water_cauldron[level=3]")
    t.set(29, 1, 19, "barrel[facing=up]")
    t.set(29, 1, 20, "barrel[facing=up]")
    t.chest(29, 1, 22, "academy_lab", facing="west")
    t.fill(23, 1, 23, 24, 2, 23, "bookshelf")
    t.set(26, 4, 20, "lantern[hanging=true]")
    t.mob(26, 1, 21, "witch")

    # garden: fountain, hedges, flowers, paths
    for x in range(8, 13):
        for z in range(20, 25):
            rim = x in (8, 12) or z in (20, 24)
            t.set(x, 0, z, "polished_deepslate" if rim else "water[level=0]")
            if rim:
                t.set(x, 1, z, "polished_deepslate_wall")
    t.fill(10, 0, 22, 10, 1, 22, "amethyst_block")
    t.set(10, 2, 22, "amethyst_cluster[facing=up]")
    for x in list(range(1, 8)) + list(range(14, 21)):
        t.set(x, 1, 18, "azalea_leaves[persistent=true]")
    for x in range(1, 21):
        t.set(x, 1, 27, "azalea_leaves[persistent=true]")
    for x in range(1, 21):
        for z in range(19, 27):
            if not (7 <= x <= 13 and 19 <= z <= 25) and t.blocks[(x, 0, z)][0] == "grass_block" and t.r.random() < 0.12:
                t.set(x, 1, z, t.r.choice(["allium", "azure_bluet", "oxeye_daisy", "cornflower", "lily_of_the_valley"]))
    for x in range(9, 14):
        for z in range(17, 20):
            t.set(x, 0, z, "dirt_path")
    for x in range(13, 22):
        t.set(x, 0, 20, "dirt_path")
    for z in range(12, 16):
        t.set(27, 0, z, "dirt_path")


# ---------------------------------------------------------------- bandit fortress (35 x 31)

def watchtower(t, a, b):
    for x in (a, a + 4):
        for z in (b, b + 4):
            t.fill(x, 1, z, x, 10, z, "spruce_log[axis=y]")
    t.fill(a + 2, 1, b + 2, a + 2, 6, b + 2, "spruce_log[axis=y]")
    t.fill(a, 7, b, a + 4, 7, b + 4, "spruce_planks")
    for x, z in perimeter(a, b, a + 4, b + 4):
        if not (x in (a, a + 4) and z in (b, b + 4)):
            t.set(x, 8, z, "spruce_fence")
    t.fill(a, 11, b, a + 4, 11, b + 4, "spruce_slab[type=bottom]")
    for y in range(1, 8):
        t.set(a + 2, y, b + 3, "ladder[facing=south]")
    guard(t, a + 1, 8, b + 1, "pillager", mainhand="crossbow")


def bandit_fortress(t):
    clear(t, 35, 31, 14, t.pick("coarse_dirt", "grass_block", "grass_block", "dirt_path", "podzol"))
    for x, z in perimeter(1, 1, 33, 29):  # palisade with ragged tops
        h = 5 + (x * 7 + z * 3) % 2
        t.fill(x, 1, z, x, h, z, "spruce_log[axis=y]")
        t.set(x, h + 1, z, "spruce_fence")
    t.fill(16, 1, 29, 18, 7, 29, "air")
    t.fill(15, 6, 29, 19, 6, 29, "stripped_spruce_log[axis=x]")
    t.set(15, 4, 30, "red_wall_banner[facing=south]")
    t.set(19, 4, 30, "black_wall_banner[facing=south]")
    for a, b in ((2, 2), (28, 2), (2, 24), (28, 24)):
        watchtower(t, a, b)

    # the warlord's hall
    for y in range(1, 5):
        for x, z in perimeter(12, 4, 22, 12):
            post = (x in (12, 17, 22) and z in (4, 12)) or (x in (12, 22) and z == 8)
            t.set(x, y, z, "spruce_log[axis=y]" if post else "spruce_planks")
    t.fill(13, 0, 5, 21, 0, 11, "spruce_planks")
    t.gable_roof(11, 23, 3, 13, 5, "dark_oak_stairs", "dark_oak_slab", "spruce_planks")
    t.fill(12, 5, 4, 22, 5, 4, "spruce_planks")
    t.fill(12, 5, 12, 22, 5, 12, "spruce_planks")
    t.fill(16, 1, 12, 18, 3, 12, "air")
    for x, y, z in ((14, 2, 4), (20, 2, 4), (14, 2, 12), (20, 2, 12), (12, 2, 6), (12, 2, 10), (22, 2, 6), (22, 2, 10)):
        t.set(x, y, z, "glass_pane")
    t.fill(17, 1, 6, 17, 1, 11, "red_carpet")
    t.set(17, 1, 5, "spruce_stairs[facing=north,half=bottom]")
    t.set(15, 3, 5, "black_wall_banner[facing=south]")
    t.set(19, 3, 5, "red_wall_banner[facing=south]")
    t.chest(13, 1, 5, "fortress_hoard", facing="south")
    t.chest(21, 1, 5, "fortress_hoard", facing="south")
    for x, z in ((14, 8), (15, 8)):
        t.set(x, 1, z, "spruce_fence")
        t.set(x, 2, z, "spruce_pressure_plate")
    t.set(14, 2, 9, "lantern[hanging=false]")  # on the table's edge post below
    t.set(14, 1, 9, "spruce_fence")
    for x, z in ((21, 10), (21, 11), (20, 11)):
        t.set(x, 1, z, "gold_block")
    boss_spot(t, 17, 1, 9, "fortress")

    # barracks
    for y in range(1, 4):
        for x, z in perimeter(3, 13, 9, 21):
            t.set(x, y, z, "spruce_log[axis=y]" if x in (3, 9) and z in (13, 21) else "spruce_planks")
    t.fill(4, 0, 14, 8, 0, 20, "spruce_planks")
    t.gable_roof(2, 10, 12, 22, 4, "spruce_stairs", "spruce_slab", "spruce_planks")
    t.fill(3, 4, 13, 9, 4, 13, "spruce_planks")
    t.fill(3, 4, 21, 9, 4, 21, "spruce_planks")
    t.door(9, 1, 17, "east", "spruce")
    for x in (5, 7):
        t.bed(x, 1, 15, "north", "brown")
        t.bed(x, 1, 19, "south", "brown")
    t.chest(4, 1, 17, "fortress_barracks", facing="east", kind="barrel")
    t.set(8, 1, 15, "lantern[hanging=false]")
    guard(t, 6, 1, 17, "pillager", mainhand="crossbow")

    # stable pen
    for x, z in perimeter(24, 13, 31, 20):
        t.set(x, 1, z, "spruce_fence")
    t.set(24, 1, 16, "spruce_fence_gate[facing=west]")
    t.set(30, 1, 14, "hay_block[axis=y]")
    t.set(30, 1, 15, "hay_block[axis=y]")
    t.set(30, 2, 14, "hay_block[axis=y]")
    t.set(29, 1, 19, "water_cauldron[level=3]")
    t.mob(27, 1, 16, "horse")
    t.mob(28, 1, 18, "horse")

    # loot tent
    for x in range(21, 28):
        h = 4 - abs(x - 24)
        for z in range(22, 28):
            t.set(x, h, z, "red_wool" if z % 2 else "white_wool")
    t.chest(24, 1, 26, "fortress_hoard", facing="north")
    t.chest(23, 1, 23, "camp", facing="east", kind="barrel")

    # yard: campfire, benches, targets, crates, guards
    t.set(17, 1, 18, "campfire[lit=true]")
    for x in (15, 19):
        t.fill(x, 1, 17, x, 1, 19, "stripped_spruce_log[axis=z]")
    for z in (9, 11):
        t.set(2, 1, z, "hay_block[axis=y]")
        t.set(2, 2, z, "target")
    for x, z in ((12, 15), (12, 16), (13, 15)):
        t.set(x, 1, z, "barrel[facing=up]")
    t.set(13, 1, 16, "fletching_table")
    for x, z in ((14, 22), (20, 16), (10, 25)):
        guard(t, x, 1, z, "pillager", mainhand="crossbow")
    for x in (15, 19):
        guard(t, x, 1, 13, "vindicator", mainhand="iron_axe")


# ---------------------------------------------------------------- sun temple (33 x 37)

def sun_temple(t):
    clear(t, 33, 37, 24, t.pick("sand", "sand", "sand", "sandstone"))
    body = t.pick("sandstone", "sandstone", "smooth_sandstone")
    for i, (lo, hi) in enumerate(((3, 29), (5, 27), (7, 25), (9, 23), (11, 21))):  # stepped tiers, 3 tall
        y0 = 1 + 3 * i
        t.fill(lo, y0, lo, hi, y0 + 2, hi, body)
        for x, z in perimeter(lo, lo, hi, hi):
            t.set(x, y0 + 1, z, "chiseled_sandstone" if (x + z) % 4 == 0 else "orange_terracotta")
            t.set(x, y0 + 2, z, "cut_sandstone")

    # grand stair up the south face to the summit shrine
    for y in range(1, 16):
        z = 37 - y
        if y > 1:
            t.fill(14, 1, z, 18, y - 1, z, "smooth_sandstone")
        t.fill(15, y, z, 17, y, z, "sandstone_stairs[facing=north,half=bottom]")
        t.set(14, y, z, "cut_sandstone")
        t.set(18, y, z, "cut_sandstone")
    for x, z in ((12, 12), (20, 12), (12, 20), (20, 20)):
        t.fill(x, 16, z, x, 19, z, "chiseled_sandstone")
    t.fill(11, 20, 11, 21, 20, 21, "cut_sandstone")
    t.fill(13, 21, 13, 19, 21, 19, "smooth_sandstone_slab[type=bottom]")
    t.set(16, 21, 16, "gold_block")
    t.set(16, 16, 16, "chiseled_sandstone")
    t.chest(16, 16, 17, "temple_vault", facing="south")
    t.set(15, 16, 16, "gold_block")
    t.set(17, 16, 16, "gold_block")
    t.set(16, 19, 16, "lantern[hanging=true]")

    # the pillared hall inside, entered from the east and west
    t.fill(8, 0, 8, 24, 0, 24, t.pick("smooth_sandstone", "cut_sandstone"))
    t.fill(8, 1, 8, 24, 8, 24, "air")
    for lo, hi in ((3, 7), (25, 29)):
        t.fill(lo, 0, 15, hi, 0, 17, "cut_sandstone")
        t.fill(lo, 1, 15, hi, 4, 17, "air")
    for px in (10, 21):
        for pz in (10, 21):
            t.fill(px, 1, pz, px + 1, 8, pz + 1, "cut_sandstone")
            t.fill(px, 1, pz, px + 1, 1, pz + 1, "chiseled_sandstone")
            t.fill(px, 8, pz, px + 1, 8, pz + 1, "chiseled_sandstone")
    t.set(13, 8, 16, "lantern[hanging=true]")
    t.set(19, 8, 16, "lantern[hanging=true]")
    t.fill(13, 1, 9, 19, 1, 10, "smooth_sandstone")
    t.chest(14, 2, 9, "temple_vault", facing="south")
    t.chest(18, 2, 9, "temple_vault", facing="south")
    t.set(16, 2, 9, "gold_block")
    t.spawner(9, 1, 23, "husk")
    t.spawner(23, 1, 23, "husk")
    for x, z in ((12, 19), (20, 19), (16, 22)):
        t.mob(x, 1, z, "husk")
    boss_spot(t, 16, 1, 15, "temple")

    # obelisks, a crumbling outer wall, desert scrub
    for x in (8, 24):
        t.fill(x, 1, 33, x, 6, 33, "cut_sandstone")
        t.set(x, 1, 33, "chiseled_sandstone")
        t.set(x, 7, 33, "gold_block")
    for x, z in perimeter(0, 0, 32, 36):
        if not (13 <= x <= 19 and z == 36) and t.r.random() < 0.6:
            t.set(x, 1, z, "sandstone_wall")
    for x in range(1, 32):
        for z in range(1, 36):
            if t.blocks[(x, 1, z)][0] == "air" and t.blocks[(x, 0, z)][0] == "sand" and t.r.random() < 0.02:
                t.set(x, 1, z, "dead_bush")


# ---------------------------------------------------------------- jungle ziggurat (31 x 31)

def jungle_ziggurat(t):
    clear(t, 31, 31, 24, t.pick("grass_block", "grass_block", "moss_block", "coarse_dirt", "podzol"))
    stone = t.pick("mossy_stone_bricks", "mossy_stone_bricks", "stone_bricks", "cracked_stone_bricks", "mossy_cobblestone")
    tiers = ((2, 28, 1), (5, 25, 5), (8, 22, 9))  # four-tall terraces
    for lo, hi, y0 in tiers:
        t.fill(lo, y0, lo, hi, y0 + 3, hi, stone)
        for x, z in perimeter(lo, lo, hi, hi):
            if (x + z) % 6 == 0:
                t.set(x, y0 + 1, z, "chiseled_stone_bricks")

    # stair cut into the south face, from the ground to the top terrace
    for y in range(1, 13):
        z = 31 - y
        if y > 1:
            t.fill(13, 1, z, 17, y - 1, z, stone)
        t.fill(14, y, z, 16, y, z, "mossy_stone_brick_stairs[facing=north,half=bottom]")
        t.set(13, y, z, "stone_bricks")
        t.set(17, y, z, "stone_bricks")
        t.fill(14, y + 1, z, 16, y + 3, z, "air")

    # temple house on the summit; a ladder shaft drops from it into the hidden hall
    for y in range(13, 18):
        for x, z in perimeter(11, 9, 19, 17):
            t.set(x, y, z, "chiseled_stone_bricks" if x in (11, 19) and z in (9, 17) else stone())
    t.fill(12, 13, 10, 18, 17, 16, "air")
    t.fill(15, 13, 17, 15, 15, 17, "air")
    t.set(11, 15, 13, "air")
    t.set(19, 15, 13, "air")
    t.fill(10, 18, 8, 20, 18, 18, stone)
    t.fill(12, 19, 10, 18, 19, 16, "mossy_stone_brick_slab[type=bottom]")
    t.set(15, 19, 13, "chiseled_stone_bricks")
    t.chest(13, 13, 11, "ziggurat_vault", facing="south")
    t.chest(17, 13, 11, "ziggurat_vault", facing="south")
    t.set(12, 13, 15, "gold_block")
    t.set(18, 13, 15, "gold_block")
    t.set(15, 17, 13, "lantern[hanging=true]")

    # the serpent hall inside the bottom two terraces
    t.fill(8, 0, 8, 22, 0, 22, stone)
    t.fill(8, 1, 8, 22, 7, 22, "air")
    for z in (12, 18):
        t.fill(9, 0, z, 21, 0, z, "water[level=0]")
    for x, z in ((11, 11), (19, 11), (11, 19), (19, 19)):
        t.fill(x, 1, z, x, 7, z, "chiseled_stone_bricks")
    t.fill(15, 1, 9, 15, 7, 9, stone)
    for y in range(1, 13):
        t.set(15, y, 10, "ladder[facing=south]")
    for x, z in ((9, 9), (21, 9), (9, 21), (21, 21)):
        t.set(x, 1, z, "soul_lantern[hanging=false]")
    t.spawner(9, 1, 15, "cave_spider")
    t.spawner(21, 1, 15, "cave_spider")
    guard(t, 12, 1, 16, "bogged", mainhand="bow")
    guard(t, 18, 1, 16, "bogged", mainhand="bow")
    boss_spot(t, 15, 1, 15, "ziggurat")

    # overgrowth: vines on the faces, leaves and moss on the terraces, ferns around
    for lo, hi, y0 in tiers:
        for y in range(y0, y0 + 4):
            for i in range(lo, hi + 1):
                for (x, z, side) in ((i, hi + 1, "north"), (i, lo - 1, "south"), (lo - 1, i, "east"), (hi + 1, i, "west")):
                    if side == "north" and 13 <= x <= 17:
                        continue
                    if t.blocks.get((x, y, z), ("air",))[0] == "air" and t.r.random() < 0.12:
                        t.set(x, y, z, f"vine[{side}=true]")
    for (lo, hi, y0), (ilo, ihi, _) in zip(tiers, tiers[1:] + ((11, 19, 13),)):
        for x, z in [(x, z) for x in range(lo, hi + 1) for z in range(lo, hi + 1)
                     if not (ilo <= x <= ihi and ilo <= z <= ihi) and not (13 <= x <= 17 and z > ihi)]:
            r = t.r.random()
            if r < 0.08:
                t.set(x, y0 + 4, z, "jungle_leaves[persistent=true]")
            elif r < 0.2:
                t.set(x, y0 + 4, z, "moss_carpet")
    for x in range(31):
        for z in range(31):
            if t.blocks[(x, 1, z)][0] == "air" and t.blocks[(x, 0, z)][0] == "grass_block" and t.r.random() < 0.08:
                t.set(x, 1, z, "fern")


# ---------------------------------------------------------------- frost giant's hall (35 x 31)

def frost_hall(t):
    clear(t, 35, 31, 20, t.pick("grass_block[snowy=true]", "grass_block[snowy=true]", "snow_block"))

    # the longhouse
    t.fill(6, 0, 9, 28, 0, 21, "cobblestone")
    t.fill(7, 0, 10, 27, 0, 20, "spruce_planks")
    for y in range(1, 9):
        for x, z in perimeter(6, 9, 28, 21):
            post = (x in (6, 10, 14, 18, 22, 26, 28) and z in (9, 21)) or (x in (6, 28) and z in (9, 13, 17, 21))
            if y == 1:
                b = "cobblestone"
            elif post:
                b = "spruce_log[axis=y]"
            elif y == 8:
                b = f"stripped_spruce_log[axis={'x' if z in (9, 21) else 'z'}]"
            else:
                b = "spruce_planks"
            t.set(x, y, z, b)
    t.gable_roof(5, 29, 8, 22, 9, "spruce_stairs", "spruce_slab", "spruce_planks")
    t.fill(6, 9, 9, 28, 9, 9, "spruce_planks")
    t.fill(6, 9, 21, 28, 9, 21, "spruce_planks")
    t.fill(6, 1, 14, 6, 5, 16, "air")
    for z in (13, 17):
        t.set(4, 1, z, "campfire[lit=true]")
    for x in range(0, 6):
        for z in range(14, 17):
            t.set(x, 0, z, "cobblestone")

    # inside: pillars, a cold blue hearth, tables, weapon racks, the throne
    for x in (9, 13, 17, 21, 25):
        for z in (11, 19):
            t.fill(x, 1, z, x, 11, z, "spruce_log[axis=y]")
    t.fill(11, 0, 14, 21, 0, 16, "cobblestone")
    t.fill(13, 0, 15, 19, 0, 15, "packed_ice")
    for x in (12, 16, 20):
        t.set(x, 1, 15, "soul_campfire[lit=true]")
    for x in (12, 20):
        t.fill(x, 9, 15, x, 15, 15, "iron_chain[axis=y]")
        t.set(x, 8, 15, "soul_lantern[hanging=true]")
    for x in range(9, 14):
        t.set(x, 1, 12, "spruce_fence")
        t.set(x, 2, 12, "spruce_pressure_plate")
        t.set(x, 1, 13, "spruce_stairs[facing=south,half=bottom]")
    for x in (10, 14, 18):
        t.display(x, 1, 20, 180.0, head="iron_helmet", chest="iron_chestplate", mainhand="iron_axe")
    t.fill(24, 1, 13, 26, 1, 17, "polished_diorite")
    t.set(26, 2, 15, "spruce_stairs[facing=east,half=bottom]")
    for z in (12, 18):
        t.fill(24, 1, z, 24, 6, z, "packed_ice")
    for z in (13, 17):
        t.set(27, 5, z, "blue_wall_banner[facing=west]")
    t.chest(27, 1, 12, "frost_hoard", facing="west")
    t.chest(27, 1, 18, "frost_hoard", facing="west")
    for x, z in ((10, 17), (22, 13), (8, 15)):
        guard(t, x, 1, z, "stray", mainhand="bow")
    boss_spot(t, 18, 1, 17, "frost")

    # storehouse
    for y in range(1, 4):
        for x, z in perimeter(9, 1, 15, 6):
            t.set(x, y, z, "spruce_log[axis=y]" if x in (9, 15) and z in (1, 6) else "spruce_planks")
    t.fill(8, 4, 0, 16, 4, 7, "spruce_slab[type=bottom]")
    t.door(12, 1, 6, "south", "spruce")
    for x in (10, 11, 14):
        t.set(x, 1, 2, "barrel[facing=up]")
    t.chest(13, 1, 2, "camp", facing="south", kind="barrel")

    # open forge
    for x in (20, 26):
        for z in (24, 29):
            t.fill(x, 1, z, x, 3, z, "spruce_log[axis=y]")
    t.fill(19, 4, 23, 27, 4, 30, "spruce_slab[type=bottom]")
    t.fill(20, 0, 24, 26, 0, 29, "cobblestone")
    t.set(22, 1, 25, "anvil[facing=east]")
    t.set(24, 1, 25, "blast_furnace[facing=south]")
    t.set(25, 1, 28, "grindstone[face=floor,facing=north]")
    t.set(21, 1, 28, "smithing_table")

    # frozen pond, runestones, then snow over the bare ground
    for x in range(29, 34):
        for z in range(1, 8):
            if (x - 31) ** 2 + (z - 4) ** 2 <= 8:
                t.set(x, 0, z, "blue_ice" if t.r.random() < 0.15 else "ice")
    for z in (4, 26):
        t.fill(2, 1, z, 2, 2, z, "chiseled_stone_bricks")
        t.set(2, 3, z, "stone_brick_wall")
    for x in range(35):
        for z in range(31):
            if t.blocks[(x, 1, z)][0] == "air" and t.blocks[(x, 0, z)][0] in ("grass_block[snowy=true]", "snow_block") \
                    and t.r.random() < 0.7:
                t.set(x, 1, z, "snow[layers=1]")


# ---------------------------------------------------------------- witch coven (33 x 33, on stilts)

COVEN_DEPTH = 3  # template y of the surface layer; platforms stand 4 above it


def witch_coven(t):
    P = COVEN_DEPTH + 4

    def stilt(x, z):
        t.fill(x, 0, z, x, P - 1, z, "spruce_log[axis=y]")

    def platform(x1, z1, x2, z2):
        t.fill(x1, P, z1, x2, P, z2, "spruce_planks")
        for x in sorted(set(range(x1, x2 + 1, 3)) | {x2}):
            stilt(x, z1)
            stilt(x, z2)
        for z in sorted(set(range(z1, z2 + 1, 3)) | {z2}):
            stilt(x1, z)
            stilt(x2, z)

    def hut(x1, z1, x2, z2, h, door):
        t.fill(x1 - 1, P + 1, z1 - 1, x2 + 1, P + h + 8, z2 + 1, "air")  # no swamp trees through the roof
        platform(x1 - 1, z1 - 1, x2 + 1, z2 + 1)
        for y in range(P + 1, P + h + 1):
            for x, z in perimeter(x1, z1, x2, z2):
                t.set(x, y, z, "oak_log[axis=y]" if x in (x1, x2) and z in (z1, z2) else "spruce_planks")
        t.gable_roof(x1 - 1, x2 + 1, z1 - 1, z2 + 1, P + h + 1, "dark_oak_stairs", "dark_oak_slab", "spruce_planks")
        t.fill(x1, P + h + 1, z1, x2, P + h + 1, z1, "spruce_planks")
        t.fill(x1, P + h + 1, z2, x2, P + h + 1, z2, "spruce_planks")
        dx, dz = door
        t.fill(dx, P + 1, dz, dx, P + 2, dz, "air")
        t.set(x1 - 1, P + 1, z1 - 1, "lantern[hanging=false]")
        t.set(x2 + 1, P + 1, z2 + 1, "lantern[hanging=false]")

    def walkway(x1, z1, x2, z2, along_x):
        t.fill(x1, P, z1, x2, P, z2, "spruce_planks")
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if (z in (z1, z2)) if along_x else (x in (x1, x2)):
                    t.set(x, P + 1, z, "spruce_fence")
        t.fill(x1, P + 2, z1, x2, P + 4, z2, "air")
        stilt((x1 + x2) // 2, (z1 + z2) // 2)

    # the coven hall in the middle, four huts around it
    hut(11, 11, 21, 21, 5, (16, 11))
    for dx, dz in ((16, 21), (11, 16), (21, 16)):
        t.fill(dx, P + 1, dz, dx, P + 2, dz, "air")
    huts = [((13, 1, 19, 5), (16, 5), (16, P + 1, 3)), ((13, 27, 19, 31), (16, 27), (16, P + 1, 29)),
            ((1, 13, 5, 19), (5, 16), (3, P + 1, 16)), ((27, 13, 31, 19), (27, 16), (29, P + 1, 16))]
    for (x1, z1, x2, z2), door, (wx, wy, wz) in huts:
        hut(x1, z1, x2, z2, 3, door)
        t.set(x1 + 1, P + 1, z1 + 1, "brewing_stand")
        t.set(x2 - 1, P + 1, z1 + 1, "water_cauldron[level=3]")
        t.chest(x2 - 1, P + 1, z2 - 1, "coven_stores", kind="barrel", facing="up")
        t.set(x1 + 1, P + 1, z2 - 1, t.r.choice(["potted_red_mushroom", "potted_brown_mushroom", "potted_fern", "potted_dead_bush"]))
        t.mob(wx, wy, wz, "witch")
    walkway(15, 7, 17, 9, False)
    walkway(15, 23, 17, 25, False)
    walkway(7, 15, 9, 17, True)
    walkway(23, 15, 25, 17, True)

    # ladders up from the water
    stilt(11, 29)
    for y in range(1, P + 1):
        t.set(12, y, 29, "ladder[facing=east]")
    stilt(3, 11)
    for y in range(1, P + 1):
        t.set(3, y, 12, "ladder[facing=south]")

    # inside the hall: cauldrons, brewing, stores, a hanging lantern over the circle
    for x, z in ((13, 13), (19, 13), (13, 19), (19, 19)):
        t.set(x, P + 1, z, "water_cauldron[level=3]")
    t.set(16, P + 1, 13, "brewing_stand")
    t.set(16, P + 1, 19, "brewing_stand")
    t.chest(13, P + 1, 16, "coven_stores", facing="east")
    t.chest(19, P + 1, 16, "coven_stores", facing="west")
    for x in (12, 20):
        t.fill(x, P + 1, 12, x, P + 3, 12, "bookshelf")
    for x, pot in ((14, "potted_red_mushroom"), (18, "potted_brown_mushroom")):
        t.set(x, P + 1, 20, pot)
    t.fill(16, P + 6, 16, 16, P + 11, 16, "iron_chain[axis=y]")
    t.set(16, P + 5, 16, "lantern[hanging=true]")
    for x, z in ((15, 7), (17, 7), (15, 25), (17, 25)):
        t.set(x, P + 2, z, "skeleton_skull[rotation=0]")
    boss_spot(t, 16, P + 1, 15, "coven")


# ---------------------------------------------------------------- registration with structures.py

GREAT = {  # name -> (builder, variants, group, biome tag, start depth, terrain adaptation)
    "castle_keep": (castle_keep, 2, "great", "great_castle", -1, "beard_box"),
    "crypt": (crypt, 2, "great", "great_crypt", -(CRYPT_DEPTH + 1), "none"),
    "arcane_academy": (arcane_academy, 2, "great", "great_academy", -1, "beard_box"),
    "bandit_fortress": (bandit_fortress, 2, "great", "great_fortress", -1, "beard_box"),
    "sun_temple": (sun_temple, 2, "great", "great_temple", -1, "beard_box"),
    "jungle_ziggurat": (jungle_ziggurat, 2, "great", "great_ziggurat", -1, "beard_box"),
    "frost_hall": (frost_hall, 2, "great", "great_frost", -1, "beard_box"),
    "witch_coven": (witch_coven, 2, "great", "great_coven", -(COVEN_DEPTH + 1), "none"),
}
BIOMES = {
    "great_castle": ["plains", "sunflower_plains", "meadow", "windswept_hills", "windswept_forest", "snowy_plains", "forest",
                     "flower_forest"],
    "great_crypt": ["dark_forest", "pale_garden", "swamp", "taiga", "old_growth_pine_taiga", "old_growth_spruce_taiga",
                    "birch_forest", "plains", "snowy_taiga"],
    "great_academy": ["forest", "birch_forest", "old_growth_birch_forest", "flower_forest", "cherry_grove", "meadow",
                      "dappled_forest"],
    "great_fortress": ["taiga", "snowy_taiga", "savanna", "savanna_plateau", "windswept_savanna", "badlands",
                       "wooded_badlands", "grove", "old_growth_spruce_taiga"],
    "great_temple": ["desert", "badlands", "eroded_badlands", "wooded_badlands"],
    "great_ziggurat": ["jungle", "bamboo_jungle", "sparse_jungle"],
    "great_frost": ["snowy_plains", "snowy_taiga", "ice_spikes", "grove", "snowy_slopes"],
    "great_coven": ["swamp", "mangrove_swamp"],
}
MONSTERS = {"castle_keep": [("skeleton", 3), ("zombie", 2)],
            "crypt": [("zombie", 3), ("skeleton", 3), ("stray", 1)],
            "arcane_academy": [("witch", 3), ("vindicator", 1)],
            "bandit_fortress": [("pillager", 4), ("vindicator", 1)],
            "sun_temple": [("husk", 4), ("spider", 1)],
            "jungle_ziggurat": [("spider", 3), ("cave_spider", 1), ("bogged", 1)],
            "frost_hall": [("stray", 3), ("zombie", 1)],
            "witch_coven": [("witch", 2), ("slime", 2)]}
EMBLEMS = [table(f"emblem_{c}") for c in ("warrior", "mage", "hunter")]
SEALS = [table(f"seal_{c}_1") for c in ("warrior", "mage", "hunter")]
BOOK = {"type": "minecraft:item", "name": "minecraft:book", "weight": 10, "modifier": {"type": "minecraft:enchant_randomly"}}


def some(*entries, lo=3, hi=5):
    return pool(list(entries), {"type": "minecraft:uniform", "min": lo, "max": hi})


LOOT = {
    "castle_barracks": [some(item("iron_ingot", 2, 5), item("bread", 2, 6), item("arrow", 6, 16), item("shield", w=4),
                             item("iron_sword", w=3), item("iron_helmet", w=3), item("chainmail_chestplate", w=2)),
                        pool([table("emblem_warrior")], chance=0.3), pool([table("lore_arms")], chance=0.3), TOME],
    "castle_treasury": [some(item("gold_ingot", 3, 9), item("gold_block", w=3), item("emerald", 2, 6), item("diamond", 1, 3, w=5),
                             item("golden_apple", w=4), item("enchanted_golden_apple", w=1), item("name_tag", w=3), lo=4, hi=6),
                        pool([BOOK], chance=0.5), pool([table("seal_warrior_1")], chance=0.25),
                        pool([table("mount_egg_griffin")], chance=0.15), pool([table("tome")], chance=0.15)],
    "crypt_tomb": [some(item("bone", 3, 9), item("rotten_flesh", 2, 6), item("gold_nugget", 3, 9), item("candle", 1, 3),
                        item("iron_ingot", 1, 3), item("golden_apple", w=2), item("name_tag", w=2)),
                   pool([table("lore_golems")], chance=0.3), TOME],
    "crypt_vault": [some(item("diamond", 1, 4, w=6), item("emerald", 3, 8), item("gold_ingot", 3, 8), item("totem_of_undying", w=1),
                         item("golden_apple", w=4), item("experience_bottle", 3, 8), lo=4, hi=6),
                    pool([BOOK], chance=0.6), pool(SEALS, chance=0.25), pool([table("dino_egg_random")], chance=0.2),
                    pool([table("tome")], chance=0.2)],
    "academy_lab": [some(item("blaze_powder", 1, 4), item("nether_wart", 2, 6), item("glowstone_dust", 2, 6), item("redstone", 3, 9),
                         item("ghast_tear", w=2), item("glass_bottle", 2, 6), item("experience_bottle", 2, 5)),
                    pool([table("emblem_mage")], chance=0.3), ELEMENTAL_WAND],
    "academy_archive": [some(item("book", 2, 5), item("lapis_lazuli", 4, 12), item("experience_bottle", 3, 8), item("paper", 3, 9),
                             item("amethyst_shard", 2, 6)),
                        pool([BOOK], rolls=2, chance=0.8), pool([table("seal_mage_1")], chance=0.3),
                        pool([table("lore_seals")], chance=0.5), pool([table("wand_diamond", 3), table("wand_golden", 7)], chance=0.3),
                        pool([table("mount_egg_drake")], chance=0.15), pool([table("tome")], chance=0.25)],
    "fortress_barracks": [some(item("arrow", 6, 16), item("crossbow", w=4), item("bread", 2, 5), item("cooked_porkchop", 1, 4),
                               item("leather", 2, 5), item("iron_ingot", 1, 4), item("emerald", 1, 4)),
                          pool([table("emblem_hunter")], chance=0.3), pool([table("mount_egg_hawk")], chance=0.05)],
    "fortress_hoard": [some(item("emerald", 4, 12), item("gold_ingot", 2, 6), item("diamond", w=3), item("saddle", w=3),
                            item("iron_horse_armor", w=3), item("golden_horse_armor", w=2), item("crossbow", w=3), lo=4, hi=6),
                       pool(EMBLEMS, chance=0.35), pool([table("mount_egg_griffin"), table("mount_egg_hawk")], chance=0.2),
                       pool([table("tome")], chance=0.15)],
    "temple_vault": [some(item("gold_ingot", 4, 10), item("gold_block", w=3), item("emerald", 2, 6), item("diamond", 1, 3, w=5),
                          item("golden_apple", w=4), item("enchanted_golden_apple", w=1), item("golden_horse_armor", w=2), lo=4, hi=6),
                     pool([BOOK], chance=0.5), pool(SEALS, chance=0.25), pool([table("mount_egg_griffin")], chance=0.1),
                     pool([table("tome")], chance=0.15)],
    "ziggurat_vault": [some(item("emerald", 4, 10), item("gold_ingot", 2, 6), item("diamond", 1, 2, w=4), item("cocoa_beans", 3, 9),
                            item("bamboo", 4, 12), item("golden_apple", w=3), lo=4, hi=6),
                       pool([BOOK], chance=0.5), pool([table("dino_egg_random")], chance=0.35),
                       pool([table("mount_egg_hawk")], chance=0.2), pool(SEALS, chance=0.2), pool([table("tome")], chance=0.2)],
    "frost_hoard": [some(item("iron_ingot", 4, 10), item("diamond", 1, 3, w=4), item("emerald", 2, 6), item("iron_axe", w=3),
                         item("diamond_axe", w=1), item("cooked_mutton", 2, 6), item("goat_horn", w=2), lo=4, hi=6),
                    pool([BOOK], chance=0.5), pool([table("emblem_warrior")], chance=0.3),
                    pool([table("mount_egg_griffin")], chance=0.15), pool([table("tome")], chance=0.15)],
    "coven_stores": [some(item("nether_wart", 2, 6), item("redstone", 3, 9), item("glowstone_dust", 2, 6), item("spider_eye", 1, 4),
                          item("fermented_spider_eye", 1, 2), item("sugar", 2, 6), item("rabbit_foot", w=2), item("glass_bottle", 2, 6),
                          item("slime_ball", 1, 4)),
                     pool([table("emblem_mage")], chance=0.3), ELEMENTAL_WAND, pool([table("seal_mage_1")], chance=0.1),
                     pool([table("tome")], chance=0.15)],
}



def register(s):
    s.STRUCTURES.update(GREAT)
    s.GROUPS["great"] = (36, 14, 70114553)  # about one great structure every ~580 blocks
    s.BIOMES.update(BIOMES)
    s.LOOT.update(LOOT)
    s.DANGER_MONSTERS.update(MONSTERS)
    s.PROCESSORS["castle_keep"] = "rpg:castle_decay"
    s.DIG_SITES.update({k: 6 for k in GREAT if k != "witch_coven"})  # the coven stands on stilts over water


# ---------------------------------------------------------------- the mini-bosses

def summon_nbt(nbt):
    return json.dumps(nbt, separators=(",", ":"))


ADD_TAG = '"rpg.badd"'
BOSSES = {
    "castle": {
        "name": "The Hollow King", "color": "gold", "bar": "yellow", "mob": "wither_skeleton", "hp": 200, "armor": 10,
        "scale": 1.2, "wake": 16, "cd": 12, "cd2": 8, "gear": {"head": "golden_helmet", "mainhand": "iron_sword"},
        "awake": "rises from his throne", "rage": "The Hollow King rises in fury!",
        "add": 'summon minecraft:skeleton ~ ~ ~ {Tags:[' + ADD_TAG + '],equipment:{head:{id:"minecraft:chainmail_helmet",count:1},'
               'mainhand:{id:"minecraft:bow",count:1}}}',
        "ability": ["title @a[distance=..24] actionbar {\"text\":\"The Hollow King calls his guard!\",\"color\":\"gold\"}",
                    "playsound minecraft:entity.wither_skeleton.ambient hostile @a[distance=..24] ~ ~ ~ 1 0.6",
                    "particle minecraft:soul ~ ~1 ~ 1 0.5 1 0.02 30"],
        "adds": 2, "phase": ["effect give @s minecraft:strength infinite 0 true", "effect give @s minecraft:speed infinite 0 true"],
        "phase_adds": 3,
    },
    "crypt": {
        "name": "Morvath the Lich", "color": "dark_aqua", "bar": "blue", "mob": "stray", "hp": 170, "armor": 6,
        "scale": 1.15, "wake": 10, "cd": 10, "cd2": 7, "gear": {"head": "wither_skeleton_skull", "mainhand": "bow"},
        "awake": "stirs in the dark", "rage": "Morvath drinks the souls of the living!",
        "add": 'summon minecraft:zombie ~ ~ ~ {Tags:[' + ADD_TAG + ']}',
        "ability": ["title @a[distance=..24] actionbar {\"text\":\"A grave chill fills the crypt\",\"color\":\"dark_aqua\"}",
                    "particle minecraft:soul_fire_flame ~ ~1 ~ 4 1 4 0.02 60",
                    "playsound minecraft:entity.stray.ambient hostile @a[distance=..24] ~ ~ ~ 1 0.5",
                    "effect give @a[distance=..10,gamemode=!spectator,gamemode=!creative] minecraft:slowness 3 1",
                    "effect give @a[distance=..10,gamemode=!spectator,gamemode=!creative] minecraft:darkness 4 0",
                    "execute if entity @s[tag=rpg.bph2] if entity @a[distance=..6,gamemode=!spectator,gamemode=!creative] "
                    "run function rpg:boss/drain"],
        "adds": 2, "phase": ["effect give @s minecraft:resistance infinite 0 true"], "phase_adds": 3,
    },
    "academy": {
        "name": "Archmagus Seren", "color": "light_purple", "bar": "purple", "mob": "evoker", "hp": 180, "armor": 6,
        "scale": 1.2, "wake": 14, "cd": 9, "cd2": 6, "gear": {},
        "awake": "looks up from her books", "rage": "Archmagus Seren unleashes her full power!",
        "add": 'summon minecraft:vex ~ ~1 ~ {Tags:[' + ADD_TAG + '],LifeTicks:600}',
        "ability": ["title @a[distance=..24] actionbar {\"text\":\"Arcane Pulse!\",\"color\":\"light_purple\"}",
                    "particle minecraft:witch ~ ~1 ~ 3 1 3 0.1 80",
                    "playsound minecraft:entity.evoker.cast_spell hostile @a[distance=..24] ~ ~ ~ 1 1",
                    "effect give @a[distance=..7,gamemode=!spectator,gamemode=!creative] minecraft:levitation 2 0",
                    "tag @s add rpg.bcast", "execute as @a[distance=..7,gamemode=!spectator,gamemode=!creative] run damage @s 4 minecraft:magic by @e[tag=rpg.bcast,limit=1]", "tag @s remove rpg.bcast"],
        "adds": 0, "phase": ["effect give @s minecraft:speed infinite 0 true"], "phase_adds": 3,
    },
    "fortress": {
        "name": "Warlord Krell", "color": "red", "bar": "red", "mob": "vindicator", "hp": 220, "armor": 8,
        "scale": 1.2, "wake": 16, "cd": 12, "cd2": 8, "gear": {"mainhand": "iron_axe"},
        "awake": "grabs his axe", "rage": "Krell whistles for his beast!",
        "add": 'summon minecraft:pillager ~ ~ ~ {Tags:[' + ADD_TAG + '],equipment:{mainhand:{id:"minecraft:crossbow",count:1}}}',
        "ability": ["title @a[distance=..24] actionbar {\"text\":\"Krell sounds the war horn!\",\"color\":\"red\"}",
                    "playsound minecraft:event.raid.horn hostile @a[distance=..48] ~ ~ ~ 2 1"],
        "adds": 2,
        "phase": ["effect give @s minecraft:strength infinite 0 true", "effect give @s minecraft:speed infinite 0 true",
                  'summon minecraft:ravager ~ ~ ~ {Tags:[' + ADD_TAG + ']}'],
        "phase_adds": 0,
    },
    "temple": {
        "name": "Sehkara, the Sun Queen", "color": "yellow", "bar": "yellow", "mob": "husk", "hp": 210, "armor": 8,
        "scale": 1.3, "wake": 14, "cd": 11, "cd2": 7, "gear": {"head": "golden_helmet", "mainhand": "golden_sword"},
        "awake": "wakes beneath the sands", "rage": "The Sun Queen calls the scarab swarm!",
        "add": 'summon minecraft:husk ~ ~ ~ {Tags:[' + ADD_TAG + ']}',
        "ability": ["title @a[distance=..24] actionbar {\"text\":\"Sandstorm!\",\"color\":\"yellow\"}",
                    "particle minecraft:white_ash ~ ~1 ~ 6 2 6 0.02 200",
                    "playsound minecraft:entity.husk.ambient hostile @a[distance=..24] ~ ~ ~ 1 0.6",
                    "effect give @a[distance=..10,gamemode=!spectator,gamemode=!creative] minecraft:blindness 3 0",
                    "effect give @a[distance=..10,gamemode=!spectator,gamemode=!creative] minecraft:slowness 3 1"],
        "adds": 2,
        "phase": ["effect give @s minecraft:strength infinite 0 true",
                  *['summon minecraft:silverfish ~ ~ ~ {Tags:[' + ADD_TAG + ']}'] * 4],
        "phase_adds": 0,
    },
    "ziggurat": {
        "name": "The Vine Warden", "color": "green", "bar": "green", "mob": "bogged", "hp": 190, "armor": 8,
        "scale": 1.35, "wake": 10, "cd": 10, "cd2": 7, "gear": {"head": "moss_block", "mainhand": "bow"},
        "awake": "uncoils from the roots", "rage": "Thorns burst from the walls!",
        "add": 'summon minecraft:cave_spider ~ ~ ~ {Tags:[' + ADD_TAG + ']}',
        "ability": ["title @a[distance=..24] actionbar {\"text\":\"Strangling vines!\",\"color\":\"green\"}",
                    "particle minecraft:spore_blossom_air ~ ~1 ~ 5 1 5 0 80",
                    "playsound minecraft:entity.spider.ambient hostile @a[distance=..24] ~ ~ ~ 1 0.5",
                    "effect give @a[distance=..8,gamemode=!spectator,gamemode=!creative] minecraft:poison 4 0",
                    "effect give @a[distance=..8,gamemode=!spectator,gamemode=!creative] minecraft:slowness 3 2"],
        "adds": 2, "phase": ["effect give @s minecraft:resistance infinite 0 true", "effect give @s minecraft:speed infinite 0 true"],
        "phase_adds": 3,
    },
    "frost": {
        "name": "Jarnvald the Frostbound", "color": "aqua", "bar": "white", "mob": "zombie", "hp": 240, "armor": 12,
        "scale": 1.8, "wake": 16, "cd": 11, "cd2": 7, "gear": {"head": "blue_ice", "mainhand": "mace"},
        "awake": "rises from his frozen throne", "rage": "Jarnvald roars and the air freezes!",
        "add": 'summon minecraft:stray ~ ~ ~ {Tags:[' + ADD_TAG + '],equipment:{mainhand:{id:"minecraft:bow",count:1}}}',
        "ability": ["title @a[distance=..24] actionbar {\"text\":\"Frost Nova!\",\"color\":\"aqua\"}",
                    "particle minecraft:snowflake ~ ~1 ~ 4 1 4 0.05 120",
                    "playsound minecraft:entity.player.hurt_freeze hostile @a[distance=..24] ~ ~ ~ 1 0.6",
                    "effect give @a[distance=..8,gamemode=!spectator,gamemode=!creative] minecraft:slowness 4 2",
                    "tag @s add rpg.bcast",
                    "execute as @a[distance=..8,gamemode=!spectator,gamemode=!creative] run damage @s 4 minecraft:freeze by @e[tag=rpg.bcast,limit=1]",
                    "tag @s remove rpg.bcast"],
        "adds": 2, "phase": ["effect give @s minecraft:strength infinite 0 true", "effect give @s minecraft:speed infinite 0 true"],
        "phase_adds": 2,
    },
    "coven": {
        "name": "Mother Grimsel", "color": "dark_green", "bar": "pink", "mob": "witch", "hp": 160, "armor": 4,
        "scale": 1.2, "wake": 12, "cd": 9, "cd2": 6, "gear": {},
        "awake": "cackles over her cauldron", "rage": "Mother Grimsel calls her sisters!",
        "add": 'summon minecraft:slime ~ ~1 ~ {Tags:[' + ADD_TAG + '],Size:0}',
        "ability": ["title @a[distance=..24] actionbar {\"text\":\"Hex!\",\"color\":\"dark_green\"}",
                    "particle minecraft:witch ~ ~1 ~ 3 1 3 0.1 80",
                    "playsound minecraft:entity.witch.celebrate hostile @a[distance=..24] ~ ~ ~ 1 0.8",
                    "effect give @a[distance=..8,gamemode=!spectator,gamemode=!creative] minecraft:weakness 6 0",
                    "effect give @a[distance=..8,gamemode=!spectator,gamemode=!creative] minecraft:poison 3 0"],
        "adds": 2,
        "phase": ["effect give @s minecraft:speed infinite 0 true", *['summon minecraft:witch ~ ~ ~ {Tags:[' + ADD_TAG + ']}'] * 2],
        "phase_adds": 0,
    },
}
# optional keys, used by dragons.py: tags (extra summon tags), glow (default on), nbt (extra summon NBT, ending in a
# comma), on_spawn (lines after the boss is leveled), tick (a function run as the boss every tick)



def relic(base, name, color, lore, comps, w=10):
    return {"type": "minecraft:item", "name": f"minecraft:{base}", "weight": w, "modifier": {"type": "minecraft:set_components", "components": {
        "minecraft:custom_name": {"text": name, "color": color, "italic": False},
        "minecraft:lore": [{"text": line, "color": "gray", "italic": False} for line in lore],
        "minecraft:rarity": "epic", "minecraft:custom_data": {"rpg_relic": True}, **comps}}}


def ench(**levels):
    return {"minecraft:enchantments": {f"minecraft:{k}": v for k, v in levels.items()}}


BOSS_LEVEL = {"castle": 20, "ziggurat": 30, "fortress": 35, "temple": 45, "crypt": 50, "academy": 55, "coven": 60,
              "frost": 70}


BOSS_PARTY_RANGE = 48
BOSS_PARTY_HP = 0.5     # +50% health per extra player nearby when the boss wakes
BOSS_PARTY_MAX = 3      # extra players that count


BOSS_LOOT = {
    "castle": [pool([relic("diamond_sword", "Hollow King's Blade", "gold", ["Taken from the throne of the Hollow King."],
                           ench(sharpness=5, looting=3, unbreaking=3))]),
               pool([relic("golden_helmet", "Hollow Crown", "gold", ["Still cold to the touch."],
                           ench(protection=4, unbreaking=3))], chance=0.5),
               some(item("gold_ingot", 4, 10), item("emerald", 3, 8), lo=2, hi=3),
               pool(SEALS, chance=0.3), pool([table("mount_egg_griffin")], chance=0.25)],
    "crypt": [pool([relic("totem_of_undying", "Lich's Phylactery", "dark_aqua", ["Morvath's soul was bound to this.",
                                                                              "Saves you from death once."], {})]),
              pool([relic("bow", "Gravecaller", "dark_aqua", ["A bow strung with grave-silk."],
                          ench(power=5, flame=1, unbreaking=3))], chance=0.6),
              some(item("experience_bottle", 6, 12), item("diamond", 1, 3), lo=2, hi=2),
              pool(SEALS, chance=0.3), pool([table("dino_egg_random")], chance=0.2)],
    "academy": [pool([relic("leather_chestplate", "Archmagus Robe", "light_purple", ["Woven with old wards."],
                            {**ench(protection=4, unbreaking=3), "minecraft:dyed_color": 6958224})]),
                pool([table(f"wand_{w}") for w in ("ember", "frost", "storm", "void", "bone")]),
                some(item("lapis_lazuli", 8, 16), item("experience_bottle", 4, 8), lo=2, hi=2),
                pool([table("seal_mage_1")], chance=0.3), pool([table("mount_egg_drake")], chance=0.3)],
    "fortress": [pool([relic("crossbow", "Warlord's Crossbow", "red", ["Krell never missed twice."],
                             ench(quick_charge=3, multishot=1, unbreaking=3))]),
                 pool([relic("diamond_axe", "Krell's Cleaver", "red", ["Notched from a hundred raids."],
                             ench(sharpness=4, unbreaking=3))], chance=0.5),
                 some(item("emerald", 8, 16), item("gold_ingot", 3, 8), lo=2, hi=2),
                 pool(EMBLEMS, chance=0.4), pool([table("mount_egg_griffin"), table("mount_egg_hawk")], chance=0.3)],
    "temple": [pool([relic("diamond_sword", "Sunfang", "yellow", ["Forged in the Sun Queen's light."],
                           ench(sharpness=4, fire_aspect=2, unbreaking=3))]),
               pool([relic("golden_helmet", "Sun Crown", "yellow", ["Warm even in the dark."],
                           ench(fire_protection=4, unbreaking=3))], chance=0.5),
               some(item("gold_ingot", 6, 14), item("emerald", 3, 8), lo=2, hi=2),
               pool(SEALS, chance=0.3), pool([table("mount_egg_griffin")], chance=0.2)],
    "ziggurat": [pool([relic("trident", "Serpent's Fang", "green", ["Pulled from the Vine Warden's roots."],
                             ench(loyalty=3, impaling=4, unbreaking=3))]),
                 some(item("emerald", 6, 12), item("diamond", 1, 3), lo=2, hi=2),
                 pool([table("dino_egg_random")], chance=0.5), pool([table("mount_egg_hawk")], chance=0.25),
                 pool(SEALS, chance=0.3)],
    "frost": [pool([relic("mace", "Frostbreaker", "aqua", ["Jarnvald's hammer. Heavier than it looks."],
                          ench(density=4, unbreaking=3))]),
              pool([relic("diamond_boots", "Frostward Boots", "aqua", ["Walk where the giant walked."],
                          ench(frost_walker=2, feather_falling=4, unbreaking=3))], chance=0.5),
              some(item("iron_ingot", 6, 12), item("goat_horn", w=3), lo=2, hi=2),
              pool(EMBLEMS, chance=0.3), pool([table("mount_egg_griffin")], chance=0.25)],
    "coven": [pool([relic("potion", "Coven Elixir", "dark_green", ["Strength, speed and regeneration.", "Smells terrible."],
                          {"minecraft:potion_contents": {"custom_color": 4031026, "custom_effects": [
                              {"id": "minecraft:strength", "amplifier": 1, "duration": 3600},
                              {"id": "minecraft:speed", "amplifier": 1, "duration": 3600},
                              {"id": "minecraft:regeneration", "amplifier": 1, "duration": 900}]}})], rolls=3),
              pool([table(f"wand_{w}") for w in ("ember", "frost", "storm", "void", "bone")]),
              some(item("experience_bottle", 4, 8), item("glowstone_dust", 4, 8), lo=2, hi=2),
              pool([table("seal_mage_1")], chance=0.3), pool([table("mount_egg_drake")], chance=0.25)],
}



def boss_summon(bid, b):
    attrs = [("max_health", b["hp"]), ("armor", b["armor"]), ("knockback_resistance", 0.6), ("scale", b["scale"]),
             ("follow_range", 40)]
    a = ",".join(f'{{id:"minecraft:{k}",base:{v}d}}' for k, v in attrs)
    eq = ",".join(f'{s}:{{id:"minecraft:{i}",count:1}}' for s, i in b["gear"].items())
    dc = ",".join(f"{s}:0.0f" for s in b["gear"])
    lv = BOSS_LEVEL[bid]
    name = summon_nbt(["", {"text": f"[Lv {lv}] ", "color": mob_levels.BAND_COLOR[mob_levels.band_of(lv)]},
                       {"text": b["name"], "color": b["color"], "bold": True}])
    tags = ",".join(f'"{t}"' for t in ["rpg.boss", f"rpg.boss_{bid}", "rpg.lv", "rpg.bnew", *b.get("tags", [])])
    glow = "Glowing:1b," if b.get("glow", True) else ""
    return (f'summon minecraft:{b["mob"]} ~ ~ ~ {{Tags:[{tags}],PersistenceRequired:1b,{glow}{b.get("nbt", "")}'
            f'CustomName:{name},DeathLootTable:"rpg:bosses/{bid}",Health:{b["hp"]}.0f,attributes:[{a}],'
            f'equipment:{{{eq}}},drop_chances:{{{dc}}}}}')


def build(h):
    fn, js, snbt = h["fn"], h["js"], h["snbt"]
    near = "@a[distance=..32,gamemode=!spectator]"

    js("data/rpg/worldgen/processor_list/castle_decay.json", {"processors": [
        {"processor_type": "minecraft:block_rot", "integrity": 0.97, "rottable_blocks": "#rpg:castle_rot"},
        {"processor_type": "minecraft:rule", "rules": [
            {"input_predicate": {"predicate_type": "minecraft:random_block_match", "block": "minecraft:stone_bricks", "probability": p},
             "location_predicate": {"predicate_type": "minecraft:always_true"}, "output_state": out}
            for p, out in ((0.15, "minecraft:mossy_stone_bricks"), (0.1, "minecraft:cracked_stone_bricks"))]}]})
    js("data/rpg/tags/block/castle_rot.json", {"values": ["minecraft:stone_bricks", "minecraft:cracked_stone_bricks",
                                                          "minecraft:mossy_stone_bricks"]})

    load = ["scoreboard objectives add rpg.btime dummy", "scoreboard objectives add rpg.bsec dummy",
            "scoreboard objectives add rpg.bsn dummy", "scoreboard players set #100 rpg.const 100"]
    tick = []
    spot = []
    for bid, b in BOSSES.items():
        bar = f"rpg:boss_{bid}"
        # one shared bar per boss kind mixed up two of a kind fighting at once; each boss now has its own (rpg:b<n>)
        load.append(f"bossbar remove {bar}")
        tick.append(f"execute if entity @s[tag=rpg.boss_{bid}] run return run function rpg:boss/t_{bid}")
        fn(f"boss/bar_ensure_{bid}", ["$execute store success score #ok rpg.tmp run bossbar get rpg:b$(n) max",
                                      f"$execute if score #ok rpg.tmp matches 0 run function rpg:boss/bar_make_{bid} {{n:$(n)}}"])
        fn(f"boss/bar_make_{bid}", ["$bossbar add rpg:b$(n) " + snbt({"text": b["name"], "color": b["color"]}),
                                    f"$bossbar set rpg:b$(n) color {b['bar']}", "$bossbar set rpg:b$(n) style notched_10",
                                    "$execute store result bossbar rpg:b$(n) max run attribute @s minecraft:max_health get",
                                    "$data modify storage rpg:boss bars append value $(n)"])
        spot.append(f"execute if entity @s[tag=rpg.bs_{bid}] if entity @a[distance=..{b['wake']},gamemode=!spectator] "
                    f"run return run function rpg:boss/wake_{bid}")

        fn(f"boss/spawn_{bid}", [
            boss_summon(bid, b),
            f"execute as @e[tag=rpg.bnew] run function rpg:boss/level {{level:{BOSS_LEVEL[bid]}}}",
            *b.get("on_spawn", []),
            "tellraw @a[distance=..48] " + snbt([{"text": "⚔ ", "color": "red"}, {"text": b["name"], "color": b["color"], "bold": True},
                                                 {"text": f" {b['awake']}!", "color": "red"}]),
            "playsound minecraft:entity.wither.spawn hostile @a[distance=..48] ~ ~ ~ 0.5 1.2",
        ])
        fn(f"boss/wake_{bid}", [f"function rpg:boss/spawn_{bid}", "kill @s"])
        fn(f"boss/t_{bid}", [
            "execute store result storage rpg:tmp bn.n int 1 run scoreboard players get @s rpg.bsn",
            "function rpg:boss/bar_val with storage rpg:tmp bn",
            "scoreboard players add @s rpg.btime 1",
            *([f"function {b['tick']}"] if "tick" in b else []),
            f"execute if score @s rpg.btime matches 20.. run function rpg:boss/s_{bid}",
        ])
        fn(f"boss/s_{bid}", [
            "scoreboard players set @s rpg.btime 0",
            "scoreboard players add @s rpg.bsec 1",
            "execute unless score @s rpg.bsn matches 1.. run function rpg:boss/bar_id",
            "execute store result storage rpg:tmp bn.n int 1 run scoreboard players get @s rpg.bsn",
            f"function rpg:boss/bar_ensure_{bid} with storage rpg:tmp bn",
            "execute unless entity @s[tag=rpg.bph2] store result score #h rpg.tmp run data get entity @s Health",
            "execute unless entity @s[tag=rpg.bph2] store result score #hm rpg.tmp run attribute @s minecraft:max_health get 0.5",
            f"execute unless entity @s[tag=rpg.bph2] if score #h rpg.tmp <= #hm rpg.tmp run function rpg:boss/p_{bid}",
            f"execute unless entity {near} run return 0",
            f"execute if entity @s[tag=rpg.bph2] if score @s rpg.bsec matches {b['cd2']}.. run return run function rpg:boss/a_{bid}",
            f"execute if score @s rpg.bsec matches {b['cd']}.. run function rpg:boss/a_{bid}",
        ])
        adds = []
        if b["adds"]:
            adds = ["execute store result score #a rpg.tmp if entity @e[tag=rpg.badd,distance=..24]",
                    *[f"execute if score #a rpg.tmp matches ..3 run {b['add']}" for _ in range(b["adds"])]]
        fn(f"boss/a_{bid}", ["scoreboard players set @s rpg.bsec 0", *b["ability"], *adds])
        fn(f"boss/p_{bid}", [
            "tag @s add rpg.bph2",
            "tellraw @a[distance=..48] " + snbt({"text": "⚔ " + b["rage"], "color": b["color"], "bold": True}),
            "playsound minecraft:entity.ravager.roar hostile @a[distance=..32] ~ ~ ~ 1 0.8",
            "particle minecraft:explosion ~ ~1 ~ 1 1 1 0 3",
            *b["phase"], *[b["add"]] * b["phase_adds"],
        ])
        js(f"data/rpg/loot_table/bosses/{bid}.json", {"type": "minecraft:entity", "pools": BOSS_LOOT[bid]})
        js(f"data/rpg/advancement/boss/slain_{bid}.json", {
            "criteria": {"slain": {"trigger": "minecraft:player_killed_entity", "conditions": {
                "entity": {"type": "minecraft:entity_properties", "entity": "this",
                           "predicate": {"minecraft:nbt": "{Tags:[\"rpg.boss_" + bid + "\"]}"}}}}},
            "rewards": {"function": f"rpg:boss/slain_{bid}"}})
        fn(f"boss/slain_{bid}", [
            f"advancement revoke @s only rpg:boss/slain_{bid}",
            "tellraw @a " + snbt([{"text": "⚔ ", "color": "gold"}, {"selector": "@s", "color": "yellow"},
                                  {"text": " has defeated ", "color": "gold"}, {"text": b["name"], "color": b["color"], "bold": True},
                                  {"text": "!", "color": "gold"}]),
            # everyone who fought shares the victory, not just whoever landed the last hit
            f"execute at @s as @a[distance=..{BOSS_PARTY_RANGE},gamemode=!spectator] at @s run function rpg:boss/reward_{bid}",
        ])
        fn(f"boss/reward_{bid}", [
            "title @s title " + snbt({"text": "Victory", "color": "gold", "bold": True}),
            "title @s subtitle " + snbt({"text": b["name"] + " has fallen", "color": b["color"]}),
            "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1",
            "xp add @s 10 levels",
        ])

    fn("boss/load", load)
    fn("boss/level", [
        "tag @s remove rpg.bnew", "$scoreboard players set @s rpg.mlvl $(level)", "function rpg:lvl/apply",
        # more health for each extra player nearby when it wakes
        f"execute store result score #np rpg.tmp if entity @a[distance=..{BOSS_PARTY_RANGE},gamemode=!spectator]",
        "scoreboard players remove #np rpg.tmp 1",
        f"execute if score #np rpg.tmp matches {BOSS_PARTY_MAX + 1}.. run scoreboard players set #np rpg.tmp {BOSS_PARTY_MAX}",
        f"execute if score #np rpg.tmp matches 1.. store result storage rpg:tmp bp.m double {BOSS_PARTY_HP} run scoreboard players get #np rpg.tmp",
        "execute if score #np rpg.tmp matches 1.. run function rpg:boss/party with storage rpg:tmp bp",
        "function rpg:boss/bar_id",
    ])
    fn("boss/party", ["attribute @s minecraft:max_health modifier remove rpg:party",
                      "$attribute @s minecraft:max_health modifier add rpg:party $(m) add_multiplied_total",
                      "execute store result entity @s Health float 0.01 run attribute @s minecraft:max_health get 100"])
    fn("boss/bar_id", ["execute store result score @s rpg.bsn run scoreboard players add #bsn rpg.const 1"])
    fn("boss/bar_val", ["$execute store result bossbar rpg:b$(n) value run data get entity @s Health"])
    fn("boss/bar_players", ["execute unless score @s rpg.bsn matches 1.. run return 0",
                            "execute store result storage rpg:tmp bn.n int 1 run scoreboard players get @s rpg.bsn",
                            "function rpg:boss/bar_show with storage rpg:tmp bn"])
    fn("boss/bar_show", ["$bossbar set rpg:b$(n) players @a[distance=..40]"])
    # bars of bosses that died or are in unloaded chunks go away; a boss that loads again remakes its bar
    fn("boss/bar_gc", ["data modify storage rpg:boss todo set from storage rpg:boss bars",
                       "data modify storage rpg:boss bars set value []", "function rpg:boss/bar_gc_step"])
    fn("boss/bar_gc_step", ["execute unless data storage rpg:boss todo[0] run return 0",
                            "data modify storage rpg:boss cur.n set from storage rpg:boss todo[0]",
                            "data remove storage rpg:boss todo[0]",
                            "function rpg:boss/bar_gc_one with storage rpg:boss cur",
                            "function rpg:boss/bar_gc_step"])
    fn("boss/bar_gc_one", ["$scoreboard players set #n rpg.tmp $(n)", "scoreboard players set #alive rpg.tmp 0",
                           "execute as @e[tag=rpg.boss] if score @s rpg.bsn = #n rpg.tmp run scoreboard players set #alive rpg.tmp 1",
                           "$execute if score #alive rpg.tmp matches 0 run return run bossbar remove rpg:b$(n)",
                           "$data modify storage rpg:boss bars append value $(n)"])
    fn("boss/bar_clear", ["execute unless data storage rpg:boss bars[0] run return 0",
                          "data modify storage rpg:boss cur.n set from storage rpg:boss bars[0]",
                          "data remove storage rpg:boss bars[0]",
                          "function rpg:boss/bar_clear_one with storage rpg:boss cur", "function rpg:boss/bar_clear"])
    fn("boss/bar_clear_one", ["$bossbar remove rpg:b$(n)"])
    fn("boss/tick_all", ["execute as @e[tag=rpg.boss] at @s run function rpg:boss/tick"])
    fn("boss/tick", tick)
    fn("boss/spot", spot)
    fn("boss/slow", ["execute as @e[type=minecraft:interaction,tag=rpg.bspot] at @s run function rpg:boss/spot",
                     "execute as @e[tag=rpg.boss] at @s run function rpg:boss/bar_players", "function rpg:boss/bar_gc"])
    fn("boss/drain", [  # the lich heals itself from nearby players
        "tag @s add rpg.bcast",
        "execute as @a[distance=..6,gamemode=!spectator,gamemode=!creative] run damage @s 3 minecraft:magic by @e[tag=rpg.bcast,limit=1]",
        "tag @s remove rpg.bcast",
        "particle minecraft:sculk_soul ~ ~1 ~ 2 1 2 0.02 20",
        "execute store result score #h rpg.tmp run data get entity @s Health",
        "scoreboard players add #h rpg.tmp 6",
        # capped at its real (leveled, party-scaled) max health, not the base value
        "execute store result score #hm rpg.tmp run attribute @s minecraft:max_health get",
        "execute if score #h rpg.tmp > #hm rpg.tmp run scoreboard players operation #h rpg.tmp = #hm rpg.tmp",
        "execute store result entity @s Health float 1 run scoreboard players get #h rpg.tmp",
    ])
    fn("boss/uninstall", [*[f"bossbar remove rpg:boss_{bid}" for bid in BOSSES], "function rpg:boss/bar_clear",
                          "scoreboard objectives remove rpg.bsn",
                          "kill @e[tag=rpg.boss]", "kill @e[type=minecraft:interaction,tag=rpg.bspot]",
                          "scoreboard objectives remove rpg.btime", "scoreboard objectives remove rpg.bsec"])
    fn("admin/boss", ["$execute positioned ^ ^ ^5 run function rpg:boss/spawn_$(id)"])
