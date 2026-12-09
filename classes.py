"""Phase 2: classes (Warrior / Mage / Hunter): mana, weapons, emblems and seals, shared casting helpers and skills.

Paths, skill points, ranks and the loadout live in talents.py; the newer Warrior skills in warrior.py.
"""
import math

import fx
import mounts

CLASS_MAX_LEVEL = 100
JOB_LEVELS = {1: 10, 2: 30}          # path tier -> class level required
MAX_RANK = 5


def class_threshold(level):           # cumulative class XP to reach `level`
    n = level - 1
    return 30 * n * level + 40 * n


# kind: 0 = right-click cast, 1 = applied to the arrow you fire, 2 = cast when you start drawing the bow
TYPES = {  # skill type -> (icon, label)
    "single": ("⚔", "Single-target attack"), "area": ("✹", "Area attack"),
    "move": ("➶", "Movement"), "buff": ("✚", "Buff"),
}


def S(sid, name, cost, cd, desc, t, kind=0, ready=True):
    """An active skill. t: single / area / move / buff. kind (hunter): 0 cast, 1 empowers the arrow you shoot,
    2 fires when you start drawing the bow."""
    return {"id": sid, "name": name, "cost": cost, "cd": cd, "desc": desc, "type": t, "ready": ready, "kind": kind}


def B(bid, name, desc, attr=None, fx=None, ready=True):
    """A passive buff. attr: (attribute, amount per rank, operation). fx: (hook, amount per rank) for kit.py hooks:
    power (% skill power), cd (% cooldown cut), refund (% chance a skill is free), arrow (hundredths of arrow damage),
    regen (mana per regen pulse per 2 ranks), kill_mana, pet_hp, pet_dmg. Neither: special code (talents.py)."""
    return {"id": bid, "name": name, "desc": desc, "attr": attr, "fx": fx, "ready": ready}


def P(pid, name, blurb, skills, buffs):
    return {"id": pid, "name": name, "blurb": blurb, "skills": skills, "buffs": buffs}


CLASSES = {
    "warrior": {
        "id": 1, "color": "red", "jobs": ["Warrior"],
        "weapon": "any sword or axe", "weapon_tag": "#rpg:warrior_weapons",
        "blurb": "Front-line fighter. Cleaves crowds, charges in, shrugs off hits.",
        "passive": "+2 armor",
        "base": [
            S("cleave", "Cleave", 15, 80, "Sweep all enemies in front of you", "area"),
            S("charge", "Charge", 20, 160, "Dash forward, hitting everything in your path (farther with rank)", "move"),
            S("shield_wall", "Shield Wall", 30, 400, "Resistance II and absorption hearts for 6s", "buff"),
        ],
        "paths": {
            1: [
                P("knight", "Knight", "Defender: protects allies and holds the line.", [
                    S("shield_bash", "Shield Bash", 20, 120, "Bash your target: knockback and a 2s stun", "single"),
                    S("taunt", "Taunt", 25, 300, "Every monster within 10 blocks takes a hit and turns on you; you gain Resistance I", "area"),
                    S("intercept", "Intercept", 20, 160, "Dash up to 8 blocks and stop at the first enemy: it's knocked back and stunned", "move"),
                    S("bulwark", "Bulwark", 40, 600, "Absorption hearts for you and allies near you", "buff"),
                ], [
                    B("iron_hide", "Iron Hide", "+1 armor per rank", ("minecraft:armor", 1, "add_value")),
                    B("steadfast", "Steadfast", "+4% knockback resistance per rank", ("minecraft:knockback_resistance", 0.04, "add_value")),
                ]),
                P("berserker", "Berserker", "All-out offense: trades safety for damage.", [
                    S("reckless_blow", "Reckless Blow", 20, 160, "A huge blow that hits harder the more health you're missing (up to triple)", "single"),
                    S("whirlwind", "Whirlwind", 30, 240, "Spin for 3s, hitting everything around you", "area"),
                    S("leap_slam", "Leap Slam", 25, 200, "Leap up to 8 blocks forward and slam the ground", "move"),
                    S("bloodrage", "Bloodrage", 15, 600, "Costs 3 hearts: Strength II and Regeneration I for 8s", "buff"),
                ], [
                    B("frenzy", "Frenzy", "+3% attack speed per rank", ("minecraft:attack_speed", 0.03, "add_multiplied_base")),
                    B("last_stand", "Last Stand", "+4% damage per rank while below half health"),
                ]),
                P("warlord", "Warlord", "Battlefield control: commands allies, breaks enemies.", [
                    S("spear_throw", "Spear Throw", 20, 140, "Hurl a spear at your target: damage, and it's pinned in place for 2s", "single"),
                    S("ground_slam", "Ground Slam", 25, 200, "Slam the ground: damage and Slowness III around you", "area"),
                    S("rally_banner", "Rally Banner", 40, 600, "Throw your banner up to 12 blocks ahead and leap to it; allies near it regenerate for 10s", "move"),
                    S("war_cry", "War Cry", 30, 400, "Allies gain Strength, nearby monsters Weakness", "buff"),
                ], [
                    B("vigor", "Vigor", "+1 heart per rank", ("minecraft:max_health", 2, "add_value")),
                    B("commander", "Commander", "+2% damage per rank for each ally within 8 blocks (max 4)"),
                ]),
            ],
            2: [
                P("paladin", "Paladin", "Holy warrior: smites undead and heals.", [
                    S("smite", "Holy Smite", 40, 300, "Strike your target with holy light and heal yourself", "single"),
                    S("consecration", "Consecration", 45, 500, "Holy ground for 6s: burns undead, heals allies in it", "area"),
                    S("lightstep", "Lightstep", 25, 200, "Flash up to 12 blocks ahead; allies where you left and where you land are healed", "move"),
                    S("divine_shield", "Divine Shield", 60, 1200, "3s of invulnerability", "buff"),
                ], [
                    B("devotion", "Devotion", "+1 heart per rank", ("minecraft:max_health", 2, "add_value")),
                    B("blessed", "Blessed", "Every 10s, 1s of Regeneration II per rank"),
                ]),
                P("juggernaut", "Juggernaut", "Unstoppable: shakes the ground and grows huge.", [
                    S("piledriver", "Piledriver", 30, 240, "Hoist your target into the air, then drive it into the ground a second later", "single"),
                    S("earthquake", "Earthquake", 35, 240, "A shockwave rolls 10 blocks ahead, launching enemies", "area"),
                    S("avalanche", "Avalanche", 40, 300, "Charge up to 16 blocks, launching everything in your path", "move"),
                    S("titan_form", "Titan Form", 60, 900, "Grow to 1.5x size with longer reach and knockback resistance for 10s", "buff"),
                ], [
                    B("titan_bones", "Titan Bones", "+1 armor toughness per rank", ("minecraft:armor_toughness", 1, "add_value")),
                    B("immovable", "Immovable", "+3% knockback resistance per rank", ("minecraft:knockback_resistance", 0.03, "add_value")),
                ]),
                P("blademaster", "Blademaster", "Precision: fast strikes and finishing blows.", [
                    S("execute", "Execute", 30, 240, "Heavy strike; triple damage on targets under 30% health", "single"),
                    S("blade_storm", "Blade Storm", 35, 300, "5 rapid slashes at every enemy within 4 blocks over 2.5s", "area"),
                    S("wind_step", "Wind Step", 20, 120, "Dash 8 blocks exactly where you look: up, down or mid-air", "move"),
                    S("riposte", "Riposte", 25, 300, "For 3s, block the next hit and strike back at everything around you", "buff"),
                ], [
                    B("precision", "Precision", "+3% attack damage per rank", ("minecraft:attack_damage", 0.03, "add_multiplied_base")),
                    B("flurry", "Flurry", "+3% attack speed per rank", ("minecraft:attack_speed", 0.03, "add_multiplied_base")),
                ]),
            ],
        },
    },
    "mage": {
        "id": 2, "color": "light_purple", "jobs": ["Mage"],
        "weapon": "a Staff (craft: amethyst shard + 2 sticks)", "weapon_tag": "*[minecraft:custom_data~{rpg_staff:1b}]",
        "blurb": "Glass cannon. Big mana pool, ranged spells, teleports.",
        "passive": "+50 max mana, faster mana regeneration",
        "base": [
            S("firebolt", "Firebolt", 10, 20, "Hurl a bolt of fire that sets the target ablaze", "single"),
            S("frost_nova", "Frost Nova", 25, 160, "Freeze and damage everything around you", "area"),
            S("blink", "Blink", 20, 120, "Teleport where you look (farther with rank)", "move"),
        ],
        "paths": {
            1: [
                P("pyromancer", "Pyromancer", "Fire: burning, waves of flame, trails of fire.", [
                    S("immolate", "Immolate", 25, 200, "Set your target ablaze: 5 bursts of fire over 2.5s", "single"),
                    S("flame_wave", "Flame Wave", 35, 260, "A widening wave of fire rolls 8 blocks ahead, burning everything", "area"),
                    S("flame_dash", "Flame Dash", 25, 200, "Dash 8 blocks, leaving a trail of fire that burns monsters for 4s", "move"),
                    S("blazing_aura", "Blazing Aura", 40, 600, "For 8s, monsters within 3 blocks burn every second; you resist fire", "buff"),
                ], [
                    B("fire_mastery", "Fire Mastery", "+4% skill power per rank", fx=("power", 4)),
                    B("kindling", "Kindling", "5% chance per rank that a skill costs no mana", fx=("refund", 5)),
                ]),
                P("cryomancer", "Cryomancer", "Ice: slows, freezes and shields.", [
                    S("ice_lance", "Ice Lance", 20, 100, "A fast spear of ice: double damage to slowed or frozen targets", "single"),
                    S("blizzard", "Blizzard", 50, 500, "A blizzard rages where you look for 6s: damage and Slowness every second", "area"),
                    S("frost_glide", "Frost Glide", 25, 200, "Slide 10 blocks on a frozen path, chilling monsters you pass; water you cross freezes", "move"),
                    S("frost_armor", "Frost Armor", 40, 600, "For 10s: absorption hearts, and whatever hits you is frozen and slowed", "buff"),
                ], [
                    B("frost_mastery", "Frost Mastery", "+4% skill power per rank", fx=("power", 4)),
                    B("ice_skin", "Ice Skin", "+1 armor per rank", ("minecraft:armor", 1, "add_value")),
                ]),
                P("stormcaller", "Stormcaller", "Lightning: strikes, chains and speed.", [
                    S("thunderbolt", "Thunderbolt", 30, 200, "Lightning strikes the target you look at: heavy damage and a 1s stun", "single"),
                    S("chain_lightning", "Chain Lightning", 40, 300, "Lightning arcs from your target to more enemies nearby (more with rank)", "area"),
                    S("lightning_rush", "Lightning Rush", 25, 160, "Become lightning and zap up to 14 blocks ahead, shocking enemies on the way", "move"),
                    S("overcharge", "Overcharge", 30, 700, "For 8s, skills cost half mana and cooldowns run twice as fast", "buff"),
                ], [
                    B("storm_mastery", "Storm Mastery", "+4% skill power per rank", fx=("power", 4)),
                    B("quickening", "Quickening", "-3% skill cooldowns per rank", fx=("cd", 3)),
                ]),
            ],
            2: [
                P("archmage", "Archmage", "Pure arcane power: missiles, meteors and time.", [
                    S("arcane_missiles", "Arcane Missiles", 30, 160, "5 arcane missiles streak into your target over 2.5s", "single"),
                    S("meteor", "Meteor", 60, 400, "Call down a meteor on the spot you look at", "area"),
                    S("time_warp", "Time Warp", 15, 300, "Leave a time rune. Cast again within 10s to snap back to it", "move"),
                    S("mana_shield", "Mana Shield", 40, 600, "Absorption hearts (more with rank) and Resistance I for 15s", "buff"),
                ], [
                    B("arcane_reserve", "Arcane Reserve", "+10 max mana per rank"),
                    B("arcane_power", "Arcane Power", "+4% skill power per rank", fx=("power", 4)),
                ]),
                P("necromancer", "Necromancer", "Death magic: drains life, swaps with corpses, raises spirits.", [
                    S("life_drain", "Life Drain", 25, 160, "Drain your target over 2s: 4 hits that each heal you", "single"),
                    S("soul_burst", "Soul Burst", 40, 300, "Rip at every soul within 5 blocks: damage and Wither; you heal for each one hit", "area"),
                    S("corpse_swap", "Corpse Swap", 20, 200, "Swap places with the monster you look at (20 blocks); it's dazed", "move"),
                    S("raise_dead", "Raise Dead", 50, 900, "3 skull spirits circle you for 15s, firing at monsters within 8 blocks", "buff"),
                ], [
                    B("soul_siphon", "Soul Siphon", "Kills restore 3 mana per rank", fx=("kill_mana", 3)),
                    B("bone_armor", "Bone Armor", "+1 armor per rank", ("minecraft:armor", 1, "add_value")),
                ]),
                P("elementalist", "Elementalist", "Every element at once: prisms, storms and stone.", [
                    S("prismatic_bolt", "Prismatic Bolt", 20, 80, "A bolt of a random element: fire burns, frost slows, storm stuns", "single"),
                    S("elemental_storm", "Elemental Storm", 55, 500, "Rings of fire, then frost, then lightning burst out from you", "area"),
                    S("earthen_pillar", "Earthen Pillar", 20, 300, "A stone pillar lifts you 5 blocks; it crumbles after 8s", "move"),
                    S("prism_shield", "Prism Shield", 40, 600, "For 10s: absorption, Fire Resistance, and whatever hits you is scorched", "buff"),
                ], [
                    B("attunement", "Attunement", "+4% skill power per rank", fx=("power", 4)),
                    B("mana_flow", "Mana Flow", "+1 mana regeneration per pulse for every 2 ranks", fx=("regen", 1)),
                ]),
            ],
        },
    },
    "hunter": {
        "id": 3, "color": "green", "jobs": ["Hunter"],
        "weapon": "a bow or crossbow", "weapon_tag": "#rpg:hunter_weapons",
        "blurb": "Ranged skirmisher. Your selected skill empowers the next arrow you fire.",
        "passive": "Permanent Speed I, +5% movement speed",
        "base": [
            S("power_shot", "Power Shot", 15, 60, "Next arrow deals double damage", "single", kind=1),
            S("volley", "Volley", 20, 120, "Next shot fires 5 arrows in a spread", "area", kind=1),
            S("evasive_roll", "Evasive Roll", 15, 100, "Start drawing your bow to dash backward and gain Speed II", "move", kind=2),
        ],
        "paths": {
            1: [
                P("ranger", "Ranger", "Piercing, exploding and grappling arrows.", [
                    S("piercing_shot", "Piercing Shot", 20, 120, "Next arrow pierces every enemy in its path and deals +50% damage", "single", kind=1),
                    S("explosive", "Explosive Arrow", 30, 200, "Next arrow explodes on impact (no block damage)", "area", kind=1),
                    S("grapple", "Grapple Arrow", 20, 160, "Next arrow is a grappling line: you're pulled to where it lands", "move", kind=1),
                    S("wind_arrows", "Wind Arrows", 30, 600, "Start drawing: for 10s your arrows fly dead straight and 50% faster", "buff", kind=2),
                ], [
                    B("sharp_arrows", "Sharp Arrows", "+0.5 arrow damage per rank", fx=("arrow", 50)),
                    B("fleet", "Fleet", "+2% movement speed per rank", ("minecraft:movement_speed", 0.02, "add_multiplied_base")),
                ]),
                P("trapper", "Trapper", "Poison, nets and caltrops.", [
                    S("poison_arrow", "Poison Arrow", 20, 140, "Next arrow injects venom: damage every second for 6s (even undead) and Weakness", "single", kind=1),
                    S("net_arrow", "Net Arrow", 30, 300, "Next arrow bursts into a net where it lands: monsters within 4 blocks are rooted for 3s", "area", kind=1),
                    S("caltrop_dash", "Caltrop Dash", 25, 200, "Start drawing: Speed III for 3s, scattering caltrops that slow and hurt monsters", "move", kind=2),
                    S("predator_instinct", "Predator Instinct", 25, 600, "Start drawing: for 15s, Night Vision, Speed I, and every monster within 32 blocks glows", "buff", kind=2),
                ], [
                    B("cunning", "Cunning", "-3% skill cooldowns per rank", fx=("cd", 3)),
                    B("predator", "Predator", "+0.5 arrow damage per rank", fx=("arrow", 50)),
                ]),
                P("beastmaster", "Beastmaster", "Hunts with a hawk and a wolf pack.", [
                    S("hawk_talon", "Hawk Talon", 20, 160, "A hawk dives on whatever your next arrow hits: extra damage and Blindness", "single", kind=1),
                    S("feral_roar", "Feral Roar", 30, 300, "Start drawing: monsters within 6 blocks are hurt, weakened and shoved away; your wolves get Strength", "area", kind=2),
                    S("pounce", "Pounce", 20, 160, "Start drawing: leap 8 blocks forward; your wolves leap with you", "move", kind=2),
                    S("call_pack", "Call the Pack", 50, 900, "Start drawing: 2 wolves (3 from rank 4) fight for you for 30s", "buff", kind=2),
                ], [
                    B("pack_health", "Pack Health", "Your wolves get +2 hearts per rank", fx=("pet_hp", 4)),
                    B("pack_fury", "Pack Fury", "Your wolves deal +1 damage per rank", fx=("pet_dmg", 1)),
                ]),
            ],
            2: [
                P("marksman", "Marksman", "Long-range precision from up high.", [
                    S("headshot", "Headshot", 30, 200, "Next arrow hits 50% harder and keeps gaining damage the longer it flies (up to +260%)", "single", kind=1),
                    S("rain", "Rain of Arrows", 50, 360, "Next arrow calls a rain of arrows where it lands", "area", kind=1),
                    S("eagle_leap", "Eagle Leap", 25, 240, "Start drawing: launch high into the air and glide down slowly", "move", kind=2),
                    S("deadeye", "Deadeye", 40, 700, "Start drawing: for 8s every arrow is a piercing critical shot with +50% damage", "buff", kind=2),
                ], [
                    B("steady_aim", "Steady Aim", "+0.5 arrow damage per rank", fx=("arrow", 50)),
                    B("eagle_eye", "Eagle Eye", "-3% skill cooldowns per rank", fx=("cd", 3)),
                ]),
                P("shadow_stalker", "Shadow Stalker", "Smoke, shadows and the killing shot.", [
                    S("assassinate", "Assassinate", 30, 200, "Next arrow deals triple damage while you're invisible, double otherwise", "single", kind=1),
                    S("smoke_bomb", "Smoke Bomb", 30, 300, "Start drawing: smoke bursts at your feet, hurting and blinding monsters within 5 blocks; you vanish for 3s", "area", kind=2),
                    S("shadow_step", "Shadow Step", 25, 200, "Start drawing: teleport behind the monster you look at (20 blocks)", "move", kind=2),
                    S("vanish", "Vanish", 40, 600, "Start drawing: 6s of invisibility and Speed II", "buff", kind=2),
                ], [
                    B("shadow_speed", "Shadow Speed", "+2% movement speed per rank", ("minecraft:movement_speed", 0.02, "add_multiplied_base")),
                    B("backstab", "Backstab", "+4% skill power per rank", fx=("power", 4)),
                ]),
                P("wild_warden", "Wild Warden", "Nature's guardian: vines, spores and roots.", [
                    S("vine_grasp", "Vine Grasp", 20, 160, "Next arrow roots its target in vines for 3s, hurting it every second", "single", kind=1),
                    S("spore_arrow", "Spore Arrow", 35, 300, "Next arrow bursts into a spore cloud for 5s: Poison and Nausea", "area", kind=1),
                    S("rootwalk", "Rootwalk", 25, 200, "Start drawing: sink into the ground and burst up where you look (16 blocks), tossing monsters there", "move", kind=2),
                    S("natures_blessing", "Nature's Blessing", 45, 700, "Start drawing: for 10s you and allies within 6 blocks regenerate and gain Resistance I", "buff", kind=2),
                ], [
                    B("wild_heart", "Wild Heart", "+1 heart per rank", ("minecraft:max_health", 2, "add_value")),
                    B("renewal", "Renewal", "Every 10s, 2s of Regeneration I per rank"),
                ]),
            ],
        },
    },
}
SKILLS_PER_PATH = 4


