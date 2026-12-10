"""RPG enchantments: data-driven like vanilla ones, found as books in RPG structure chests and boss drops (never at the table)."""

GATHER = ("mining", "woodcutting", "excavation", "farming", "fishing")
SMELT = {"raw_iron": "iron_ingot", "raw_gold": "gold_ingot", "raw_copper": "copper_ingot", "ancient_debris": "netherite_scrap"}
WARD_CALM = 16          # slow pulses (half seconds) without damage before the ward rises
BOOK_CHANCE = 0.15      # per RPG structure chest
BOSS_BOOKS = 2


def lvl(n):
    """Level-based value."""
    return {"type": "minecraft:linear", "base": n, "per_level_above_first": n}


def chance(per):
    return {"type": "minecraft:random_chance", "chance": {"type": "minecraft:enchantment_level", "amount": lvl(per)}}


def at(k, top):
    """True only at level k: lets a run_function effect know the level."""
    vals = [1.0 if i == k - 1 else 0.0 for i in range(top)]
    return {"type": "minecraft:random_chance",
            "chance": {"type": "minecraft:enchantment_level", "amount": {"type": "minecraft:lookup", "values": vals, "fallback": 0.0}}}


def run(f):
    return {"type": "minecraft:run_function", "function": f"rpg:ench/{f}"}


def ench(name, top, items, slots, effects, weight=2, excl=None, primary=None):
    e = {"description": {"text": name}, "supported_items": items, "weight": weight, "max_level": top,
         "min_cost": {"base": 15, "per_level_above_first": 10}, "max_cost": {"base": 65, "per_level_above_first": 10},
         "anvil_cost": 4, "slots": slots, "effects": effects}
    if primary:
        e["primary_items"] = primary
    if excl:
        e["exclusive_set"] = excl
    return e


def per_level(top, f, extra=None):
    """One post_attack entry per level, each calling <f>_<level> on the victim."""
    return [{"enchanted": "attacker", "affected": "victim", "effect": run(f"{f}_{k}"),
             "requirements": {"type": "minecraft:all_of", "terms": [at(k, top)] + ([extra] if extra else [])}}
            for k in range(1, top + 1)]


