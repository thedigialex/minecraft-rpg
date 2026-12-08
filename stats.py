"""Stat points: every class level gives points to spend on Strength, Intellect, Agility and Vitality, plus the
Mastery milestones at class Lv 60 and 80.

Points are worked out from the class level, so nothing is stored but what was spent. Past SOFT_CAP points a stat
counts half. Each class has a main stat that also raises its skill power.
"""
from classes import CLASSES
from talent_ui import btn, dialog, mj, trig

SOFT_CAP = 50
TWO_POINTS_FROM = 51           # levels from here give 2 points, earlier ones 1
MASTERY = {60: "Mastery I", 80: "Mastery II"}
MASTERY_POWER = 10             # +% skill power per mastery
MASTERY_HEALTH = 4             # +max health per mastery
MASTERY_MANA = 25              # +max mana per mastery
# key -> (name, colour, icon, what one point does, trigger offset)
STATS = {
    "str": ("Strength", "red", "⚔", "+1% melee damage", 1),
    "int": ("Intellect", "aqua", "✦", "+3 max mana", 2),
    "agi": ("Agility", "green", "➶", "+0.2% move speed, +0.5% attack speed", 3),
    "vit": ("Vitality", "gold", "❤", "+0.3 max health", 4),
}
MAIN_STAT = {"warrior": "str", "mage": "int", "hunter": "agi"}
UI, SPEND1, SPEND5 = 30, 30, 40   # ctrig 30 opens the screen, 31-34 spend 1, 41-44 spend 5