def skill_codes():
    """code -> (tier, index): base 1-3, Path I 11-14, Path II 21-24."""
    return {**{i: (0, i) for i in (1, 2, 3)},
            **{t * 10 + i: (t, i) for t in (1, 2) for i in range(1, SKILLS_PER_PATH + 1)}}


BUFF_CODES = {15: (1, 0), 16: (1, 1), 25: (2, 0), 26: (2, 1)}
RANK_CODES = sorted([*skill_codes(), *BUFF_CODES])


def buff_where(bid):
    """[(class dict, tier, path index, code)] for a buff id."""
    out = []
    for c in CLASSES.values():
        for code, (t, j) in BUFF_CODES.items():
            for pi, p in enumerate(c["paths"][t], start=1):
                if p["buffs"][j]["id"] == bid:
                    out.append((c, t, pi, code))
    return out


def path_line(c):
    return " → ".join([c["jobs"][0]] + ["/".join(p["name"] for p in c["paths"][t]) for t in (1, 2)])


# plus-shaped recipes: (top, side, centre, bottom). Emblems pick a class, seals advance the job.
EMBLEMS = {
    "warrior": ("minecraft:iron_sword", "minecraft:iron_ingot", "minecraft:gold_ingot", "minecraft:shield"),
    "mage": ("minecraft:book", "minecraft:lapis_lazuli", "minecraft:gold_ingot", "minecraft:amethyst_shard"),
    "hunter": ("minecraft:bow", "minecraft:leather", "minecraft:gold_ingot", "minecraft:arrow"),
}
SEALS = {  # (class, job tier) -> recipe
    ("warrior", 1): ("minecraft:diamond", "minecraft:iron_block", "minecraft:gold_ingot", "minecraft:diamond"),
    ("mage", 1): ("minecraft:diamond", "minecraft:lapis_block", "minecraft:gold_ingot", "minecraft:diamond"),
    ("hunter", 1): ("minecraft:diamond", "minecraft:rabbit_foot", "minecraft:gold_ingot", "minecraft:diamond"),
    ("warrior", 2): ("minecraft:netherite_scrap", "minecraft:golden_apple", "minecraft:diamond_block", "minecraft:netherite_scrap"),
    ("mage", 2): ("minecraft:netherite_scrap", "minecraft:ender_eye", "minecraft:diamond_block", "minecraft:netherite_scrap"),
    ("hunter", 2): ("minecraft:netherite_scrap", "minecraft:breeze_rod", "minecraft:diamond_block", "minecraft:netherite_scrap"),
}
WEAPONS = {  # class -> (loot id, base item, name, recipe pattern, key, extra components)
    "warrior": ("training_blade", "minecraft:iron_sword", "Training Blade", ["  I", " I ", "S  "],
                {"I": "minecraft:iron_ingot", "S": "minecraft:stick"}, {"minecraft:enchantments": {"minecraft:unbreaking": 1}}),
    "hunter": ("hunters_bow", "minecraft:bow", "Hunter's Bow", [" L ", "SBS", " L "],
               {"L": "minecraft:leather", "S": "minecraft:string", "B": "minecraft:bow"},
               {"minecraft:enchantments": {"minecraft:unbreaking": 1, "minecraft:power": 1}}),
}
TOKEN_BASE = "minecraft:paper"
STAFF_DURABILITY = 250              # one point per cast; repair with amethyst shards in an anvil
# food -> mana restored when eaten (any class)
FOOD_MANA = {"sweet_berries": 5, "glow_berries": 10, "melon_slice": 5, "honey_bottle": 15, "chorus_fruit": 15,
             "golden_carrot": 20, "suspicious_stew": 20, "golden_apple": 40, "enchanted_golden_apple": 100}