STRIKE = "#rpg:enchantable/striking"
MELEE = "#minecraft:enchantable/weapon"
DIRECT = {"type": "minecraft:damage_source_properties", "predicate": {"is_direct": True}}
ENCHANTS = {
    # ---- on hit
    "lifesteal": ench("Lifesteal", 3, STRIKE, ["mainhand"], {"minecraft:post_attack": [{
        "enchanted": "attacker", "affected": "attacker", "requirements": chance(0.06),
        "effect": {"type": "minecraft:all_of", "effects": [
            {"type": "minecraft:apply_mob_effect", "to_apply": "minecraft:instant_health",
             "min_duration": 1, "max_duration": 1, "min_amplifier": 0, "max_amplifier": 0}, run("fx_lifesteal")]}}]},
        primary=MELEE),
    "bleed": ench("Bleed", 3, STRIKE, ["mainhand"], {"minecraft:post_attack": per_level(3, "bleed")}, primary=MELEE),
    "frostbite": ench("Frostbite", 2, STRIKE, ["mainhand"], {"minecraft:post_attack": [{
        "enchanted": "attacker", "affected": "victim",
        "effect": {"type": "minecraft:all_of", "effects": [
            {"type": "minecraft:apply_mob_effect", "to_apply": "minecraft:slowness", "min_duration": lvl(2), "max_duration": lvl(2),
             "min_amplifier": {"type": "minecraft:linear", "base": 0, "per_level_above_first": 1},
             "max_amplifier": {"type": "minecraft:linear", "base": 0, "per_level_above_first": 1}}, run("fx_frost")]}}]},
        excl="minecraft:fire_aspect", primary=MELEE),
    "stormcall": ench("Stormcall", 3, STRIKE, ["mainhand"], {"minecraft:post_attack": [{
        "enchanted": "attacker", "affected": "victim", "requirements": chance(0.07), "effect": run("chain")}]}, weight=1, primary=MELEE),
    "executioner": ench("Executioner", 3, MELEE, ["mainhand"], {
        "minecraft:damage": [{"effect": {"type": "minecraft:add", "value": lvl(2)},
                              "requirements": {"type": "minecraft:entity_properties", "entity": "this",
                                               "predicate": {"minecraft:nbt": "{Tags:[\"rpg.low\"]}"}}}],
        "minecraft:post_attack": [{"enchanted": "attacker", "affected": "victim", "effect": run("mark_low")}]},
        excl="#minecraft:exclusive_set/damage"),
    # ---- defence
    "evasion": ench("Evasion", 3, "#minecraft:enchantable/foot_armor", ["feet"], {"minecraft:damage_immunity": [{
        "effect": {}, "requirements": {"type": "minecraft:all_of", "terms": [chance(0.05), {
            "type": "minecraft:damage_source_properties", "predicate": {
                "source_entity": {}, "tags": [{"id": "#minecraft:bypasses_invulnerability", "expected": False}]}}]}}]}),
    "retaliation": ench("Retaliation", 3, "#minecraft:enchantable/chest_armor", ["chest"], {"minecraft:post_attack": [{
        "enchanted": "victim", "affected": "attacker", "requirements": DIRECT,
        "effect": {"type": "minecraft:all_of", "effects": [
            {"type": "minecraft:damage_entity", "damage_type": "minecraft:thorns", "min_damage": lvl(1), "max_damage": lvl(1.5)},
            run("fx_retaliate")]}}]}, excl="minecraft:thorns"),
    "ward": ench("Ward", 3, "#minecraft:enchantable/chest_armor", ["chest"], {}, weight=1),
    # ---- class-themed (read by functions, so the effect lists stay empty)
    "wellspring": ench("Wellspring", 3, "#minecraft:enchantable/head_armor", ["head"], {}, excl="rpg:clarity"),
    "clarity": ench("Clarity", 3, "#minecraft:enchantable/head_armor", ["head"], {}, weight=1, excl="rpg:wellspring"),
    "packleader": ench("Packleader", 3, "#minecraft:enchantable/leg_armor", ["legs"], {}),
    # ---- utility
    "forgefire": ench("Forgefire", 1, "#minecraft:pickaxes", ["mainhand"], {}, excl="minecraft:silk_touch"),
    "insight": ench("Insight", 3, "#rpg:enchantable/gathering", ["mainhand"], {}),
    "magnetism": ench("Magnetism", 2, "#minecraft:enchantable/leg_armor", ["legs"], {}),
    # ---- curse with an upside: hits harder, but every swing makes you hungry
    "bloodlust": ench("Curse of Bloodlust", 2, MELEE, ["mainhand"], {
        "minecraft:damage": [{"effect": {"type": "minecraft:add", "value": lvl(1.5)}}],
        "minecraft:post_attack": [{"enchanted": "attacker", "affected": "attacker", "effect": {
            "type": "minecraft:apply_mob_effect", "to_apply": "minecraft:hunger", "min_duration": 3, "max_duration": 3,
            "min_amplifier": 1, "max_amplifier": 1}}]}, weight=1),
}


def has(slot, e):
    return f'items entity @s {slot} *[minecraft:enchantments~[{{enchantments:"rpg:{e}"}}]]'


def level(path, e, score="#el"):
    return f'execute store result score {score} rpg.tmp run data get entity @s {path}.components."minecraft:enchantments"."rpg:{e}"'


def register(s, great):
    """Books in every RPG structure chest table and in every boss drop."""
    book = {"rolls": 1, "entries": [{"type": "minecraft:loot_table", "value": "rpg:items/rpg_book"}],
            "conditions": [{"condition": "minecraft:random_chance", "chance": BOOK_CHANCE}]}
    for pools in s.LOOT.values():
        pools.append(book)
    for pools in great.BOSS_LOOT.values():
        pools.append({"rolls": BOSS_BOOKS, "entries": [{"type": "minecraft:loot_table", "value": "rpg:items/rpg_book"}]})


