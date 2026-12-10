"""The ruined castle: one per world, a short walk from spawn, meant as the home of the story.

Curtain walls with four corner towers (one fallen), a gatehouse on the south side, an outer bailey (barracks,
stables, smithy, well, training yard), an inner wall, and an inner ward with the great hall (throne, upper floor,
cellar dungeon below), a chapel and a library. Nothing hostile is placed in it.

Story hooks: marker entities tagged rpg.story and rpg.castle_<spot> stand at the places a quest can use
(see SPOTS). Find one with @e[type=minecraft:marker,tag=rpg.castle_throne] and so on.

Placement: a concentric_rings structure set with one ring of one castle, like a stronghold but at distance 2,
puts it about 4-10 chunks from the world origin, moved onto land if that spot is water.
"""
from great import clear, round_tower, perimeter, disc_cells
from structures import item, table, pool, TOME

W = 72            # footprint, x and z
G = 7             # template y of the ground; the cellar lies below it
TOP = 24          # air cleared this high above the ground
SALT = 70114583
# any land biome (no oceans, rivers or shores): spawn is always on land, and the castle must not miss it
GROUND = ["plains", "sunflower_plains", "snowy_plains", "ice_spikes", "desert", "swamp", "mangrove_swamp", "forest",
          "flower_forest", "birch_forest", "old_growth_birch_forest", "dark_forest", "pale_garden", "dappled_forest", "taiga",
          "snowy_taiga", "old_growth_pine_taiga", "old_growth_spruce_taiga", "savanna", "savanna_plateau", "windswept_savanna",
          "windswept_hills", "windswept_gravelly_hills", "windswept_forest", "jungle", "sparse_jungle", "bamboo_jungle",
          "badlands", "eroded_badlands", "wooded_badlands", "meadow", "cherry_grove", "grove", "snowy_slopes", "stony_peaks",
          "jagged_peaks", "frozen_peaks", "mushroom_fields"]
SPOTS = ("gate", "courtyard", "well", "hall", "throne", "chapel", "library", "dungeon", "barracks", "watchtower")