GATHER_DIVISOR = 2                  # class XP = combat XP x2 + gathering XP / this + vanilla XP points
BAR_COLOR = {"warrior": "red", "mage": "purple", "hunter": "green"}
MOUNT_IDLE = 1200                   # ticks with the owner away (not riding, not within 8 blocks) before it leaves
MOUNT_FALL_SECS = 15                # slow falling for the owner when the mount leaves

# right-click-to-use: a never-finishing "eat" fires the using_item advancement
CASTABLE = {
    "minecraft:consumable": {"consume_seconds": 3600, "animation": "none",
                             "sound": {"sound_id": "rpg:silent"}, "has_consume_particles": False},
    "minecraft:use_effects": {"can_sprint": True, "speed_multiplier": 1.0},
}
# recipes are not given away: they are learned from books found in structure chests (lore.py)
LORE_BOOKS = {"arms": "The Way of Arms", "seals": "Rites of Ascension", "golems": "Golemancy",
              "stations": "The Workshop Ledger"}


def book_hint(book):
    return f"Recipe: in the book \"{LORE_BOOKS[book]}\""


def plus_recipe(parts):
    top, side, centre, bottom = parts
    return {"pattern": [" T ", "SCS", " B "], "key": {"T": top, "S": side, "C": centre, "B": bottom}}


def item_words(i):
    return i.split(":")[1].replace("_", " ")


def plus_words(parts):
    top, side, centre, bottom = (item_words(x) for x in parts)
    if top == bottom:
        return f"{top} above and below, {side} on both sides, {centre} in the centre, corners empty"
    return f"{top} on top, {side} on both sides, {centre} in the centre, {bottom} below, corners empty"


def seal_name(cname, tier):
    return f"{CLASSES[cname]['jobs'][0]}'s Seal of {'Paths' if tier == 1 else 'Mastery'}"


# tenths of a heart-point; scaled by class level, skill rank and Arcane Power (class/power)
SKILL_DAMAGE = {"cleave": 60, "charge": 50, "smite": 140, "firebolt": 60, "frost_nova": 40, "meteor": 160,
                "explosive": 80}

PASSIVE_MOBS = ["cow", "pig", "sheep", "chicken", "rabbit", "goat", "mooshroom", "polar_bear", "panda",
                "fox", "bee", "squid", "glow_squid", "cod", "salmon", "tropical_fish", "pufferfish",
                "turtle", "frog", "armadillo", "bat", "strider", "ocelot", "sulfur_cube", "camel_husk"]

PASSABLE = ["#minecraft:air", "minecraft:water", "minecraft:short_grass", "minecraft:tall_grass",
            "minecraft:fern", "minecraft:large_fern", "#minecraft:flowers", "#minecraft:saplings",
            "minecraft:snow", "minecraft:dead_bush", "#minecraft:crops", "minecraft:vine",
            "minecraft:light", "minecraft:torch", "minecraft:wall_torch", "#minecraft:buttons",
            "#minecraft:pressure_plates", "#minecraft:rails", "minecraft:sugar_cane", "minecraft:seagrass",
            "minecraft:tall_seagrass", "minecraft:kelp", "minecraft:kelp_plant", "minecraft:bush",
            "minecraft:short_dry_grass", "minecraft:tall_dry_grass", "minecraft:leaf_litter",
            "minecraft:firefly_bush", "minecraft:redstone_wire", "minecraft:cobweb"]


