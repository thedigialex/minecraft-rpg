"""Pets: tame a weakened mob with honey, then summon it from its Pet Charm to fight beside you.

A pet out in the world is two entities: an invisible tamed wolf (the "brain": vanilla follow / defend / attack AI,
health and damage) carrying the tamed mob as a passenger with NoAI and Invulnerable (the "body"). Both carry rpg.puid
(pet id), rpg.pser (summon serial) and rpg.oid (owner's rpg.id); class skills skip anything tagged rpg.ally.

Each pet's record lives in storage rpg:pets all[{uid}] (type, name, saved body NBT, level, xp, hp, base stats,
fainted/at, off = when dismissed, out = the serial currently summoned). The charm only holds the uid, so whoever
holds a charm can summon that pet; a newer summon makes any older copy vanish.
"""
from classes import CASTABLE

# spawn-egg mobs minus humans (zombies, skeletons, villagers, illagers, piglins, witches, vex), bosses, minions,
# creakings (tied to their heart) and tadpoles (they grow into a different mob)
PET_MOBS = [
    "allay", "armadillo", "axolotl", "bat", "bee", "blaze", "breeze", "camel", "camel_husk", "cat", "cave_spider",
    "chicken", "cod", "cow", "creeper", "dolphin", "donkey", "enderman", "endermite", "fox", "frog", "ghast",
    "glow_squid", "goat", "guardian", "happy_ghast", "hoglin", "horse", "iron_golem", "llama", "magma_cube",
    "mooshroom", "mule", "nautilus", "ocelot", "panda", "parrot", "phantom", "pig", "polar_bear", "pufferfish",
    "rabbit", "ravager", "salmon", "sheep", "shulker", "silverfish", "skeleton_horse", "slime", "sniffer",
    "snow_golem", "spider", "squid", "strider", "sulfur_cube", "trader_llama", "tropical_fish", "turtle", "wolf",
    "zoglin", "zombie_horse", "zombie_nautilus",
]
SHIELD = 1000            # absorption on a pet's brain (see pet/shield)
TAME_HP_PCT = 30         # must be at or below this % of max health
TAME_BASE = 30           # % chance, + TAME_PER_COMBAT per Combat level, + TAME_LOW_BONUS at 10% health or less
TAME_PER_COMBAT = 4
TAME_LOW_BONUS = 25
FAINT_TICKS = 3600       # 3 minutes to recover on its own
REST_TICKS = 1200        # dismissed for a minute = fully healed
HONEY_HEAL_PCT = 50
MAX_LEVEL = 20
XP_PER_LEVEL = 40        # xp for the next level = level x this
KILL_XP = 10
HP_PER_LEVEL = 5         # % of base
DMG_PER_LEVEL = 4
# saved body NBT minus anything that's per-entity, state, or set again on summon
STRIP = ["UUID", "Pos", "Motion", "Rotation", "Health", "attributes", "active_effects", "Fire", "Air", "FallDistance",
         "fall_distance", "HurtTime", "HurtByTimestamp", "DeathTime", "Brain", "Leash", "leash", "Tags", "Passengers",
         "OnGround", "PortalCooldown", "Invulnerable", "NoAI", "Silent", "PersistenceRequired", "DeathLootTable",
         "AbsorptionAmount", "FallFlying", "AngerTime", "AngryAt", "angry_at", "anger_end_time", "hive_pos",
         "flower_pos", "home_pos", "sleeping_pos", "Owner", "Sitting", "InLove", "LoveCause", "CanPickUpLoot"]


