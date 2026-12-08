"""Mage wands: staffs that raise spell power. Tier wands boost every spell; elemental wands boost every spell a
little and their own school a lot.

A wand is a blaze_rod like the Apprentice Staff (custom_data rpg_staff, so casting, F-swap and wear all work),
plus rpg_wand (% spell power) and rpg_elem (school id). wand/power runs inside class/power.
"""
from classes import CASTABLE, CLASSES
from talents import SKILL_CODES, cond, skills_at

ELEMENTS = {"fire": 1, "frost": 2, "storm": 3, "arcane": 4, "shadow": 5}
ANY_ELEMENT = 6          # Elementalist spells match every elemental wand
ELEMENT_BONUS = 30       # extra % when the wand's school matches the spell
ELEMENT_NAME = {"fire": ("Fire", "gold"), "frost": ("Frost", "aqua"), "storm": ("Lightning", "yellow"),
                "arcane": ("Arcane", "light_purple"), "shadow": ("Shadow", "dark_purple")}
# spell school: base spells by id, path spells by path id
SPELL_SCHOOL = {"firebolt": "fire", "frost_nova": "frost"}
PATH_SCHOOL = {"pyromancer": "fire", "cryomancer": "frost", "stormcaller": "storm", "archmage": "arcane",
               "necromancer": "shadow", "elementalist": "any"}

# id: (name, color, power %, durability, element, recipe top item, recipe middle, recipe bottom)
WANDS = {
    "copper": ("Copper Wand", "gold", 10, 350, None, "amethyst_shard", "copper_ingot", "stick"),
    "golden": ("Golden Wand", "yellow", 20, 400, None, "amethyst_shard", "gold_ingot", "stick"),
    "diamond": ("Diamond Wand", "aqua", 35, 800, None, "diamond", "amethyst_shard", "breeze_rod"),
    "archmage": ("Archmage's Staff", "dark_purple", 50, 1500, None, "netherite_ingot", "amethyst_block", "breeze_rod"),
    "ember": ("Ember Wand", "gold", 20, 800, "fire", "fire_charge", "amethyst_shard", "breeze_rod"),
    "frost": ("Frostbite Wand", "aqua", 20, 800, "frost", "blue_ice", "amethyst_shard", "breeze_rod"),
    "storm": ("Stormcaller's Rod", "yellow", 20, 800, "storm", "lightning_rod", "amethyst_shard", "breeze_rod"),
    "void": ("Void Wand", "light_purple", 20, 800, "arcane", "ender_eye", "amethyst_shard", "breeze_rod"),
    "bone": ("Bone Wand", "dark_purple", 20, 800, "shadow", "echo_shard", "amethyst_shard", "breeze_rod"),
}


def components(wid):
    name, color, power, dur, elem, *_ = WANDS[wid]
    lore = [{"text": f"+{power}% spell damage", "color": "blue", "italic": False}]
    if elem:
        en, ec = ELEMENT_NAME[elem]
        lore.append({"text": f"+{ELEMENT_BONUS}% more to {en} spells", "color": ec, "italic": False})
    lore.append({"text": "Mage weapon: right-click to cast, F to switch spell", "color": "dark_aqua", "italic": False})
    data = {"rpg_cast": True, "rpg_staff": True, "rpg_wand": power}
    if elem:
        data["rpg_elem"] = ELEMENTS[elem]
    return {"minecraft:item_model": f"rpg:wand_{wid}", "minecraft:item_name": {"text": name, "color": color},
            "minecraft:custom_data": data, "minecraft:max_stack_size": 1, "minecraft:max_damage": dur, "minecraft:damage": 0,
            "minecraft:repairable": {"items": "minecraft:amethyst_shard"}, "minecraft:lore": lore,
            **({"minecraft:enchantment_glint_override": True} if elem or power >= 50 else {}), **CASTABLE}