def castle(t):
    stone = t.pick("stone_bricks", "stone_bricks", "stone_bricks", "cracked_stone_bricks", "mossy_stone_bricks")
    rubble = t.pick("cobblestone", "mossy_cobblestone", "gravel", "andesite", "stone_bricks", "cracked_stone_bricks")
    ground = t.pick("grass_block", "grass_block", "grass_block", "coarse_dirt", "grass_block", "podzol")
    weeds = t.pick("short_grass", "short_grass", "fern", "moss_carpet", "air", "air", "air")
    spots = {}

    def spot(name, x, y, z):
        spots[name] = (x, y, z)

    def rubble_pile(x1, z1, x2, z2, chance=0.55, high=0.2):
        for x in range(x1, x2 + 1):
            for z in range(z1, z2 + 1):
                if t.r.random() < chance:
                    t.set(x, 1, z, rubble())
                    if t.r.random() < high:
                        t.set(x, 2, z, rubble())

    def ruin_top(x1, z1, x2, z2, lo, hi):
        """Knock a ragged edge into the walls of a box between heights lo and hi."""
        for x, z in perimeter(x1, z1, x2, z2):
            cut = t.r.randint(lo, hi)
            for y in range(cut, hi + 1):
                t.set(x, y, z, "air")

    clear(t, W, W, TOP, ground)
    for x in range(W):
        for z in range(W):
            if t.r.random() < 0.25:
                t.set(x, 1, z, weeds())

    # ---- curtain wall: two thick, walk on top at y 8, crenels on the outer line
    towers = [(6, 6), (65, 6), (6, 65), (65, 65)]
    for x, z in list(perimeter(4, 4, 67, 67)) + list(perimeter(5, 5, 66, 66)):
        if any((x - a) ** 2 + (z - b) ** 2 <= 30 for a, b in towers):
            continue
        t.fill(x, 1, z, x, 8, z, stone)
        if (x in (4, 67) or z in (4, 67)) and (x + z) % 2 == 0:
            t.set(x, 9, z, "stone_brick_wall")
    for (x1, z1, x2, z2), y, inside in (((4, 45, 5, 50), 3, (6, 44, 9, 51)), ((66, 17, 67, 21), 4, (62, 16, 65, 22)),
                                        ((49, 4, 54, 5), 5, (48, 6, 55, 8))):
        t.fill(x1, y, z1, x2, 9, z2, "air")                      # breaches, rubble spilled both ways
        rubble_pile(*inside)
    rubble_pile(0, 44, 3, 51, 0.4)
    rubble_pile(68, 16, 71, 22, 0.4)

    # ---- corner towers; the north-east one has fallen
    for cx, cz in towers:
        sx, sz = (1 if cx < 36 else -1), (1 if cz < 36 else -1)
        round_tower(t, cx, cz, 5, 16, (8, 16), lambda y: stone(), ladder_side=sz)
        t.fill(cx + 5 * sx, 1, cz + 2 * sz, cx + 5 * sx, 3, cz + 2 * sz, "air")     # ground door into the ward
        for x, z in ((cx + 5 * sx, cz - sz), (cx - sx, cz + 5 * sz)):
            t.fill(x, 9, z, x, 10, z, "air")                                       # doors onto the wall walk
        t.set(cx, 7, cz, "lantern[hanging=true]")
    for x, z, inner in disc_cells(65, 6, 5):
        cut = t.r.randint(7, 11)
        for y in range(cut, 18):
            t.set(x, y, z, "air")
    rubble_pile(56, 0, 71, 14, 0.35, 0.3)
    spot("watchtower", 6, 17, 65)

    # ---- mid-wall towers, east and west
    for x1 in (1, 64):
        t.fill(x1, 1, 30, x1 + 6, 12, 37, stone)
        t.fill(x1 + 1, 1, 31, x1 + 5, 11, 36, "air")
        t.fill(x1 + 1, 8, 31, x1 + 5, 8, 36, "spruce_planks")
        for x, z in perimeter(x1, 30, x1 + 6, 37):
            if (x + z) % 2 == 0:
                t.set(x, 13, z, "stone_brick_wall")
        door_x = x1 + 6 if x1 == 1 else x1
        t.fill(door_x, 1, 33, door_x, 3, 34, "air")
        for y in range(1, 9):
            t.set(x1 + 3, y, 31, "ladder[facing=south]")
        walk = (4, 5) if x1 == 1 else (66, 67)
        for z in (30, 37):
            t.fill(walk[0], 9, z, walk[1], 10, z, "air")                           # doors onto the wall walk

    # ---- gatehouse on the south wall, with the road running through it
    for gx in (27, 40):
        t.fill(gx, 1, 61, gx + 4, 13, 70, stone)
        t.fill(gx + 1, 1, 62, gx + 3, 12, 69, "air")
        t.fill(gx + 1, 7, 62, gx + 3, 7, 69, "spruce_planks")
        for x, z in perimeter(gx, 61, gx + 4, 70):
            if (x + z) % 2 == 0:
                t.set(x, 14, z, "stone_brick_wall")
        for y in (3, 4, 9, 10):
            t.set(gx + 2, y, 70, "air")                                            # arrow slits
        t.fill(gx + (4 if gx == 27 else 0), 1, 64, gx + (4 if gx == 27 else 0), 3, 65, "air")
        for y in range(1, 8):
            t.set(gx + 2, y, 62, "ladder[facing=south]")
    t.fill(32, 1, 61, 39, 12, 70, stone)
    t.fill(33, 1, 61, 38, 6, 70, "air")
    t.fill(33, 6, 61, 38, 6, 70, "stone_brick_slab[type=top]")
    t.fill(33, 5, 68, 38, 6, 68, "iron_bars")                                       # portcullis, raised
    for x in range(33, 39):
        if t.r.random() < 0.5:
            t.set(x, 4, 68, "iron_bars")
    for x in range(32, 40):
        if (x + 61) % 2 == 0:
            t.set(x, 13, 61, "stone_brick_wall")
            t.set(x, 13, 70, "stone_brick_wall")
    road = t.pick("gravel", "coarse_dirt", "cobblestone", "dirt_path", "dirt_path")
    for z in range(32, W):                                                          # from the hall door out past the gate
        for x in range(34, 38):
            t.set(x, 0, z, road())
            if t.blocks[(x, 1, z)][0] in ("short_grass", "fern", "moss_carpet"):
                t.set(x, 1, z, "air")
    spot("gate", 35, 1, 72 - 1)

    # ---- inner wall between the bailey (south) and the ward (north), with an open gate
    for x in range(6, 66):
        if 33 <= x <= 38:
            continue
        h = 6 if not (14 <= x <= 19 or 50 <= x <= 53) else t.r.randint(1, 3)
        t.fill(x, 1, 38, x, h, 39, stone)
        if h == 6 and x % 2 == 0:
            t.set(x, 7, 38, "stone_brick_wall")
    rubble_pile(13, 40, 20, 42)
    for x in (32, 39):
        t.fill(x, 1, 38, x, 8, 39, "chiseled_stone_bricks")
    t.fill(33, 7, 38, 38, 8, 39, stone)
    for z in range(38, 40):
        t.set(33, 6, z, "stone_brick_stairs[facing=east,half=top]")
        t.set(38, 6, z, "stone_brick_stairs[facing=west,half=top]")

    # ---- the great hall
    hx1, hx2, hz1, hz2 = 20, 51, 9, 31
    t.fill(hx1, 0, hz1, hx2, 0, hz2, "polished_andesite")
    for y in range(1, 15):
        for x, z in perimeter(hx1, hz1, hx2, hz2):
            corner = x in (hx1, hx2) and z in (hz1, hz2)
            t.set(x, y, z, "chiseled_stone_bricks" if corner else stone())
    t.fill(hx1 + 1, 7, hz1 + 1, hx2 - 1, 7, hz2 - 1, "spruce_planks")             # upper floor
    for x in range(hx1 + 3, hx2 - 2, 6):                                             # tall windows
        for z in (hz1, hz2):
            if not (33 <= x <= 38 and z == hz2):
                t.fill(x, 3, z, x + 1, 5, z, "air")
                t.fill(x, 9, z, x + 1, 11, z, "air")
    for z in range(hz1 + 4, hz2 - 2, 6):
        for x in (hx1, hx2):
            t.fill(x, 3, z, x, 5, z + 1, "air")
            t.fill(x, 9, z, x, 11, z + 1, "air")
    t.fill(34, 1, hz2, 37, 5, hz2, "air")                                           # main door
    t.set(34, 5, hz2, "stone_brick_stairs[facing=east,half=top]")
    t.set(37, 5, hz2, "stone_brick_stairs[facing=west,half=top]")
    for px in (26, 32, 39, 45):                                                      # pillars
        for pz in (15, 25):
            t.fill(px, 1, pz, px, 6, pz, "polished_andesite" if px % 2 else "chiseled_stone_bricks")
            t.set(px, 6, pz, "chiseled_stone_bricks")
    for x in range(34, 38):                                                          # carpet to the dais
        for z in range(14, hz2):
            if t.r.random() < 0.85:
                t.set(x, 1, z, "red_carpet")
    t.fill(29, 1, 10, 42, 1, 13, "polished_andesite")                               # dais and throne
    for x in range(29, 43):
        t.set(x, 1, 14, "polished_andesite_stairs[facing=south,half=bottom]")
    t.set(35, 2, 11, "dark_oak_stairs[facing=south,half=bottom]")
    t.set(36, 2, 11, "dark_oak_stairs[facing=south,half=bottom]")
    t.fill(35, 2, 10, 36, 4, 10, "gold_block")
    t.set(34, 2, 11, "dark_oak_fence")
    t.set(37, 2, 11, "dark_oak_fence")
    for x in (31, 40):
        t.set(x, 2, 10, "red_banner")
    spot("throne", 35, 2, 12)
    for tx in (24, 47):                                                              # long tables and benches
        for z in range(17, 24):
            t.set(tx, 1, z, "spruce_slab[type=top]")
            if t.r.random() < 0.7:
                t.set(tx - 1, 1, z, "spruce_stairs[facing=east,half=bottom]")
            if t.r.random() < 0.7:
                t.set(tx + 1, 1, z, "spruce_stairs[facing=west,half=bottom]")
        t.set(tx, 2, 19, "candle[candles=3,lit=false]")
    for lx, lz in ((29, 20), (42, 20), (35, 26)):
        t.set(lx, 6, lz, "lantern[hanging=true]")
    spot("hall", 35, 1, 22)
    for y in range(1, 7):                                                            # stair up along the west wall
        t.set(hx1 + 1, y, hz2 - 1 - y, "spruce_stairs[facing=north,half=bottom]")
        t.fill(hx1 + 1, 7, hz2 - 1 - y, hx1 + 2, 7, hz2 - 1 - y, "air")
    for x in range(30, 43):                                                          # collapsed upper floor
        for z in range(16, 25):
            if (x - 36) ** 2 / 36 + (z - 20) ** 2 / 16 <= 1:
                t.set(x, 7, z, "air")
    rubble_pile(31, 17, 41, 23, 0.4)
    for x in range(hx1 + 1, hx2):                                                    # a roof over the north end only
        for z in range(hz1 + 1, 16):
            t.set(x, 14, z, "spruce_planks" if t.r.random() < 0.85 else "air")
    ruin_top(hx1, hz1, hx2, hz2, 9, 14)
    for x in range(hx1, hx2 + 1):                                                    # walls crenelled where they stand
        for z in (hz1, hz2):
            if (x + z) % 2 == 0 and (x, 14, z) in t.blocks and t.blocks[(x, 14, z)][0] != "air":
                t.set(x, 15, z, "stone_brick_wall")
    t.chest(hx2 - 2, 8, hz1 + 2, "castle_supplies", "west")

    # ---- the cellar under the hall, down a stair in the south-east corner
    cy = -6
    # deepslate, not stone bricks: the decay processor knocks holes in those, and below sea level water gets in
    t.fill(hx1, cy - 1, hz1, hx2, -1, hz2, "deepslate_bricks")
    t.fill(hx1 + 1, cy, hz1 + 1, hx2 - 1, -1, hz2 - 1, "air")
    t.fill(hx1 + 1, cy - 1, hz1 + 1, hx2 - 1, cy - 1, hz2 - 1, t.pick("cobblestone", "cobbled_deepslate", "mossy_cobblestone"))
    for i in range(7):                                                              # stair down along the east wall
        z = hz2 - 2 - i
        t.set(hx2 - 1, -i, z, "deepslate_brick_stairs[facing=south,half=bottom]")
        for y in range(-i + 1, 1):
            t.set(hx2 - 1, y, z, "air")
    for cx in range(hx1 + 2, hx2 - 4, 5):                                           # cells along the north wall
        t.fill(cx + 4, cy, hz1 + 1, cx + 4, -1, hz1 + 5, "deepslate_bricks")
        t.fill(cx, cy, hz1 + 6, cx + 3, -2, hz1 + 6, "iron_bars")
        t.set(cx + 1, cy, hz1 + 6, "air")
        t.set(cx + 1, cy + 1, hz1 + 6, "air")
        if t.r.random() < 0.6:
            t.set(cx + 1, cy, hz1 + 2, "cobweb")
    for cx in range(hx1 + 3, hx2 - 3, 6):
        for cz in (hz1 + 12, hz2 - 4):
            t.set(cx, -1, cz, "lantern[hanging=true]")
    for x in range(hx1 + 1, hx2):
        for z in range(hz1 + 7, hz2):
            if t.r.random() < 0.04:
                t.set(x, cy, z, "cobweb")
    t.chest(hx1 + 2, cy, hz2 - 2, "castle_supplies", "east")
    t.set(hx1 + 2, cy, hz2 - 3, "barrel[facing=up]")
    t.set(hx1 + 3, cy, hz2 - 2, "barrel[facing=up]")
    spot("dungeon", 30, cy, hz1 + 9)

    # ---- the chapel, north-east
    cx1, cx2, cz1, cz2 = 54, 62, 13, 29
    t.fill(cx1, 0, cz1, cx2, 0, cz2, "polished_diorite")
    for y in range(1, 10):
        for x, z in perimeter(cx1, cz1, cx2, cz2):
            t.set(x, y, z, stone())
    glass = t.pick("light_blue_stained_glass", "purple_stained_glass", "yellow_stained_glass", "red_stained_glass")
    for z in range(cz1 + 2, cz2 - 1, 3):
        for x in (cx1, cx2):
            for y in range(3, 7):
                t.set(x, y, z, glass() if t.r.random() < 0.7 else "air")
    for x in range(cx1 + 3, cx2 - 2):
        for y in range(4, 8):
            t.set(x, y, cz1, glass() if t.r.random() < 0.75 else "air")
    t.fill(57, 1, cz2, 59, 4, cz2, "air")
    t.fill(56, 1, cz1 + 1, 60, 1, cz1 + 2, "polished_andesite")
    t.fill(57, 2, cz1 + 1, 59, 2, cz1 + 1, "chiseled_stone_bricks")
    t.set(57, 3, cz1 + 1, "candle[candles=2,lit=false]")
    t.set(59, 3, cz1 + 1, "candle[candles=4,lit=false]")
    t.set(58, 3, cz1 + 1, "lectern[facing=south]")
    for z in range(cz1 + 5, cz2 - 2, 2):                                            # pews
        for x in (cx1 + 1, cx1 + 2, cx2 - 2, cx2 - 1):
            if t.r.random() < 0.8:
                t.set(x, 1, z, "spruce_stairs[facing=south,half=bottom]")
    t.set(58, 8, 21, "lantern[hanging=true]")
    ruin_top(cx1, cz1, cx2, cz2, 7, 9)
    for x in range(cx1 + 1, cx2):                                                    # what is left of the roof
        for z in range(cz1 + 1, cz1 + 7):
            if t.r.random() < 0.7:
                t.set(x, 9, z, "dark_oak_slab[type=bottom]")
    spot("chapel", 58, 1, cz1 + 4)

    # ---- the library, west
    lx1, lx2, lz1, lz2 = 8, 17, 14, 31
    t.fill(lx1, 0, lz1, lx2, 0, lz2, "spruce_planks")
    for y in range(1, 9):
        for x, z in perimeter(lx1, lz1, lx2, lz2):
            t.set(x, y, z, stone())
    t.fill(lx2, 1, 22, lx2, 3, 23, "air")
    for z in range(lz1 + 1, lz2):
        for y in range(1, 4):
            if t.r.random() < 0.75:
                t.set(lx1 + 1, y, z, "bookshelf")
    for x in range(lx1 + 2, lx2):
        for y in range(1, 4):
            if t.r.random() < 0.75:
                t.set(x, y, lz1 + 1, "bookshelf")
    for z in range(lz1 + 4, lz2 - 2, 4):                                            # free-standing shelves
        for x in range(lx1 + 3, lx1 + 6):
            for y in range(1, 3):
                if t.r.random() < 0.7:
                    t.set(x, y, z, "bookshelf")
    t.set(lx2 - 2, 1, lz2 - 3, "lectern[facing=west]")
    t.set(lx2 - 2, 1, lz1 + 3, "lectern[facing=west]")
    t.set(13, 7, 22, "lantern[hanging=true]")
    t.chest(lx1 + 1, 1, lz2 - 1, "castle_library", "east")
    ruin_top(lx1, lz1, lx2, lz2, 5, 8)
    spot("library", 14, 1, 24)

    # ---- outer bailey: barracks, stables, smithy, training yard, well
    bx1, bx2, bz1, bz2 = 9, 23, 43, 53
    t.fill(bx1, 0, bz1, bx2, 0, bz2, "spruce_planks")
    for y in range(1, 5):
        for x, z in perimeter(bx1, bz1, bx2, bz2):
            t.set(x, y, z, stone())
    ruin_top(bx1, bz1, bx2, bz2, 2, 4)
    t.fill(bx2, 1, 47, bx2, 3, 48, "air")
    for i, x in enumerate(range(bx1 + 2, bx2 - 1, 3)):
        if i % 2 == 0 or t.r.random() < 0.5:
            t.bed(x, 1, bz1 + 1, "south", "brown")
            t.bed(x, 1, bz2 - 2, "north", "brown")
    t.chest(bx1 + 1, 1, 48, "castle_supplies", "east")
    spot("barracks", 16, 1, 48)

    sx1, sx2, sz1, sz2 = 50, 63, 43, 57
    for z in range(sz1, sz2 + 1):
        t.set(sx2, 0, z, "cobblestone")
        for y in range(1, 4):
            t.set(sx2, y, z, "spruce_planks" if y < 3 or t.r.random() < 0.6 else "air")
    for z in range(sz1, sz2 + 1, 3):                                                # stalls
        for x in range(sx1 + 4, sx2):
            t.set(x, 1, z, "spruce_fence")
        t.set(sx2 - 1, 1, z + 1, "hay_block[axis=y]")
        if t.r.random() < 0.5:
            t.set(sx2 - 1, 2, z + 1, "hay_block[axis=y]")
    for x in range(sx1 + 4, sx2 + 1):
        for z in range(sz1, sz2 + 1):
            if t.r.random() < 0.55:
                t.set(x, 4, z, "spruce_slab[type=bottom]")
    t.set(sx2 - 1, 1, sz2 - 1, "water_cauldron[level=3]")

    for x in range(12, 23):                                                          # smithy
        for z in range(54, 62):
            t.set(x, 0, z, "cobblestone")
    t.fill(12, 1, 54, 12, 4, 61, stone)
    t.fill(12, 1, 61, 22, 4, 61, stone)
    for x, z in ((15, 55), (15, 60), (21, 55), (21, 60)):
        t.fill(x, 1, z, x, 4, z, "spruce_log[axis=y]")
    t.fill(13, 5, 54, 22, 5, 61, "spruce_slab[type=bottom]")
    for x in range(13, 23):
        for z in range(54, 62):
            if t.r.random() < 0.3:
                t.set(x, 5, z, "air")
    t.set(13, 1, 57, "blast_furnace[facing=east]")
    t.set(13, 1, 58, "blast_furnace[facing=east]")
    t.set(17, 1, 58, "chipped_anvil[facing=north]")
    t.set(19, 1, 59, "grindstone[face=floor,facing=north]")
    t.set(13, 1, 60, "lava_cauldron")
    t.set(20, 1, 55, "smithing_table")

    for x, z in ((26, 55), (30, 55), (26, 59), (30, 59)):                           # training yard
        t.set(x, 1, z, "hay_block[axis=y]")
        t.set(x, 2, z, "target")
        t.set(x, 3, z, "carved_pumpkin[facing=south]")
    for x in range(24, 33):
        for z in (53, 61):
            if t.r.random() < 0.8:
                t.set(x, 1, z, "spruce_fence")

    wx, wz = 45, 50                                                                 # well
    for x, z, inner in disc_cells(wx, wz, 2):
        t.set(x, 0, z, "water" if inner else "cobblestone")
        t.set(x, -1, z, "water" if inner else "cobblestone")
        t.set(x, -2, z, "cobblestone")
        t.set(x, 1, z, "air" if inner else "stone_brick_wall")
    for x, z in ((wx - 2, wz), (wx + 2, wz)):
        t.fill(x, 2, z, x, 3, z, "spruce_fence")
    t.fill(wx - 2, 4, wz, wx + 2, 4, wz, "spruce_slab[type=bottom]")
    spot("well", wx, 1, wz + 3)
    spot("courtyard", 35, 1, 46)

    # dead trees and loose stones about the place
    for x, z in ((24, 45), (46, 61), (58, 33), (25, 34)):
        h = t.r.randint(3, 5)
        t.fill(x, 1, z, x, h, z, "spruce_log[axis=y]")
        t.set(x + 1, h - 1, z, "spruce_log[axis=x]")
    for _ in range(40):
        x, z = t.r.randint(6, 65), t.r.randint(40, 65)
        if (x, 1, z) not in t.blocks or t.blocks[(x, 1, z)][0] in ("air", "short_grass", "fern", "moss_carpet"):
            t.set(x, 1, z, t.pick("cobblestone", "mossy_cobblestone", "stone_button[face=floor,facing=north]", "andesite")())

    assert set(spots) == set(SPOTS), "keep SPOTS (and the README list) in step with the markers"
    for name, (x, y, z) in spots.items():
        t.ents.append((x, y, z, {"id": "minecraft:marker", "Tags": ["rpg.story", f"rpg.castle_{name}"]}))

    # everything above was laid out with the ground at y 0; lift it so the cellar fits in the template
    t.blocks = {(x, y + G, z): v for (x, y, z), v in t.blocks.items()}
    t.ents = [(x, y + G, z, e) for x, y, z, e in t.ents]