def build(h):
    fn, js, snbt, exists = h["fn"], h["js"], h["snbt"], h["exists"]
    kill_mobs = h["kill_mobs"]

    targets = [f"minecraft:{m}" for m in kill_mobs + PASSIVE_MOBS if exists("entity_type", m)]
    js("data/rpg/tags/entity_type/targets.json", {"values": targets})
    js("data/rpg/tags/block/passable.json", {"values": [b for b in PASSABLE
                                                       if b.startswith("#") or exists("block", b.split(":")[1])]})
    js("data/rpg/tags/entity_type/casters.json", {"values": ["minecraft:player", "minecraft:armor_stand"]})
    js("data/rpg/tags/item/warrior_weapons.json", {"values": ["#minecraft:swords", "#minecraft:axes"]})
    js("data/rpg/tags/item/hunter_weapons.json", {"values": ["minecraft:bow", "minecraft:crossbow"]})

    js("data/rpg/item_modifier/make_castable.json", {"type": "minecraft:sequence", "functions": [
        {"type": "minecraft:set_components", "components": CASTABLE},
        {"type": "minecraft:set_custom_data", "tag": "{rpg_cast:1b}"},
        {"type": "minecraft:set_lore", "mode": "append", "lore": [
            {"text": "Class weapon: right-click to cast, F to switch skill", "color": "dark_aqua", "italic": False}]},
    ]})
    staff = {
        "minecraft:item_model": "rpg:staff",
        "minecraft:item_name": {"text": "Apprentice Staff", "color": "light_purple"},
        "minecraft:custom_data": {"rpg_cast": True, "rpg_staff": True},
        "minecraft:max_stack_size": 1,
        "minecraft:max_damage": STAFF_DURABILITY, "minecraft:damage": 0,
        "minecraft:repairable": {"items": "minecraft:amethyst_shard"},
        "minecraft:lore": [{"text": "Mage weapon: right-click to cast, F to switch spell", "color": "dark_aqua", "italic": False}],
        **CASTABLE,
    }
    js("data/rpg/recipe/apprentice_staff.json", {
        "type": "minecraft:crafting_shaped", "category": "equipment",
        "key": {"A": "minecraft:amethyst_shard", "S": "minecraft:stick"},
        "pattern": ["  A", " S ", "S  "],
        "result": {"id": "minecraft:blaze_rod", "components": staff}})
    js("data/rpg/loot_table/items/apprentice_staff.json", {"type": "minecraft:command", "pools": [{"rolls": 1, "entries": [
        {"type": "minecraft:item", "name": "minecraft:blaze_rod",
         "modifier": {"type": "minecraft:set_components", "components": staff}}]}]})

    recipes = h["recipes"]
    recipes.append("rpg:apprentice_staff")
    token_use = {"minecraft:consumable": CASTABLE["minecraft:consumable"], "minecraft:max_stack_size": 16}

    def token(custom, name, color, model, lore):
        return {"minecraft:item_name": {"text": name, "color": color}, "minecraft:item_model": model,
                "minecraft:custom_data": dict(custom, rpg_token=True), "minecraft:enchantment_glint_override": True,
                "minecraft:lore": [{"text": l, "color": "gray", "italic": False} for l in lore], **token_use}

    def give_table(path, base, comps):
        js(f"data/rpg/loot_table/items/{path}.json", {"type": "minecraft:command", "pools": [{"rolls": 1, "entries": [
            {"type": "minecraft:item", "name": base, "modifier": {"type": "minecraft:set_components", "components": comps}}]}]})

    for cname, c in CLASSES.items():
        comps = token({"rpg_emblem": cname}, f"{c['jobs'][0]} Emblem", c["color"], f"rpg:emblem_{cname}",
                      [f"Right-click to become a {c['jobs'][0]}.", path_line(c)])
        js(f"data/rpg/recipe/emblem_{cname}.json", {"type": "minecraft:crafting_shaped", "category": "misc",
                                                   **plus_recipe(EMBLEMS[cname]), "result": {"id": TOKEN_BASE, "components": comps}})
        give_table(f"emblem_{cname}", TOKEN_BASE, comps)
        recipes.append(f"rpg:emblem_{cname}")
        for tier, lv in JOB_LEVELS.items():
            comps = token({"rpg_seal": f"{cname}_{tier}"}, seal_name(cname, tier), c["color"], f"rpg:seal_{tier}",
                          [f"Right-click to choose your {'first' if tier == 1 else 'second'} path:",
                           ", ".join(p["name"] for p in c["paths"][tier]) + f" (class level {lv})."])
            js(f"data/rpg/recipe/seal_{cname}_{tier}.json", {"type": "minecraft:crafting_shaped", "category": "misc",
                                                            **plus_recipe(SEALS[(cname, tier)]),
                                                            "result": {"id": TOKEN_BASE, "components": comps}})
            give_table(f"seal_{cname}_{tier}", TOKEN_BASE, comps)
            recipes.append(f"rpg:seal_{cname}_{tier}")
    for cname, (wid, base, name, pattern, key, extra) in WEAPONS.items():
        c = CLASSES[cname]
        comps = {"minecraft:item_name": {"text": name, "color": c["color"]}, **extra,
                 "minecraft:lore": [{"text": f"{c['jobs'][0]} starter weapon", "color": "dark_aqua", "italic": False}]}
        js(f"data/rpg/recipe/{wid}.json", {"type": "minecraft:crafting_shaped", "category": "equipment",
                                          "pattern": pattern, "key": key, "result": {"id": base, "components": comps}})
        give_table(wid, base, comps)
        recipes.append(f"rpg:{wid}")
    js("data/rpg/advancement/token.json", {
        "criteria": {"use": {"trigger": "minecraft:using_item", "conditions": {
            "item": {"predicates": {"minecraft:custom_data": "{rpg_token:1b}"}}}}},
        "rewards": {"function": "rpg:class/token/on_use"}})

    js("data/rpg/advancement/draw.json", {
        "criteria": {"use": {"trigger": "minecraft:using_item", "conditions": {
            "item": {"items": "#rpg:hunter_weapons"}}}},
        "rewards": {"function": "rpg:class/hunter/draw"}})
    js("data/rpg/advancement/cast.json", {
        "criteria": {"use": {"trigger": "minecraft:using_item", "conditions": {
            "item": {"predicates": {"minecraft:custom_data": "{rpg_cast:1b}"}}}}},
        "rewards": {"function": "rpg:class/on_use"}})

    # ---------------- load / ids
    L = [
        "scoreboard objectives add rpg.class dummy", "scoreboard objectives add rpg.job dummy",
        'scoreboard objectives add rpg.clvl dummy {"text":"Class Level"}', "scoreboard objectives add rpg.cxp dummy",
        "scoreboard objectives add rpg.mana dummy", "scoreboard objectives add rpg.mana_max dummy",
        "scoreboard objectives add rpg.sel dummy", "scoreboard objectives add rpg.use dummy",
        "scoreboard objectives add rpg.cds dummy", "scoreboard objectives add rpg.id dummy",
        "scoreboard objectives add rpg.tuse dummy", "scoreboard objectives add rpg.emconf dummy",
        *[f"scoreboard objectives add rpg.eat_{f} minecraft.used:minecraft.{f}" for f in FOOD_MANA if h["exists"]("item", f)],
        'scoreboard objectives add rpg.vxp xp', "scoreboard objectives add rpg.vxp_last dummy",
        "scoreboard objectives add rpg.emt dummy",
        "scoreboard objectives add rpg.oid dummy", "scoreboard objectives add rpg.life dummy",
        'scoreboard objectives add rpg.ctrig trigger {"text":"RPG Class"}',
        "scoreboard objectives add rpg.bowshot minecraft.used:minecraft.bow",
        "scoreboard objectives add rpg.xbowshot minecraft.used:minecraft.crossbow",
        *[f"scoreboard players set #ct{n} rpg.const {class_threshold(n)}" for n in range(1, CLASS_MAX_LEVEL + 1)],
        "scoreboard players set #100 rpg.const 100", "scoreboard players set #20 rpg.const 20",
        "scoreboard players set #4 rpg.const 4", "scoreboard players set #2 rpg.const 2",
        "scoreboard players set #125 rpg.const 125",
    ]
    fn("class/load", L)
    fn("class/init", [
        "execute unless score @s rpg.id matches 1.. run function rpg:class/assign_id",
        "execute unless score @s rpg.class matches 0.. run scoreboard players set @s rpg.class 0",
        "scoreboard players enable @s rpg.ctrig",
    ])
    fn("class/assign_id", ["scoreboard players add #next_id rpg.const 1",
                           "scoreboard players operation @s rpg.id = #next_id rpg.const"])

    # ---------------- per-tick for class players
    swap = []
    for cname, c in CLASSES.items():
        swap.append(f"execute if score @s rpg.class matches {c['id']} if items entity @s weapon.offhand {c['weapon_tag']} "
                    f"unless items entity @s weapon.mainhand {c['weapon_tag']} run function rpg:class/swap_back")
    fn("class/tick", [
        "execute if score @s rpg.use matches 1.. run scoreboard players remove @s rpg.use 1",
        "execute if score @s rpg.emt matches 1.. run scoreboard players remove @s rpg.emt 1",
        "function rpg:talent/tick",
        *swap,
        "execute if score @s rpg.bowshot matches 1.. run function rpg:class/hunter/shot",
        "execute if score @s rpg.xbowshot matches 1.. run function rpg:class/hunter/shot",
    ])
    fn("class/slow", [
        "function rpg:class/regen",
        "function rpg:talent/slow",
        "execute if items entity @s weapon.mainhand minecraft:carrot_on_a_stick[minecraft:custom_data~{rpg_staff:1b}] run loot replace entity @s weapon.mainhand loot rpg:items/apprentice_staff",
        "execute if items entity @s weapon.mainhand *[minecraft:custom_data~{rpg_staff:1b},!minecraft:max_damage] run item modify entity @s weapon.mainhand "
        + snbt({"type": "minecraft:set_components", "components": {"minecraft:max_damage": STAFF_DURABILITY, "minecraft:damage": 0,
                                                                   "minecraft:repairable": {"items": "minecraft:amethyst_shard"}}}),
        "execute if score @s rpg.class matches 1 if items entity @s weapon.mainhand #rpg:warrior_weapons[!minecraft:custom_data~{rpg_cast:1b}] run item modify entity @s weapon.mainhand rpg:make_castable",
        "function rpg:class/hud",
        "function rpg:class/bar",
        "execute if score @s rpg.class matches 3 run effect give @s minecraft:speed 3 0 true",
    ])
    fn("class/eat", [
        *[f'execute if score @s rpg.eat_{f} matches 1.. run function rpg:class/eat_one {{food:"{f}",mana:{m}}}'
          for f, m in FOOD_MANA.items() if h["exists"]("item", f)],
    ])
    fn("class/eat_one", [
        "$scoreboard players set @s rpg.eat_$(food) 0",
        "execute if score @s rpg.class matches 0 run return 0",
        "$scoreboard players add @s rpg.mana $(mana)",
        "execute if score @s rpg.mana > @s rpg.mana_max run scoreboard players operation @s rpg.mana = @s rpg.mana_max",
        '$title @s actionbar {"text":"+$(mana) mana","color":"aqua"}',
        "function rpg:class/bar",
    ])
    fn("class/vxp", [  # vanilla XP points gained since last tick -> #vx (spending levels doesn't count)
        "execute unless score @s rpg.vxp_last = @s rpg.vxp_last run scoreboard players operation @s rpg.vxp_last = @s rpg.vxp",
        "scoreboard players operation #vx rpg.tmp = @s rpg.vxp",
        "scoreboard players operation #vx rpg.tmp -= @s rpg.vxp_last",
        "scoreboard players operation @s rpg.vxp_last = @s rpg.vxp",
    ])
    fn("class/regen", [
        "scoreboard players set #r rpg.tmp 1",
        "execute if score @s rpg.class matches 2 run scoreboard players set #r rpg.tmp 2",
        "execute if score @s rpg.class matches 2 if score @s rpg.job matches 1.. run scoreboard players set #r rpg.tmp 3",
        "function rpg:kit/regen",
        "scoreboard players operation @s rpg.mana += #r rpg.tmp",
        "execute if score @s rpg.mana > @s rpg.mana_max run scoreboard players operation @s rpg.mana = @s rpg.mana_max",
    ])

    # class XP: combat XP x2 + gathering XP / GATHER_DIVISOR + vanilla XP points
    fn("class/gain", [
        "scoreboard players operation #cg rpg.tmp = #g.combat rpg.tmp",
        "scoreboard players operation #cg rpg.tmp *= #2 rpg.const",
        "scoreboard players operation #gs rpg.tmp = #g.mining rpg.tmp",
        *[f"scoreboard players operation #gs rpg.tmp += #g.{s} rpg.tmp" for s in ("woodcutting", "excavation", "farming", "fishing")],
        f"scoreboard players set #k rpg.tmp {GATHER_DIVISOR}",
        "scoreboard players operation #gs rpg.tmp /= #k rpg.tmp",
        "scoreboard players operation #cg rpg.tmp += #gs rpg.tmp",
        "execute if score #vx rpg.tmp matches 1.. run scoreboard players operation #cg rpg.tmp += #vx rpg.tmp",
        "execute unless score #cg rpg.tmp matches 1.. run return 0",
        "scoreboard players operation @s rpg.cxp += #cg rpg.tmp",
        "function rpg:class/check_up",
    ])
    fn("class/check_up", [
        *[f"execute if score @s rpg.clvl matches {n - 1} if score @s rpg.cxp >= #ct{n} rpg.const run function rpg:class/levelup"
          for n in range(2, CLASS_MAX_LEVEL + 1)],
    ])
    fn("class/levelup", [
        "scoreboard players add @s rpg.clvl 1",
        "function rpg:class/apply",
        "title @s times 5 50 15",
        'title @s title {"text":"CLASS LEVEL UP","color":"aqua","bold":true}',
        'title @s subtitle ["",{"text":"Level ","color":"white"},{"score":{"name":"@s","objective":"rpg.clvl"},"color":"yellow"},{"text":"  (+1 stat point)","color":"gray"}]',
        'execute if score @s rpg.clvl matches 51.. run title @s subtitle ["",{"text":"Level ","color":"white"},{"score":{"name":"@s","objective":"rpg.clvl"},"color":"yellow"},{"text":"  (+2 stat points)","color":"gray"}]',
        "function rpg:stat/levelup",
        "playsound minecraft:entity.player.levelup master @s ~ ~ ~ 0.8 0.8",
        "particle minecraft:enchant ~ ~1 ~ 0.5 0.8 0.5 1 60",
        'function rpg:fx/ring {p:"minecraft:end_rod"}',
        "execute store result storage rpg:tmp fx.n int 1 run scoreboard players get @s rpg.clvl",
        "function rpg:class/fx/level_text with storage rpg:tmp fx",
        "function rpg:talent/levelup",
    ])

    fn("class/fx/level_text", ['$function rpg:fx/text {text:"Class Lv $(n)",color:"aqua",y:2.1}'])

    for cname, c in CLASSES.items():
        choose = [
            f"scoreboard players set @s rpg.class {c['id']}", "scoreboard players set @s rpg.job 0",
            "scoreboard players set @s rpg.clvl 1", "scoreboard players set @s rpg.cxp 0",
            "function rpg:talent/init",
            "function rpg:class/apply",
            "scoreboard players operation @s rpg.mana = @s rpg.mana_max",
            "title @s times 10 60 20",
            "title @s title " + snbt({"text": c["jobs"][0], "color": c["color"], "bold": True}),
            'title @s subtitle {"text":"Your journey begins","color":"gray"}',
            "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 0.8 1",
            "particle minecraft:totem_of_undying ~ ~1 ~ 0.5 0.8 0.5 0.4 60",
            f'function rpg:fx/spin {{model:"rpg:emblem_{cname}"}}',
            f"function rpg:fx/helix {{p:{snbt(fx.dust(c['color']))}}}",
            'function rpg:fx/ring {p:"minecraft:end_rod"}',
        ]
        choose.append("function rpg:menu/class")
        fn(f"class/{cname}/choose", choose)

    fn("class/bar", [
        "execute store result storage rpg:tmp bar.id int 1 run scoreboard players get @s rpg.id",
        "function rpg:class/bar_set with storage rpg:tmp bar",
    ])
    bar = [
        "$execute store success score #ok rpg.tmp run bossbar get rpg:cls$(id) max",
        '$execute if score #ok rpg.tmp matches 0 run bossbar add rpg:cls$(id) ""',
        "$bossbar set rpg:cls$(id) players @s",
        "$bossbar set rpg:cls$(id) style notched_10",
        "$execute store result bossbar rpg:cls$(id) max run scoreboard players get @s rpg.mana_max",
        "$execute store result bossbar rpg:cls$(id) value run scoreboard players get @s rpg.mana",
    ]
    for cname, c in CLASSES.items():
        bar.append(f"$execute if score @s rpg.class matches {c['id']} run bossbar set rpg:cls$(id) color {BAR_COLOR[cname]}")
        titles = [("if score @s rpg.p1 matches 0", c["jobs"][0])] + \
                 [(f"if score @s rpg.p1 matches {i} if score @s rpg.p2 matches 0", p["name"]) for i, p in enumerate(c["paths"][1], 1)] + \
                 [(f"if score @s rpg.p2 matches {i}", p["name"]) for i, p in enumerate(c["paths"][2], 1)]
        for when, job in titles:
            name = snbt(["", {"text": f"{job} ", "color": c["color"], "bold": True},
                         {"text": "Lv ", "color": "gray"}, {"score": {"name": "@s", "objective": "rpg.clvl"}, "color": "white"},
                         {"text": "    ◆ ", "color": "aqua"}, {"score": {"name": "@s", "objective": "rpg.mana"}, "color": "aqua"},
                         {"text": " / ", "color": "dark_aqua"}, {"score": {"name": "@s", "objective": "rpg.mana_max"}, "color": "dark_aqua"},
                         {"text": " mana", "color": "dark_aqua"}])
            bar.append(f"$execute if score @s rpg.class matches {c['id']} {when} run bossbar set rpg:cls$(id) name {name}")
    fn("class/bar_set", bar)
    fn("class/bar_remove", [
        "execute store result storage rpg:tmp bar.id int 1 run scoreboard players get @s rpg.id",
        "function rpg:class/bar_remove_id with storage rpg:tmp bar",
    ])
    fn("class/bar_remove_id", ["$bossbar remove rpg:cls$(id)"])
    fn("class/clear", [
        "function rpg:class/bar_remove",
        "scoreboard players set @s rpg.class 0", "scoreboard players set @s rpg.job 0",
        "scoreboard players set @s rpg.clvl 0", "scoreboard players set @s rpg.cxp 0",
        "scoreboard players set @s rpg.titan 0", "scoreboard players set @s rpg.ww 0", "scoreboard players set @s rpg.ripo 0",
        "function rpg:stat/reset",
        "function rpg:class/apply", "scoreboard players set @s rpg.mana_max 0", "scoreboard players set @s rpg.mana 0",
    ])
    fn("class/reset", [
        "function rpg:class/clear",
        'tellraw @s {"text":"[RPG] Your class has been reset. Craft a class emblem to pick a new one.","color":"yellow"}',
    ])

    # ---------------- emblems and seals (right-click tokens)
    fn("class/token/on_use", [
        "advancement revoke @s only rpg:token",
        "execute if score @s rpg.tuse matches 1.. run return run scoreboard players set @s rpg.tuse 3",
        "scoreboard players set @s rpg.tuse 3",
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{rpg_token:1b}] run return run function rpg:class/token/read {slot:"weapon.mainhand"}',
        'function rpg:class/token/read {slot:"weapon.offhand"}',
    ])
    read = []
    for cname, c in CLASSES.items():
        read.append(f'$execute if items entity @s $(slot) *[minecraft:custom_data~{{rpg_emblem:"{cname}"}}] run return run function rpg:class/emblem/{cname} {{slot:"$(slot)"}}')
        for tier in JOB_LEVELS:
            read.append(f'$execute if items entity @s $(slot) *[minecraft:custom_data~{{rpg_seal:"{cname}_{tier}"}}] run return run function rpg:class/seal/{cname}_{tier} {{slot:"$(slot)"}}')
    read += ['$execute if items entity @s $(slot) *[minecraft:custom_data~{rpg_whistle:1b}] run return run function rpg:class/whistle',
             '$execute if items entity @s $(slot) *[minecraft:custom_data~{rpg_mcharm:1b}] run return run function rpg:nurse/charm_read {slot:"$(slot)"}',
             '$execute if items entity @s $(slot) *[minecraft:custom_data~{rpg_tome:1b}] run return run function rpg:class/tome {slot:"$(slot)"}']
    fn("class/token/read", read)
    fn("class/token/take", ['$item modify entity @s $(slot) {type:"minecraft:set_count",count:-1,add:true}'])
    for cname, c in CLASSES.items():
        job = c["jobs"][0]
        fn(f"class/emblem/{cname}", [
            f"execute if score @s rpg.class matches {c['id']} run return run function rpg:class/msg " + snbt({"text": f"You are already a {job}", "color": "gray"}),
            f"$execute if score @s rpg.class matches 0 run return run function rpg:class/emblem/{cname}_take {{slot:\"$(slot)\"}}",
            f"$execute if score @s rpg.emconf matches {c['id']} if score @s rpg.emt matches 1.. run return run function rpg:class/emblem/{cname}_take {{slot:\"$(slot)\"}}",
            f"scoreboard players set @s rpg.emconf {c['id']}",
            "scoreboard players set @s rpg.emt 100",
            "tellraw @s " + snbt(["", {"text": f"[RPG] Become a {job}? ", "color": "gold"},
                                  {"text": "You lose your current class, job and class level. Right-click the emblem again within 5s to confirm.",
                                   "color": "red"}]),
            "playsound minecraft:block.note_block.bass master @s ~ ~ ~ 0.8 0.8",
        ])
        fn(f"class/emblem/{cname}_take", [
            "$function rpg:class/token/take {slot:\"$(slot)\"}",
            "scoreboard players set @s rpg.emt 0",
            "execute unless score @s rpg.class matches 0 run function rpg:class/clear",
            f"function rpg:class/{cname}/choose",
        ])
    # ---------------- casting
    fn("class/on_use", [
        "advancement revoke @s only rpg:cast",
        "execute if score @s rpg.use matches 1.. run return run scoreboard players set @s rpg.use 3",
        "scoreboard players set @s rpg.use 3",
        "scoreboard players set #ckind rpg.tmp 0",
        "execute if score @s rpg.class matches 1 if items entity @s weapon.mainhand #rpg:warrior_weapons run return run function rpg:class/cast",
        "execute if score @s rpg.class matches 2 if items entity @s weapon.mainhand *[minecraft:custom_data~{rpg_staff:1b}] run return run function rpg:class/cast",
    ])
    fn("class/staff_wear", [
        "execute unless items entity @s weapon.mainhand *[minecraft:custom_data~{rpg_staff:1b}] run return 0",
        'execute store result score #d rpg.tmp run data get entity @s SelectedItem.components."minecraft:damage"',
        "scoreboard players add #d rpg.tmp 1",
        'execute store result score #dmax rpg.tmp run data get entity @s SelectedItem.components."minecraft:max_damage"',
        "execute if score #dmax rpg.tmp matches 1.. if score #d rpg.tmp >= #dmax rpg.tmp run return run function rpg:class/staff_break",
        "execute store result storage rpg:tmp wear.d int 1 run scoreboard players get #d rpg.tmp",
        "function rpg:class/staff_set with storage rpg:tmp wear",
    ])
    fn("class/staff_set", ['$item modify entity @s weapon.mainhand {type:"minecraft:set_components",components:{"minecraft:damage":$(d)}}'])
    fn("class/staff_break", [
        "item replace entity @s weapon.mainhand with minecraft:air",
        "playsound minecraft:entity.item.break player @a ~ ~ ~ 1 1",
        "particle minecraft:item{item:\"minecraft:amethyst_shard\"} ~ ~1.2 ~ 0.2 0.2 0.2 0.1 12",
        'function rpg:class/msg {text:"Your staff shattered",color:"red"}',
    ])
    fn("class/msg", ['$title @s actionbar {"text":"$(text)","color":"$(color)"}', "scoreboard players set #msg rpg.tmp 1"])
    fn("class/set_damage", [  # $(base) tenths -> storage rpg:tmp amt (float), $(type) damage type
        "$scoreboard players set #d rpg.tmp $(base)",
        "scoreboard players operation #d rpg.tmp *= #pow rpg.tmp",
        "scoreboard players operation #d rpg.tmp /= #100 rpg.const",
        "execute store result storage rpg:tmp amt float 0.1 run scoreboard players get #d rpg.tmp",
        "$data modify storage rpg:tmp type set value \"$(type)\"",
    ])
    fn("class/hit", ["execute if entity @s[tag=rpg.ally] run return 0",
                     "execute store result score #hb rpg.tmp run data get entity @s Health 10",
                     "$damage @s $(amt) $(type) by @e[tag=rpg.caster,limit=1]",
                     "function rpg:dmgnum/show"])

    fn("class/swap_back", [
        'summon minecraft:item_display ~ ~ ~ {Tags:["rpg.probe"]}',
        "item replace entity @n[type=minecraft:item_display,tag=rpg.probe] contents from entity @s weapon.mainhand",
        "item replace entity @s weapon.mainhand from entity @s weapon.offhand",
        "item replace entity @s weapon.offhand from entity @n[type=minecraft:item_display,tag=rpg.probe] contents",
        "kill @e[type=minecraft:item_display,tag=rpg.probe]",
        "function rpg:talent/next_sel",
        "playsound minecraft:ui.button.click master @s ~ ~ ~ 0.4 1.6",
        "function rpg:class/hud",
    ])

    # ---------------- skills (run as caster, return 1 on success)
    ray_from_eyes = "execute anchored eyes positioned ^ ^ ^"

    def dmg(skill, dtype):
        return f'function rpg:class/set_damage {{base:{SKILL_DAMAGE[skill]},type:"{dtype}"}}'

    # Warrior
    fn("class/skill/warrior/cleave", [
        dmg("cleave", "minecraft:player_attack"),
        "execute positioned ^ ^ ^1.6 as @e[type=#rpg:targets,distance=..2.4] run function rpg:class/hit with storage rpg:tmp",
        "execute anchored eyes run particle minecraft:sweep_attack ^-0.8 ^-0.3 ^1.5 0 0 0 0 1",
        "execute anchored eyes run particle minecraft:sweep_attack ^ ^-0.3 ^1.8 0 0 0 0 1",
        "execute anchored eyes run particle minecraft:sweep_attack ^0.8 ^-0.3 ^1.5 0 0 0 0 1",
        "playsound minecraft:entity.player.attack.sweep player @a ~ ~ ~ 1 0.8",
        "return 1",
    ])
    fn("class/skill/warrior/charge", [
        dmg("charge", "minecraft:player_attack"),
        'summon minecraft:marker ~ ~ ~ {Tags:["rpg.dash"]}',
        "scoreboard players set #steps rpg.tmp 12",
        "function rpg:class/range_scale",
        "execute rotated ~ 0 positioned ^ ^ ^0.5 run function rpg:class/skill/warrior/charge_step",
        "execute at @n[type=minecraft:marker,tag=rpg.dash] run tp @s ~ ~ ~",
        "kill @e[type=minecraft:marker,tag=rpg.dash]",
        "tag @e[tag=rpg.hit] remove rpg.hit",
        "effect give @s minecraft:resistance 1 1 true",
        "playsound minecraft:entity.breeze.wind_burst player @a ~ ~ ~ 1 0.9",
        "return 1",
    ])
    fn("class/skill/warrior/charge_step", [
        "execute unless block ~ ~ ~ #rpg:passable run return 0",
        "execute unless block ~ ~1 ~ #rpg:passable run return 0",
        "tp @n[type=minecraft:marker,tag=rpg.dash] ~ ~ ~",
        "particle minecraft:cloud ~ ~0.5 ~ 0.2 0.2 0.2 0 2",
        "execute as @e[type=#rpg:targets,tag=!rpg.hit,distance=..1.6] run function rpg:class/hit_once",
        "scoreboard players remove #steps rpg.tmp 1",
        "execute if score #steps rpg.tmp matches 1.. positioned ^ ^ ^0.5 run function rpg:class/skill/warrior/charge_step",
    ])
    fn("class/find_target", [  # tags the first target along the caster's line of sight
        "tag @e[tag=rpg.target] remove rpg.target",
        "$scoreboard players set #steps rpg.tmp $(range)",
        f"{ray_from_eyes} run function rpg:class/find_target_step",
    ])
    fn("class/find_target_step", [
        "execute unless block ~ ~ ~ #rpg:passable run return 0",
        "execute positioned ~-0.5 ~-0.5 ~-0.5 as @e[type=#rpg:targets,dx=0,dy=0,dz=0,limit=1] run return run tag @s add rpg.target",
        "scoreboard players remove #steps rpg.tmp 1",
        "execute if score #steps rpg.tmp matches 1.. positioned ^ ^ ^0.5 run function rpg:class/find_target_step",
    ])
    fn("class/hit_once", ["tag @s add rpg.hit", "function rpg:class/hit with storage rpg:tmp"])
    fn("class/skill/warrior/shield_wall", [
        "effect give @s minecraft:resistance 6 1",
        "effect give @s minecraft:absorption 6 1",
        "particle minecraft:wax_on ~ ~1 ~ 0.6 0.8 0.6 0 40",
        "playsound minecraft:item.shield.block player @a ~ ~ ~ 1 0.7",
        "playsound minecraft:block.anvil.land player @a ~ ~ ~ 0.4 1.5",
        "return 1",
    ])
    fn("class/skill/warrior/smite", [
        "function rpg:class/find_target {range:32}",
        'execute unless entity @e[tag=rpg.target] run return run function rpg:class/msg {text:"No target in sight",color:"gray"}',
        dmg("smite", "minecraft:magic"),
        "execute as @e[tag=rpg.target] at @s run function rpg:class/skill/warrior/smite_hit",
        "tag @e[tag=rpg.target] remove rpg.target",
        "effect give @s minecraft:instant_health 1 0 true",
        "execute as @a[distance=..6] run effect give @s minecraft:regeneration 4 0",
        "return 1",
    ])
    fn("class/skill/warrior/smite_hit", [
        "function rpg:class/hit with storage rpg:tmp",
        "particle minecraft:end_rod ~ ~4 ~ 0.1 2.5 0.1 0.01 60",
        "particle minecraft:flash{color:[1.0,1.0,0.8,1.0]} ~ ~1 ~ 0 0 0 0 1",
        "playsound minecraft:item.trident.thunder player @a ~ ~ ~ 0.6 1.6",
    ])

    # Sky Mount (called by a Mount Charm): an invisible happy ghast does the flying, item displays draw the creature.
    # The parts ride an invisible anchor (tag rpg.manc). While someone rides, the anchor rides the ghast too, after
    # the rider, who must stay its first passenger to steer: passengers move with it on every client, where parts
    # teleported after it trailed a tick or two behind. The ghast's seats differ per passenger (mounts.SEAT_REACH),
    # so each part's place on the creature is a translation from the anchor; with no rider the anchor is
    # teleported to where its seat would be.
    def transform(angle=0.0, s=mounts.SCALE, t=(0, 0, 0)):
        half = math.radians(angle) / 2
        return (f"{{left_rotation:[0f,0f,{math.sin(half):.4f}f,{math.cos(half):.4f}f],right_rotation:[0f,0f,0f,1f],"
                f"translation:[{t[0]:.3f}f,{t[1]:.3f}f,{t[2]:.3f}f],scale:[{s}f,{s}f,{s}f]}}")

    def part_tf(name, big, angle=0.0, grown=True):
        s, off = mounts.part_offsets(big)
        return transform(angle, s if grown else 0.05 if s else 0.0, off[name])

    def sized(name):  # the selector for one part at one size
        return [(f"@s[tag=rpg.m{name},tag=!rpg.mbig]", False), (f"@s[tag=rpg.m{name},tag=rpg.mbig]", True)]

    def part(name):
        return ('$summon minecraft:item_display ~ ~ ~ {Tags:["rpg.mpart","rpg.m' + name + '","rpg.newpart","rpg.mgrow"],'
                'teleport_duration:2,interpolation_duration:' + str(mounts.FLAP_TICKS) + ',view_range:2f,'
                'item:{id:"minecraft:paper",count:1,components:{"minecraft:item_model":"rpg:mount_$(creature)_' + name + '"}},'
                'transformation:' + part_tf(name, False, grown=False) + '}')
    fn("class/mount/mine", ["execute if score @s rpg.oid = #oid rpg.tmp run return 1", "return 0"])
    fn("class/mount/summon", [  # $(harness) $(creature) $(speed) $(big)
        "scoreboard players operation #oid rpg.tmp = @s rpg.id",
        # casting again while your mount is out sends it away (no mana spent)
        "execute as @e[type=minecraft:happy_ghast,tag=rpg.mount] if function rpg:class/mount/mine run tag @s add rpg.gone",
        "execute if entity @e[tag=rpg.gone] run return run function rpg:class/mount/dismiss",
        '$summon minecraft:happy_ghast ~ ~0.5 ~ {Tags:["rpg.mount","rpg.new","rpg.mc_$(creature)"],Invulnerable:1b,PersistenceRequired:1b,Silent:1b,'
        'DeathLootTable:"minecraft:empty",drop_chances:{body:0f},'
        'equipment:{body:{id:"minecraft:$(harness)",count:1,components:{"minecraft:equippable":{slot:"body",asset_id:"rpg:mount_hidden"}}}},'
        f'attributes:[{{id:"minecraft:flying_speed",base:$(speed)d}},{{id:"minecraft:scale",base:{mounts.GHAST_SCALE}d}}],'
        'active_effects:[{id:"minecraft:invisibility",duration:-1,amplifier:0b,show_particles:0b}]}',
        part("body"), part("wing_r"), part("wing_l"),
        "$function rpg:class/mount/size_$(big)",
        "scoreboard players operation @n[type=minecraft:happy_ghast,tag=rpg.new] rpg.oid = @s rpg.id",
        "scoreboard players set @n[type=minecraft:happy_ghast,tag=rpg.new] rpg.life 0",
        "scoreboard players operation @e[type=minecraft:item_display,tag=rpg.newpart,distance=..2] rpg.oid = @s rpg.id",
        "scoreboard players set @e[type=minecraft:item_display,tag=rpg.newpart,distance=..2] rpg.life 0",
        "tag @e[type=minecraft:item_display,tag=rpg.newpart] remove rpg.newpart",
        "ride @s mount @n[type=minecraft:happy_ghast,tag=rpg.new]",
        "execute as @n[type=minecraft:happy_ghast,tag=rpg.new] at @s run function rpg:class/fx/mount_parts",
        "tag @e[type=minecraft:happy_ghast,tag=rpg.new] remove rpg.new",
        "particle minecraft:cloud ~ ~1 ~ 1 0.6 1 0.05 40",
        "playsound minecraft:entity.ender_dragon.flap player @a ~ ~ ~ 1 1.2",
        "return 1",
    ])
    fn("class/mount/size_0", ["return 0"])
    fn("class/mount/size_1", [  # as the rider: their new parts are a dragon's, drawn larger
        "tag @e[type=minecraft:item_display,tag=rpg.newpart,distance=..2] add rpg.mbig",
        *[f"execute as @e[type=minecraft:item_display,tag=rpg.newpart,tag=rpg.m{n},distance=..2] run data merge entity @s "
          f"{{transformation:{part_tf(n, True, grown=False)}}}" for n in ("body", "wing_r", "wing_l")],
    ])
    fn("class/mount/dismiss", [
        "execute as @e[tag=rpg.gone] at @s run function rpg:class/mount/vanish",
        'function rpg:class/msg {text:"Your mount flies away",color:"gray"}',
        "return 0",
    ])
    fn("class/mount/vanish", [
        "particle minecraft:cloud ~ ~1.5 ~ 1.5 0.8 1.5 0.05 60",
        "playsound minecraft:entity.ender_dragon.flap neutral @a ~ ~ ~ 1 1.4",
        "scoreboard players operation #oid rpg.tmp = @s rpg.oid",
        # don't let a rider who stepped off high up fall to their death
        f"execute as @a if score @s rpg.id = #oid rpg.tmp run effect give @s minecraft:slow_falling {MOUNT_FALL_SECS} 0",
        "execute as @e[type=minecraft:item_display,tag=rpg.mpart] if score @s rpg.oid = #oid rpg.tmp run function rpg:class/fx/part_fade",
        "execute on passengers run ride @s dismount",
        "execute as @e[type=minecraft:item_display,tag=rpg.manc] if score @s rpg.oid = #oid rpg.tmp run kill @s",
        "tp @s ~ -400 ~",
        "kill @s",
    ])
    names = ("body", "wing_r", "wing_l")
    fn("class/fx/mount_parts", [  # as the mount, at it: keep its creature parts on it (yaw only)
        "scoreboard players operation #oid rpg.tmp = @s rpg.oid",
        "scoreboard players set #rid rpg.tmp 0",
        "execute on passengers if entity @s[type=minecraft:player] run scoreboard players set #rid rpg.tmp 1",
        "tag @s add rpg.mcur",
        "scoreboard players set #anc rpg.tmp 0",
        f"execute rotated ~ 0 positioned ^-{mounts.SEAT_REACH:.3f} ^{mounts.SEAT_Y:.3f} ^ as @e[type=minecraft:item_display,tag=rpg.manc,distance=..24] "
        "if score @s rpg.oid = #oid rpg.tmp run function rpg:class/fx/anchor",
        f"execute if score #anc rpg.tmp matches 0 rotated ~ 0 positioned ^-{mounts.SEAT_REACH:.3f} ^{mounts.SEAT_Y:.3f} ^ "
        "run function rpg:class/fx/anchor_new",
        "execute rotated ~ 0 as @e[type=minecraft:item_display,tag=rpg.mpart,distance=..24] "
        "if score @s rpg.oid = #oid rpg.tmp run function rpg:class/fx/part_turn",
        "tag @e[type=minecraft:item_display,tag=rpg.mcura] remove rpg.mcura",
        "tag @s remove rpg.mcur",
    ])
    fn("class/fx/anchor", [  # as the mount's anchor, at its seat
        "scoreboard players set #anc rpg.tmp 1",
        "scoreboard players set @s rpg.life 0",
        "tag @s add rpg.mcura",
        "execute if score #rid rpg.tmp matches 1 run return run function rpg:class/fx/anchor_ride",
        "execute if function rpg:class/fx/riding run ride @s dismount",
        "tp @s ~ ~ ~",
    ])
    fn("class/fx/anchor_ride", ["execute unless function rpg:class/fx/riding run ride @s mount @n[type=minecraft:happy_ghast,tag=rpg.mcur]",
                                "return 1"])
    fn("class/fx/anchor_new", [  # summoned with the mount, or again if it was lost
        'summon minecraft:item_display ~ ~ ~ {Tags:["rpg.manc","rpg.mcura"],teleport_duration:2}',
        "scoreboard players operation @n[type=minecraft:item_display,tag=rpg.mcura] rpg.oid = #oid rpg.tmp",
        "scoreboard players set @n[type=minecraft:item_display,tag=rpg.mcura] rpg.life 0",
        "execute if score #rid rpg.tmp matches 1 run ride @n[type=minecraft:item_display,tag=rpg.mcura] mount @n[type=minecraft:happy_ghast,tag=rpg.mcur]",
    ])
    fn("class/fx/part_turn", [  # as a part, facing the mount's way
        "scoreboard players set @s rpg.life 0",
        # parts from before anchors rode the ghast itself
        "execute if function rpg:class/fx/riding unless function rpg:class/fx/on_anchor run ride @s dismount",
        "execute unless function rpg:class/fx/riding run ride @s mount @n[type=minecraft:item_display,tag=rpg.mcura]",
        "rotate @s ~ ~",
    ])
    fn("class/fx/on_anchor", ["execute on vehicle if entity @s[tag=rpg.manc] run return 1", "return 0"])
    fn("class/fx/riding", ["execute on vehicle run return 1", "return 0"])
    fn("class/fx/part_grow", [
        "tag @s remove rpg.mgrow",
        *[f"execute if entity {sel} run data merge entity @s {{start_interpolation:0,interpolation_duration:8,transformation:{part_tf(n, big)}}}"
          for n in names for sel, big in sized(n)],
    ])
    fn("class/fx/part_fade", [
        *[f"execute if entity {sel} run data merge entity @s {{start_interpolation:0,interpolation_duration:6,"
          f"transformation:{transform(0, 0.0, mounts.part_offsets(big)[1][n])}}}" for n in names for sel, big in sized(n)],
        *[f"tag @s remove rpg.{t}" for t in ("mpart", "mbody", "mwing_r", "mwing_l", "mgrow", "mbig")],
        "scoreboard players reset @s rpg.fxt",
        "tag @s add rpg.fx", "tag @s add rpg.fx_fade",
    ])
    fn("class/fx/mount", [  # as each mount, every tick
        "function rpg:class/fx/mount_parts",
        "execute if function rpg:class/fx/has_rider run return run scoreboard players set @s rpg.life 0",
        # the owner standing on it or hovering nearby keeps it around
        "scoreboard players set #near rpg.tmp 0",
        "execute as @a[distance=..8] if score @s rpg.id = #oid rpg.tmp run scoreboard players set #near rpg.tmp 1",
        "execute if score #near rpg.tmp matches 1 run return run scoreboard players set @s rpg.life 0",
        "scoreboard players add @s rpg.life 1",
        f"execute if score @s rpg.life matches {MOUNT_IDLE}.. run function rpg:class/mount/vanish",
    ])
    fn("class/fx/has_rider", ["execute on passengers if entity @s[type=minecraft:player] run return 1",
                              "execute on passengers if entity @s[type=minecraft:armor_stand] run return 1", "return 0"])
    fn("class/fx/mount_tick", [  # once per tick: flap wings, clean up parts whose mount is gone
        "scoreboard players add #flap rpg.tmp 1",
        f"execute if score #flap rpg.tmp matches {mounts.FLAP_TICKS}.. run function rpg:class/fx/flap",
        "scoreboard players add @e[type=minecraft:item_display,tag=rpg.mpart] rpg.life 1",
        "scoreboard players add @e[type=minecraft:item_display,tag=rpg.manc] rpg.life 1",
        "kill @e[type=minecraft:item_display,tag=rpg.manc,scores={rpg.life=40..}]",
        # parts spawn tiny and grow in once the client has seen them
        "scoreboard players add @e[type=minecraft:item_display,tag=rpg.mgrow] rpg.fxt 1",
        "execute as @e[type=minecraft:item_display,tag=rpg.mgrow,scores={rpg.fxt=2..}] run function rpg:class/fx/part_grow",
        "kill @e[type=minecraft:item_display,tag=rpg.mpart,scores={rpg.life=40..}]",
    ])
    up, down = mounts.FLAP_DEG, -mounts.FLAP_DEG * 0.6
    fn("class/fx/flap", [
        "scoreboard players set #flap rpg.tmp 0",
        "scoreboard players add #fdir rpg.tmp 1",
        "execute if score #fdir rpg.tmp matches 2.. run scoreboard players set #fdir rpg.tmp 0",
        *[f"execute if score #fdir rpg.tmp matches {d} as @e[type=minecraft:item_display,tag=rpg.m{n},tag={'' if big else '!'}rpg.mbig,tag=!rpg.mgrow] "
          f"run data merge entity @s {{start_interpolation:0,transformation:{part_tf(n, big, a if n == 'wing_r' else -a)}}}"
          for d, a in ((0, up), (1, down)) for n in ("wing_r", "wing_l") for big in (False, True)],
    ])

    # Mage
    fn("class/skill/mage/firebolt", [
        dmg("firebolt", "minecraft:magic"),
        "scoreboard players set #steps rpg.tmp 48",
        "playsound minecraft:entity.blaze.shoot player @a ~ ~ ~ 0.8 1.2",
        f"{ray_from_eyes} run function rpg:class/skill/mage/firebolt_step",
        "return 1",
    ])
    fn("class/skill/mage/firebolt_step", [
        "particle minecraft:flame ~ ~ ~ 0.05 0.05 0.05 0.01 3",
        "execute unless block ~ ~ ~ #rpg:passable run return run particle minecraft:lava ~ ~ ~ 0.2 0.2 0.2 0 4",
        "execute positioned ~-0.5 ~-0.5 ~-0.5 as @e[type=#rpg:targets,dx=0,dy=0,dz=0,limit=1] at @s run return run function rpg:class/skill/mage/firebolt_hit",
        "scoreboard players remove #steps rpg.tmp 1",
        "execute if score #steps rpg.tmp matches 1.. positioned ^ ^ ^0.5 run function rpg:class/skill/mage/firebolt_step",
    ])
    fn("class/skill/mage/firebolt_hit", [
        "function rpg:class/hit with storage rpg:tmp",
        "data merge entity @s {Fire:80s}",
        "particle minecraft:flame ~ ~1 ~ 0.3 0.5 0.3 0.05 20",
        "playsound minecraft:entity.generic.burn player @a ~ ~ ~ 0.6 1.4",
    ])
    fn("class/skill/mage/frost_nova", [
        dmg("frost_nova", "minecraft:freeze"),
        "execute as @e[type=#rpg:targets,distance=..5] run function rpg:class/skill/mage/frost_hit",
        "particle minecraft:snowflake ~ ~1 ~ 2.5 0.4 2.5 0.02 120",
        "particle minecraft:cloud ~ ~0.3 ~ 2 0.1 2 0.02 30",
        "playsound minecraft:block.glass.break player @a ~ ~ ~ 1 0.6",
        "playsound minecraft:entity.player.hurt_freeze player @a ~ ~ ~ 1 1",
        "return 1",
    ])
    fn("class/skill/mage/frost_hit", [
        "function rpg:class/hit with storage rpg:tmp",
        "effect give @s minecraft:slowness 4 3",
        "data merge entity @s {TicksFrozen:140}",
    ])
    fn("class/skill/mage/blink", [
        'summon minecraft:marker ~ ~ ~ {Tags:["rpg.dash"]}',
        "scoreboard players set #moved rpg.tmp 0",
        "scoreboard players set #steps rpg.tmp 24",
        "function rpg:class/range_scale",
        "execute positioned ~ ~0.1 ~ positioned ^ ^ ^0.5 run function rpg:class/skill/mage/blink_step",
        "execute if score #moved rpg.tmp matches ..1 run kill @e[type=minecraft:marker,tag=rpg.dash]",
        'execute if score #moved rpg.tmp matches ..1 run return run function rpg:class/msg {text:"Nowhere to blink",color:"gray"}',
        "particle minecraft:portal ~ ~1 ~ 0.3 0.6 0.3 0.5 40",
        "execute at @n[type=minecraft:marker,tag=rpg.dash] run tp @s ~ ~ ~",
        "kill @e[type=minecraft:marker,tag=rpg.dash]",
        "execute at @s run particle minecraft:reverse_portal ~ ~1 ~ 0.3 0.6 0.3 0.05 40",
        "execute at @s run playsound minecraft:entity.enderman.teleport player @a ~ ~ ~ 1 1.2",
        "return 1",
    ])
    fn("class/skill/mage/blink_step", [
        "execute unless block ~ ~ ~ #rpg:passable run return 0",
        "execute unless block ~ ~1 ~ #rpg:passable run return 0",
        "tp @n[type=minecraft:marker,tag=rpg.dash] ~ ~-0.1 ~",
        "scoreboard players add #moved rpg.tmp 1",
        "scoreboard players remove #steps rpg.tmp 1",
        "execute if score #steps rpg.tmp matches 1.. positioned ^ ^ ^0.5 run function rpg:class/skill/mage/blink_step",
    ])
    fn("class/skill/mage/meteor", [
        "scoreboard players set #steps rpg.tmp 64",
        'summon minecraft:marker ~ ~ ~ {Tags:["rpg.aim"]}',
        f"{ray_from_eyes} run function rpg:class/skill/mage/aim_step",
        'execute as @n[type=minecraft:marker,tag=rpg.aim] run tag @s add rpg.meteor',
        'execute as @n[type=minecraft:marker,tag=rpg.aim] run tag @s add rpg.fx',
        "scoreboard players operation @n[type=minecraft:marker,tag=rpg.aim] rpg.oid = @s rpg.id",
        "scoreboard players operation @n[type=minecraft:marker,tag=rpg.aim] rpg.tmp = #pow rpg.tmp",
        "scoreboard players set @n[type=minecraft:marker,tag=rpg.aim] rpg.life 24",
        "tag @e[type=minecraft:marker,tag=rpg.aim] remove rpg.aim",
        "playsound minecraft:entity.blaze.ambient player @a ~ ~ ~ 1 0.5",
        "return 1",
    ])
    fn("class/skill/mage/aim_step", [
        "tp @n[type=minecraft:marker,tag=rpg.aim] ~ ~ ~",
        "execute unless block ~ ~ ~ #rpg:passable run return 0",
        "execute positioned ~-0.5 ~-0.5 ~-0.5 if entity @e[type=#rpg:targets,dx=0,dy=0,dz=0] run return 0",
        "scoreboard players remove #steps rpg.tmp 1",
        "execute if score #steps rpg.tmp matches 1.. positioned ^ ^ ^0.5 run function rpg:class/skill/mage/aim_step",
    ])
    fn("class/fx/meteor", [  # marker, every tick
        "scoreboard players remove @s rpg.life 1",
        "particle minecraft:flame ~ ~0.2 ~ 2 0 2 0 6",
        "execute store result storage rpg:tmp h double 0.5 run scoreboard players get @s rpg.life",
        "function rpg:class/fx/meteor_fall with storage rpg:tmp",
        "execute if score @s rpg.life matches ..0 run function rpg:class/fx/meteor_boom",
    ])
    fn("class/fx/meteor_fall", ["$particle minecraft:lava ~ ~$(h) ~ 0.3 0.3 0.3 0 3",
                                "$particle minecraft:large_smoke ~ ~$(h) ~ 0.3 0.3 0.3 0 3"])
    fn("class/fx/meteor_boom", [
        "scoreboard players operation #pow rpg.tmp = @s rpg.tmp",
        "scoreboard players operation #oid rpg.tmp = @s rpg.oid",
        "execute as @e[type=#rpg:casters] if score @s rpg.id = #oid rpg.tmp run tag @s add rpg.caster",
        dmg("meteor", "minecraft:player_explosion"),
        "execute if entity @e[tag=rpg.caster] as @e[type=#rpg:targets,distance=..4] run function rpg:class/hit with storage rpg:tmp",
        "execute as @e[type=#rpg:targets,distance=..4] run data merge entity @s {Fire:100s}",
        "tag @e[tag=rpg.caster] remove rpg.caster",
        "particle minecraft:explosion_emitter ~ ~1 ~ 0 0 0 0 1",
        "particle minecraft:flame ~ ~0.5 ~ 2 0.5 2 0.1 80",
        "playsound minecraft:entity.generic.explode player @a ~ ~ ~ 2 0.7",
        "kill @s",
    ])

    # Hunter: skills apply to the arrow(s) just fired
    fn("class/hunter/shot", [
        "scoreboard players reset @s rpg.bowshot", "scoreboard players reset @s rpg.xbowshot",
        "execute unless score @s rpg.class matches 3 run return 0",
        "tag @s add rpg.caster",
        "execute as @e[type=#minecraft:arrows,tag=!rpg.arrow,distance=..6] if function rpg:class/hunter/is_mine run tag @s add rpg.shot",
        "tag @s remove rpg.caster",
        "execute unless entity @e[tag=rpg.shot] run return 0",
        "function rpg:talent/arrow_bonus",
        "execute if score #ad rpg.tmp matches 1.. as @e[tag=rpg.shot] run function rpg:class/hunter/marksman",
        "function rpg:kit/shot_mods",
        "scoreboard players set #ckind rpg.tmp 1",
        "function rpg:class/cast",
        "tag @e[tag=rpg.shot] add rpg.arrow",
        "tag @e[tag=rpg.shot] remove rpg.shot",
    ])
    fn("class/hunter/is_mine", ["execute on origin if entity @s[tag=rpg.caster] run return 1", "return 0"])
    fn("class/hunter/marksman", [  # +#ad hundredths of arrow damage (Sharp Arrows, Steady Aim)
        "execute store result score #a rpg.tmp run data get entity @s damage 100",
        "scoreboard players operation #a rpg.tmp += #ad rpg.tmp",
        "execute store result entity @s damage double 0.01 run scoreboard players get #a rpg.tmp",
    ])
    fn("class/skill/hunter/power_shot", [
        "execute as @e[tag=rpg.shot] run function rpg:class/skill/hunter/power_arrow",
        "playsound minecraft:item.crossbow.shoot player @a ~ ~ ~ 1 0.6",
        "return 1",
    ])
    fn("class/skill/hunter/power_arrow", [
        "execute store result score #a rpg.tmp run data get entity @s damage 100",
        "execute store result entity @s damage double 0.02 run scoreboard players get #a rpg.tmp",
        "tag @s add rpg.trail",
    ])
    fn("class/skill/hunter/volley", [
        "execute as @e[tag=rpg.shot,limit=1] at @s run function rpg:class/skill/hunter/volley_arrow",
        "playsound minecraft:item.crossbow.shoot player @a ~ ~ ~ 1 1.3",
        "return 1",
    ])
    fn("class/skill/hunter/volley_arrow", [
        f'function rpg:class/skill/hunter/volley_one {{dx:{dx},dz:{dz}}}'
        for dx, dz in ((180, 180), (-180, -180), (180, -180), (-180, 180))])
    fn("class/skill/hunter/volley_one", [
        'summon minecraft:arrow ~ ~ ~ {Tags:["rpg.vnew","rpg.arrow"],pickup:0b}',
        "data modify entity @n[type=minecraft:arrow,tag=rpg.vnew] Owner set from entity @s Owner",
        "data modify entity @n[type=minecraft:arrow,tag=rpg.vnew] damage set from entity @s damage",
        "data modify entity @n[type=minecraft:arrow,tag=rpg.vnew] Motion set from entity @s Motion",
        "execute store result score #m rpg.tmp run data get entity @s Motion[0] 1000",
        "$scoreboard players set #o rpg.tmp $(dx)", "scoreboard players operation #m rpg.tmp += #o rpg.tmp",
        "execute store result entity @n[type=minecraft:arrow,tag=rpg.vnew] Motion[0] double 0.001 run scoreboard players get #m rpg.tmp",
        "execute store result score #m rpg.tmp run data get entity @s Motion[2] 1000",
        "$scoreboard players set #o rpg.tmp $(dz)", "scoreboard players operation #m rpg.tmp += #o rpg.tmp",
        "execute store result entity @n[type=minecraft:arrow,tag=rpg.vnew] Motion[2] double 0.001 run scoreboard players get #m rpg.tmp",
        "tag @n[type=minecraft:arrow,tag=rpg.vnew] remove rpg.vnew",
    ])
    fn("class/skill/hunter/evasive_roll", [
        'summon minecraft:marker ~ ~ ~ {Tags:["rpg.dash"]}',
        "scoreboard players set #moved rpg.tmp 0",
        "scoreboard players set #steps rpg.tmp 10",
        "function rpg:class/range_scale",
        "execute positioned ~ ~0.1 ~ rotated ~180 0 positioned ^ ^ ^0.5 run function rpg:class/skill/mage/blink_step",
        "execute if score #moved rpg.tmp matches ..1 run kill @e[type=minecraft:marker,tag=rpg.dash]",
        'execute if score #moved rpg.tmp matches ..1 run return run function rpg:class/msg {text:"No room to roll",color:"gray"}',
        "particle minecraft:cloud ~ ~0.3 ~ 0.3 0.1 0.3 0.02 10",
        "execute at @n[type=minecraft:marker,tag=rpg.dash] run tp @s ~ ~ ~",
        "kill @e[type=minecraft:marker,tag=rpg.dash]",
        "function rpg:class/dur {base:3}",
        "function rpg:class/hunter/roll_fx with storage rpg:tmp",
        "playsound minecraft:entity.breeze.jump player @a ~ ~ ~ 1 1.3",
        "return 1",
    ])
    fn("class/hunter/roll_fx", ["$effect give @s minecraft:speed $(d) 1", "particle minecraft:cloud ~ ~0.3 ~ 0.3 0.1 0.3 0.02 10"])
    for sid, tag in (("explosive", "rpg.explosive"), ("rain", "rpg.rain")):
        fn(f"class/skill/hunter/{sid}", [
            f"execute as @e[tag=rpg.shot,limit=1] at @s run function rpg:class/hunter/track {{tag:\"{tag}\"}}",
            "return 1",
        ])
    fn("class/hunter/track", [  # as the arrow: a marker rides it and fires the effect where it lands
        '$summon minecraft:marker ~ ~ ~ {Tags:["rpg.fx","rpg.track","$(tag)","rpg.new"]}',
        "scoreboard players operation @n[type=minecraft:marker,tag=rpg.new] rpg.oid = @e[tag=rpg.caster,limit=1] rpg.id",
        "scoreboard players operation @n[type=minecraft:marker,tag=rpg.new] rpg.tmp = #pow rpg.tmp",
        "scoreboard players set @n[type=minecraft:marker,tag=rpg.new] rpg.life 200",
        "ride @n[type=minecraft:marker,tag=rpg.new] mount @s",
        "tag @e[type=minecraft:marker,tag=rpg.new] remove rpg.new",
        "tag @s add rpg.trail",
    ])
    fn("class/fx/track", [
        "scoreboard players remove @s rpg.life 1",
        "execute if score @s rpg.life matches ..0 run return run kill @s",
        "execute on vehicle if data entity @s {inGround:1b} run tag @s add rpg.landed",
        "execute unless function rpg:class/fx/has_vehicle run return run function rpg:class/fx/impact",
        "execute on vehicle if entity @s[tag=rpg.landed] run return run function rpg:class/fx/impact",
    ])
    fn("class/fx/has_vehicle", ["execute on vehicle run return 1", "return 0"])
    fn("class/fx/impact", [
        "execute on vehicle run kill @s",
        "execute if entity @s[tag=rpg.explosive] run function rpg:class/fx/explode",
        "execute if entity @s[tag=rpg.rain] run function rpg:class/fx/rain_start",
        "function rpg:kit/impact",
        "execute if entity @s[tag=rpg.track] run kill @s",
    ])
    fn("class/fx/explode", [
        "scoreboard players operation #pow rpg.tmp = @s rpg.tmp",
        "scoreboard players operation #oid rpg.tmp = @s rpg.oid",
        "execute as @e[type=#rpg:casters] if score @s rpg.id = #oid rpg.tmp run tag @s add rpg.caster",
        dmg("explosive", "minecraft:player_explosion"),
        "execute if entity @e[tag=rpg.caster] as @e[type=#rpg:targets,distance=..3.5] run function rpg:class/hit with storage rpg:tmp",
        "tag @e[tag=rpg.caster] remove rpg.caster",
        "particle minecraft:explosion ~ ~0.5 ~ 0.8 0.5 0.8 0 6",
        "playsound minecraft:entity.generic.explode player @a ~ ~ ~ 1.2 1.1",
    ])
    fn("class/fx/rain_start", [
        'summon minecraft:marker ~ ~ ~ {Tags:["rpg.fx","rpg.rainzone","rpg.new"]}',
        "scoreboard players operation @n[type=minecraft:marker,tag=rpg.new] rpg.oid = @s rpg.oid",
        "scoreboard players set @n[type=minecraft:marker,tag=rpg.new] rpg.life 40",
        "tag @e[type=minecraft:marker,tag=rpg.new] remove rpg.new",
        "playsound minecraft:entity.arrow.shoot player @a ~ ~ ~ 1 0.5",
    ])
    fn("class/fx/rainzone", [
        "scoreboard players remove @s rpg.life 1",
        "execute if score @s rpg.life matches ..0 run return run kill @s",
        "scoreboard players operation #oid rpg.tmp = @s rpg.oid",
        "execute store result score #r rpg.tmp run random value 0..1",
        "execute if score #r rpg.tmp matches 1 run function rpg:class/fx/rain_arrow",
        "execute if score #r rpg.tmp matches 1 run function rpg:class/fx/rain_arrow",
        "particle minecraft:crit ~ ~0.2 ~ 2.5 0 2.5 0 6",
    ])
    fn("class/fx/rain_arrow", [
        "execute store result storage rpg:tmp rx double 0.1 run random value -30..30",
        "execute store result storage rpg:tmp rz double 0.1 run random value -30..30",
        "function rpg:class/fx/rain_arrow_at with storage rpg:tmp",
    ])
    fn("class/fx/rain_arrow_at", [
        '$summon minecraft:arrow ~$(rx) ~12 ~$(rz) {Tags:["rpg.arrow","rpg.rainarrow"],pickup:0b,damage:3.0d,Motion:[0.0,-2.2,0.0]}',
        "execute as @e[type=#rpg:casters] if score @s rpg.id = #oid rpg.tmp run data modify entity @n[type=minecraft:arrow,tag=rpg.rainarrow,tag=!rpg.owned] Owner set from entity @s UUID",
        "tag @e[type=minecraft:arrow,tag=rpg.rainarrow,tag=!rpg.owned] add rpg.owned",
    ])
    fn("class/fx/tick", [
        "execute as @e[type=minecraft:marker,tag=rpg.meteor] at @s run function rpg:class/fx/meteor",
        "execute as @e[type=minecraft:marker,tag=rpg.track] at @s run function rpg:class/fx/track",
        "execute as @e[type=minecraft:marker,tag=rpg.rainzone] at @s run function rpg:class/fx/rainzone",
        "execute as @e[type=minecraft:happy_ghast,tag=rpg.mount] at @s run function rpg:class/fx/mount",
        "function rpg:class/fx/mount_tick",
        "function rpg:warrior/fx_tick",
        "function rpg:kit/fx_tick",
        "function rpg:hunter/fx_tick",
        "execute as @e[type=#minecraft:arrows,tag=rpg.trail] at @s unless data entity @s {inGround:1b} run particle minecraft:crit ~ ~ ~ 0 0 0 0 1",
        "kill @e[type=minecraft:arrow,tag=rpg.rainarrow,nbt={inGround:1b}]",
    ])

    # ---------------- class menu + dialogs
    write_class_menu(h)


