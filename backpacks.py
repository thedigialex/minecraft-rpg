"""Backpacks. No component opens a chest screen from an item, so a pack swaps its contents with your top inventory rows.

Contents live in storage rpg:packs all[{uid}] keyed by a number written on the item the first time it's used, so they
survive death and travel with the item. Two chest minecarts that exist for a single tick carry items between the
player's slots and storage (player inventories can't be edited with /data).
"""
from classes import CASTABLE

# size, name, colour, model, upgrade material to reach the next tier, how many
TIERS = [(9, "Leather Pouch", "gold", "minecraft:bundle", "leather", 8),
         (18, "Backpack", "gold", "minecraft:brown_bundle", "iron_ingot", 6),
         (27, "Traveler's Pack", "light_purple", "minecraft:black_bundle", None, 0)]
MAT_NAMES = {"leather": "leather", "iron_ingot": "iron ingots"}
ROWS = {9: "your top inventory row", 18: "your top two inventory rows", 27: "your whole inventory (not the hotbar)"}
LOOT = {"camp": (1, 0.08), "market": (1, 0.1), "bandit_camp": (1, 0.1), "castle_treasury": (2, 0.12), "crypt_vault": (2, 0.1)}


def lore(i, stacks=None):
    size, _, _, _, mat, n = TIERS[i]
    g = lambda t, c="gray": {"text": t, "color": c, "italic": False}  # noqa: E731
    out = [g(f"{size} slots. Right-click to swap them with {ROWS[size]}.")]
    if mat:
        out.append(g(f"Upgrade: sneak + right-click with {n} {MAT_NAMES[mat]} in your off hand.", "dark_gray"))
    out.append(g("Empty." if stacks is None else stacks, "dark_aqua"))
    return out


def comps(i):
    size, name, color, model, _, _ = TIERS[i]
    return {"minecraft:item_model": model, "minecraft:item_name": {"text": name, "color": color},
            "minecraft:custom_data": {"rpg_bp": True, "rpg_bps": size}, "minecraft:max_stack_size": 1,
            "minecraft:lore": lore(i), **CASTABLE}


def register(s):
    for table, (tier, p) in LOOT.items():
        s.LOOT[table].append({"rolls": 1, "entries": [{"type": "minecraft:loot_table", "value": f"rpg:items/pack_{tier}"}],
                              "conditions": [{"condition": "minecraft:random_chance", "chance": p}]})