def build(h):
    fn, snbt = h["fn"], h["snbt"]
    keys = list(STATS)

    fn("stat/load", [*[f"scoreboard objectives add rpg.st_{k} dummy" for k in keys], "scoreboard objectives add rpg.stv dummy",
                     "scoreboard players set #5 rpg.const 5"])

    # #spt = earned - spent
    fn("stat/points", [
        "scoreboard players operation #spt rpg.tmp = @s rpg.clvl",
        "scoreboard players remove #spt rpg.tmp 1",
        f"execute if score #spt rpg.tmp matches {TWO_POINTS_FROM - 1}.. run scoreboard players set #spt rpg.tmp {TWO_POINTS_FROM - 2}",
        "scoreboard players operation #k rpg.tmp = @s rpg.clvl",
        f"scoreboard players remove #k rpg.tmp {TWO_POINTS_FROM - 1}",
        "execute if score #k rpg.tmp matches 1.. run scoreboard players operation #spt rpg.tmp += #k rpg.tmp",
        "execute if score #k rpg.tmp matches 1.. run scoreboard players operation #spt rpg.tmp += #k rpg.tmp",
        "execute if score #spt rpg.tmp matches ..-1 run scoreboard players set #spt rpg.tmp 0",
        *[f"scoreboard players operation #spt rpg.tmp -= @s rpg.st_{k}" for k in keys],
    ])
    # #e_<k> = effective points after the soft cap
    eff = []
    for k in keys:
        eff += [f"scoreboard players operation #e_{k} rpg.tmp = @s rpg.st_{k}",
                f"execute if score #e_{k} rpg.tmp matches {SOFT_CAP + 1}.. run scoreboard players remove #e_{k} rpg.tmp {SOFT_CAP}",
                f"execute if score @s rpg.st_{k} matches {SOFT_CAP + 1}.. run scoreboard players operation #e_{k} rpg.tmp /= #2 rpg.const",
                f"execute if score @s rpg.st_{k} matches {SOFT_CAP + 1}.. run scoreboard players add #e_{k} rpg.tmp {SOFT_CAP}"]
    fn("stat/eff", eff)

    # from class/apply, after the base mana is set
    fn("stat/apply", [
        "attribute @s minecraft:attack_damage modifier remove rpg:st_str",
        "attribute @s minecraft:movement_speed modifier remove rpg:st_agi",
        "attribute @s minecraft:attack_speed modifier remove rpg:st_agi",
        "attribute @s minecraft:max_health modifier remove rpg:st_vit",
        "execute unless score @s rpg.class matches 1.. run return 0",
        "function rpg:stat/eff",
        "scoreboard players operation #k rpg.tmp = #e_int rpg.tmp",
        "scoreboard players operation #k rpg.tmp *= #3 rpg.const",
        "scoreboard players operation @s rpg.mana_max += #k rpg.tmp",
        *[f"execute if score @s rpg.clvl matches {lv}.. run scoreboard players add @s rpg.mana_max {MASTERY_MANA}" for lv in MASTERY],
        "scoreboard players operation #k rpg.tmp = #e_vit rpg.tmp",
        "scoreboard players operation #k rpg.tmp *= #3 rpg.const",
        *[f"execute if score @s rpg.clvl matches {lv}.. run scoreboard players add #k rpg.tmp {MASTERY_HEALTH * 10}" for lv in MASTERY],
        "execute store result storage rpg:tmp st.vit double 0.1 run scoreboard players get #k rpg.tmp",
        "execute store result storage rpg:tmp st.str double 0.01 run scoreboard players get #e_str rpg.tmp",
        "execute store result storage rpg:tmp st.spd double 0.002 run scoreboard players get #e_agi rpg.tmp",
        "execute store result storage rpg:tmp st.as double 0.005 run scoreboard players get #e_agi rpg.tmp",
        "function rpg:stat/mods with storage rpg:tmp st",
    ])
    fn("stat/mods", [
        "$attribute @s minecraft:attack_damage modifier add rpg:st_str $(str) add_multiplied_base",
        "$attribute @s minecraft:movement_speed modifier add rpg:st_agi $(spd) add_multiplied_base",
        "$attribute @s minecraft:attack_speed modifier add rpg:st_agi $(as) add_multiplied_base",
        "$attribute @s minecraft:max_health modifier add rpg:st_vit $(vit) add_value",
    ])
    # from class/power: the class's main stat and each mastery add skill power
    power = ["function rpg:stat/eff"]
    for cname, k in MAIN_STAT.items():
        power.append(f"execute if score @s rpg.class matches {CLASSES[cname]['id']} run scoreboard players operation #pow rpg.tmp += #e_{k} rpg.tmp")
    power += [f"execute if score @s rpg.clvl matches {lv}.. run scoreboard players add #pow rpg.tmp {MASTERY_POWER}" for lv in MASTERY]
    fn("stat/power", power)
    fn("class/power_plain", [  # rank-1 skill power without wand or kit, for the screen
        "scoreboard players operation #pow rpg.tmp = @s rpg.clvl",
        "scoreboard players operation #pow rpg.tmp *= #3 rpg.const",
        "scoreboard players operation #pow rpg.tmp /= #2 rpg.const",
        "scoreboard players add #pow rpg.tmp 100",
        "function rpg:stat/power",
    ])
    fn("stat/hub_btn", [
        "function rpg:stat/points",
        "execute store result storage rpg:ui spt int 1 run scoreboard players get #spt rpg.tmp",
        "execute if score #spt rpg.tmp matches 1.. run return run function rpg:stat/hub_btn_pts with storage rpg:ui",
        "data modify storage rpg:ui a append value " + snbt(btn({"text": "📊 Stats", "color": "gold"}, trig(UI),
                                                                 "Strength, Intellect, Agility, Vitality and Mastery")),
    ])
    fn("stat/hub_btn_pts", ["$data modify storage rpg:ui a append value " + mj(btn(
        [{"text": "📊 Stats", "color": "gold"}, {"text": "   @@spt@@ point(s) to spend", "color": "green", "bold": True}], trig(UI),
        "Strength, Intellect, Agility, Vitality and Mastery"))])

    # ---- spending
    for k, (name, col, icon, _, off) in STATS.items():
        for n, base in ((1, SPEND1), (5, SPEND5)):
            fn(f"stat/spend/{k}_{n}", [
                "function rpg:stat/points",
                'execute unless score #spt rpg.tmp matches 1.. run return run function rpg:talent/deny {text:"No stat points left"}',
                f"scoreboard players set #k rpg.tmp {n}",
                "scoreboard players operation #k rpg.tmp < #spt rpg.tmp",
                f"scoreboard players operation @s rpg.st_{k} += #k rpg.tmp",
                "function rpg:class/apply",
                "playsound minecraft:block.enchantment_table.use master @s ~ ~ ~ 0.6 1.6",
                "function rpg:stat/ui",
            ])
    fn("stat/reset", [*[f"scoreboard players set @s rpg.st_{k} 0" for k in keys]])
    fn("stat/trigger", [
        f"execute if score #t rpg.tmp matches {UI} run return run function rpg:stat/ui",
        *[f"execute if score #t rpg.tmp matches {SPEND1 + off} run return run function rpg:stat/spend/{k}_1"
          for k, (*_, off) in STATS.items()],
        *[f"execute if score #t rpg.tmp matches {SPEND5 + off} run return run function rpg:stat/spend/{k}_5"
          for k, (*_, off) in STATS.items()],
    ])

    # ---- the screen (rpg.ctrig 30)
    main = []
    for cname, k in MAIN_STAT.items():
        main.append(f'execute if score @s rpg.class matches {CLASSES[cname]["id"]} run data modify storage rpg:ui main set value "{STATS[k][0]}"')
    fn("stat/ui", [
        'execute if score @s rpg.class matches 0 run return run function rpg:class/msg {text:"Pick a class first",color:"gray"}',
        "function rpg:stat/points",
        "function rpg:stat/eff",
        *main,
        "execute store result storage rpg:ui pt int 1 run scoreboard players get #spt rpg.tmp",
        *[f"execute store result storage rpg:ui {k} int 1 run scoreboard players get @s rpg.st_{k}" for k in keys],
        "scoreboard players operation #k rpg.tmp = #e_str rpg.tmp",
        "execute store result storage rpg:ui mstr int 1 run scoreboard players get #e_str rpg.tmp",
        "scoreboard players operation #k rpg.tmp = #e_int rpg.tmp",
        "scoreboard players operation #k rpg.tmp *= #3 rpg.const",
        "execute store result storage rpg:ui mint int 1 run scoreboard players get #k rpg.tmp",
        "execute store result storage rpg:ui magi double 0.2 run scoreboard players get #e_agi rpg.tmp",
        "execute store result storage rpg:ui mvit double 0.3 run scoreboard players get #e_vit rpg.tmp",
        "function rpg:class/power_plain",
        "execute store result storage rpg:ui pow int 1 run scoreboard players get #pow rpg.tmp",
        'data modify storage rpg:ui mas set value "none yet (class Lv 60)"',
        *[f'execute if score @s rpg.clvl matches {lv}.. run data modify storage rpg:ui mas set value "{name}"' for lv, name in MASTERY.items()],
        "function rpg:stat/ui_show with storage rpg:ui",
    ])
    rows = []
    for k, (name, col, icon, per, _) in STATS.items():
        rows.append({"text": f"{icon} {name} ", "color": col, "bold": True})
        rows.append({"text": f"@@{k}@@", "color": "white", "bold": True})
        rows.append({"text": f"   {per} each\n", "color": "gray"})
    acts = []
    for k, (name, col, icon, per, off) in STATS.items():
        acts.append(btn({"text": f"+1 {name}", "color": col}, trig(SPEND1 + off), f"{per} per point", width=145))
        acts.append(btn({"text": f"+5 {name}", "color": col}, trig(SPEND5 + off), f"Spend up to 5 points on {name}", width=145))
    fn("stat/ui_show", ["$dialog show @s " + mj(dialog(
        {"text": "📊 Stats", "color": "gold", "bold": True},
        [["", {"text": "Points to spend: ", "color": "gray"}, {"text": "@@pt@@\n\n", "color": "green", "bold": True}, *rows,
          {"text": "\nNow: ", "color": "gray"},
          {"text": "+@@mstr@@% melee, +@@mint@@ mana, +@@magi@@% speed, +@@mvit@@ health\n", "color": "white"},
          {"text": "Skill power: ", "color": "gray"}, {"text": "@@pow@@%", "color": "yellow", "bold": True},
          {"text": "   (your main stat, ", "color": "gray"}, {"text": "@@main@@", "color": "yellow"},
          {"text": ", adds 1% per point)\n", "color": "gray"},
          {"text": "Mastery: ", "color": "gray"}, {"text": "@@mas@@\n\n", "color": "light_purple"},
          {"text": f"Class levels 2-{TWO_POINTS_FROM - 1} give 1 point, {TWO_POINTS_FROM}-100 give 2. Past {SOFT_CAP} points "
                   "a stat counts half. A Tome of Forgetting gives your points back.", "color": "dark_gray"}]],
        actions=acts, columns=2, exit_=btn({"text": "← Character"}, trig(19), width=120)))])

    # ---- level-up extras
    fn("stat/levelup", [
        "function rpg:stat/points",
        "execute if score #spt rpg.tmp matches 1.. run tellraw @s " + snbt(
            ["", {"text": "✦ Stat points to spend. ", "color": "green"},
             {"text": "[Stats]", "color": "aqua", "click_event": {"action": "run_command", "command": f"/trigger rpg.ctrig set {UI}"}}]),
        *[f"execute if score @s rpg.clvl matches {lv} run function rpg:stat/mastery {{name:\"{name}\"}}" for lv, name in MASTERY.items()],
    ])
    fn("stat/mastery", [
        "title @s times 10 70 20",
        '$title @s title {"text":"$(name)","color":"light_purple","bold":true}',
        f'title @s subtitle {{"text":"+{MASTERY_POWER}% skill power, +{MASTERY_HEALTH // 2} hearts, +{MASTERY_MANA} max mana","color":"white"}}',
        "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 0.9",
        'function rpg:fx/ring {p:"minecraft:totem_of_undying"}',
    ])
    fn("stat/intro", [  # once, for players who had a class before stats existed
        "scoreboard players set @s rpg.stv 1",
        "execute unless score @s rpg.clvl matches 2.. run return 0",
        "tellraw @s " + snbt(["", {"text": "[RPG] Class levels now go to 100, and every level gives stat points: Strength, Intellect, "
                                           "Agility and Vitality. Your points are waiting. ", "color": "gold"},
                              {"text": "[Stats]", "color": "aqua", "click_event": {"action": "run_command", "command": f"/trigger rpg.ctrig set {UI}"}}]),
    ])
    fn("stat/uninstall", [*[f"scoreboard objectives remove rpg.st_{k}" for k in keys], "scoreboard objectives remove rpg.stv",
                          *[f"execute as @a run attribute @s minecraft:{a} modifier remove rpg:{m}" for a, m in (
                              ("attack_damage", "st_str"), ("movement_speed", "st_agi"), ("attack_speed", "st_agi"),
                              ("max_health", "st_vit"))]])
