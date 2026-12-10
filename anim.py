"""Flying creature animation: Sky Mounts and the lair wyrms.

Each creature is a body display and two wing displays. One pose sets all three at once: the wing stroke, a bank
into turns, a pitch on climbs and dives, and a body bob against the stroke. Poses are written out ahead of time and
picked by key (bank * 100 + pitch * 10 + wing), so a creature only touches its parts when its pose changes.
The owner (the mount's ghast, the wyrm's ravager) works out the key from how it moved since last tick.

Display frame: +x left, +y up, +z forward. A wing_r tip lies toward -x, so a turn about +z by -a raises it.
"""
import math

import dragons
import mounts

OBJS = ("rpg.apx", "rpg.apy", "rpg.apz", "rpg.ayw", "rpg.abk", "rpg.abh", "rpg.atm", "rpg.aph", "rpg.akey")

# (tip raise in degrees, body bob as a share of the rig's bob)
WINGS = {
    "up": (34, -0.5), "down": (-22, 1.0), "glide": (5, 0.0), "fold": (-40, 0.0),
    "tuck": (55, 0.0), "hover_up": (18, -0.3), "hover_down": (-10, 0.5), "breathe": (-36, 0.3),
}
W = {name: i for i, name in enumerate(WINGS)}
# mode -> (first wing, second wing, ticks per half stroke); a mode with one wing holds it
MODES = {
    "mount": {"hover": ("hover_up", "hover_down", 14), "flap": ("up", "down", 9), "fast": ("up", "down", 6),
              "glide": ("glide", "glide", 10)},
    "wyrm": {"flap": ("up", "down", 10), "fast": ("up", "down", 7), "glide": ("glide", "glide", 10),
             "tuck": ("tuck", "tuck", 10), "ground": ("fold", "breathe", 30)},
}
BANK_TURN = 2      # degrees of yaw per tick that count as turning
BANK_HOLD = 6      # ticks a bank lingers once the turn eases
CLIMB = 7          # hundredths of a block per tick up (or down) that count as climbing (diving)


def qaxis(axis, deg):
    h = math.radians(deg) / 2
    s, c = math.sin(h), math.cos(h)
    return {"x": (s, 0, 0, c), "y": (0, s, 0, c), "z": (0, 0, s, c)}[axis]


def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def qrot(q, v):
    r = qmul(qmul(q, (*v, 0)), (-q[0], -q[1], -q[2], q[3]))
    return r[:3]