def build(h):
    fn, js, snbt = h["fn"], h["js"], h["snbt"]
    say = lambda text, color="gray": "tellraw @s " + snbt({"text": f"[RPG] {text}", "color": color})  # noqa: E731
    cart = "@e[type=minecraft:chest_minecart,tag=rpg.bp{},limit=1]"
    for i in range(len(TIERS)):
        js(f"data/rpg/loot_table/items/pack_{i}.json", {"type": "minecraft:command", "pools": [{"rolls": 1, "entries": [
            {"type": "minecraft:item", "name": "minecraft:paper",
             "modifier": {"type": "minecraft:set_components", "components": comps(i)}}]}]})
    js("data/rpg/recipe/leather_pouch.json", {
        "type": "minecraft:crafting_shaped", "category": "equipment", "pattern": ["SLS", "L L", "LLL"],
        "key": {"S": "minecraft:string", "L": "minecraft:leather"},
        "result": {"id": "minecraft:paper", "components": comps(0)}})
    js("data/rpg/advancement/pack/learn.json", {  # the pouch is common knowledge: learned when you first hold leather
        "criteria": {"leather": {"trigger": "minecraft:inventory_changed", "conditions": {"items": [{"items": "minecraft:leather"}]}}},
        "rewards": {"recipes": ["rpg:leather_pouch"]}})
    js("data/rpg/advancement/pack/use.json", {
        "criteria": {"use": {"trigger": "minecraft:using_item",
                             "conditions": {"item": {"predicates": {"minecraft:custom_data": "{rpg_bp:1b}"}}}}},
        "rewards": {"function": "rpg:pack/use"}})
    fn("admin/give_packs", [f"loot give @s loot rpg:items/pack_{i}" for i in range(len(TIERS))])
    fn("pack/uninstall", ["data remove storage rpg:packs all", "data remove storage rpg:packs next"])

    held = 'components."minecraft:custom_data"'
    fn("pack/use", [
        "advancement revoke @s only rpg:pack/use",
        "execute if score @s rpg.tuse matches 1.. run return run scoreboard players set @s rpg.tuse 3",  # once per right-click
        "scoreboard players set @s rpg.tuse 3",
        'data modify storage rpg:tmp bp set value {slot:"weapon.offhand",path:"equipment.offhand"}',
        'execute if items entity @s weapon.mainhand *[minecraft:custom_data~{rpg_bp:1b}] run data modify storage rpg:tmp bp set value {slot:"weapon.mainhand",path:"SelectedItem"}',
        "function rpg:pack/read with storage rpg:tmp bp",
        "execute if score #bu rpg.tmp matches ..0 run function rpg:pack/new_uid with storage rpg:tmp bp",
        "execute store result storage rpg:tmp bp.uid int 1 run scoreboard players get #bu rpg.tmp",
        "execute store result storage rpg:tmp bp.size int 1 run scoreboard players get #bs rpg.tmp",
        "function rpg:pack/ensure with storage rpg:tmp bp",
        "execute if predicate rpg:sneaking run return run function rpg:pack/sneak",
        "function rpg:pack/swap with storage rpg:tmp bp",
    ])
    fn("pack/read", [
        f"$execute store result score #bu rpg.tmp run data get entity @s $(path).{held}.rpg_bpu",
        f"$execute store result score #bs rpg.tmp run data get entity @s $(path).{held}.rpg_bps",
    ])
    fn("pack/new_uid", [
        "execute store result score #bu rpg.tmp run data get storage rpg:packs next",
        "scoreboard players add #bu rpg.tmp 1",
        "execute store result storage rpg:packs next int 1 run scoreboard players get #bu rpg.tmp",
        "execute store result storage rpg:tmp bp.uid int 1 run scoreboard players get #bu rpg.tmp",
        "function rpg:pack/stamp with storage rpg:tmp bp",
    ])
    fn("pack/stamp", ['$item modify entity @s $(slot) {type:"minecraft:set_custom_data",tag:{rpg_bpu:$(uid)}}'])
    fn("pack/ensure", ["$execute unless data storage rpg:packs all[{uid:$(uid)}] run data modify storage rpg:packs all append value {uid:$(uid),items:[]}"])

    fn("pack/swap", [  # $(uid) $(size) $(slot)
        "summon minecraft:chest_minecart ~ ~ ~ {Tags:[\"rpg.bpa\"],Invulnerable:1b,NoGravity:1b,Silent:1b}",
        "summon minecraft:chest_minecart ~ ~ ~ {Tags:[\"rpg.bpb\"],Invulnerable:1b,NoGravity:1b,Silent:1b}",
        f"$data modify entity {cart.format('a')} Items set from storage rpg:packs all[{{uid:$(uid)}}].items",
        "$function rpg:pack/swap_$(size)",
        "$data modify storage rpg:packs all[{uid:$(uid)}].items set value []",
        f"$data modify storage rpg:packs all[{{uid:$(uid)}}].items set from entity {cart.format('b')} Items",
        "execute as @e[type=minecraft:chest_minecart,tag=rpg.bpa] run function rpg:pack/cart_gone",
        "execute as @e[type=minecraft:chest_minecart,tag=rpg.bpb] run function rpg:pack/cart_gone",
        "$execute store result score #n rpg.tmp run data get storage rpg:packs all[{uid:$(uid)}].items",
        "execute store result storage rpg:tmp bp.n int 1 run scoreboard players get #n rpg.tmp",
        "function rpg:pack/relore with storage rpg:tmp bp",
        "playsound minecraft:item.bundle.insert player @s ~ ~ ~ 0.8 0.9",
    ])
    fn("pack/cart_gone", ["data modify entity @s Items set value []", "tp @s ~ -1000 ~", "kill @s"])
    for size in (9, 18, 27):
        fn(f"pack/swap_{size}", [ln for k in range(size) for ln in (
            f"item replace entity {cart.format('b')} container.{k} from entity @s inventory.{k}",
            f"item replace entity @s inventory.{k} from entity {cart.format('a')} container.{k}")])
    for i, (size, *_rest) in enumerate(TIERS):
        stacks = [{"text": "Holds ", "color": "dark_aqua", "italic": False},
                  {"text": "$(n)", "color": "white", "italic": False}, {"text": " stacks.", "color": "dark_aqua", "italic": False}]
        ln = lore(i, "")
        ln[-1] = stacks
        fn(f"pack/lore_{size}", ["$item modify entity @s $(slot) " + snbt(
            {"type": "minecraft:set_lore", "mode": "replace_all", "lore": ln})])
    fn("pack/relore", ["$function rpg:pack/lore_$(size) with storage rpg:tmp bp",
                       "$title @s actionbar " + snbt([{"text": "Pack swapped: ", "color": "gold"},
                                                       {"text": "$(n)", "color": "white"},
                                                       {"text": " stacks inside.", "color": "gray"}])])

    # sneak + right-click: upgrade when the material is in the off hand, otherwise say what's inside
    sn = ["execute store result score #n rpg.tmp run function rpg:pack/count with storage rpg:tmp bp"]
    for i, (size, name, _, _, mat, n) in enumerate(TIERS):
        if not mat:
            continue
        nxt = TIERS[i + 1]
        fn(f"pack/up_{size}", [
            f"item modify entity @s weapon.offhand {{type:\"minecraft:set_count\",count:-{n},add:true}}",
            f"item modify entity @s weapon.mainhand {{type:\"minecraft:set_custom_data\",tag:{{rpg_bps:{nxt[0]}}}}}",
            "item modify entity @s weapon.mainhand " + snbt({"type": "minecraft:set_components", "components": {
                "minecraft:item_model": nxt[3], "minecraft:item_name": {"text": nxt[1], "color": nxt[2]}}}),
            f"data modify storage rpg:tmp bp.size set value {nxt[0]}",
            "execute store result storage rpg:tmp bp.n int 1 run scoreboard players get #n rpg.tmp",
            f"function rpg:pack/lore_{nxt[0]} with storage rpg:tmp bp",
            "playsound minecraft:item.armor.equip_leather player @s ~ ~ ~ 1 0.9",
            "particle minecraft:happy_villager ~ ~1 ~ 0.4 0.5 0.4 0 12",
            say(f"Your {name} is now a {nxt[1]} with {nxt[0]} slots.", "green"),
        ])
        sn.append(f'execute if score #bs rpg.tmp matches {size} if data storage rpg:tmp bp{{slot:"weapon.mainhand"}} '
                  f"if function rpg:pack/has_{mat} run return run function rpg:pack/up_{size}")
        fn(f"pack/has_{mat}", [f"execute unless items entity @s weapon.offhand minecraft:{mat} run return 0",
                               "execute store result score #m rpg.tmp run data get entity @s equipment.offhand.count",
                               f"return run execute if score #m rpg.tmp matches {n}.."])
    sn.append("function rpg:pack/info")
    fn("pack/sneak", sn)
    fn("pack/count", ["$return run data get storage rpg:packs all[{uid:$(uid)}].items"])
    fn("pack/info", ["tellraw @s " + snbt([{"text": "[RPG] This pack holds ", "color": "gray"},
                                           {"score": {"name": "#n", "objective": "rpg.tmp"}, "color": "white"},
                                           {"text": " stacks in ", "color": "gray"},
                                           {"score": {"name": "#bs", "objective": "rpg.tmp"}, "color": "white"},
                                           {"text": " slots. Right-click to swap them with your top inventory rows.", "color": "gray"}])])
