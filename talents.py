"""Class paths, skill points and ranks, the 3-slot loadout, Tome of Forgetting, Sky Whistle and migration.

Codes name a skill or buff by its place, not its id: base skills 1-3, Path I skills 11-14 and buffs 15-16,
Path II skills 21-24 and buffs 25-26. What a code means depends on the player's class and chosen paths.
"""
from classes import (BUFF_CODES, CASTABLE, CLASSES, JOB_LEVELS, MAX_RANK, MOUNT_HARNESS, RANK_CODES, SKILLS_PER_PATH,
                     TOKEN_BASE, book_hint, buff_where, seal_name, skill_codes)
import mounts

POINT_RANGES = {0: (2, 9), 1: (10, 29), 2: (30, 50)}   # class levels whose level-up gives that tier a point
RANK_POWER, RANK_CD, RANK_RANGE = 15, 6, 25           # % per rank above 1: power, cooldown cut, dash range
WHISTLE_LEVEL = JOB_LEVELS[2]
WHISTLE_CD = 100
TALENT_VERSION = 2   # rpg.tv: 1 = paths with 3 skills, 2 = paths with 4 skills (buff codes moved up by one)
TOME_CHESTS = {"stronghold_library": 15, "ancient_city": 10, "end_city_treasure": 10, "woodland_mansion": 10,
               "bastion_treasure": 8}
TIER_NAME = {0: "Basic", 1: "Path I", 2: "Path II"}
SKILL_CODES = skill_codes()


def cond(c, tier, pidx):
    s = f"if score @s rpg.class matches {c['id']}"
    return s + (f" if score @s rpg.p{tier} matches {pidx}" if tier else "")


def skills_at(c, code):
    """[(path index or 0, skill)] that this code can mean for class c."""
    tier, i = SKILL_CODES[code]
    if tier == 0:
        return [(0, c["base"][i - 1])]
    return [(pi, p["skills"][i - 1]) for pi, p in enumerate(c["paths"][tier], start=1)]


def buffs_at(c, code):
    tier, j = BUFF_CODES[code]
    return [(pi, p["buffs"][j]) for pi, p in enumerate(c["paths"][tier], start=1)]


def items_at(c, code):
    return skills_at(c, code) if code in SKILL_CODES else buffs_at(c, code)


def stars(r):
    return [{"text": "★" * r, "color": "gold"}, {"text": "☆" * (MAX_RANK - r), "color": "dark_gray"}]


def path_ready(p):
    return any(s["ready"] for s in p["skills"])