LOOT = {
    "castle_supplies": [pool([item("bread", 2, 6), item("apple", 1, 4), item("torch", 4, 12), item("coal", 3, 8),
                              item("iron_ingot", 1, 4), item("arrow", 4, 12), item("leather", 1, 4), item("candle", 1, 3, w=5),
                              item("iron_sword", w=2), item("shield", w=2)], {"type": "minecraft:uniform", "min": 3, "max": 6}),
                        pool([table("lore_arms")], chance=0.25)],
    "castle_library": [pool([item("book", 2, 5), item("paper", 3, 8), item("writable_book", w=5), item("ink_sac", 1, 3),
                             item("experience_bottle", 1, 4), item("lapis_lazuli", 2, 6)], {"type": "minecraft:uniform", "min": 3, "max": 5}),
                       pool([table("lore_seals")], chance=0.4), TOME],
}


def register(s):
    s.STRUCTURES["ruined_castle"] = (castle, 1, "castle", "castle_ground", -(G + 1), "beard_box")
    s.BIOMES["castle_ground"] = GROUND
    s.LOOT.update(LOOT)
    s.PROCESSORS["ruined_castle"] = "rpg:castle_decay"
    s.DRY.add("ruined_castle")   # the cellar's bars and stairs would otherwise pick up groundwater and flood it
    s.GROUPS["castle"] = (0, 0, SALT)
    s.PLACEMENTS["castle"] = {"type": "minecraft:concentric_rings", "distance": 2, "spread": 1, "count": 1,
                              "preferred_biomes": "#rpg:castle_ground", "salt": SALT}