def build(h):
    fn, js = h["fn"], h["js"]
    for e, data in ENCHANTS.items():
        js(f"data/rpg/enchantment/{e}.json", data)
    js("data/rpg/tags/item/enchantable/striking.json", {"values": [
        "#minecraft:enchantable/weapon", "minecraft:bow", "minecraft:crossbow", "minecraft:trident"]})
    js("data/rpg/tags/item/enchantable/gathering.json", {"values": [
        "#minecraft:enchantable/mining", "minecraft:fishing_rod"]})
    js("data/rpg/tags/enchantment/books.json", {"values": [f"rpg:{e}" for e in ENCHANTS]})
    js("data/minecraft/tags/enchantment/curse.json", {"replace": False, "values": ["rpg:bloodlust"]})
    js("data/rpg/loot_table/items/rpg_book.json", {"type": "minecraft:chest", "pools": [{"rolls": 1, "entries": [{
        "type": "minecraft:item", "name": "minecraft:book",
        "modifier": {"type": "minecraft:enchant_randomly", "options": "#rpg:books"}}]}]})

    fn("ench/load", ["scoreboard objectives add rpg.bleed dummy", "scoreboard objectives add rpg.ward dummy",
                     "scoreboard objectives add rpg.edt minecraft.custom:minecraft.damage_taken"])
    fn("ench/uninstall", [f"scoreboard objectives remove {o}" for o in ("rpg.bleed", "rpg.ward", "rpg.edt")])

    # ---- on hit
    fn("ench/fx_lifesteal", ["particle minecraft:heart ~ ~1.8 ~ 0.3 0.2 0.3 0 2"])
    fn("ench/fx_frost", ["particle minecraft:snowflake ~ ~1 ~ 0.3 0.5 0.3 0.02 10"])
    fn("ench/fx_retaliate", ["particle minecraft:crit ~ ~1 ~ 0.3 0.4 0.3 0.2 8"])
    for k in range(1, 4):  # bleed lasts level+1 half-second pulses, refreshed rather than stacked
        fn(f"ench/bleed_{k}", [f"execute unless score @s rpg.bleed matches {k + 1}.. run scoreboard players set @s rpg.bleed {k + 1}",
                               "particle minecraft:dust{color:[0.6,0.0,0.0],scale:1.2} ~ ~1 ~ 0.25 0.4 0.25 0 8"])
    fn("ench/bleed_tick", ["scoreboard players remove @s rpg.bleed 1",
                           "damage @s 1 minecraft:generic",
                           "particle minecraft:dust{color:[0.6,0.0,0.0],scale:1.0} ~ ~0.8 ~ 0.2 0.3 0.2 0 5"])
    fn("ench/chain", [  # as the victim: arc to up to three more monsters close by
        "tag @s add rpg.zap0",
        "particle minecraft:electric_spark ~ ~1 ~ 0.3 0.5 0.3 0.2 15",
        "playsound minecraft:entity.lightning_bolt.impact hostile @a[distance=..24] ~ ~ ~ 0.5 1.6",
        "execute as @e[type=#rpg:hostiles,tag=!rpg.zap0,tag=!rpg.ally,tag=!rpg.pbody,distance=..5,sort=nearest,limit=3] at @s run function rpg:ench/zap",
        "tag @s remove rpg.zap0",
    ])
    fn("ench/zap", ["damage @s 4 minecraft:magic", "particle minecraft:electric_spark ~ ~1 ~ 0.3 0.5 0.3 0.2 15"])
    fn("ench/mark_low", [  # as the victim, after the hit: tag it once it's at 30% health or less
        "execute store result score #hp rpg.tmp run data get entity @s Health 10",
        "execute store result score #m rpg.tmp run attribute @s minecraft:max_health get 3",
        "execute if score #hp rpg.tmp <= #m rpg.tmp run tag @s add rpg.low",
        "execute if score #hp rpg.tmp <= #m rpg.tmp run particle minecraft:damage_indicator ~ ~1.2 ~ 0.2 0.3 0.2 0.1 4",
    ])

    # ---- every half second (rpg:slow)
    fn("ench/slow", [
        "execute as @e[scores={rpg.bleed=1..}] at @s run function rpg:ench/bleed_tick",
        "execute as @a[gamemode=!spectator] if " + has("armor.chest", "ward") + " at @s run function rpg:ench/ward",
    ])
    fn("ench/ward", [  # a calm spell raises a shield of absorption; any damage taken restarts the count
        "execute if score @s rpg.edt matches 1.. run scoreboard players set @s rpg.ward 0",
        "scoreboard players set @s rpg.edt 0",
        "scoreboard players add @s rpg.ward 1",
        f"execute if score @s rpg.ward matches {WARD_CALM} run function rpg:ench/ward_up",
    ])
    fn("ench/ward_up", [
        level("equipment.chest", "ward"),
        "execute store result score #ab rpg.tmp run data get entity @s AbsorptionAmount",
        "scoreboard players operation #k rpg.tmp = #el rpg.tmp",
        "scoreboard players operation #k rpg.tmp *= #4 rpg.const",
        "execute if score #ab rpg.tmp >= #k rpg.tmp run return 0",  # a golden apple's bigger shield stays
        "scoreboard players remove #el rpg.tmp 1",
        "execute store result storage rpg:tmp ward.a int 1 run scoreboard players get #el rpg.tmp",
        "effect clear @s minecraft:absorption",
        "function rpg:ench/ward_give with storage rpg:tmp ward",
        "particle minecraft:enchant ~ ~1 ~ 0.4 0.6 0.4 0.5 30",
        "playsound minecraft:item.armor.equip_gold player @s ~ ~ ~ 0.8 1.4",
    ])
    fn("ench/ward_give", ["$effect give @s minecraft:absorption 120 $(a) true"])

    # ---- class-themed hooks
    fn("ench/regen", [  # in class/regen: +1 mana per pulse per level
        "execute unless " + has("armor.head", "wellspring") + " run return 0",
        level("equipment.head", "wellspring"),
        "scoreboard players operation #r rpg.tmp += #el rpg.tmp",
    ])
    fn("ench/cd", [  # in skill casts: -5% cooldown per level
        "execute unless " + has("armor.head", "clarity") + " run return 0",
        level("equipment.head", "clarity"),
        "scoreboard players operation #el rpg.tmp *= #5 rpg.const",
        "scoreboard players set #k rpg.tmp 100",
        "scoreboard players operation #k rpg.tmp -= #el rpg.tmp",
        "scoreboard players operation #c rpg.tmp *= #k rpg.tmp",
        "scoreboard players operation #c rpg.tmp /= #100 rpg.const",
    ])
    fn("ench/pet_dmg", [  # in pet/stats: +15% pet damage per level, read from the owner's leggings
        "scoreboard players set #pl rpg.tmp 0",
        "execute if entity @s[type=minecraft:player] run function rpg:ench/pet_lvl",
        "execute unless entity @s[type=minecraft:player] as @a if score @s rpg.id = #oid rpg.tmp run function rpg:ench/pet_lvl",
        "execute if score #pl rpg.tmp matches ..0 run return 0",
        "scoreboard players operation #pl rpg.tmp *= #15 rpg.const",
        "scoreboard players add #pl rpg.tmp 100",
        "scoreboard players operation #dm rpg.tmp *= #pl rpg.tmp",
        "scoreboard players operation #dm rpg.tmp /= #100 rpg.const",
    ])
    fn("ench/pet_lvl", ["execute if " + has("armor.legs", "packleader") + " run " + level("equipment.legs", "packleader", "#pl")])

    # ---- every tick, as each player, after gathering XP is counted and before it is added
    fn("ench/player_tick", [
        "execute if " + has("weapon.mainhand", "insight") + " run function rpg:ench/insight",
        "execute if " + has("weapon.mainhand", "forgefire") + " as @e[type=minecraft:item,tag=!rpg.seen,distance=..8] run function rpg:ench/smelt",
        "execute unless predicate rpg:sneaking if " + has("armor.legs", "magnetism") + " run function rpg:ench/magnet",
    ])
    fn("ench/insight", [  # +20% gathering XP per level, rounded
        level("SelectedItem", "insight"),
        "scoreboard players operation #el rpg.tmp *= #20 rpg.const",
        "scoreboard players add #el rpg.tmp 100",
        *[ln for s in GATHER for ln in (
            f"scoreboard players operation #g.{s} rpg.tmp *= #el rpg.tmp",
            f"scoreboard players add #g.{s} rpg.tmp 50",
            f"scoreboard players operation #g.{s} rpg.tmp /= #100 rpg.const")],
    ])
    fn("ench/smelt", [  # fresh block drops only (thrown items wait 40 ticks before pickup)
        "execute store result score #pd rpg.tmp run data get entity @s PickupDelay",
        "execute unless score #pd rpg.tmp matches 5..10 run return 0",
        *[f'execute if items entity @s contents minecraft:{a} run data modify entity @s Item.id set value "minecraft:{b}"'
          for a, b in SMELT.items()],
        *[f"execute if items entity @s contents minecraft:{b} run particle minecraft:flame ~ ~0.2 ~ 0.1 0.1 0.1 0.01 4"
          for b in SMELT.values()],
    ])
    fn("ench/magnet", [
        level("equipment.legs", "magnetism"),
        "execute if score #el rpg.tmp matches 1 as @e[type=minecraft:item,distance=1.5..5,nbt={PickupDelay:0s}] run tp @s ~ ~0.4 ~",
        "execute if score #el rpg.tmp matches 2.. as @e[type=minecraft:item,distance=1.5..8,nbt={PickupDelay:0s}] run tp @s ~ ~0.4 ~",
    ])