def build(h):
    fn, js = h["fn"], h["js"]
    # wands are blaze rods underneath: vanilla "Into Fire" should only count real ones, which stack to 64
    js("data/minecraft/advancement/nether/obtain_blaze_rod.json", {
        "parent": "minecraft:nether/find_fortress",
        "criteria": {"blaze_rod": {"trigger": "minecraft:inventory_changed", "conditions": {
            "items": [{"items": "minecraft:blaze_rod", "components": {"minecraft:max_stack_size": 64}}]}}},
        "display": {"description": {"translate": "advancements.nether.obtain_blaze_rod.description"},
                    "icon": {"id": "minecraft:blaze_rod"},
                    "title": {"translate": "advancements.nether.obtain_blaze_rod.title"}},
        "requirements": [["blaze_rod"]], "sends_telemetry_event": True})
    for wid, (name, color, power, dur, elem, top, mid, bottom) in WANDS.items():
        comps = components(wid)
        js(f"data/rpg/recipe/wand_{wid}.json", {
            "type": "minecraft:crafting_shaped", "category": "equipment",
            "key": {"T": f"minecraft:{top}", "M": f"minecraft:{mid}", "B": f"minecraft:{bottom}"},
            "pattern": ["  T", " M ", "B  "], "result": {"id": "minecraft:blaze_rod", "components": comps}})
        js(f"data/rpg/loot_table/items/wand_{wid}.json", {"type": "minecraft:command", "pools": [{"rolls": 1, "entries": [
            {"type": "minecraft:item", "name": "minecraft:blaze_rod", "modifier": {"type": "minecraft:set_components", "components": comps}}]}]})
        h["recipes"].append(f"rpg:wand_{wid}")

    # which school is the spell being cast (#code), for the caster's class and path
    mage = CLASSES["mage"]
    school = ["scoreboard players set #se rpg.tmp 0"]
    for code in sorted(SKILL_CODES):
        tier = code // 10
        for pidx, s in skills_at(mage, code):
            e = SPELL_SCHOOL.get(s["id"]) if tier == 0 else PATH_SCHOOL[mage["paths"][tier][pidx - 1]["id"]]
            if not e:
                continue
            eid = ANY_ELEMENT if e == "any" else ELEMENTS[e]
            school.append(f"execute if score #code rpg.tmp matches {code} {cond(mage, tier, pidx)} run scoreboard players set #se rpg.tmp {eid}")
    fn("wand/school", school)
    item = 'SelectedItem.components."minecraft:custom_data"'
    stand = 'equipment.mainhand.components."minecraft:custom_data"'  # the test armor stand has no SelectedItem
    fn("wand/power", [
        f"execute store result score #wp rpg.tmp run data get entity @s {item}.rpg_wand",
        f"execute store result score #we rpg.tmp run data get entity @s {item}.rpg_elem",
        f"execute if entity @s[type=armor_stand] store result score #wp rpg.tmp run data get entity @s {stand}.rpg_wand",
        f"execute if entity @s[type=armor_stand] store result score #we rpg.tmp run data get entity @s {stand}.rpg_elem",
        "execute if score #we rpg.tmp matches 1.. run function rpg:wand/school",
        f"execute if score #we rpg.tmp matches 1.. if score #se rpg.tmp = #we rpg.tmp run scoreboard players add #wp rpg.tmp {ELEMENT_BONUS}",
        f"execute if score #we rpg.tmp matches 1.. if score #se rpg.tmp matches {ANY_ELEMENT} run scoreboard players add #wp rpg.tmp {ELEMENT_BONUS}",
        "execute if score #wp rpg.tmp matches ..0 run return 0",
        "scoreboard players add #wp rpg.tmp 100",
        "scoreboard players operation #pow rpg.tmp *= #wp rpg.tmp",
        "scoreboard players operation #pow rpg.tmp /= #100 rpg.const",
    ])
    fn("admin/give_wands", [f"loot give @s loot rpg:items/wand_{w}" for w in WANDS])