def write_class_menu(h):
    fn, js, snbt = h["fn"], h["js"], h["snbt"]
    fn("menu/class", ["execute if score @s rpg.class matches 1.. run return run function rpg:talent/ui/hub",
                      'tellraw @s {"text":"━━━━━━━━ ⚔ Class ━━━━━━━━","color":"aqua"}',
                      "function rpg:menu/class_pick",
                      'tellraw @s {"text":"━━━━━━━━━━━━━━━━━━━━━━━━━━","color":"aqua"}'])

    pick = ['tellraw @s {"text":"Craft a class emblem and right-click it to pick a class (hover for the recipe):","color":"gray"}']
    for cname, c in CLASSES.items():
        pick.append("tellraw @s " + snbt([
            "", {"type": "object", "atlas": "minecraft:items", "sprite": f"rpg:item/class/{cname}"},
            {"text": f" {c['jobs'][0]} ", "color": c["color"], "bold": True},
            {"text": f"[{c['jobs'][0]} Emblem]", "color": "aqua",
             "hover_event": {"action": "show_text", "value": f"{book_hint('arms')}\n{path_line(c)}\nWeapon: {c['weapon']}"}},
            {"text": f"\n   {c['blurb']}", "color": "gray"}]))
    fn("menu/class_pick", pick)

    calc = ["scoreboard players set #prev rpg.tmp 0", "scoreboard players set #next rpg.tmp 0"]
    for n in range(1, CLASS_MAX_LEVEL + 1):
        calc.append(f"execute if score #lvl rpg.tmp matches {n} run scoreboard players operation #prev rpg.tmp = #ct{n} rpg.const")
        if n < CLASS_MAX_LEVEL:
            calc.append(f"execute if score #lvl rpg.tmp matches {n} run scoreboard players operation #next rpg.tmp = #ct{n + 1} rpg.const")
    calc += ["scoreboard players set #seg rpg.tmp 10",
             f"execute if score #lvl rpg.tmp matches ..{CLASS_MAX_LEVEL - 1} run function rpg:menu/seg",
             "execute store result storage rpg:menu i int 1 run scoreboard players get #seg rpg.tmp",
             "function rpg:menu/bar with storage rpg:menu"]
    fn("menu/class_calc", calc)

    js("data/rpg/dialog/choose_class.json", {
        "type": "minecraft:notice",
        "title": {"text": "Classes", "color": "aqua", "bold": True},
        "body": [{"type": "minecraft:plain_message", "width": 300, "contents": [
            "", {"text": "Craft a class emblem and right-click it. At class level 10 and 30, a seal lets you choose a path.\n", "color": "gray"},
            {"text": f"The recipes are written in old books: \"{LORE_BOOKS['arms']}\" and \"{LORE_BOOKS['seals']}\". "
                     "Search dungeons, villages, strongholds and other structures.\n\n", "color": "yellow"},
            *sum(([{"text": f"{c['jobs'][0]} Emblem: ", "color": c["color"], "bold": True},
                   {"text": path_line(c) + "\n", "color": "gray"},
                   {"text": f"   {c['blurb']}\n\n", "color": "dark_gray"}] for n, c in CLASSES.items()), [])]}],
        "can_close_with_escape": True, "pause": False, "after_action": "none",
        "action": {"label": {"text": "Back"}, "width": 120,
                   "action": {"type": "minecraft:show_dialog", "dialog": "rpg:menu"}},
    })
    js("data/rpg/dialog/reset_class.json", {
        "type": "minecraft:confirmation",
        "title": {"text": "Reset class?", "color": "red", "bold": True},
        "body": [{"type": "minecraft:plain_message", "contents": {
            "text": "You lose your class, paths, skill points and class level. Gathering skills are kept. You need a new emblem to pick a class again.", "color": "gray"}}],
        "can_close_with_escape": True, "pause": False, "after_action": "none",
        "yes": {"label": {"text": "Reset", "color": "red"},
                "action": {"type": "minecraft:run_command", "command": "/trigger rpg.ctrig set 99"}},
        "no": {"label": {"text": "Cancel"}, "action": {"type": "minecraft:show_dialog", "dialog": "rpg:menu"}},
    })