def build(h):
    fn, js, snbt = h["fn"], h["js"], h["snbt"]
    codes = list(SKILL_CODES)

    # ---------------- items: Sky Whistle and Tome of Forgetting
    token_use = {"minecraft:consumable": CASTABLE["minecraft:consumable"]}

    def item(custom, name, color, model, lore, stack):
        return {"minecraft:item_name": {"text": name, "color": color}, "minecraft:item_model": model,
                "minecraft:custom_data": dict(custom, rpg_token=True), "minecraft:enchantment_glint_override": True,
                "minecraft:max_stack_size": stack,
                "minecraft:lore": [{"text": l, "color": "gray", "italic": False} for l in lore], **token_use}
    whistle = item({"rpg_whistle": True}, "Sky Whistle", "aqua", "minecraft:goat_horn",
                   ["Right-click to call your Sky Mount.", "Right-click again to send it away.",
                    f"Answers from class level {WHISTLE_LEVEL}."], 1)
    tome = item({"rpg_tome": True}, "Tome of Forgetting", "dark_purple", "minecraft:enchanted_book",
                ["Right-click twice to forget your paths,", "skill points and specializations.", "Your levels are kept."], 16)
    for name, comps in (("sky_whistle", whistle), ("tome", tome)):
        js(f"data/rpg/loot_table/items/{name}.json", {"type": "minecraft:command", "pools": [{"rolls": 1, "entries": [
            {"type": "minecraft:item", "name": TOKEN_BASE, "modifier": {"type": "minecraft:set_components", "components": comps}}]}]})
    tome_entry = {"type": "minecraft:item", "name": TOKEN_BASE,
                  "modifier": {"type": "minecraft:set_components", "components": tome}}
    h.setdefault("chest_extra", {})
    for table, pct in TOME_CHESTS.items():
        h["chest_extra"].setdefault(table, []).append((tome_entry, pct))

    # ---------------- load, init, migration
    fn("talent/load", [
        *[f"scoreboard objectives add rpg.rk{k} dummy" for k in RANK_CODES],
        *[f"scoreboard objectives add rpg.cd{k} dummy" for k in codes],
        *[f"scoreboard objectives add rpg.eq{s} dummy" for s in (1, 2, 3)],
        *[f"scoreboard objectives add rpg.{o} dummy" for o in ("p1", "p2", "pend", "tv", "cdw")],
        *[f"scoreboard players set #{n} rpg.const {n}" for n in (3, 6, 10, 11, 12, 15, 25, 50)],
    ])
    reset_ranks = [*[f"scoreboard players set @s rpg.rk{k} 1" for k in (1, 2, 3)],
                   *[f"scoreboard players set @s rpg.rk{k} 0" for k in RANK_CODES if k > 3],
                   "scoreboard players set @s rpg.p1 0", "scoreboard players set @s rpg.p2 0",
                   "scoreboard players set @s rpg.job 0", "scoreboard players set @s rpg.pend 0",
                   *[f"scoreboard players set @s rpg.eq{s} {s}" for s in (1, 2, 3)],
                   "scoreboard players set @s rpg.sel 1"]
    fn("talent/init", [  # a fresh class (emblem)
        *reset_ranks,
        *[f"scoreboard players set @s rpg.cd{k} 0" for k in codes],
        f"scoreboard players set @s rpg.tv {TALENT_VERSION}",
    ])
    fn("talent/recount", ["scoreboard players set @s rpg.job 0",
                          "execute if score @s rpg.p1 matches 1.. run scoreboard players add @s rpg.job 1",
                          "execute if score @s rpg.p2 matches 1.. run scoreboard players add @s rpg.job 1"])
    fn("talent/check_pending", [  # a level-qualified path choice that hasn't been made yet
        "scoreboard players set @s rpg.pend 0",
        f"execute if score @s rpg.clvl matches {JOB_LEVELS[1]}.. unless score @s rpg.p1 matches 1.. run return run scoreboard players set @s rpg.pend 1",
        f"execute if score @s rpg.clvl matches {JOB_LEVELS[2]}.. unless score @s rpg.p2 matches 1.. run scoreboard players set @s rpg.pend 2",
    ])
    # old jobs -> paths: Knight/Paladin, Archmage, Ranger/Marksman (Sorcerer has no match and picks again)
    old = {"warrior": (1, 1), "mage": (0, 1), "hunter": (1, 1)}
    mig = [f"execute unless score @s rpg.class matches 1.. run return run scoreboard players set @s rpg.tv {TALENT_VERSION}",
           "scoreboard players operation #oldjob rpg.tmp = @s rpg.job", *reset_ranks]
    for cname, (p1, p2) in old.items():
        cid = CLASSES[cname]["id"]
        if p1:
            mig.append(f"execute if score @s rpg.class matches {cid} if score #oldjob rpg.tmp matches 1.. run scoreboard players set @s rpg.p1 {p1}")
        if p2:
            mig.append(f"execute if score @s rpg.class matches {cid} if score #oldjob rpg.tmp matches 2.. run scoreboard players set @s rpg.p2 {p2}")
    mig += [
        *[f"execute if score @s rpg.p{t} matches 1.. run scoreboard players set @s rpg.rk{t}{i} 1" for t in (1, 2) for i in range(1, SKILLS_PER_PATH + 1)],
        *[f"scoreboard players set @s rpg.cd{k} 0" for k in codes],
        "function rpg:talent/recount",
        "function rpg:talent/check_pending",
        f"execute if score @s rpg.clvl matches {WHISTLE_LEVEL}.. run loot give @s loot rpg:items/sky_whistle",
        f"execute unless score @s rpg.clvl matches {WHISTLE_LEVEL}.. if score #oldjob rpg.tmp matches 2.. run loot give @s loot rpg:items/sky_whistle",
        "function rpg:class/apply",
        f"scoreboard players set @s rpg.tv {TALENT_VERSION}",
        "tellraw @s " + snbt(["", {"text": "[RPG] Classes now have paths, skill points and a 3-skill loadout. ", "color": "gold"},
                              {"text": "Your level is kept and your skill points are waiting. ", "color": "yellow"},
                              {"text": "[Skill points]", "color": "aqua", "click_event": {"action": "run_command", "command": "/trigger rpg.ctrig set 20"}},
                              " ", {"text": "[Loadout]", "color": "aqua", "click_event": {"action": "run_command", "command": "/trigger rpg.ctrig set 21"}}]),
        "execute if score @s rpg.pend matches 1.. run tellraw @s " + snbt(
            ["", {"text": "You can choose a path now. ", "color": "yellow"},
             {"text": "[Choose path]", "color": "gold", "bold": True, "click_event": {"action": "run_command", "command": "/trigger rpg.ctrig set 23"}}]),
    ]
    fn("talent/migrate", mig)
    # v1 -> v2: every path gained a 4th skill. Buff ranks move to their new codes; path skill ranks are refunded
    # because skills changed places.
    fn("talent/migrate2", [
        f"execute unless score @s rpg.class matches 1.. run return run scoreboard players set @s rpg.tv {TALENT_VERSION}",
        *[f"scoreboard players operation @s rpg.rk{t}6 = @s rpg.rk{t}5" for t in (1, 2)],
        *[f"scoreboard players operation @s rpg.rk{t}5 = @s rpg.rk{t}4" for t in (1, 2)],
        *[f"execute if score @s rpg.p{t} matches 1.. run scoreboard players set @s rpg.rk{t}{i} 1" for t in (1, 2) for i in range(1, 5)],
        *[f"execute unless score @s rpg.p{t} matches 1.. run scoreboard players set @s rpg.rk{t}{i} 0" for t in (1, 2) for i in range(1, 7)],
        *[f"scoreboard players set @s rpg.cd{k} 0" for k in codes],
        *[f"execute if score @s rpg.eq{s} matches 14 run scoreboard players set @s rpg.eq{s} 0" for s in (1, 2, 3)],
        *[f"execute if score @s rpg.eq{s} matches 24 run scoreboard players set @s rpg.eq{s} 0" for s in (1, 2, 3)],
        "function rpg:class/apply",
        f"scoreboard players set @s rpg.tv {TALENT_VERSION}",
        "tellraw @s " + snbt(["", {"text": "[RPG] Every path now has 4 skills: a single-target attack, an area attack, a movement skill "
                                           "and a buff. ", "color": "gold"},
                              {"text": "Your path skill points were refunded so you can spend them again; buff ranks are kept. ", "color": "yellow"},
                              {"text": "[Skills & upgrades]", "color": "aqua", "click_event": {"action": "run_command", "command": "/trigger rpg.ctrig set 20"}}]),
    ])
    fn("talent/reset", [  # Tome of Forgetting
        *reset_ranks,
        "function rpg:spec/reset",
        "function rpg:talent/check_pending",
        "function rpg:class/apply",
    ])

    # ---------------- points
    def clamp(score, lo, hi):
        return [f"execute if score {score} rpg.tmp matches ..{lo - 1} run scoreboard players set {score} rpg.tmp {lo}",
                f"execute if score {score} rpg.tmp matches {hi + 1}.. run scoreboard players set {score} rpg.tmp {hi}"]
    pts = []
    for t, (lo, hi) in POINT_RANGES.items():
        pts += [f"scoreboard players operation #e{t} rpg.tmp = @s rpg.clvl",
                f"scoreboard players remove #e{t} rpg.tmp {lo - 1}", *clamp(f"#e{t}", 0, hi - lo + 1)]
    pts += ["scoreboard players operation #s0 rpg.tmp = @s rpg.rk1",
            "scoreboard players operation #s0 rpg.tmp += @s rpg.rk2",
            "scoreboard players operation #s0 rpg.tmp += @s rpg.rk3",
            "scoreboard players remove #s0 rpg.tmp 3"]
    for t in (1, 2):  # spent = buff ranks + (skill ranks - 1 each)
        pts += [f"scoreboard players operation #s{t} rpg.tmp = @s rpg.rk{t}{SKILLS_PER_PATH + 1}",
                f"scoreboard players operation #s{t} rpg.tmp += @s rpg.rk{t}{SKILLS_PER_PATH + 2}",
                *[f"execute if score @s rpg.p{t} matches 1.. run scoreboard players operation #s{t} rpg.tmp += @s rpg.rk{t}{i}"
                  for i in range(1, SKILLS_PER_PATH + 1)],
                f"execute if score @s rpg.p{t} matches 1.. run scoreboard players remove #s{t} rpg.tmp {SKILLS_PER_PATH}"]
    for t in POINT_RANGES:
        pts += [f"scoreboard players operation #pt{t} rpg.tmp = #e{t} rpg.tmp",
                f"scoreboard players operation #pt{t} rpg.tmp -= #s{t} rpg.tmp", *clamp(f"#pt{t}", 0, 99)]
    fn("talent/points", pts)

    # is this code a ready skill/buff the player has?
    for code in RANK_CODES:
        lines = []
        for c in CLASSES.values():
            tier = code // 10
            for pidx, it in items_at(c, code):
                if it["ready"]:
                    lines.append(f"execute {cond(c, tier, pidx)} run return 1")
        fn(f"talent/known/{code}", lines + ["return 0"])

    # ---------------- spend / equip / choose (from the rpg.ctrig trigger)
    for code in RANK_CODES:
        tier = code // 10
        fn(f"talent/spend/{code}", [
            f'execute unless function rpg:talent/known/{code} run return run function rpg:talent/deny {{text:"You can\'t train that yet"}}',
            "function rpg:talent/points",
            f'execute if score @s rpg.rk{code} matches {MAX_RANK}.. run return run function rpg:talent/deny {{text:"Already at max rank"}}',
            f'execute unless score #pt{tier} rpg.tmp matches 1.. run return run function rpg:talent/deny {{text:"No {TIER_NAME[tier]} points left"}}',
            f"scoreboard players add @s rpg.rk{code} 1",
            "function rpg:class/apply",
            "playsound minecraft:block.enchantment_table.use master @s ~ ~ ~ 0.6 1.4",
            "particle minecraft:enchant ~ ~1.2 ~ 0 0 0 1.5 30",
        ])
    fn("talent/deny", ['$function rpg:class/msg {text:"$(text)",color:"red"}',
                       "playsound minecraft:block.note_block.bass master @s ~ ~ ~ 0.6 0.7"])
    fn("talent/equip", [  # {slot, code}
        '$execute unless function rpg:talent/known/$(code) run return run function rpg:talent/ui/skills',
        "$scoreboard players set #v rpg.tmp $(code)",
        # equipping a skill that sits in another slot swaps the two
        *[f"$execute if score @s rpg.eq{s} matches $(code) run scoreboard players operation @s rpg.eq{s} = @s rpg.eq$(slot)" for s in (1, 2, 3)],
        "$scoreboard players set @s rpg.eq$(slot) $(code)",
        "playsound minecraft:item.armor.equip_generic master @s ~ ~ ~ 0.6 1.3",
        "function rpg:class/hud",
        "function rpg:talent/ui/info_decode",
    ])
    fn("talent/equip_decode", [
        "scoreboard players operation #v rpg.tmp = #t rpg.tmp",
        "scoreboard players remove #v rpg.tmp 2000",
        "scoreboard players operation #slot rpg.tmp = #v rpg.tmp",
        "scoreboard players operation #slot rpg.tmp /= #100 rpg.const",
        "scoreboard players operation #v rpg.tmp %= #100 rpg.const",
        "execute unless score #slot rpg.tmp matches 1..3 run return 0",
        *[f"execute if score #v rpg.tmp matches {k} run return run function rpg:talent/equip_go" for k in codes],
    ])
    fn("talent/equip_go", ["execute store result storage rpg:tmp eq.slot int 1 run scoreboard players get #slot rpg.tmp",
                           "execute store result storage rpg:tmp eq.code int 1 run scoreboard players get #v rpg.tmp",
                           "function rpg:talent/equip with storage rpg:tmp eq"])

    # path choice: #pc = tier*10 + path
    disp = []
    for t in (1, 2):
        for i in (1, 2, 3):
            disp.append(f"execute if score #pc rpg.tmp matches {t * 10 + i} run return run function rpg:talent/choose/{t}_{i}")
    fn("talent/choose_dispatch", disp)
    for t in (1, 2):
        for i in (1, 2, 3):
            lines = [f'execute unless score @s rpg.pend matches {t} run return run function rpg:class/msg {{text:"Use your seal to choose a path",color:"red"}}']
            for cname, c in CLASSES.items():
                lines.append(f"execute if score @s rpg.class matches {c['id']} run return run function rpg:talent/choose/{cname}/{t}_{i}")
            fn(f"talent/choose/{t}_{i}", lines)
            for cname, c in CLASSES.items():
                p = c["paths"][t][i - 1]
                if not path_ready(p):
                    fn(f"talent/choose/{cname}/{t}_{i}", [
                        "tellraw @s " + snbt({"text": f"[RPG] The {p['name']} path comes in a later update. Pick another for now.", "color": "red"}),
                        f"dialog show @s rpg:path/{cname}_{t}"])
                    continue
                new = " + ".join(s["name"] for s in p["skills"] if s["ready"])
                fn(f"talent/choose/{cname}/{t}_{i}", [
                    f"scoreboard players set @s rpg.p{t} {i}",
                    *[f"scoreboard players set @s rpg.rk{t}{k} 1" for k in range(1, SKILLS_PER_PATH + 1)],
                    *[f"scoreboard players set @s rpg.rk{t}{k} 0" for k in (SKILLS_PER_PATH + 1, SKILLS_PER_PATH + 2)],
                    "function rpg:talent/recount",
                    "function rpg:class/apply",
                    "scoreboard players operation @s rpg.mana = @s rpg.mana_max",
                    "title @s times 10 70 20",
                    "title @s title " + snbt({"text": p["name"], "color": c["color"], "bold": True}),
                    "title @s subtitle " + snbt({"text": f"New: {new}", "color": "white"}),
                    "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 0.7",
                    "playsound minecraft:block.beacon.activate master @s ~ ~ ~ 1 1.2",
                    "particle minecraft:totem_of_undying ~ ~1 ~ 0.6 1 0.6 0.5 120",
                    'function rpg:fx/ring {p:"minecraft:totem_of_undying"}',
                    f'function rpg:fx/spin {{model:"rpg:seal_{t}"}}',
                    "tellraw @s " + snbt(["", {"text": f"[RPG] You are now a {p['name']}. ", "color": c["color"], "bold": True},
                                          {"text": f"New skills: {new}. Equip them in your ", "color": "gray"},
                                          {"text": "[Loadout]", "color": "aqua", "click_event": {"action": "run_command", "command": "/trigger rpg.ctrig set 21"}},
                                          {"text": " and spend points in ", "color": "gray"},
                                          {"text": "[Skill points]", "color": "aqua", "click_event": {"action": "run_command", "command": "/trigger rpg.ctrig set 20"}}]),
                    "function rpg:talent/check_pending",
                    "execute if score @s rpg.pend matches 2 run function rpg:talent/show_pending",
                ])
    show = []
    for cname, c in CLASSES.items():
        for t in (1, 2):
            show.append(f"execute if score @s rpg.class matches {c['id']} if score @s rpg.pend matches {t} run return run dialog show @s rpg:path/{cname}_{t}")
    fn("talent/show_pending", show + ['function rpg:class/msg {text:"No path choice is waiting",color:"gray"}'])

    # ---------------- seals, tome, whistle (right-click tokens)
    for cname, c in CLASSES.items():
        for t, lv in JOB_LEVELS.items():
            lines = [f"execute unless score @s rpg.class matches {c['id']} run return run function rpg:class/msg "
                     + snbt({"text": f"This seal is for the {c['jobs'][0]} class", "color": "red"}),
                     f"execute if score @s rpg.p{t} matches 1.. run return run function rpg:class/msg "
                     + snbt({"text": "You have already chosen this path", "color": "gray"})]
            if t == 2:
                lines.append("execute unless score @s rpg.p1 matches 1.. run return run function rpg:class/msg "
                             + snbt({"text": "Choose your first path first", "color": "red"}))
            lines += [f"execute unless score @s rpg.clvl matches {lv}.. run return run function rpg:class/msg "
                      + snbt({"text": f"Reach class level {lv} first", "color": "red"}),
                      f"execute if score @s rpg.pend matches {t} run return run dialog show @s rpg:path/{cname}_{t}",
                      "$function rpg:class/token/take {slot:\"$(slot)\"}",
                      f"scoreboard players set @s rpg.pend {t}",
                      "playsound minecraft:block.beacon.power_select master @s ~ ~ ~ 1 1",
                      f"dialog show @s rpg:path/{cname}_{t}"]
            fn(f"class/seal/{cname}_{t}", lines)
    fn("class/tome", [
        'execute if score @s rpg.class matches 0 run return run function rpg:class/msg {text:"There is nothing to forget yet",color:"gray"}',
        '$execute if score @s rpg.emconf matches 9 if score @s rpg.emt matches 1.. run return run function rpg:talent/tome_use {slot:"$(slot)"}',
        "scoreboard players set @s rpg.emconf 9",
        "scoreboard players set @s rpg.emt 100",
        "tellraw @s " + snbt(["", {"text": "[RPG] Forget everything? ", "color": "dark_purple"},
                              {"text": "Your paths, skill points and gathering specializations reset (levels are kept). "
                                       "Right-click the tome again within 5s to confirm.", "color": "red"}]),
        "playsound minecraft:block.note_block.bass master @s ~ ~ ~ 0.8 0.8",
    ])
    fn("talent/tome_use", [
        '$function rpg:class/token/take {slot:"$(slot)"}',
        "scoreboard players set @s rpg.emt 0", "scoreboard players set @s rpg.emconf 0",
        "function rpg:talent/reset",
        "playsound minecraft:entity.illusioner.cast_spell master @s ~ ~ ~ 1 0.8",
        "particle minecraft:reverse_portal ~ ~1 ~ 0.4 0.8 0.4 0.05 80",
        'function rpg:fx/spin {model:"minecraft:enchanted_book"}',
        'tellraw @s {"text":"[RPG] You forget your training. Your skill points are back to spend.","color":"dark_purple"}',
        "function rpg:talent/show_pending",
    ])
    whistle_lines = [
        'execute if score @s rpg.class matches 0 run return run function rpg:class/msg {text:"Only a class hero can call a mount",color:"gray"}',
        f'execute unless score @s rpg.clvl matches {WHISTLE_LEVEL}.. run return run function rpg:class/msg {{text:"The whistle answers at class level {WHISTLE_LEVEL}",color:"gray"}}',
        'execute if score @s rpg.cdw matches 1.. run return run function rpg:class/msg {text:"Your mount needs a moment",color:"gray"}',
        f"scoreboard players set @s rpg.cdw {WHISTLE_CD}",
    ]
    for cname, c in CLASSES.items():
        whistle_lines.append(f"execute if score @s rpg.class matches {c['id']} run return run function rpg:class/mount/summon "
                             f'{{harness:"{MOUNT_HARNESS[cname]}",creature:"{mounts.CLASS_CREATURE[cname]}"}}')
    fn("class/whistle", whistle_lines)

    # ---------------- per tick / slow / level up
    fn("talent/tick", [
        *[f"execute if score @s rpg.cd{k} matches 1.. run scoreboard players remove @s rpg.cd{k} 1" for k in codes],
        "execute if score @s rpg.cdw matches 1.. run scoreboard players remove @s rpg.cdw 1",
        "execute if score @s rpg.class matches 1 run function rpg:warrior/tick",
        "function rpg:kit/tick",
    ])
    fn("talent/levelup", [
        "function rpg:talent/ui/levelup",
        *[f"execute if score @s rpg.class matches {c['id']} if score @s rpg.clvl matches {lv} run tellraw @s "
          + snbt(["", {"text": "✦ A new path opens! ", "color": "gold", "bold": True},
                  {"text": f"Craft a {seal_name(cname, t)} and right-click it to choose: "
                           + ", ".join(p["name"] for p in c["paths"][t]) + ".", "color": "yellow",
                   "hover_event": {"action": "show_text", "value": book_hint("seals")}}])
          for t, lv in JOB_LEVELS.items() for cname, c in CLASSES.items()],
        f"execute if score @s rpg.clvl matches {WHISTLE_LEVEL} run loot give @s loot rpg:items/sky_whistle",
        f'execute if score @s rpg.clvl matches {WHISTLE_LEVEL} run tellraw @s {{"text":"✦ You earned a Sky Whistle: right-click it to call your flying mount.","color":"aqua"}}',
    ])

    # ---------------- casting: loadout -> skill
    fn("talent/sel_code", [*[f"execute if score @s rpg.sel matches {s} run scoreboard players operation #code rpg.tmp = @s rpg.eq{s}" for s in (1, 2, 3)]])
    fn("class/clamp_sel", ["execute unless score @s rpg.sel matches 1..3 run scoreboard players set @s rpg.sel 1",
                           "scoreboard players set #code rpg.tmp 0", "function rpg:talent/sel_code"])
    fn("talent/next_sel", ["scoreboard players set #i rpg.tmp 0", "function rpg:talent/next_sel_step"])
    fn("talent/next_sel_step", [
        "scoreboard players add @s rpg.sel 1",
        "execute if score @s rpg.sel matches 4.. run scoreboard players set @s rpg.sel 1",
        "scoreboard players add #i rpg.tmp 1",
        "scoreboard players set #code rpg.tmp 0",
        "function rpg:talent/sel_code",
        "execute if score #code rpg.tmp matches 0 if score #i rpg.tmp matches ..2 run function rpg:talent/next_sel_step",
    ])
    cast = ["function rpg:class/clamp_sel"]
    for cn, c in CLASSES.items():
        for code in codes:
            tier = code // 10
            for pidx, s in skills_at(c, code):
                if not s["ready"]:
                    continue
                args = snbt({"code": code, "skill": f"{cn}/{s['id']}", "cost": s["cost"], "cd": s["cd"],
                             "name": s["name"], "hunger": max(s["cost"] - 1, 0)})
                cast.append(f"execute {cond(c, tier, pidx)} if score #code rpg.tmp matches {code} if score #ckind rpg.tmp matches {s['kind']} "
                            f"run return run function rpg:class/try {args}")
    cast.append('execute if score #ckind rpg.tmp matches 0 if score #code rpg.tmp matches 0 run function rpg:class/msg {text:"Empty skill slot: open your Loadout (/trigger rpg.menu)",color:"gray"}')
    fn("class/cast", cast)
    fn("class/try", [
        '$execute if score @s rpg.cd$(code) matches 1.. run return run function rpg:class/msg {text:"$(name) is on cooldown",color:"gray"}',
        '$execute unless score @s rpg.mana matches $(cost).. run return run function rpg:class/msg {text:"Not enough mana for $(name)",color:"blue"}',
        "$scoreboard players set #code rpg.tmp $(code)",
        "$scoreboard players operation #rank rpg.tmp = @s rpg.rk$(code)",
        "execute unless score #rank rpg.tmp matches 1.. run scoreboard players set #rank rpg.tmp 1",
        "function rpg:class/power",
        "tag @s add rpg.caster",
        "scoreboard players set #cdo rpg.tmp -1",
        "$execute store result score #ok rpg.tmp run function rpg:class/skill/$(skill)",
        "tag @s remove rpg.caster",
        "execute unless score #ok rpg.tmp matches 1.. run return 0",
        "$scoreboard players remove @s rpg.mana $(cost)",
        "$scoreboard players set #cost rpg.tmp $(cost)",
        "function rpg:kit/after_cast",
        # hunger amplifier = cost-1 for 1s  ->  0.1 exhaustion per mana point
        "$effect give @s minecraft:hunger 1 $(hunger) true",
        "$scoreboard players set #c rpg.tmp $(cd)",
        "function rpg:class/cd_rank",
        "function rpg:kit/cd_mods",
        "execute if score #cdo rpg.tmp matches 0.. run scoreboard players operation #c rpg.tmp = #cdo rpg.tmp",
        "$scoreboard players operation @s rpg.cd$(code) = #c rpg.tmp",
        "execute if score @s rpg.class matches 2 run function rpg:class/staff_wear",
        "function rpg:class/hud",
        "return 1",
    ])

    def pct_of(score, per):  # score * (100 + per*(rank-1)) / 100
        return ["scoreboard players operation #k rpg.tmp = #rank rpg.tmp", "scoreboard players remove #k rpg.tmp 1",
                f"scoreboard players operation #k rpg.tmp *= #{per} rpg.const", "scoreboard players add #k rpg.tmp 100",
                f"scoreboard players operation {score} rpg.tmp *= #k rpg.tmp", f"scoreboard players operation {score} rpg.tmp /= #100 rpg.const"]
    fn("class/cd_rank", [  # #c * (100 - RANK_CD*(rank-1)) / 100
        "scoreboard players operation #k rpg.tmp = #rank rpg.tmp", "scoreboard players remove #k rpg.tmp 1",
        f"scoreboard players operation #k rpg.tmp *= #{RANK_CD} rpg.const",
        "scoreboard players set #j rpg.tmp 100", "scoreboard players operation #j rpg.tmp -= #k rpg.tmp",
        "scoreboard players operation #c rpg.tmp *= #j rpg.tmp",
        "scoreboard players operation #c rpg.tmp /= #100 rpg.const"])
    fn("class/power", [  # #pow = percent multiplier for skill damage
        "scoreboard players operation #pow rpg.tmp = @s rpg.clvl",
        "scoreboard players operation #pow rpg.tmp *= #3 rpg.const",
        "scoreboard players operation #pow rpg.tmp /= #2 rpg.const",
        "scoreboard players add #pow rpg.tmp 100",
        *pct_of("#pow", RANK_POWER),
        "execute if score @s rpg.class matches 2 run function rpg:wand/power",
        "function rpg:kit/power_mods",
    ])
    fn("class/range_scale", pct_of("#steps", RANK_RANGE))
    fn("class/dur", ["$scoreboard players set #dur rpg.tmp $(base)", *pct_of("#dur", RANK_POWER),
                     "execute store result storage rpg:tmp d int 1 run scoreboard players get #dur rpg.tmp"])

    fn("class/hunter/draw", [
        "advancement revoke @s only rpg:draw",
        "execute unless score @s rpg.class matches 3 run return 0",
        "execute if score @s rpg.use matches 1.. run return run scoreboard players set @s rpg.use 3",
        "scoreboard players set @s rpg.use 3",
        "scoreboard players set #ckind rpg.tmp 2",
        "function rpg:class/cast",
    ])

    # ---------------- passives and buffs
    attrs = ["minecraft:armor", "minecraft:armor_toughness", "minecraft:max_health", "minecraft:knockback_resistance",
             "minecraft:movement_speed", "minecraft:attack_speed", "minecraft:attack_damage"]
    # class_health/kb/toughness were the old job passives: still removed so they don't linger
    old = {"class_armor": "armor", "class_speed": "movement_speed", "class_health": "max_health",
           "class_kb": "knockback_resistance", "class_toughness": "armor_toughness"}
    apply = [f"attribute @s minecraft:{a} modifier remove rpg:{m}" for m, a in old.items()]
    apply += [f"attribute @s {a} modifier remove rpg:tb{k}" for k in sorted({*BUFF_CODES, 14, 24}) for a in attrs]
    apply += [
        "scoreboard players operation @s rpg.mana_max = @s rpg.clvl",
        "scoreboard players operation @s rpg.mana_max *= #4 rpg.const",
        "scoreboard players add @s rpg.mana_max 96",
        "execute if score @s rpg.class matches 2 run scoreboard players add @s rpg.mana_max 50",
        *[f"execute {cond(c, t, pi)} run function rpg:talent/buff/arcane_reserve" for c, t, pi, _ in buff_where("arcane_reserve")],
        "execute if score @s rpg.mana > @s rpg.mana_max run scoreboard players operation @s rpg.mana = @s rpg.mana_max",
        "execute if score @s rpg.class matches 1 run attribute @s minecraft:armor modifier add rpg:class_armor 2 add_value",
        "execute if score @s rpg.class matches 3 run attribute @s minecraft:movement_speed modifier add rpg:class_speed 0.05 add_multiplied_base",
    ]
    for c in CLASSES.values():
        for code in BUFF_CODES:
            tier = code // 10
            for pidx, b in buffs_at(c, code):
                if not (b["ready"] and b["attr"]):
                    continue
                a, per, op = b["attr"]
                for r in range(1, MAX_RANK + 1):
                    apply.append(f"execute {cond(c, tier, pidx)} if score @s rpg.rk{code} matches {r} run "
                                 f"attribute @s {a} modifier add rpg:tb{code} {round(per * r, 4)} {op}")
    apply.append("execute unless score @s rpg.titan matches 1.. run function rpg:warrior/titan_clear")
    fn("class/apply", apply)
    fn("talent/buff/arcane_reserve", [f"scoreboard players operation #k rpg.tmp = @s rpg.rk{buff_where('arcane_reserve')[0][3]}",
                                      "scoreboard players operation #k rpg.tmp *= #10 rpg.const",
                                      "scoreboard players operation @s rpg.mana_max += #k rpg.tmp"])
    # buffs that depend on the moment: Last Stand, Commander (Warrior Path I), Blessed (Path II)
    special = {b: buff_where(b)[0] for b in ("last_stand", "commander", "blessed", "renewal")}
    rk = {b: f"rpg.rk{w[3]}" for b, w in special.items()}

    def when(b):
        c, t, pi, code = special[b]
        return f"execute {cond(c, t, pi)} if score @s {rk[b]} matches 1.. "
    slow = ["attribute @s minecraft:attack_damage modifier remove rpg:tb_ls",
            "attribute @s minecraft:attack_damage modifier remove rpg:tb_cmd",
            when("last_stand") + "run function rpg:talent/buff/last_stand",
            when("commander") + "run function rpg:talent/buff/commander",
            "scoreboard players operation #m rpg.tmp = #aura rpg.tmp",
            "scoreboard players operation #m rpg.tmp %= #20 rpg.const",
            "execute if score #m rpg.tmp matches 0 " + when("blessed")[len("execute "):] + "run function rpg:talent/buff/blessed",
            "execute if score #m rpg.tmp matches 0 " + when("renewal")[len("execute "):] + "run function rpg:talent/buff/renewal"]
    fn("talent/slow", slow)
    fn("talent/buff/last_stand", [
        "execute store result score #mh rpg.tmp run attribute @s minecraft:max_health get",
        "scoreboard players operation #h2 rpg.tmp = @s rpg.hp",
        "scoreboard players operation #h2 rpg.tmp *= #2 rpg.const",
        "execute unless score #h2 rpg.tmp < #mh rpg.tmp run return 0",
        *[f"execute if score @s {rk['last_stand']} matches {r} run attribute @s minecraft:attack_damage modifier add rpg:tb_ls {0.04 * r:.2f} add_multiplied_base"
          for r in range(1, MAX_RANK + 1)],
    ])
    fn("talent/buff/commander", [
        "execute store result score #al rpg.tmp if entity @a[distance=0.01..8,gamemode=!spectator]",
        "execute if score #al rpg.tmp matches 5.. run scoreboard players set #al rpg.tmp 4",
        *[f"execute if score @s {rk['commander']} matches {r} if score #al rpg.tmp matches {a} run attribute @s minecraft:attack_damage modifier add rpg:tb_cmd {0.02 * r * a:.2f} add_multiplied_base"
          for r in range(1, MAX_RANK + 1) for a in range(1, 5)],
    ])
    fn("talent/buff/blessed", [f"execute if score @s {rk['blessed']} matches {r} run effect give @s minecraft:regeneration {r} 1 true"
                               for r in range(1, MAX_RANK + 1)])
    fn("talent/buff/renewal", [f"execute if score @s {rk['renewal']} matches {r} run effect give @s minecraft:regeneration {2 * r} 0 true"
                               for r in range(1, MAX_RANK + 1)])

    # ---------------- admin
    fn("admin/set_path", [  # /function rpg:admin/set_path {tier:1,path:2}
        "$scoreboard players set @s rpg.pend $(tier)",
        "$scoreboard players set #pc rpg.tmp $(tier)$(path)",
        "function rpg:talent/choose_dispatch",
    ])
    fn("admin/max_ranks", [*[f"scoreboard players set @s rpg.rk{k} {MAX_RANK}" for k in RANK_CODES], "function rpg:class/apply"])