def f(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return ("0" if s in ("-0", "") else s) + "f"


def tf(q, t, s):
    return ("{left_rotation:[" + ",".join(f(c) for c in q) + "],right_rotation:[0f,0f,0f,1f],"
            f"translation:[{f(t[0])},{f(t[1])},{f(t[2])}],scale:[{f(s)},{f(s)},{f(s)}]}}")


def rig(fn, name, scale, center, rel, tags, bank, pitch, bob):
    """Write anim/<name>/<key> for every pose (macro: $(dur)). rel: part -> its pivot from the body centre;
    pitch: (dive, level, climb) degrees, nose up positive."""
    for bi, b in enumerate((-1, 0, 1)):
        for pi, p in enumerate(pitch):
            att = qmul(qaxis("x", -p), qaxis("z", b * bank))
            for wi, (raise_, share) in enumerate(WINGS.values()):
                c = (center[0], center[1] + bob * share, center[2])
                lines = []
                for part, off in rel.items():
                    roll = 0 if part == "body" else -raise_ if part == "wing_r" else raise_
                    q = qmul(qaxis("x", -p), qaxis("z", b * bank + roll))
                    t = tuple(c[i] + d for i, d in enumerate(qrot(att, off)))
                    lines.append(f"$execute if entity @s[tag={tags[part]}] run data merge entity @s "
                                 f"{{start_interpolation:0,interpolation_duration:$(dur),transformation:{tf(q, t, scale)}}}")
                fn(f"anim/{name}/{bi * 100 + pi * 10 + wi}", lines)


def build(h):
    fn = h["fn"]
    fn("anim/load", [f"scoreboard objectives add {o} dummy" for o in OBJS])
    fn("anim/uninstall", [f"scoreboard objectives remove {o}" for o in OBJS])

    for big in (False, True):
        s, off = mounts.part_offsets(big)
        c = off["body"]
        rig(fn, f"m{int(big)}", s, c, {p: tuple(v - c[i] for i, v in enumerate(o)) for p, o in off.items()},
            {p: f"rpg.m{p}" for p in off}, bank=18, pitch=(-12, 0, 10), bob=0.08 if big else 0.06)
    hx, hy, hz = (v * dragons.BOSS_SCALE / 16 for v in mounts.HINGE_PX)
    rig(fn, "wyrm", dragons.BOSS_SCALE, (0, 0, 0), {"body": (0, 0, 0), "wing_r": (-hx, hy, hz), "wing_l": (hx, hy, hz)},
        {"body": "rpg.wbody", "wing_r": "rpg.wwing_r", "wing_l": "rpg.wwing_l"}, bank=22, pitch=(-24, 0, 14), bob=0.22)
    for kind, modes in MODES.items():
        for mode, (a, b, per) in modes.items():
            fn(f"anim/w/{kind}_{mode}", [f"scoreboard players set #wa rpg.tmp {W[a]}", f"scoreboard players set #wb rpg.tmp {W[b]}",
                                         f"scoreboard players set #aper rpg.tmp {per}"])

    # as the owner: how it moved since last tick -> #dy, #h2 (hundredths of a block), #ab bank, #ap pitch
    fn("anim/motion", [
        *[f"execute store result score #a{a} rpg.tmp run data get entity @s Pos[{i}] 100" for i, a in enumerate("xyz")],
        "execute store result score #ayaw rpg.tmp run data get entity @s Rotation[0]",
        "execute unless score @s rpg.apx matches -2147483648.. run function rpg:anim/motion_init",
        *[line for a in "xyz" for line in (f"scoreboard players operation #d{a} rpg.tmp = #a{a} rpg.tmp",
                                           f"scoreboard players operation #d{a} rpg.tmp -= @s rpg.ap{a}",
                                           f"scoreboard players operation @s rpg.ap{a} = #a{a} rpg.tmp")],
        "scoreboard players operation #dyaw rpg.tmp = #ayaw rpg.tmp",
        "scoreboard players operation #dyaw rpg.tmp -= @s rpg.ayw",
        "scoreboard players operation @s rpg.ayw = #ayaw rpg.tmp",
        "execute if score #dyaw rpg.tmp matches 180.. run scoreboard players remove #dyaw rpg.tmp 360",
        "execute if score #dyaw rpg.tmp matches ..-180 run scoreboard players add #dyaw rpg.tmp 360",
        "scoreboard players operation #h2 rpg.tmp = #dx rpg.tmp",
        "scoreboard players operation #h2 rpg.tmp *= #dx rpg.tmp",
        "scoreboard players operation #dz rpg.tmp *= #dz rpg.tmp",
        "scoreboard players operation #h2 rpg.tmp += #dz rpg.tmp",
        f"execute if score #dyaw rpg.tmp matches {BANK_TURN}.. run scoreboard players set @s rpg.abk 1",
        f"execute if score #dyaw rpg.tmp matches ..-{BANK_TURN} run scoreboard players set @s rpg.abk -1",
        f"execute unless score #dyaw rpg.tmp matches -{BANK_TURN - 1}..{BANK_TURN - 1} run scoreboard players set @s rpg.abh {BANK_HOLD}",
        f"execute if score #dyaw rpg.tmp matches -{BANK_TURN - 1}..{BANK_TURN - 1} run scoreboard players remove @s rpg.abh 1",
        "execute if score @s rpg.abh matches ..0 run scoreboard players set @s rpg.abk 0",
        "scoreboard players operation #ab rpg.tmp = @s rpg.abk",
        "scoreboard players add #ab rpg.tmp 1",
        "scoreboard players set #ap rpg.tmp 1",
        f"execute if score #dy rpg.tmp matches {CLIMB}.. run scoreboard players set #ap rpg.tmp 2",
        f"execute if score #dy rpg.tmp matches ..-{CLIMB} run scoreboard players set #ap rpg.tmp 0",
    ])
    fn("anim/motion_init", [*[f"scoreboard players operation @s rpg.ap{a} = #a{a} rpg.tmp" for a in "xyz"],
                            "scoreboard players operation @s rpg.ayw = #ayaw rpg.tmp",
                            "scoreboard players set @s rpg.akey -1"])
    # as the owner, with #wa #wb #aper set: advance the stroke -> #apply 1 and storage rpg:tmp anim {key, dur}
    fn("anim/stroke", [
        "scoreboard players set #apply rpg.tmp 0",
        "scoreboard players set #adur rpg.tmp 5",
        "scoreboard players add @s rpg.atm 1",
        "execute if score @s rpg.atm >= #aper rpg.tmp run function rpg:anim/turn",
        "scoreboard players operation #key rpg.tmp = #wa rpg.tmp",
        "execute if score @s rpg.aph matches 1 run scoreboard players operation #key rpg.tmp = #wb rpg.tmp",
        "scoreboard players operation #k rpg.tmp = #ab rpg.tmp",
        "scoreboard players set #c rpg.tmp 100",
        "scoreboard players operation #k rpg.tmp *= #c rpg.tmp",
        "scoreboard players operation #key rpg.tmp += #k rpg.tmp",
        "scoreboard players operation #k rpg.tmp = #ap rpg.tmp",
        "scoreboard players set #c rpg.tmp 10",
        "scoreboard players operation #k rpg.tmp *= #c rpg.tmp",
        "scoreboard players operation #key rpg.tmp += #k rpg.tmp",
        "execute if score #key rpg.tmp = @s rpg.akey run return 0",
        "scoreboard players operation @s rpg.akey = #key rpg.tmp",
        "scoreboard players set #apply rpg.tmp 1",
        "execute store result storage rpg:tmp anim.key int 1 run scoreboard players get #key rpg.tmp",
        "execute store result storage rpg:tmp anim.dur int 1 run scoreboard players get #adur rpg.tmp",
    ])
    fn("anim/turn", ["scoreboard players set @s rpg.atm 0", "scoreboard players add @s rpg.aph 1",
                     "execute if score @s rpg.aph matches 2.. run scoreboard players set @s rpg.aph 0",
                     "scoreboard players operation #adur rpg.tmp = #aper rpg.tmp"])
    fn("anim/apply", ["$function rpg:anim/$(rig)/$(key) {dur:$(dur)}"])  # as a part

    fn("anim/mount", [  # as the mount's ghast, after #rid is known
        "function rpg:anim/motion",
        'data modify storage rpg:tmp anim.rig set value "m0"',
        'execute if entity @s[tag=rpg.mbig] run data modify storage rpg:tmp anim.rig set value "m1"',
        "function rpg:anim/w/mount_hover",
        "execute if score #h2 rpg.tmp matches 100.. run function rpg:anim/w/mount_flap",
        "execute if score #dy rpg.tmp matches 5.. run function rpg:anim/w/mount_fast",
        "execute if score #rid rpg.tmp matches 1 if score #dy rpg.tmp matches ..-8 run function rpg:anim/w/mount_glide",
        "function rpg:anim/stroke",
    ])
    fn("anim/wyrm", [  # as the wyrm, after it moved this tick
        "function rpg:anim/motion",
        'data modify storage rpg:tmp anim.rig set value "wyrm"',
        "execute if score @s rpg.dst matches 3 run return run function rpg:anim/wyrm_ground",
        "function rpg:anim/w/wyrm_flap",
        "scoreboard players operation #k rpg.tmp = @s rpg.dtm",
        "scoreboard players set #c rpg.tmp 100",
        "scoreboard players operation #k rpg.tmp %= #c rpg.tmp",
        # circling: a few strokes, then a long glide
        "execute if score @s rpg.dst matches 0 if score #k rpg.tmp matches 50.. run function rpg:anim/w/wyrm_glide",
        "execute if score #dy rpg.tmp matches 5.. run function rpg:anim/w/wyrm_fast",
        "execute if score @s rpg.dst matches 4 run function rpg:anim/w/wyrm_fast",
        "execute if score @s rpg.dst matches 0 if score #dy rpg.tmp matches ..-5 run function rpg:anim/w/wyrm_glide",
        "execute if score @s rpg.dst matches 2 if score #dy rpg.tmp matches ..-5 run function rpg:anim/w/wyrm_glide",
        "execute if score @s rpg.dst matches 1 if score #dy rpg.tmp matches ..-10 run function rpg:anim/w/wyrm_tuck",
        "function rpg:anim/stroke",
    ])
    fn("anim/wyrm_ground", ["scoreboard players set #ab rpg.tmp 1", "scoreboard players set #ap rpg.tmp 1",
                            "function rpg:anim/w/wyrm_ground", "function rpg:anim/stroke"])
