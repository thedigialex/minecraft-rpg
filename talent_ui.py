"""Class screens: the Character hub, skill list and skill details, loadout dropdowns, path picker, help page,
the main-menu button badge, level-up nudges and the action-bar loadout strip.

Screens that change per player are macro `dialog show` lines; "@@x@@" placeholders become $(x), filled from storage rpg:ui.
"""
import json
import re

from classes import CLASS_MAX_LEVEL, CLASSES, JOB_LEVELS, MAX_RANK, TYPES, book_hint, seal_name
from talents import (POINT_RANGES, RANK_CD, RANK_CODES, RANK_POWER, SKILL_CODES, cond, items_at, path_ready, skills_at,
                     stars)

W = 300
TIER_WORD = {1: "first", 2: "second"}


HUNTER_KIND = {1: "\nFires with the next arrow you shoot", 2: "\nFires when you start drawing your bow"}


def mj(obj):
    """JSON for a macro line: @@x@@ becomes $(x) inside its string; "@@!x@@" (a list or compound from storage) loses its quotes."""
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return re.sub(r"@@(\w+)@@", r"$(\1)", re.sub(r'"@@!(\w+)@@"', r"@@\1@@", s))


def trig(n):
    return {"type": "minecraft:run_command", "command": f"/trigger rpg.ctrig set {n}"}


def btn(label, action, tooltip=None, width=W):
    b = {"label": label, "width": width, "action": action}
    if tooltip:
        b["tooltip"] = {"text": tooltip} if isinstance(tooltip, str) else tooltip
    return b


def dialog(title, body, actions="@@!a@@", exit_=None, columns=1, inputs=None):
    d = {"type": "minecraft:multi_action", "title": title,
         "body": [{"type": "minecraft:plain_message", "width": W + 20, "contents": b} for b in body],
         "columns": columns, "can_close_with_escape": True, "pause": False, "after_action": "none", "actions": actions}
    if inputs:
        d["inputs"] = inputs
    if exit_:
        d["exit_action"] = exit_
    return d


def pool_name(c, tier, pidx):
    return "Basic" if tier == 0 else c["paths"][tier][pidx - 1]["name"]


def cd_at(ticks, r):
    return f"{ticks * (100 - RANK_CD * (r - 1)) // 100 / 20:g}"


def buff_at(desc, r):
    """'+1 heart per rank' at rank 3 -> '+3 hearts'."""
    m = re.match(r"^(.*?)(\d+(?:\.\d+)?)(%|s)?( .*?) per rank(.*)$", desc)
    if not m:
        return desc
    pre, num, unit, word, tail = m.groups()
    v = round(float(num) * r, 2)
    if word.strip() in ("heart", "armor point") and v != 1:
        word += "s"
    return f"{pre}{v:g}{unit or ''}{word}{tail}"