ICONS = {
    "class/warrior": [
        "................",
        ".kkk......kkk...",
        ".ksSk....kSsk...",
        "..kSsk..ksSk....",
        "...kSskksSk.....",
        "....kSssSk......",
        ".....kSSk.......",
        "....kYkkYk......",
        "...kYkWWkYk.....",
        "..kYk.kWk.kYk...",
        "..kk..kWk..kk...",
        "......kWk.......",
        ".....kYYYk......",
        "......kkk.......",
        "................",
        "................",
    ],
    "class/mage": [
        "................",
        ".......kk.......",
        "......kppk......",
        ".....kpPPpk.....",
        "......kppk......",
        ".......kk.......",
        ".......kwk......",
        ".......kwk......",
        "......kwk.......",
        "......kwk.......",
        ".....kwk........",
        ".....kwk........",
        "....kWk.........",
        "....kWk.........",
        "....kk..........",
        "................",
    ],
    "class/hunter": [
        "................",
        "..kkkk..........",
        ".kwwWkk.........",
        ".kwk..fk........",
        "..k....fk.......",
        "..k.....fk......",
        "..k......fk.....",
        "..k.......fk....",
        "..k........fk...",
        "..k.......fk....",
        "..k......fk.....",
        ".kwk...fk.......",
        ".kwwWkkk........",
        "..kkkk..........",
        "................",
        "................",
    ],
    "staff": [
        "................",
        "............kk..",
        "...........kppk.",
        "..........kpPPpk",
        "...........kppk.",
        "..........kwkk..",
        ".........kwk....",
        "........kwk.....",
        ".......kwk......",
        "......kwk.......",
        ".....kwk........",
        "....kWk.........",
        "...kWk..........",
        "..kWk...........",
        "..kk............",
        "................",
    ],
}
ICON_PALETTE_EXTRA = {"p": (190, 120, 240), "P": (120, 60, 190)}