def build(h):
    fn, js, snbt = h["fn"], h["js"], h["snbt"]
    objs = ("rpg.puid", "rpg.pser", "rpg.plast", "rpg.pback")
    fn("pet/load", [f"scoreboard objectives add {o} dummy" for o in objs])
    fn("pet/uninstall", ["execute as @e[type=minecraft:wolf,tag=rpg.pbrain] run function rpg:pet/remove",
                         "execute as @e[tag=rpg.pbody] run function rpg:pet/remove_one",
                         *[f"scoreboard objectives remove {o}" for o in objs], "data remove storage rpg:pets all"])
    js("data/rpg/tags/entity_type/tameable.json", {"values": [f"minecraft:{m}" for m in PET_MOBS]})

    def adv(name, item, func):
        js(f"data/rpg/advancement/pet/{name}.json", {
            "criteria": {"use": {"trigger": "minecraft:using_item", "conditions": {"item": item}}},
            "rewards": {"function": f"rpg:pet/{func}"}})
    adv("honey", {"items": "minecraft:honey_bottle"}, "honey")
    adv("charm", {"predicates": {"minecraft:custom_data": "{rpg_charm:1b}"}}, "charm_use")
    adv("jelly", {"predicates": {"minecraft:custom_data": "{rpg_jelly:1b}"}}, "jelly_use")
    # You can't hurt your own pet. A brain can't be brought back once a hit has killed it, so no hit reaches its
    # health directly: a big absorption shield takes every hit, and each tick what the shield lost comes off its
    # health, unless the hit was its owner's (they get tagged rpg.pohit here).
    js("data/rpg/advancement/pet/hit_own.json", {
        "criteria": {"hit": {"trigger": "minecraft:player_hurt_entity", "conditions": {
            "entity": {"type": "minecraft:entity_properties", "entity": "this",
                       "predicate": {"minecraft:entity_type": "minecraft:wolf", "minecraft:nbt": "{Tags:[\"rpg.pbrain\"]}"}}}}},
        "rewards": {"function": "rpg:pet/hit_own"}})
    fn("pet/hit_own", [  # as the player, at them
        "advancement revoke @s only rpg:pet/hit_own",
        "scoreboard players operation #oid rpg.tmp = @s rpg.id",
        "execute as @e[type=minecraft:wolf,tag=rpg.pbrain,distance=..64] if score @s rpg.oid = #oid rpg.tmp run function rpg:pet/owner_hit",
    ])
    fn("pet/owner_hit", ["tag @s add rpg.pohit", "data merge entity @s {Motion:[0d,0d,0d],Fire:0s}"])
    fn("pet/shield", [  # as the brain, every tick
        "execute unless entity @s[tag=rpg.pshield] run return run function rpg:pet/shield_reset",
        "execute store result score #lost rpg.tmp run data get entity @s AbsorptionAmount 100",
        f"scoreboard players remove #lost rpg.tmp {SHIELD * 100}",
        "execute if score #lost rpg.tmp matches 0.. run return run tag @s remove rpg.pohit",
        "execute if entity @s[tag=rpg.pohit] run return run function rpg:pet/shield_reset",
        "execute store result score #h rpg.tmp run data get entity @s Health 100",
        "scoreboard players operation #h rpg.tmp += #lost rpg.tmp",
        "execute if score #h rpg.tmp matches ..0 run data modify entity @s Health set value 0f",
        "execute if score #h rpg.tmp matches 1.. store result entity @s Health float 0.01 run scoreboard players get #h rpg.tmp",
        "function rpg:pet/shield_reset",
    ])
    fn("pet/shield_reset", [
        "execute if entity @s[tag=rpg.pohit] run data modify entity @s Fire set value 0s",   # fire aspect lands after the hit
        "tag @s remove rpg.pohit", "tag @s add rpg.pshield",
        f"attribute @s minecraft:max_absorption base set {SHIELD}",
        f"data modify entity @s AbsorptionAmount set value {SHIELD}f",
    ])
    guard = lambda a: [f"advancement revoke @s only rpg:pet/{a}",  # noqa: E731  once per right-click
                       "execute if score @s rpg.tuse matches 1.. run return run scoreboard players set @s rpg.tuse 3",
                       "scoreboard players set @s rpg.tuse 3"]
    say = lambda text, color="gray": "tellraw @s " + snbt({"text": f"[RPG] {text}", "color": color})  # noqa: E731
    tamer = lambda text, color="gray": "tellraw @a[tag=rpg.tamer] " + snbt({"text": f"[RPG] {text}", "color": color})  # noqa: E731

    # ---------------- items
    jelly = {"minecraft:item_model": "minecraft:honey_bottle", "minecraft:item_name": {"text": "Royal Jelly", "color": "gold"},
             "minecraft:custom_data": {"rpg_jelly": True}, "minecraft:enchantment_glint_override": True,
             "minecraft:lore": [{"text": "Right-click: instantly revives and heals your last pet.", "color": "gray", "italic": False}],
             **CASTABLE}
    js("data/rpg/recipe/royal_jelly.json", {
        "type": "minecraft:crafting_shapeless", "category": "misc",
        "ingredients": ["minecraft:honey_bottle", "minecraft:honey_bottle", "minecraft:glistering_melon_slice"],
        "result": {"id": "minecraft:paper", "count": 1, "components": jelly}})
    js("data/rpg/loot_table/items/royal_jelly.json", {"type": "minecraft:command", "pools": [{"rolls": 1, "entries": [
        {"type": "minecraft:item", "name": "minecraft:paper", "modifier": {"type": "minecraft:set_components", "components": jelly}}]}]})
    h["recipes"].append("rpg:royal_jelly")
    fn("admin/give_pet_items", ["give @s minecraft:honey_bottle 8", "loot give @s loot rpg:items/royal_jelly",
                                "loot give @s loot rpg:items/royal_jelly"])
    lore = [{"text": "Right-click: summon or dismiss", "color": "gray", "italic": False},
            {"text": "Sneak + right-click: pet info", "color": "dark_gray", "italic": False},
            {"text": "Honey heals it. Royal Jelly revives it.", "color": "dark_gray", "italic": False}]
    cons = ",".join(f"{k}={snbt(v)}" for k, v in CASTABLE.items())
    fn("pet/give_charm", [  # as the player, with the record
        '$give @s minecraft:paper[minecraft:item_model="$(egg)",'
        'minecraft:item_name=[{text:"Pet: ",color:"gold"},{translate:"$(tkey)",fallback:"$(fb)",color:"gold"}],'
        'minecraft:custom_data={rpg_charm:1b,rpg_pet:$(uid)},minecraft:max_stack_size=1,'
        f'minecraft:enchantment_glint_override=true,minecraft:lore={snbt(lore)},{cons}]'])

    # ---------------- honey: tame a weakened mob, or heal your own pet (tap right-click while looking at it)
    fn("pet/honey", [
        *guard("honey"),
        "tag @s add rpg.tamer",
        "scoreboard players set #pr rpg.tmp 0",
        "execute anchored eyes positioned ^ ^ ^ run function rpg:pet/ray",
        "tag @s remove rpg.tamer",
    ])
    fn("pet/ray", [
        "scoreboard players add #pr rpg.tmp 1",
        "execute if score #pr rpg.tmp matches 11.. run return 0",
        "execute as @e[tag=rpg.pbody,distance=..1.6,sort=nearest,limit=1] run return run function rpg:pet/honey_pet",
        "execute as @e[tag=rpg.dwild,distance=..3,sort=nearest,limit=1] run return run function rpg:pet/try_tame",
        "execute as @e[type=#rpg:tameable,tag=!rpg.ally,tag=!rpg.pet,tag=!rpg.dino,distance=..1.6,sort=nearest,limit=1] run return run function rpg:pet/try_tame",
        "execute positioned ^ ^ ^0.5 run function rpg:pet/ray",
    ])
    fn("pet/use_honey", ["execute if entity @s[gamemode=creative] run return 0",
                         "clear @s minecraft:honey_bottle 1", "give @s minecraft:glass_bottle"])
    fn("pet/try_tame", [  # as the mob
        "execute if data entity @s Owner run return run " + tamer("That one already belongs to someone."),
        "execute if entity @s[tag=rpg.d_trex] run return run " + tamer("A T-Rex is far too wild to tame. Raise one from an egg instead.", "yellow"),
        "execute store result score #h rpg.tmp run data get entity @s Health 100",
        f"execute store result score #m rpg.tmp run attribute @s minecraft:max_health get {TAME_HP_PCT}",
        "execute if score #h rpg.tmp > #m rpg.tmp run return run "
        + tamer(f"It's too strong to tame. Weaken it below {TAME_HP_PCT}% health first, then offer honey.", "yellow"),
        "execute as @a[tag=rpg.tamer] run function rpg:pet/use_honey",
        f"scoreboard players set #c rpg.tmp {TAME_BASE}",
        "scoreboard players operation #k rpg.tmp = @a[tag=rpg.tamer,limit=1] rpg.combat.lvl",
        f"scoreboard players set #f rpg.tmp {TAME_PER_COMBAT}",
        "scoreboard players operation #k rpg.tmp *= #f rpg.tmp",
        "scoreboard players operation #c rpg.tmp += #k rpg.tmp",
        "execute store result score #m rpg.tmp run attribute @s minecraft:max_health get 10",
        f"execute if score #h rpg.tmp <= #m rpg.tmp run scoreboard players add #c rpg.tmp {TAME_LOW_BONUS}",
        "execute store result score #r rpg.tmp run random value 1..100",
        "execute if score #r rpg.tmp > #c rpg.tmp run return run function rpg:pet/tame_fail",
        "function rpg:pet/tame_ok",
    ])
    fn("pet/tame_fail", [
        "particle minecraft:angry_villager ~ ~1 ~ 0.4 0.4 0.4 0 6",
        "playsound minecraft:entity.generic.eat neutral @a[distance=..16] ~ ~ ~ 0.8 0.6",
        "tellraw @a[tag=rpg.tamer] " + snbt([{"text": "[RPG] It gulped the honey but isn't convinced yet ", "color": "yellow"},
                                             {"text": "(", "color": "gray"}, {"score": {"name": "#c", "objective": "rpg.tmp"}, "color": "gray"},
                                             {"text": "% chance). Try again.", "color": "gray"}]),
    ])
    fn("pet/tame_ok", [  # as the mob
        "scoreboard players add #pu rpg.const 1",
        "data modify storage rpg:tmp pt set value {lvl:1,xp:0,hp:0f,fainted:0b,at:0,off:0,out:0}",
        "execute store result storage rpg:tmp pt.uid int 1 run scoreboard players get #pu rpg.const",
        "data modify storage rpg:tmp pt.nbt set from entity @s",
        *[f"data remove storage rpg:tmp pt.nbt.{k}" for k in STRIP],
        "execute if entity @s[tag=rpg.dino] run function rpg:dino/record_of",
        "execute unless entity @s[tag=rpg.dino] run function rpg:pet/type_of",
        "execute store result score #b rpg.tmp run attribute @s minecraft:max_health base get 10",
        "execute if score #b rpg.tmp matches ..99 run scoreboard players set #b rpg.tmp 100",
        "execute if score #b rpg.tmp matches 801.. run scoreboard players set #b rpg.tmp 800",
        "execute store result storage rpg:tmp pt.bhp int 1 run scoreboard players get #b rpg.tmp",
        "scoreboard players set #b rpg.tmp 0",
        "execute store result score #b rpg.tmp run attribute @s minecraft:attack_damage base get 10",
        "execute if score #b rpg.tmp matches ..29 run scoreboard players set #b rpg.tmp 30",
        "execute if score #b rpg.tmp matches 151.. run scoreboard players set #b rpg.tmp 150",
        "execute store result storage rpg:tmp pt.bdmg int 1 run scoreboard players get #b rpg.tmp",
        "data modify storage rpg:pets all append from storage rpg:tmp pt",
        "execute as @a[tag=rpg.tamer,limit=1] run function rpg:pet/give_charm with storage rpg:tmp pt",
        "recipe give @a[tag=rpg.tamer] rpg:royal_jelly",
        "particle minecraft:heart ~ ~1 ~ 0.5 0.5 0.5 0 12",
        "playsound minecraft:entity.player.levelup neutral @a[distance=..16] ~ ~ ~ 0.8 1.6",
        "execute as @a[tag=rpg.tamer,limit=1] run function rpg:pet/tame_msg with storage rpg:tmp pt",
        "execute on passengers run function rpg:pet/remove_one",
        "function rpg:pet/remove_one",
    ])
    # entity data has no id, so name the type by testing each one
    fn("pet/type_of", [f'execute if entity @s[type=minecraft:{m}] run return run data modify storage rpg:tmp pt merge value '
                       f'{{type:"minecraft:{m}",name:"{m}",tkey:"entity.minecraft.{m}",fb:"",egg:"minecraft:{m}_spawn_egg",bscale:0.6}}'
                       for m in PET_MOBS])
    fn("pet/tame_msg", ["$tellraw @s " + snbt([
        {"text": "✦ Tamed! ", "color": "gold", "bold": True},
        {"text": "Your ", "color": "gray", "bold": False}, {"translate": "$(tkey)", "fallback": "$(fb)", "color": "white", "bold": False},
        {"text": " is bound to a Pet Charm: right-click it to summon. Royal Jelly (2 honey bottles + a glistering melon slice) "
                 "revives it if it faints.", "color": "gray", "bold": False}])])

    # ---------------- honey on your own pet
    fn("pet/honey_pet", [  # as the body
        "execute unless score @s rpg.oid = @a[tag=rpg.tamer,limit=1] rpg.id run return run " + tamer("That's someone else's pet."),
        "execute as @a[tag=rpg.tamer] run function rpg:pet/use_honey",
        f"execute on vehicle run function rpg:pet/heal {{pct:{HONEY_HEAL_PCT}}}",
        "particle minecraft:heart ~ ~1.2 ~ 0.4 0.4 0.4 0 6",
        "playsound minecraft:entity.generic.eat neutral @a[distance=..16] ~ ~ ~ 0.8 1.2",
    ])
    fn("pet/heal", [  # as the brain: +$(pct)% of max health
        "execute store result score #m rpg.tmp run attribute @s minecraft:max_health get 10",
        "execute store result score #hp rpg.tmp run data get entity @s Health 10",
        "$scoreboard players set #f rpg.tmp $(pct)",
        "scoreboard players operation #f rpg.tmp *= #m rpg.tmp",
        "scoreboard players operation #f rpg.tmp /= #100 rpg.const",
        "scoreboard players operation #hp rpg.tmp += #f rpg.tmp",
        "scoreboard players operation #hp rpg.tmp < #m rpg.tmp",
        "execute store result entity @s Health float 0.1 run scoreboard players get #hp rpg.tmp",
    ])

    # ---------------- charm: summon / dismiss / info
    item = 'components."minecraft:custom_data".rpg_pet'
    fn("pet/charm_use", [
        *guard("charm"),
        f"execute if items entity @s weapon.mainhand *[minecraft:custom_data~{{rpg_charm:1b}}] store result score #pu rpg.tmp run data get entity @s SelectedItem.{item}",
        f"execute unless items entity @s weapon.mainhand *[minecraft:custom_data~{{rpg_charm:1b}}] store result score #pu rpg.tmp run data get entity @s equipment.offhand.{item}",
        "execute store result storage rpg:tmp pq.uid int 1 run scoreboard players get #pu rpg.tmp",
        "function rpg:pet/charm with storage rpg:tmp pq",
    ])
    fn("pet/charm", [  # $(uid), #pu = uid
        "$execute unless data storage rpg:pets all[{uid:$(uid)}] run return run " + say("This charm's bond has faded.", "red"),
        "$data modify storage rpg:tmp pr set from storage rpg:pets all[{uid:$(uid)}]",
        "execute unless data storage rpg:tmp pr.tkey run function rpg:pet/fix_record with storage rpg:tmp pr",
        "execute if predicate rpg:sneaking run return run function rpg:pet/info",
        "execute if score @s rpg.puid = #pu rpg.tmp run return run function rpg:pet/dismiss",
        "function rpg:pet/summon",
    ])
    fn("pet/resummon", [  # $(uid): after waystone travel
        "$execute unless data storage rpg:pets all[{uid:$(uid)}] run return 0",
        "$data modify storage rpg:tmp pr set from storage rpg:pets all[{uid:$(uid)}]",
        "execute unless data storage rpg:tmp pr.tkey run function rpg:pet/fix_record with storage rpg:tmp pr",
        "$scoreboard players set #pu rpg.tmp $(uid)",
        "function rpg:pet/summon",
    ])
    fn("pet/summon", [  # as the player; storage rpg:tmp pr = the record, #pu = its uid
        "execute store result score #now rpg.tmp run time query gametime",
        "execute if data storage rpg:tmp pr{fainted:1b} store result score #at rpg.tmp run data get storage rpg:tmp pr.at",
        "execute if data storage rpg:tmp pr{fainted:1b} if score #now rpg.tmp < #at rpg.tmp run return run function rpg:pet/still_fainted",
        "execute if data storage rpg:tmp pr{fainted:1b} run function rpg:pet/recover with storage rpg:tmp pr",
        "execute if score @s rpg.puid matches 1.. run function rpg:pet/stow_mine",
        "function rpg:pet/stats",
        "execute if data storage rpg:tmp pr.stage run function rpg:nurse/prep with storage rpg:tmp pr",
        # health: saved hp, plus resting time since it was dismissed
        "execute store result score #hp rpg.tmp run data get storage rpg:tmp pr.hp 10",
        "execute if score #hp rpg.tmp matches ..0 run scoreboard players operation #hp rpg.tmp = #mh rpg.tmp",
        "execute store result score #off rpg.tmp run data get storage rpg:tmp pr.off",
        "scoreboard players operation #el rpg.tmp = #now rpg.tmp",
        "scoreboard players operation #el rpg.tmp -= #off rpg.tmp",
        f"execute if score #el rpg.tmp matches {REST_TICKS}.. run scoreboard players operation #hp rpg.tmp = #mh rpg.tmp",
        f"execute if score #el rpg.tmp matches 1..{REST_TICKS - 1} run function rpg:pet/rest_heal",
        "scoreboard players operation #hp rpg.tmp < #mh rpg.tmp",
        "execute store result storage rpg:tmp pr.hpf float 0.1 run scoreboard players get #hp rpg.tmp",
        "scoreboard players operation #d rpg.tmp = #hp rpg.tmp",
        "function rpg:pet/whole",
        "execute store result storage rpg:tmp pr.hpi int 1 run scoreboard players get #d rpg.tmp",
        "scoreboard players add #pser rpg.const 1",
        "scoreboard players operation @s rpg.pser = #pser rpg.const",
        "scoreboard players operation @s rpg.puid = #pu rpg.tmp",
        "scoreboard players operation @s rpg.plast = #pu rpg.tmp",
        "execute store result storage rpg:tmp pr.out int 1 run scoreboard players get #pser rpg.const",
        "function rpg:pet/set_out with storage rpg:tmp pr",
        'data modify storage rpg:tmp pr.nbt.Tags set value ["rpg.pbody","rpg.ally","rpg.pnew"]',
        'data modify storage rpg:tmp pr.nbt merge value {NoAI:1b,Invulnerable:1b,Silent:1b,PersistenceRequired:1b,DeathLootTable:"minecraft:empty"}',
        "execute rotated ~ 0 positioned ^ ^ ^1.5 run function rpg:pet/spawn with storage rpg:tmp pr",
        "execute unless data storage rpg:tmp pr.lctx run data modify storage rpg:tmp pr.lctx set value \"pet\"",
        "execute if data storage rpg:tmp pr.dino at @n[type=minecraft:wolf,tag=rpg.pnew] run function rpg:dino/pet_legs with storage rpg:tmp pr",
        "execute if data storage rpg:tmp pr.stage as @n[type=minecraft:wolf,tag=rpg.pnew] at @s run function rpg:nurse/baby_setup with storage rpg:tmp pr",
        "scoreboard players operation @e[tag=rpg.pnew] rpg.puid = #pu rpg.tmp",
        "scoreboard players operation @e[tag=rpg.pnew] rpg.pser = #pser rpg.const",
        "scoreboard players operation @e[tag=rpg.pnew] rpg.oid = @s rpg.id",
        "data modify entity @n[type=minecraft:wolf,tag=rpg.pnew] Owner set from entity @s UUID",
        "execute as @n[type=minecraft:wolf,tag=rpg.pnew] run function rpg:pet/apply_stats with storage rpg:tmp pr",  # taming resets them
        "execute if data storage rpg:tmp pr.stage as @n[type=minecraft:wolf,tag=rpg.pnew] run attribute @s minecraft:attack_damage base set 0",
        "ride @n[tag=rpg.pbody,tag=rpg.pnew] mount @n[type=minecraft:wolf,tag=rpg.pnew]",
        "execute as @e[tag=rpg.dleg,tag=rpg.pnew] run ride @s mount @n[type=minecraft:wolf,tag=rpg.pnew]",
        "execute at @n[type=minecraft:wolf,tag=rpg.pnew] run particle minecraft:poof ~ ~0.6 ~ 0.4 0.4 0.4 0.02 15",
        "playsound minecraft:block.amethyst_block.chime neutral @a[distance=..16] ~ ~ ~ 1 1.4",
        "tag @e[tag=rpg.pnew] remove rpg.pnew",
        "function rpg:pet/summon_msg with storage rpg:tmp pr",
    ])
    fn("pet/fix_record", ['$data modify storage rpg:tmp pr merge value {tkey:"entity.minecraft.$(name)",fb:"",egg:"minecraft:$(name)_spawn_egg",bscale:0.6}',
                            "$data modify storage rpg:pets all[{uid:$(uid)}] merge from storage rpg:tmp pr"])
    fn("pet/rest_heal", ["scoreboard players operation #f rpg.tmp = #mh rpg.tmp",
                         "scoreboard players operation #f rpg.tmp *= #el rpg.tmp",
                         f"scoreboard players set #k rpg.tmp {REST_TICKS}",
                         "scoreboard players operation #f rpg.tmp /= #k rpg.tmp",
                         "scoreboard players operation #hp rpg.tmp += #f rpg.tmp"])
    fn("pet/set_out", ["$data modify storage rpg:pets all[{uid:$(uid)}].out set value $(out)"])
    fn("pet/spawn", [
        '$summon minecraft:wolf ~ ~ ~ {Tags:["rpg.pbrain","rpg.ally","rpg.pnew"],Silent:1b,PersistenceRequired:1b,'
        'DeathLootTable:"minecraft:empty",CustomName:{translate:"$(tkey)",fallback:"$(fb)"},'
        'active_effects:[{id:"minecraft:invisibility",duration:-1,amplifier:0b,show_particles:0b,show_icon:0b}],'
        'attributes:[{id:"minecraft:max_health",base:$(mhpf)},{id:"minecraft:attack_damage",base:$(dmgf)},'
        '{id:"minecraft:scale",base:$(bscale)},{id:"minecraft:movement_speed",base:0.35}],Health:$(hpf)f}',
        "$summon $(type) ~ ~ ~ $(nbt)",
    ])
    fn("pet/stats", [  # storage rpg:tmp pr -> #mh / #dm (tenths) and pr.mhpf / pr.dmgf
        "execute store result score #lv rpg.tmp run data get storage rpg:tmp pr.lvl",
        "scoreboard players remove #lv rpg.tmp 1",
        "scoreboard players operation #f rpg.tmp = #lv rpg.tmp",
        f"scoreboard players set #k rpg.tmp {HP_PER_LEVEL}",
        "scoreboard players operation #f rpg.tmp *= #k rpg.tmp",
        "scoreboard players add #f rpg.tmp 100",
        "execute store result score #mh rpg.tmp run data get storage rpg:tmp pr.bhp",
        "scoreboard players operation #mh rpg.tmp *= #f rpg.tmp",
        "scoreboard players operation #mh rpg.tmp /= #100 rpg.const",
        "scoreboard players operation #f rpg.tmp = #lv rpg.tmp",
        f"scoreboard players set #k rpg.tmp {DMG_PER_LEVEL}",
        "scoreboard players operation #f rpg.tmp *= #k rpg.tmp",
        "scoreboard players add #f rpg.tmp 100",
        "execute store result score #dm rpg.tmp run data get storage rpg:tmp pr.bdmg",
        "scoreboard players operation #dm rpg.tmp *= #f rpg.tmp",
        "scoreboard players operation #dm rpg.tmp /= #100 rpg.const",
        "function rpg:ench/pet_dmg",
        "execute store result storage rpg:tmp pr.mhpf float 0.1 run scoreboard players get #mh rpg.tmp",
        "execute store result storage rpg:tmp pr.dmgf float 0.1 run scoreboard players get #dm rpg.tmp",
        "scoreboard players operation #d rpg.tmp = #mh rpg.tmp",
        "function rpg:pet/whole",
        "execute store result storage rpg:tmp pr.mhpi int 1 run scoreboard players get #d rpg.tmp",
    ])
    # tenths -> whole health shown to players, rounded up so a pet still standing never reads 0
    fn("pet/whole", ["scoreboard players add #d rpg.tmp 9", "scoreboard players set #k rpg.tmp 10",
                     "scoreboard players operation #d rpg.tmp /= #k rpg.tmp"])
    fn("pet/summon_msg", ["$title @s actionbar " + snbt([
        {"translate": "$(tkey)", "fallback": "$(fb)", "color": "gold"}, {"text": "  Lv $(lvl)", "color": "yellow"},
        {"text": "  ♥ ", "color": "red"}, {"text": "$(hpi) / $(mhpi)", "color": "white"}])])
    fn("pet/still_fainted", [
        "scoreboard players operation #at rpg.tmp -= #now rpg.tmp",
        "scoreboard players operation #at rpg.tmp /= #20 rpg.const",
        "scoreboard players add #at rpg.tmp 1",
        "tellraw @s " + snbt([{"text": "[RPG] Your pet is still recovering: ", "color": "yellow"},
                              {"score": {"name": "#at", "objective": "rpg.tmp"}, "color": "white"},
                              {"text": "s left, or revive it now with Royal Jelly.", "color": "yellow"}]),
    ])
    fn("pet/recover", ["$data modify storage rpg:pets all[{uid:$(uid)}].fainted set value 0b",
                       "$data modify storage rpg:pets all[{uid:$(uid)}].hp set value 0f",
                       "data modify storage rpg:tmp pr.fainted set value 0b", "data modify storage rpg:tmp pr.hp set value 0f"])
    fn("pet/info", ["execute if data storage rpg:tmp pr.stage run return run function rpg:nurse/info",
                    "function rpg:pet/stats", "execute store result score #need rpg.tmp run data get storage rpg:tmp pr.lvl",
                    f"scoreboard players set #k rpg.tmp {XP_PER_LEVEL}", "scoreboard players operation #need rpg.tmp *= #k rpg.tmp",
                    "execute store result storage rpg:tmp pr.need int 1 run scoreboard players get #need rpg.tmp",
                    "function rpg:pet/info_show with storage rpg:tmp pr"])
    fn("pet/info_show", ["$tellraw @s " + snbt([
        {"text": "✦ ", "color": "gold"}, {"translate": "$(tkey)", "fallback": "$(fb)", "color": "gold", "bold": True},
        {"text": "  Level $(lvl)  ·  XP $(xp)/$(need)\n", "color": "yellow", "bold": False},
        {"text": "   Max health $(mhpi)  ·  Damage $(dmgf)", "color": "gray", "bold": False}]),
        "execute if data storage rpg:tmp pr{fainted:1b} run tellraw @s " + snbt({"text": "   Fainted: resting until it recovers.", "color": "red"})])

    # dismissing: save health and when it went to rest, then remove both entities
    fn("pet/dismiss", ["function rpg:pet/stow_mine",
                       "title @s actionbar " + snbt({"text": "Your pet returned to its charm", "color": "gray"})])
    fn("pet/stow_mine", [
        "execute store result score #now rpg.tmp run time query gametime",
        "scoreboard players operation #ps rpg.tmp = @s rpg.pser",
        "execute as @e[type=minecraft:wolf,tag=rpg.pbrain] if score @s rpg.pser = #ps rpg.tmp at @s run function rpg:pet/stow",
        "scoreboard players reset @s rpg.puid",
    ])
    fn("pet/stow", [  # as the brain
        "execute store result storage rpg:tmp ps.uid int 1 run scoreboard players get @s rpg.puid",
        "execute store result storage rpg:tmp ps.now int 1 run scoreboard players get #now rpg.tmp",
        "function rpg:pet/save_stow with storage rpg:tmp ps",
        "particle minecraft:poof ~ ~0.6 ~ 0.4 0.4 0.4 0.02 15",
        "function rpg:pet/remove",
    ])
    fn("pet/save_stow", ["$data modify storage rpg:pets all[{uid:$(uid)}].hp set from entity @s Health",
                         "$data modify storage rpg:pets all[{uid:$(uid)}].off set value $(now)",
                         "$data modify storage rpg:pets all[{uid:$(uid)}].out set value 0"])
    fn("pet/remove", [  # as the brain: passenger and self, with no death message or drops
        "execute if entity @s[tag=rpg.pbaby] run function rpg:nurse/unfeed",
        "execute on passengers run function rpg:pet/remove_one",
        "data modify entity @s Owner set value [I;0,0,0,1]",
        "function rpg:pet/remove_one",
    ])
    fn("pet/remove_one", ["tp @s ~ -400 ~", "kill @s"])

    # ---------------- every tick / every 10 ticks
    fn("pet/brain_tick", ["function rpg:pet/shield",
                          "execute rotated ~ 0 on passengers run rotate @s facing ^ ^ ^8",
                          "execute if entity @s[tag=rpg.dino] run function rpg:dino/pet_gait",
                          "execute if entity @s[tag=rpg.pbaby] run function rpg:nurse/follow"])
    fn("pet/slow", [
        "execute as @e[tag=rpg.pbody] at @s run function rpg:pet/body_slow",
        "execute as @e[type=minecraft:wolf,tag=rpg.pbrain] at @s run function rpg:pet/brain_slow",
    ])
    fn("pet/brain_slow", [
        "scoreboard players operation #oid rpg.tmp = @s rpg.oid",
        "scoreboard players operation #ps rpg.tmp = @s rpg.pser",
        "scoreboard players set #ok rpg.tmp 0",
        "execute as @a[distance=..64] if score @s rpg.id = #oid rpg.tmp if score @s rpg.pser = #ps rpg.tmp run scoreboard players set #ok rpg.tmp 1",
        "execute store result storage rpg:tmp ps.uid int 1 run scoreboard players get @s rpg.puid",
        "function rpg:pet/check_out with storage rpg:tmp ps",
        "execute unless score #ok rpg.tmp matches 1 run return run function rpg:pet/vanish",
        "execute unless data entity @s {DeathTime:0s} run return 0",
        "function rpg:pet/save_hp with storage rpg:tmp ps",
    ])
    fn("pet/check_out", ["$execute store result score #o rpg.tmp run data get storage rpg:pets all[{uid:$(uid)}].out",
                         "execute unless score #o rpg.tmp = #ps rpg.tmp run scoreboard players set #ok rpg.tmp 0"])
    fn("pet/vanish", [  # owner gone, or a newer summon of this pet exists: keep the record as it is
        "function rpg:pet/remove"])
    fn("pet/save_hp", ["$data modify storage rpg:pets all[{uid:$(uid)}].hp set from entity @s Health"])
    # kills by a tamed wolf are credited to its owner, so the owner's kill count covers both of you
    fn("pet/owner_kill", [
        "scoreboard players operation #kx rpg.tmp = @s rpg.kills",
        f"scoreboard players set #k rpg.tmp {KILL_XP}",
        "scoreboard players operation #kx rpg.tmp *= #k rpg.tmp",
        "scoreboard players operation #oid rpg.tmp = @s rpg.id",
        "scoreboard players operation #ps rpg.tmp = @s rpg.pser",
        "execute as @e[type=minecraft:wolf,tag=rpg.pbrain,tag=!rpg.pbaby,distance=..64] if score @s rpg.pser = #ps rpg.tmp run function rpg:pet/gain_here",
    ])
    fn("pet/gain_here", ["execute store result storage rpg:tmp ps.uid int 1 run scoreboard players get @s rpg.puid",
                         "function rpg:pet/gain with storage rpg:tmp ps"])
    fn("pet/gain", [  # as the brain, $(uid)
        "$data modify storage rpg:tmp pr set from storage rpg:pets all[{uid:$(uid)}]",
        "execute store result score #xp rpg.tmp run data get storage rpg:tmp pr.xp",
        "execute store result score #lv rpg.tmp run data get storage rpg:tmp pr.lvl",
        "scoreboard players operation #xp rpg.tmp += #kx rpg.tmp",
        f"execute if score #lv rpg.tmp matches {MAX_LEVEL}.. run scoreboard players set #xp rpg.tmp 0",
        "scoreboard players operation #need rpg.tmp = #lv rpg.tmp",
        f"scoreboard players set #k rpg.tmp {XP_PER_LEVEL}",
        "scoreboard players operation #need rpg.tmp *= #k rpg.tmp",
        "scoreboard players set #up rpg.tmp 0",
        f"execute if score #lv rpg.tmp matches ..{MAX_LEVEL - 1} if score #xp rpg.tmp >= #need rpg.tmp run scoreboard players set #up rpg.tmp 1",
        "execute if score #up rpg.tmp matches 1 run scoreboard players operation #xp rpg.tmp -= #need rpg.tmp",
        "execute if score #up rpg.tmp matches 1 run scoreboard players add #lv rpg.tmp 1",
        "execute store result storage rpg:tmp pr.xp int 1 run scoreboard players get #xp rpg.tmp",
        "execute store result storage rpg:tmp pr.lvl int 1 run scoreboard players get #lv rpg.tmp",
        "$data modify storage rpg:pets all[{uid:$(uid)}].xp set from storage rpg:tmp pr.xp",
        "$data modify storage rpg:pets all[{uid:$(uid)}].lvl set from storage rpg:tmp pr.lvl",
        "execute if score #up rpg.tmp matches 1 run function rpg:pet/levelup",
    ])
    fn("pet/levelup", [  # as the brain
        "function rpg:pet/stats",
        "function rpg:pet/apply with storage rpg:tmp pr",
        "execute on passengers at @s run function rpg:fx/text {text:\"Lv up!\",color:\"gold\",y:1.6}",
        "execute as @a if score @s rpg.id = #oid rpg.tmp run function rpg:pet/levelup_msg with storage rpg:tmp pr",
    ])
    fn("pet/apply_stats", ["$attribute @s minecraft:max_health base set $(mhpf)", "$attribute @s minecraft:attack_damage base set $(dmgf)",
                           "$data modify entity @s Health set value $(hpf)f"])
    fn("pet/apply", ["$attribute @s minecraft:max_health base set $(mhpf)", "$attribute @s minecraft:attack_damage base set $(dmgf)",
                     "$data modify entity @s Health set value $(mhpf)f"])
    fn("pet/levelup_msg", ["$tellraw @s " + snbt([
        {"text": "✦ Your ", "color": "gold"}, {"translate": "$(tkey)", "fallback": "$(fb)", "color": "gold"},
        {"text": " reached level $(lvl)! ", "color": "gold"},
        {"text": "Max health $(mhpi), damage $(dmgf).", "color": "gray"}]),
        "playsound minecraft:entity.player.levelup neutral @s ~ ~ ~ 0.6 1.8"])

    fn("pet/body_slow", [  # as the body: still riding a live brain?
        "scoreboard players set #r rpg.tmp 0",
        "execute store success score #r rpg.tmp on vehicle if entity @s[tag=rpg.pbrain] if data entity @s {DeathTime:0s} unless data entity @s {Health:0.0f}",
        "execute if score #r rpg.tmp matches 1 run return 0",
        "scoreboard players operation #ps rpg.tmp = @s rpg.pser",
        "execute as @e[type=minecraft:wolf,tag=rpg.pbrain,distance=..12] if score @s rpg.pser = #ps rpg.tmp if data entity @s {DeathTime:0s} unless data entity @s {Health:0.0f} run tag @s add rpg.pmount",
        "execute if entity @e[type=minecraft:wolf,tag=rpg.pmount] run return run function rpg:pet/remount",
        "function rpg:pet/faint",
    ])
    fn("pet/remount", ["ride @s mount @n[type=minecraft:wolf,tag=rpg.pmount]", "tag @e[type=minecraft:wolf,tag=rpg.pmount] remove rpg.pmount"])
    fn("pet/faint", [  # as the body whose brain died
        "scoreboard players operation #oid rpg.tmp = @s rpg.oid",
        "execute store result score #at rpg.tmp run time query gametime",
        f"scoreboard players add #at rpg.tmp {FAINT_TICKS}",
        "execute store result storage rpg:tmp ps.uid int 1 run scoreboard players get @s rpg.puid",
        "execute store result storage rpg:tmp ps.at int 1 run scoreboard players get #at rpg.tmp",
        "function rpg:pet/save_faint with storage rpg:tmp ps",
        "particle minecraft:soul ~ ~0.8 ~ 0.3 0.4 0.3 0.02 12",
        "execute as @a if score @s rpg.id = #oid rpg.tmp if score @s rpg.pser = #ps rpg.tmp run function rpg:pet/faint_msg",
        "function rpg:pet/remove_one",
    ])
    fn("pet/save_faint", ["$data modify storage rpg:pets all[{uid:$(uid)}].fainted set value 1b",
                          "$data modify storage rpg:pets all[{uid:$(uid)}].at set value $(at)",
                          "$data modify storage rpg:pets all[{uid:$(uid)}].hp set value 0f",
                          "$data modify storage rpg:pets all[{uid:$(uid)}].out set value 0"])
    fn("pet/faint_msg", [
        "scoreboard players reset @s rpg.puid",
        "playsound minecraft:entity.wolf.whine neutral @s ~ ~ ~ 1 1",
        "tellraw @s " + snbt([{"text": "✦ Your pet fainted! ", "color": "red", "bold": True},
                              {"text": f"It will recover in {FAINT_TICKS // 1200} minutes, or revive it now with Royal Jelly.",
                               "color": "gray", "bold": False}]),
    ])
    fn("pet/player_check", [  # every 10 ticks while you have a pet out
        "scoreboard players operation #ps rpg.tmp = @s rpg.pser",
        "scoreboard players set #ok rpg.tmp 0",
        "execute as @e[type=minecraft:wolf,tag=rpg.pbrain,distance=..64] if score @s rpg.pser = #ps rpg.tmp run scoreboard players set #ok rpg.tmp 1",
        "execute if score #ok rpg.tmp matches 1 run return 0",
        "scoreboard players reset @s rpg.puid",
        "title @s actionbar " + snbt({"text": "Your pet returned to its charm", "color": "gray"}),
    ])

    # ---------------- Royal Jelly: revive and heal your last pet
    fn("pet/jelly_use", [
        *guard("jelly"),
        "execute unless score @s rpg.plast matches 1.. run return run " + say("You haven't summoned a pet yet.", "yellow"),
        "execute if score @s rpg.puid = @s rpg.plast run return run function rpg:pet/jelly_out",
        "execute store result storage rpg:tmp pq.uid int 1 run scoreboard players get @s rpg.plast",
        "function rpg:pet/jelly_rest with storage rpg:tmp pq",
    ])
    fn("pet/jelly_out", [
        "scoreboard players operation #ps rpg.tmp = @s rpg.pser",
        "execute as @e[type=minecraft:wolf,tag=rpg.pbrain,distance=..64] if score @s rpg.pser = #ps rpg.tmp at @s run function rpg:pet/heal {pct:100}",
        "function rpg:pet/jelly_eat",
    ])
    fn("pet/jelly_rest", [
        "$execute unless data storage rpg:pets all[{uid:$(uid)}] run return 0",
        "$execute unless data storage rpg:pets all[{uid:$(uid),fainted:1b}] run return run " + say("Your pet is resting and doesn't need reviving.", "gray"),
        "$data modify storage rpg:pets all[{uid:$(uid)}].fainted set value 0b",
        "$data modify storage rpg:pets all[{uid:$(uid)}].hp set value 0f",
        "function rpg:pet/jelly_eat",
        "tellraw @s " + snbt({"text": "✦ Your pet is revived! Summon it from its charm.", "color": "gold"}),
    ])
    fn("pet/jelly_eat", ["execute unless entity @s[gamemode=creative] run clear @s *[minecraft:custom_data~{rpg_jelly:1b}] 1",
                         "particle minecraft:heart ~ ~1.5 ~ 0.4 0.3 0.4 0 6",
                         "playsound minecraft:block.honey_block.place player @a[distance=..16] ~ ~ ~ 1 1.2"])

    # waystone travel: pets come along
    fn("pet/travel_out", ["execute unless score @s rpg.puid matches 1.. run return 0",
                          "function rpg:pet/stow_mine", "scoreboard players set @s rpg.pback 1"])
    fn("pet/travel_in", ["scoreboard players reset @s rpg.pback",
                         "execute store result storage rpg:tmp pq.uid int 1 run scoreboard players get @s rpg.plast",
                         "execute at @s run function rpg:pet/resummon with storage rpg:tmp pq"])