def build(h):
    fn, js, snbt = h["fn"], h["js"], h["snbt"]
    codes = list(SKILL_CODES)
    menu_body, menu_rest = h["menu_body"], h["menu_rest"]
    back_hub = btn({"text": "← Character"}, trig(19), width=120)

    def append(item):
        return "data modify storage rpg:ui a append value " + snbt(item)

    # ---------------- shared: names of the 3 equipped skills, class colour/name, spendable points
    names = [*[f'data modify storage rpg:ui n{s} set value "empty"' for s in (1, 2, 3)]]
    for c in CLASSES.values():
        names += [f'execute if score @s rpg.class matches {c["id"]} run data modify storage rpg:ui col set value "{c["color"]}"',
                  f'execute if score @s rpg.class matches {c["id"]} run data modify storage rpg:ui cls set value "{c["jobs"][0]}"']
        for code in codes:
            for pidx, s in skills_at(c, code):
                if s["ready"]:
                    for slot in (1, 2, 3):
                        names.append(f"execute if score @s rpg.eq{slot} matches {code} {cond(c, code // 10, pidx)} "
                                     f"run data modify storage rpg:ui n{slot} set value {json.dumps(s['name'])}")
    fn("talent/ui/names", names)
    # points the player can spend now: a path's points only count once that path is chosen
    fn("talent/ui/spendable", [
        "function rpg:talent/points",
        "scoreboard players operation #ptall rpg.tmp = #pt0 rpg.tmp",
        "execute if score @s rpg.p1 matches 1.. run scoreboard players operation #ptall rpg.tmp += #pt1 rpg.tmp",
        "execute if score @s rpg.p2 matches 1.. run scoreboard players operation #ptall rpg.tmp += #pt2 rpg.tmp",
    ])

    # ---------------- Character hub (rpg.ctrig 19)
    hub = [
        "execute if score @s rpg.class matches 0 run return run function rpg:menu/class",
        "function rpg:talent/ui/spendable",
        "function rpg:talent/ui/names",
        "scoreboard players operation #lvl rpg.tmp = @s rpg.clvl",
        "function rpg:menu/class_calc",
        "data modify storage rpg:ui f set from storage rpg:menu f",
        "data modify storage rpg:ui e set from storage rpg:menu e",
        *[f"execute store result storage rpg:ui {k} int 1 run scoreboard players get {v}" for k, v in (
            ("lvl", "@s rpg.clvl"), ("xp", "@s rpg.cxp"), ("next", "#next rpg.tmp"), ("mana", "@s rpg.mana"),
            ("mmax", "@s rpg.mana_max"), ("pt", "#ptall rpg.tmp"))],
        "function rpg:talent/ui/xpt with storage rpg:ui",
        f'execute if score @s rpg.clvl matches {CLASS_MAX_LEVEL}.. run data modify storage rpg:ui xpt set value "max level"',
    ]
    for cname, c in CLASSES.items():
        for t, lv in JOB_LEVELS.items():
            k = f"p{t}"
            pre = f"execute if score @s rpg.class matches {c['id']} "
            for i, p in enumerate(c["paths"][t], start=1):
                hub += [pre + f"if score @s rpg.{k} matches {i} run data modify storage rpg:ui {k} set value {json.dumps(p['name'] + ' — ' + p['blurb'])}",
                        pre + f"if score @s rpg.{k} matches {i} run data modify storage rpg:ui {k}c set value \"{c['color']}\""]
            none = f"unless score @s rpg.{k} matches 1.. "
            hub += [pre + none + f"run data modify storage rpg:ui {k} set value \"unlocks at class Lv {lv} with a {seal_name(cname, t)}\"",
                    pre + none + f"run data modify storage rpg:ui {k}c set value \"dark_gray\"",
                    pre + none + f"if score @s rpg.pend matches {t} run data modify storage rpg:ui {k} set value \"⚑ ready to choose!\"",
                    pre + none + f"if score @s rpg.pend matches {t} run data modify storage rpg:ui {k}c set value \"gold\""]
    hub += [
        "data modify storage rpg:ui a set value []",
        "execute if score #ptall rpg.tmp matches 1.. run function rpg:talent/ui/hub_pts with storage rpg:ui",
        "execute unless score #ptall rpg.tmp matches 1.. run " + append(btn({"text": "✦ Skills & upgrades", "color": "gold"}, trig(20),
                                                                           "See what each skill does and spend skill points")),
        "execute if score @s rpg.pend matches 1.. run " + append(btn(
            [{"text": "⚑ Choose your path", "color": "gold", "bold": True}, {"text": "  (waiting for you)", "color": "yellow"}], trig(23))),
        "function rpg:stat/hub_btn",
        append(btn({"text": "🎒 Loadout: pick your 3 skills", "color": "aqua"}, trig(21), "Choose which skills F cycles through")),
        append(btn({"text": "🌿 Gathering specializations", "color": "green"}, trig(22))),
        append(btn({"text": "❓ How classes work", "color": "gray"}, {"type": "minecraft:show_dialog", "dialog": "rpg:talent_help"})),
        "function rpg:talent/ui/hub_show with storage rpg:ui",
    ]
    fn("talent/ui/hub", hub)
    fn("talent/ui/xpt", ['$data modify storage rpg:ui xpt set value "$(xp) / $(next) XP"'])
    fn("talent/ui/hub_pts", ["$" + append(btn([{"text": "✦ Skills & upgrades", "color": "gold"},
                                                 {"text": "   $(pt) point(s) to spend", "color": "green", "bold": True}], trig(20),
                                                "See what each skill does and spend skill points"))])
    fn("talent/ui/hub_show", ["$dialog show @s " + mj(dialog(
        {"text": "⚔ @@cls@@", "color": "@@col@@", "bold": True},
        [["", {"text": "Class Lv @@lvl@@   ", "color": "white", "bold": True},
          {"text": "@@f@@", "color": "aqua"}, {"text": "@@e@@", "color": "dark_gray"}, {"text": "   @@xpt@@\n", "color": "gray"},
          {"text": "◆ Mana @@mana@@ / @@mmax@@\n\n", "color": "aqua"},
          {"text": "Path I:   ", "color": "gray"}, {"text": "@@p1@@\n", "color": "@@p1c@@"},
          {"text": "Path II:  ", "color": "gray"}, {"text": "@@p2@@\n\n", "color": "@@p2c@@"},
          {"text": "Equipped:  ", "color": "gray"}, {"text": "1 ", "color": "dark_gray"}, {"text": "@@n1@@", "color": "white"},
          {"text": "  ·  2 ", "color": "dark_gray"}, {"text": "@@n2@@", "color": "white"},
          {"text": "  ·  3 ", "color": "dark_gray"}, {"text": "@@n3@@", "color": "white"}]],
        exit_=btn({"text": "← Main menu"}, {"type": "minecraft:run_command", "command": "/trigger rpg.menu set 1"}, width=120)))])

    # ---------------- Skills list (20)
    hdr_line = {"label": [{"text": "@@name@@", "color": "@@color@@", "bold": True}, {"text": "   @@extra@@", "color": "@@ec@@"}],
                "tooltip": {"text": "@@tip@@"}, "width": W, "action": trig(20)}
    fn("talent/ui/hdr", ["$data modify storage rpg:ui a append value " + mj(hdr_line)])

    def header(key, name, color, tier, tip):
        fn(f"talent/ui/hdr/{key}", [
            f"data modify storage rpg:ui h set value {snbt({'name': name, 'color': color, 'tip': tip, 'extra': 'no points to spend', 'ec': 'dark_gray'})}",
            f"execute if score #pt{tier} rpg.tmp matches 1.. run function rpg:talent/ui/hdr_pts",
            "function rpg:talent/ui/hdr with storage rpg:ui h",
        ])
    fn("talent/ui/hdr_pts", ["execute store result storage rpg:ui h.n int 1 run scoreboard players get #h rpg.tmp",
                             "function rpg:talent/ui/hdr_pts2 with storage rpg:ui h"])
    fn("talent/ui/hdr_pts2", ['$data modify storage rpg:ui h.extra set value "✦ $(n) point(s) to spend"',
                              'data modify storage rpg:ui h.ec set value "green"'])

    def item_rows(c, tier, pidx, prefix):
        rows = []
        for code in RANK_CODES:
            if code // 10 != tier:
                continue
            for pi, it in items_at(c, code):
                if tier and pi != pidx:
                    continue
                is_skill = code in SKILL_CODES
                icon = f"   {TYPES[it['type']][0]} " if is_skill else "   ◇ "
                if not it["ready"]:
                    rows.append(prefix + "run " + append(btn([{"text": icon + it["name"], "color": "dark_gray"},
                                                              {"text": "  coming soon", "color": "dark_gray", "italic": True}],
                                                             trig(1000 + code), "Coming in a later update")))
                    continue
                tip = f"{it['name']}{'' if is_skill else ' (passive buff)'}\n{it['desc']}\nClick for details and upgrades."
                for r in range(0 if not is_skill else 1, MAX_RANK + 1):
                    if r == 0:
                        label = [{"text": icon + it["name"], "color": "gray"}, {"text": "  not learned", "color": "dark_gray", "italic": True}]
                    else:
                        label = [{"text": icon + it["name"] + "  ", "color": "white" if is_skill else "light_purple"}, *stars(r)]
                    for up in ((False, True) if r < MAX_RANK else (False,)):
                        lab = label + ([{"text": "  ▲ upgrade", "color": "green", "bold": True}] if up else [])
                        pts = f"{'if' if up else 'unless'} score #pt{tier} rpg.tmp matches 1.. " if r < MAX_RANK else ""
                        rows.append(prefix + f"if score @s rpg.rk{code} matches {r} {pts}run " + append(btn(lab, trig(1000 + code), tip)))
        return rows

    for cname, c in CLASSES.items():
        lst = ["scoreboard players operation #h rpg.tmp = #pt0 rpg.tmp", f"function rpg:talent/ui/hdr/{cname}_0"]
        header(f"{cname}_0", f"{c['jobs'][0]} basics", "white", 0, "Points from class Lv 2-9 go here")
        lst += item_rows(c, 0, 0, "execute ")
        for t, lv in JOB_LEVELS.items():
            lo, hi = POINT_RANGES[t]
            for i, p in enumerate(c["paths"][t], start=1):
                header(f"{cname}_{t}_{i}", f"{p['name']} (Path {'I' * t})", c["color"], t, f"Points from class Lv {lo}-{hi} go here")
                lst += [f"execute if score @s rpg.p{t} matches {i} run scoreboard players operation #h rpg.tmp = #pt{t} rpg.tmp",
                        f"execute if score @s rpg.p{t} matches {i} run function rpg:talent/ui/hdr/{cname}_{t}_{i}"]
                lst += item_rows(c, t, i, f"execute if score @s rpg.p{t} matches {i} ")
            none = f"execute unless score @s rpg.p{t} matches 1.. "
            seal = seal_name(cname, t)
            lst += [
                none + f"if score @s rpg.pend matches {t} run " + append(btn(
                    [{"text": f"⚑ Path {'I' * t}: choose your path now", "color": "gold", "bold": True}], trig(23))),
                none + f"unless score @s rpg.pend matches {t} if score @s rpg.clvl matches ..{lv - 1} run " + append(btn(
                    [{"text": f"🔒 Path {'I' * t}", "color": "dark_gray", "bold": True},
                     {"text": f"   opens at class Lv {lv}", "color": "dark_gray"}], trig(20),
                    f"At class Lv {lv}, right-click a {seal} to choose: " + ", ".join(p["name"] for p in c["paths"][t]) + ".\n" + book_hint("seals"))),
                none + f"unless score @s rpg.pend matches {t} if score @s rpg.clvl matches {lv}.. run " + append(btn(
                    [{"text": f"⚑ Path {'I' * t}", "color": "yellow", "bold": True},
                     {"text": f"   right-click a {seal} to choose", "color": "yellow"}], trig(20),
                    "Paths: " + ", ".join(p["name"] for p in c["paths"][t]) + ".\n" + book_hint("seals"))),
            ]
        fn(f"talent/ui/list/{cname}", lst)
    fn("talent/ui/skills", [
        'execute if score @s rpg.class matches 0 run return run function rpg:class/msg {text:"Pick a class first",color:"gray"}',
        "function rpg:talent/points",
        "data modify storage rpg:ui a set value []",
        *[f"execute if score @s rpg.class matches {c['id']} run function rpg:talent/ui/list/{n}" for n, c in CLASSES.items()],
        "function rpg:talent/ui/skills_show with storage rpg:ui",
    ])
    fn("talent/ui/skills_show", ["$dialog show @s " + mj(dialog(
        {"text": "✦ Skills & upgrades", "color": "gold", "bold": True},
        [["", {"text": "Click a skill to see what it does and upgrade it. ", "color": "gray"},
          {"text": "▲ upgrade", "color": "green", "bold": True}, {"text": " means you have a point for it.\n", "color": "gray"},
          {"text": "⚔ single target  ✹ area  ➶ movement  ✚ buff  ◇ passive\n", "color": "aqua"},
          {"text": f"Class levels give 1 point each. Lv 2-9 points go to your basics, Lv 10-29 to your first path, "
                   f"Lv 30-{POINT_RANGES[2][1]} to your second.", "color": "dark_gray"}]],
        exit_=back_hub))])

    # ---------------- Skill details (1000+code), spend (1100+code), equip (2000+slot*100+code)
    for slot in (1, 2, 3):
        fn(f"talent/ui/eqbtn{slot}", ["$data modify storage rpg:ui a append value " + mj(btn(
            [{"text": f"Put in slot {slot}", "color": "aqua"}, {"text": f"  (now: @@n{slot}@@)", "color": "dark_gray"}],
            {"type": "minecraft:run_command", "command": f"/trigger rpg.ctrig set 2{slot}@@c2@@"}))])
    for code in RANK_CODES:
        tier = code // 10
        is_skill = code in SKILL_CODES
        lines = ["data modify storage rpg:ui a set value []", f'data modify storage rpg:ui c2 set value "{code:02d}"',
                 "function rpg:talent/points", "function rpg:talent/ui/names"]
        if tier:
            lines.append(f"execute unless score @s rpg.p{tier} matches 1.. run return run function rpg:talent/ui/skills")
        for c in CLASSES.values():
            for pidx, it in items_at(c, code):
                pre = f"execute {cond(c, tier, pidx)} "
                pool = pool_name(c, tier, pidx)
                lines.append(pre + f'run data modify storage rpg:ui pool set value "{pool}"')
                title = {"text": it["name"], "color": c["color"], "bold": True}
                lines.append(pre + "run data modify storage rpg:ui title set value " + snbt(title))
                kind = (f"{TYPES[it['type']][0]} {TYPES[it['type']][1]} · {pool} skill · {it['cost']} mana{HUNTER_KIND.get(it['kind'], '')}"
                        if is_skill else f"{pool} passive buff (always on once learned)")
                if not it["ready"]:
                    lines.append(pre + "run data modify storage rpg:ui body set value " + snbt(
                        ["", {"text": kind.split(" ·")[0] + "\n\n", "color": "dark_gray"},
                         {"text": "Coming in a later update.", "color": "gray"}]))
                    continue
                for r in range(0 if not is_skill else 1, MAX_RANK + 1):
                    body = ["", {"text": kind + "\n", "color": "dark_gray"}, {"text": it["desc"] + "\n\n", "color": "white"},
                            {"text": f"Rank {r} / {MAX_RANK}   ", "color": "gray"}, *stars(r), {"text": "\n"}]
                    if is_skill:
                        now = f"{'base power' if r == 1 else f'+{RANK_POWER * (r - 1)}% power'} · {cd_at(it['cd'], r)}s cooldown"
                        body.append({"text": f"Now:   {now}\n", "color": "white"})
                        if r < MAX_RANK:
                            body.append({"text": f"Next:  +{RANK_POWER * r}% power · {cd_at(it['cd'], r + 1)}s cooldown", "color": "green"})
                    else:
                        body.append({"text": f"Now:   {buff_at(it['desc'], r) if r else 'not learned'}\n", "color": "white"})
                        if r < MAX_RANK:
                            body.append({"text": f"Next:  {buff_at(it['desc'], r + 1)}", "color": "green"})
                    if r == MAX_RANK:
                        body.append({"text": "Max rank.", "color": "gold"})
                    lines.append(pre + f"if score @s rpg.rk{code} matches {r} run data modify storage rpg:ui body set value " + snbt(body))
                    if r < MAX_RANK:
                        word = "Learn it" if r == 0 else f"Upgrade to rank {r + 1}"
                        lines += [
                            pre + f"if score @s rpg.rk{code} matches {r} if score #pt{tier} rpg.tmp matches 1.. run " + append(btn(
                                [{"text": f"✦ {word}", "color": "green", "bold": True}, {"text": f"  (1 {pool} point)", "color": "gray"}],
                                trig(1100 + code))),
                            pre + f"if score @s rpg.rk{code} matches {r} unless score #pt{tier} rpg.tmp matches 1.. run " + append(btn(
                                {"text": f"No {pool} points to spend", "color": "dark_gray"}, trig(1000 + code),
                                f"You get 1 point each class level from Lv {POINT_RANGES[tier][0]} to {POINT_RANGES[tier][1]}.")),
                        ]
                lines.append(pre + f"if score @s rpg.rk{code} matches {MAX_RANK} run " + append(btn(
                    {"text": "★ Max rank", "color": "gold"}, trig(1000 + code))))
                if is_skill:
                    for slot in (1, 2, 3):
                        lines += [pre + f"if score @s rpg.eq{slot} matches {code} run " + append(btn(
                                      {"text": f"✔ Equipped in slot {slot}", "color": "green"}, trig(1000 + code))),
                                  pre + f"unless score @s rpg.eq{slot} matches {code} run function rpg:talent/ui/eqbtn{slot} with storage rpg:ui"]
        lines += [f"execute store result storage rpg:ui n int 1 run scoreboard players get #pt{tier} rpg.tmp",
                  "function rpg:talent/ui/info_show with storage rpg:ui"]
        fn(f"talent/ui/info/{code}", lines)
    fn("talent/ui/info_show", ["$dialog show @s " + mj(dialog(
        "@@!title@@", ["@@!body@@", ["", {"text": "@@pool@@ points to spend: ", "color": "gray"}, {"text": "@@n@@", "color": "gold", "bold": True}]],
        exit_=btn({"text": "← All skills"}, trig(20), width=120)))])
    fn("talent/ui/info_decode", [f"execute if score #v rpg.tmp matches {k} run return run function rpg:talent/ui/info/{k}" for k in RANK_CODES])

    # ---------------- Loadout (21): three dropdowns, saved as one trigger value 5SSTTUU
    lo = [*[f'data modify storage rpg:ui o{s} set value [{{id:"00",display:{{text:"— empty —",color:"dark_gray"}}}}]' for s in (1, 2, 3)]]
    for c in CLASSES.values():
        for code in codes:
            tier = code // 10
            for pidx, s in skills_at(c, code):
                if s["ready"]:
                    opt = snbt({"id": f"{code:02d}", "display": {"text": s["name"], "color": "white" if tier == 0 else c["color"]}})
                    lo += [f"execute {cond(c, tier, pidx)} run data modify storage rpg:ui o{slot} append value {opt}" for slot in (1, 2, 3)]
    for slot in (1, 2, 3):
        lo += [f'execute if score @s rpg.eq{slot} matches {code} run data modify storage rpg:ui o{slot}[{{id:"{code:02d}"}}].initial set value 1b'
               for code in codes]
    lo += ['data modify storage rpg:ui tpl set value "/trigger rpg.ctrig set 5$(s1)$(s2)$(s3)"',
           "function rpg:talent/ui/loadout_show with storage rpg:ui"]
    fn("talent/ui/loadout", ['execute if score @s rpg.class matches 0 run return run function rpg:class/msg {text:"Pick a class first",color:"gray"}', *lo])
    inputs = [{"type": "minecraft:single_option", "key": f"s{s}", "label": {"text": f"Slot {s}"}, "width": 220,
               "options": f"@@!o{s}@@"} for s in (1, 2, 3)]
    save = {"label": {"text": "✔ Save loadout", "color": "green", "bold": True}, "width": 220,
            "action": {"type": "minecraft:dynamic/run_command", "template": "@@tpl@@"}}
    fn("talent/ui/loadout_show", ["$dialog show @s " + mj(dialog(
        {"text": "🎒 Loadout", "color": "aqua", "bold": True},
        [{"text": "Pick a skill for each slot, then Save. In a fight, F (swap hands) with your class weapon moves to the "
                  "next slot. The bar above your hotbar shows all three, with the selected one in ▸ ◂.", "color": "gray"}],
        actions=[save], inputs=inputs, exit_=back_hub))])
    fn("talent/loadout_save", [
        "scoreboard players operation #v rpg.tmp = #t rpg.tmp",
        "scoreboard players remove #v rpg.tmp 5000000",
        "scoreboard players operation #q1 rpg.tmp = #v rpg.tmp",
        "scoreboard players set #k rpg.tmp 10000",
        "scoreboard players operation #q1 rpg.tmp /= #k rpg.tmp",
        "scoreboard players operation #q2 rpg.tmp = #v rpg.tmp",
        "scoreboard players operation #q2 rpg.tmp /= #100 rpg.const",
        "scoreboard players operation #q2 rpg.tmp %= #100 rpg.const",
        "scoreboard players operation #q3 rpg.tmp = #v rpg.tmp",
        "scoreboard players operation #q3 rpg.tmp %= #100 rpg.const",
        "scoreboard players set #bad rpg.tmp 0",
        *[f"execute if score #bad rpg.tmp matches 0 unless score #q{s} rpg.tmp matches 0 run function rpg:talent/loadout_check {{s:{s}}}"
          for s in (1, 2, 3)],
        "execute if score #bad rpg.tmp matches 1 run return 0",
        'execute unless score #q1 rpg.tmp matches 0 if score #q1 rpg.tmp = #q2 rpg.tmp run return run function rpg:talent/loadout_dupe',
        'execute unless score #q1 rpg.tmp matches 0 if score #q1 rpg.tmp = #q3 rpg.tmp run return run function rpg:talent/loadout_dupe',
        'execute unless score #q2 rpg.tmp matches 0 if score #q2 rpg.tmp = #q3 rpg.tmp run return run function rpg:talent/loadout_dupe',
        *[f"scoreboard players operation @s rpg.eq{s} = #q{s} rpg.tmp" for s in (1, 2, 3)],
        "function rpg:class/clamp_sel",
        "execute if score #code rpg.tmp matches 0 run function rpg:talent/next_sel",
        "playsound minecraft:item.armor.equip_generic master @s ~ ~ ~ 0.6 1.3",
        'function rpg:class/msg {text:"Loadout saved",color:"green"}',
        "function rpg:class/hud",
        "function rpg:talent/ui/hub",
    ])
    fn("talent/loadout_check", ["$scoreboard players operation #v rpg.tmp = #q$(s) rpg.tmp",
                                *[f"execute if score #v rpg.tmp matches {k} if function rpg:talent/known/{k} run return 1" for k in codes],
                                "scoreboard players set #bad rpg.tmp 1",
                                'function rpg:class/msg {text:"You don\'t know that skill",color:"red"}',
                                "function rpg:talent/ui/loadout"])
    fn("talent/loadout_dupe", ['function rpg:class/msg {text:"Each skill can only go in one slot",color:"red"}',
                               "playsound minecraft:block.note_block.bass master @s ~ ~ ~ 0.6 0.7", "function rpg:talent/ui/loadout"])

    # ---------------- path picker: list, then a page per path with Choose / Back
    for cname, c in CLASSES.items():
        for t in (1, 2):
            acts = []
            for i, p in enumerate(c["paths"][t], start=1):
                ready = path_ready(p)
                acts.append(btn([{"text": p["name"], "color": c["color"] if ready else "dark_gray", "bold": True},
                                 {"text": "  " + (p["blurb"] if ready else "coming soon"), "color": "gray" if ready else "dark_gray"}],
                                {"type": "minecraft:show_dialog", "dialog": f"rpg:path/{cname}_{t}_{i}"}))
                lines = ["", {"text": p["blurb"] + "\n\n", "color": "white"}, {"text": "Skills\n", "color": "gold", "bold": True}]
                for s in p["skills"]:
                    lines += [{"text": f"{TYPES[s['type']][0]} {s['name']}", "color": "white" if s["ready"] else "dark_gray", "bold": True},
                              {"text": f"  {s['desc'] if s['ready'] else 'coming soon'}\n", "color": "gray" if s["ready"] else "dark_gray"}]
                lines.append({"text": "\nPassive buffs\n", "color": "light_purple", "bold": True})
                for b in p["buffs"]:
                    lines += [{"text": f"◇ {b['name']}", "color": "white" if b["ready"] else "dark_gray", "bold": True},
                              {"text": f"  {b['desc'] if b['ready'] else 'coming soon'}\n", "color": "gray" if b["ready"] else "dark_gray"}]
                lines.append({"text": "\nNew skills start at rank 1. Points from your levels upgrade them. "
                                      "The choice is permanent; only a Tome of Forgetting resets it.", "color": "dark_gray"})
                page = {"title": {"text": f"{p['name']} (Path {'I' * t})", "color": c["color"], "bold": True},
                        "body": [{"type": "minecraft:plain_message", "width": W + 20, "contents": lines}],
                        "can_close_with_escape": True, "pause": False, "after_action": "none"}
                back = {"label": {"text": "← Other paths"}, "width": 150,
                        "action": {"type": "minecraft:show_dialog", "dialog": f"rpg:path/{cname}_{t}"}}
                if ready:
                    page.update({"type": "minecraft:confirmation", "no": back,
                                 "yes": {"label": {"text": f"✔ Become a {p['name']}", "color": "green", "bold": True}, "width": 150,
                                         "action": trig(3000 + t * 10 + i)}})
                else:
                    page.update({"type": "minecraft:notice", "action": back})
                js(f"data/rpg/dialog/path/{cname}_{t}_{i}.json", page)
            js(f"data/rpg/dialog/path/{cname}_{t}.json", {
                "type": "minecraft:multi_action",
                "title": {"text": f"{c['jobs'][0]}: choose your {TIER_WORD[t]} path", "color": c["color"], "bold": True},
                "body": [{"type": "minecraft:plain_message", "width": W + 20, "contents": {
                    "text": "Click a path to read about its skills and buffs. You can look at all three before you choose.",
                    "color": "gray"}}],
                "columns": 1, "can_close_with_escape": True, "pause": False, "after_action": "none",
                "actions": acts, "exit_action": {"label": {"text": "Decide later"}, "width": 120, "action": {"type": "minecraft:run_command", "command": "/trigger rpg.menu set 99"}}})

    # ---------------- help page
    js("data/rpg/dialog/talent_help.json", {
        "type": "minecraft:notice",
        "title": {"text": "❓ How classes work", "color": "gold", "bold": True},
        "body": [{"type": "minecraft:plain_message", "width": W + 20, "contents": [
            "",
            {"text": "Levels and points\n", "color": "gold", "bold": True},
            {"text": f"Class XP comes from fighting and from your gathering, and levels go up to {CLASS_MAX_LEVEL}. Skill points "
                     "belong to the stage you earned them in: Lv 2-9 to your basics, Lv 10-29 to your first path, "
                     f"Lv 30-{POINT_RANGES[2][1]} to your second.\n\n", "color": "gray"},
            {"text": "Stats and mastery\n", "color": "gold", "bold": True},
            {"text": "Every level also gives stat points (2 a level from Lv 51): Strength, Intellect, Agility and Vitality. "
                     "Your class's main stat raises your skill power too. Lv 60 and 80 bring Mastery: more power, health and mana.\n\n",
             "color": "gray"},
            {"text": "Monster levels\n", "color": "gold", "bold": True},
            {"text": "Monsters are Lv 1-80: tougher the farther you go from spawn, in harsh biomes and deep caves, and in the Nether "
                     "and the End. Kills near your level give bonus class XP; monsters far below you give none.\n\n", "color": "gray"},
            {"text": "Paths\n", "color": "gold", "bold": True},
            {"text": f"At class Lv {JOB_LEVELS[1]} and {JOB_LEVELS[2]}, right-click a seal to choose 1 of 3 paths. Each path adds "
                     "3 skills and 2 passive buffs. The recipes are in the book \"Rites of Ascension\".\n\n", "color": "gray"},
            {"text": "Ranks\n", "color": "gold", "bold": True},
            {"text": f"Skills start at rank 1 and go up to {MAX_RANK}. Each rank adds +{RANK_POWER}% power (damage, healing, range "
                     f"or duration) and cuts the cooldown by {RANK_CD}%. Buffs start at rank 0: spend a point to switch one on.\n\n", "color": "gray"},
            {"text": "Loadout\n", "color": "gold", "bold": True},
            {"text": "You can know up to 9 skills but you fight with 3. Pick them in the Loadout. Hold your class weapon: "
                     "right-click casts (hunters: shoot), F moves to the next slot.\n\n", "color": "gray"},
            {"text": "Starting over\n", "color": "gold", "bold": True},
            {"text": "A Tome of Forgetting (rare, found in chests) refunds every point and lets you choose your paths again.",
             "color": "gray"}]}],
        "can_close_with_escape": True, "pause": False, "after_action": "none",
        "action": btn({"text": "← Character"}, trig(19), width=120)})

    # ---------------- main menu (rpg.menu 1): the Character button shows waiting points or a path choice
    fn("menu/open", [
        f"data modify storage rpg:ui a set value {snbt(menu_rest)}",
        "execute if score @s rpg.class matches 0 run data modify storage rpg:ui a prepend value " + snbt(btn(
            {"text": "⚔ Choose a class", "color": "light_purple"}, {"type": "minecraft:run_command", "command": "/trigger rpg.menu set 2"}, width=220)),
        "execute if score @s rpg.class matches 1.. run function rpg:menu/open_class",
        "function rpg:menu/open_show with storage rpg:ui",
    ])
    char = lambda extra: btn([{"text": "⚔ Character & skills", "color": "light_purple"}, *extra], trig(19), width=220)  # noqa: E731
    fn("menu/open_class", [
        "function rpg:talent/ui/spendable",
        "execute store result storage rpg:ui pt int 1 run scoreboard players get #ptall rpg.tmp",
        "execute if score @s rpg.pend matches 1.. run return run data modify storage rpg:ui a prepend value " + snbt(
            char([{"text": "  ⚑ path!", "color": "gold", "bold": True}])),
        "execute if score #ptall rpg.tmp matches 1.. run return run function rpg:menu/open_pts with storage rpg:ui",
        "data modify storage rpg:ui a prepend value " + snbt(char([])),
    ])
    fn("menu/open_pts", ["$data modify storage rpg:ui a prepend value " + mj(char([{"text": "  ✦ @@pt@@", "color": "gold", "bold": True}]))])
    fn("menu/open_show", ["$dialog show @s " + mj({
        "type": "minecraft:multi_action", "title": {"text": "⚔ RPG Skills", "color": "gold", "bold": True},
        "body": menu_body, "columns": 1, "can_close_with_escape": True, "pause": False, "after_action": "none",
        "actions": "@@!a@@", "exit_action": {"label": {"text": "Close"}, "width": 120, "action": {"type": "minecraft:run_command", "command": "/trigger rpg.menu set 99"}}})])

    # ---------------- level-up nudge: which pool the new point went to
    nudge = []
    for t, (lo_, hi) in POINT_RANGES.items():
        rng = f"if score @s rpg.clvl matches {lo_}..{hi}"
        if t == 0:
            nudge.append(f"execute {rng} run tellraw @s " + snbt(
                ["", {"text": "✦ +1 Basic skill point  ", "color": "gold"},
                 {"text": "[Upgrade skills]", "color": "aqua", "click_event": {"action": "run_command", "command": "/trigger rpg.ctrig set 20"}}]))
            continue
        for c in CLASSES.values():
            for i, p in enumerate(c["paths"][t], start=1):
                nudge.append(f"execute {rng} if score @s rpg.class matches {c['id']} if score @s rpg.p{t} matches {i} run tellraw @s " + snbt(
                    ["", {"text": f"✦ +1 {p['name']} point  ", "color": "gold"},
                     {"text": "[Upgrade skills]", "color": "aqua", "click_event": {"action": "run_command", "command": "/trigger rpg.ctrig set 20"}}]))
        nudge.append(f"execute {rng} unless score @s rpg.p{t} matches 1.. run tellraw @s " + snbt(
            {"text": f"✦ +1 Path {'I' * t} point: it waits until you choose your {TIER_WORD[t]} path.", "color": "gold"}))
    fn("talent/ui/levelup", nudge)

    # ---------------- action-bar strip while holding the class weapon: 1 Cleave · ▸2 Taunt◂ · 3 Bulwark  ◆ mana  status  ✦ points
    hud = [f"execute if score @s rpg.class matches {c['id']} unless items entity @s weapon.mainhand {c['weapon_tag']} run return 0"
           for c in CLASSES.values()]
    hud += ["execute if score @s rpg.class matches 0 run return 0", "function rpg:class/clamp_sel", "function rpg:talent/ui/names",
            "function rpg:talent/ui/spendable", "scoreboard players set #cost rpg.tmp 0", "scoreboard players set #cdv rpg.tmp 0"]
    for c in CLASSES.values():
        for code in codes:
            for pidx, s in skills_at(c, code):
                if s["ready"]:
                    hud.append(f"execute if score #code rpg.tmp matches {code} {cond(c, code // 10, pidx)} run scoreboard players set #cost rpg.tmp {s['cost']}")
    hud += [f"execute if score #code rpg.tmp matches {k} run scoreboard players operation #cdv rpg.tmp = @s rpg.cd{k}" for k in codes]
    hud += ["scoreboard players operation @s rpg.cds = #cdv rpg.tmp", "scoreboard players add @s rpg.cds 19",
            "scoreboard players operation @s rpg.cds /= #20 rpg.const",
            "scoreboard players set #st rpg.tmp 0",
            "execute if score #code rpg.tmp matches 0 run scoreboard players set #st rpg.tmp 3",
            "execute if score #st rpg.tmp matches 0 if score #cdv rpg.tmp matches 1.. run scoreboard players set #st rpg.tmp 1",
            "execute if score #st rpg.tmp matches 0 unless score @s rpg.mana >= #cost rpg.tmp run scoreboard players set #st rpg.tmp 2",
            "execute store result storage rpg:ui cost int 1 run scoreboard players get #cost rpg.tmp",
            "function rpg:class/hud_show with storage rpg:ui"]
    fn("class/hud", hud)
    mana = [{"text": "   ◆ ", "color": "aqua"}, {"score": {"name": "@s", "objective": "rpg.mana"}, "color": "aqua"},
            {"text": "/", "color": "dark_aqua"}, {"score": {"name": "@s", "objective": "rpg.mana_max"}, "color": "dark_aqua"}, {"text": "   "}]
    status = {0: [{"text": "✔ ready", "color": "green"}],
              1: [{"text": "⏳ ", "color": "gray"}, {"score": {"name": "@s", "objective": "rpg.cds"}, "color": "gray"}, {"text": "s", "color": "gray"}],
              2: [{"text": "need @@cost@@ mana", "color": "red"}],
              3: [{"text": "empty slot", "color": "gray"}]}
    badge = [{"text": "   ✦ ", "color": "gold"}, {"score": {"name": "#ptall", "objective": "rpg.tmp"}, "color": "gold"}]
    show = []
    for sel in (1, 2, 3):
        strip = [""]
        for slot in (1, 2, 3):
            if slot > 1:
                strip.append({"text": "  ·  ", "color": "dark_gray"})
            if slot == sel:
                strip.append({"text": f"▸{slot} @@n{slot}@@◂", "color": "@@col@@", "bold": True})
            else:
                strip.append({"text": f"{slot} @@n{slot}@@", "color": "gray"})
        for st, tail in status.items():
            for b in (True, False):
                cmd = f"$execute if score @s rpg.sel matches {sel} if score #st rpg.tmp matches {st} "
                cmd += ("if" if b else "unless") + " score #ptall rpg.tmp matches 1.. run return run title @s actionbar "
                show.append(cmd + mj(strip + mana + tail + (badge if b else [])))
    fn("class/hud_show", show)

    # ---------------- rpg.ctrig handler
    tr = ["scoreboard players operation #t rpg.tmp = @s rpg.ctrig",
          "scoreboard players set @s rpg.ctrig 0", "scoreboard players enable @s rpg.ctrig", "dialog clear @s"]
    for cname, c in CLASSES.items():
        tr.append(f"execute if score #t rpg.tmp matches {c['id']} run tellraw @s "
                  + snbt(["", {"text": f"[RPG] Craft a {c['jobs'][0]} Emblem and right-click it: ", "color": "yellow"},
                          {"text": book_hint("arms"), "color": "gray"}]))
    tr += [
        "execute if score #t rpg.tmp matches 19 run function rpg:talent/ui/hub",
        "execute if score #t rpg.tmp matches 20 run function rpg:talent/ui/skills",
        "execute if score #t rpg.tmp matches 21 run function rpg:talent/ui/loadout",
        "execute if score #t rpg.tmp matches 22 run function rpg:spec/ui",
        "execute if score #t rpg.tmp matches 23 run function rpg:talent/show_pending",
        "execute if score #t rpg.tmp matches 99 run function rpg:class/reset",
        "execute if score #t rpg.tmp matches 30..44 run function rpg:stat/trigger",
        "execute if score #t rpg.tmp matches 1001..1099 if score @s rpg.class matches 1.. run function rpg:talent/info_decode",
        "execute if score #t rpg.tmp matches 1101..1199 if score @s rpg.class matches 1.. run function rpg:talent/spend_decode",
        "execute if score #t rpg.tmp matches 2101..2399 if score @s rpg.class matches 1.. run function rpg:talent/equip_decode",
        "execute if score #t rpg.tmp matches 3011..3029 if score @s rpg.class matches 1.. run function rpg:talent/choose_decode",
        "execute if score #t rpg.tmp matches 4000..4999 run function rpg:spec/choose_decode",
        "execute if score #t rpg.tmp matches 5000000..5999999 if score @s rpg.class matches 1.. run function rpg:talent/loadout_save",
        "execute if score #t rpg.tmp matches 6000000..6999999 run function rpg:way/travel_decode",
    ]
    fn("class/trigger", tr)
    fn("talent/choose_decode", ["scoreboard players operation #pc rpg.tmp = #t rpg.tmp", "scoreboard players remove #pc rpg.tmp 3000",
                                "function rpg:talent/choose_dispatch"])
    fn("talent/info_decode", ["scoreboard players operation #v rpg.tmp = #t rpg.tmp", "scoreboard players remove #v rpg.tmp 1000",
                              "function rpg:talent/ui/info_decode"])
    fn("talent/spend_decode", ["scoreboard players operation #v rpg.tmp = #t rpg.tmp", "scoreboard players remove #v rpg.tmp 1100",
                               *[f"execute if score #v rpg.tmp matches {k} run function rpg:talent/spend/{k}" for k in RANK_CODES],
                               "function rpg:talent/ui/info_decode"])
