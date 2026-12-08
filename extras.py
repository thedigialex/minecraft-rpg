"""Small vanilla-style extras: dig sites with lore pages, food buffs, and returning as a soul after death.

Dig sites: structures.dig_sites() swaps a few floor blocks in great structures and ancient ruins for suspicious sand
or gravel; brushing them rolls rpg:archaeology/<structure> (that place's torn lore page, sherds, small treasure).
Food buffs: eating certain cooked foods gives a vanilla effect (stats rpg.fd_<food>, checked every half second).
Soul return: after respawning, a chat button within SOUL_WINDOW ticks puts you back near where you died, at a safe
spot found by spreadplayers, protected for a short while so you can grab your things or get away.
"""

LORE_PAGES = {  # structure -> (title, lines)
    "castle_keep": ("The Hollow King", ["He swore the crown would never leave his head.",
                                        "Death did not take it from him; it took the rest.",
                                        "His guards still keep their watch, hollow as he."]),
    "crypt": ("Morvath", ["Morvath meant to outlive every one of his students.",
                          "He bound his heart in a jar of glass and bone.",
                          "Break the jar, and the lich will follow."]),
    "arcane_academy": ("Archmagus Seren", ["The archive below was sealed for a reason.",
                                           "Seren read every book in it anyway.",
                                           "Now the library reads her."]),
    "bandit_fortress": ("Warlord Krell", ["Krell paid his men in stolen gold and promises.",
                                          "The horn on his belt still calls them.",
                                          "No friend has ever answered it."]),
    "sun_temple": ("Sehkara", ["The Sun Queen asked the desert for eternity.",
                               "It gave her sand, and a storm to wear.",
                               "Her scarabs still keep the vault."]),
    "jungle_ziggurat": ("The Vine Warden", ["It was built to guard the serpent hall,",
                                            "and slowly grew into its walls.",
                                            "The vines still listen for footsteps."]),
    "frost_hall": ("Jarnvald", ["Jarnvald's feast never ended; the hall froze around it.",
                                "His mace still hangs at his side.",
                                "The hearth burns blue for him alone."]),
    "ancient_ruins": ("An Older Kingdom", ["Before the castles and the crypts, there were these stones.",
                                           "The names carved here belong to no one alive.",
                                           "Some say every great ruin points back to them."]),
}
SHERDS = ["angler", "archer", "arms_up", "blade", "brewer", "burn", "danger", "explorer", "friend", "heart", "heartbreak",
          "howl", "miner", "mourner", "plenty", "prize", "scrape", "sheaf", "shelter", "skull", "snort"]

# food -> (effect, amplifier, seconds, buff name)
FOOD_BUFFS = {
    "rabbit_stew": ("health_boost", 0, 300, "Hearty: +2 hearts"),
    "mushroom_stew": ("regeneration", 0, 20, "Warm belly: regeneration"),
    "beetroot_soup": ("resistance", 0, 120, "Sturdy: resistance"),
    "pumpkin_pie": ("haste", 0, 180, "Sugar rush: haste"),
    "cookie": ("speed", 0, 60, "Quick snack: speed"),
    "golden_carrot": ("night_vision", 0, 180, "Sharp eyes: night vision"),
    "cooked_salmon": ("water_breathing", 0, 60, "Fish oil: water breathing"),
    "cooked_cod": ("water_breathing", 0, 60, "Fish oil: water breathing"),
}
CAKE_BUFF = ("luck", 0, 300, "Celebration: luck")

SOUL_WINDOW = 6000     # ticks after respawning that the return button works
SOUL_RANGE = 8         # how far from the death spot you may land
SOUL_SECONDS = 20      # protection after arriving


def build(h):
    fn, js, snbt, exists = h["fn"], h["js"], h["snbt"], h["exists"]

    # ---------------- dig sites
    for name, (title, lines) in LORE_PAGES.items():
        page = {"type": "minecraft:item", "name": "minecraft:paper", "weight": 12, "modifier": {
            "type": "minecraft:set_components", "components": {
                "minecraft:item_name": {"text": f"Torn Page: {title}", "color": "gold"},
                "minecraft:lore": [{"text": ln, "color": "gray", "italic": True} for ln in lines],
                "minecraft:rarity": "uncommon", "minecraft:custom_data": {"rpg_page": name}}}}
        entries = [page,
                   *[{"type": "minecraft:item", "name": f"minecraft:{s}_pottery_sherd", "weight": 1}
                     for s in SHERDS if exists("item", f"{s}_pottery_sherd")],
                   {"type": "minecraft:item", "name": "minecraft:emerald", "weight": 8},
                   {"type": "minecraft:item", "name": "minecraft:gold_nugget", "weight": 10,
                    "modifier": {"type": "minecraft:set_count", "count": {"type": "minecraft:uniform", "min": 2, "max": 5}}},
                   {"type": "minecraft:item", "name": "minecraft:diamond", "weight": 2},
                   {"type": "minecraft:loot_table", "value": "rpg:items/dino_egg_random", "weight": 2},
                   {"type": "minecraft:item", "name": "minecraft:enchanted_golden_apple", "weight": 1}]
        js(f"data/rpg/loot_table/archaeology/{name}.json", {"type": "minecraft:archaeology", "pools": [{"rolls": 1, "entries": entries}]})

    # ---------------- food buffs
    foods = {f: b for f, b in FOOD_BUFFS.items() if exists("item", f)}
    fn("food/load", [*[f"scoreboard objectives add rpg.fd_{f} minecraft.used:minecraft.{f}" for f in foods],
                     "scoreboard objectives add rpg.fd_cake minecraft.custom:minecraft.eat_cake_slice"])
    check = []
    for f, (eff, amp, secs, label) in [*foods.items(), ("cake", CAKE_BUFF)]:
        fn(f"food/buff/{f}", [f"scoreboard players set @s rpg.fd_{f} 0",
                              f"effect give @s minecraft:{eff} {secs} {amp}",
                              "title @s actionbar " + snbt({"text": f"🍲 {label} ({secs // 60}:{secs % 60:02d})", "color": "gold"})])
        check.append(f"execute if score @s rpg.fd_{f} matches 1.. run function rpg:food/buff/{f}")
    fn("food/slow", check)
    fn("food/uninstall", [f"scoreboard objectives remove rpg.fd_{f}" for f in [*foods, "cake"]])

    # ---------------- soul return
    fn("soul/load", ['scoreboard objectives add rpg.soul trigger {"text":"Return as a soul"}',
                     "scoreboard objectives add rpg.soult dummy", "scoreboard objectives add rpg.soulp dummy"])
    fn("soul/offer", [  # from player/respawned
        "execute unless data entity @s LastDeathLocation run return 0",
        f"scoreboard players set @s rpg.soult {SOUL_WINDOW}",
        "scoreboard players enable @s rpg.soul",
        "tellraw @s " + snbt(["", {"text": "☠ You died. ", "color": "gray"},
                              {"text": "[Return as a soul]", "color": "aqua", "bold": True,
                               "click_event": {"action": "run_command", "command": "/trigger rpg.soul"},
                               "hover_event": {"action": "show_text", "value":
                                               f"Go back near where you died, to a safe spot within {SOUL_RANGE} blocks.\n"
                                               f"You're protected for {SOUL_SECONDS}s so you can grab your things or get away.\n"
                                               f"Works for {SOUL_WINDOW // 1200} minutes."}},
                              {"text": f"  (within {SOUL_WINDOW // 1200} min)", "color": "dark_gray"}]),
    ])
    fn("soul/slow", [  # as a player
        "execute if score @s rpg.soult matches 1.. run scoreboard players remove @s rpg.soult 10",
        "execute if score @s rpg.soul matches 1.. run function rpg:soul/use",
        "execute if score @s rpg.soulp matches 1.. run function rpg:soul/protect",
    ])
    fn("soul/use", [
        "scoreboard players set @s rpg.soul 0",
        'execute unless score @s rpg.soult matches 1.. run return run tellraw @s {"text":"[RPG] Too late: your soul has moved on.","color":"gray"}',
        "data modify storage rpg:tmp sl.dim set from entity @s LastDeathLocation.dimension",
        "execute store result storage rpg:tmp sl.x int 1 run data get entity @s LastDeathLocation.pos[0]",
        "execute store result storage rpg:tmp sl.z int 1 run data get entity @s LastDeathLocation.pos[2]",
        "execute store result score #y rpg.tmp run data get entity @s LastDeathLocation.pos[1]",
        "scoreboard players add #y rpg.tmp 2",
        "execute store result storage rpg:tmp sl.y int 1 run scoreboard players get #y rpg.tmp",
        "scoreboard players set #ok rpg.tmp 0",
        "function rpg:soul/go with storage rpg:tmp sl",
        'execute if score #ok rpg.tmp matches 0 run return run tellraw @s {"text":"[RPG] There is no safe ground near where you died.","color":"red"}',
        "scoreboard players set @s rpg.soult 0",
        f"scoreboard players set @s rpg.soulp {SOUL_SECONDS * 20}",
        f"effect give @s minecraft:resistance {SOUL_SECONDS} 3 true",
        f"effect give @s minecraft:fire_resistance {SOUL_SECONDS} 0 true",
        f"effect give @s minecraft:invisibility {SOUL_SECONDS} 0 true",
        f"effect give @s minecraft:water_breathing {SOUL_SECONDS} 0 true",
        "effect give @s minecraft:slow_falling 8 0 true",
        "execute at @s run playsound minecraft:particle.soul_escape player @a[distance=..16] ~ ~ ~ 1 0.8",
        "execute at @s run particle minecraft:soul ~ ~1 ~ 0.4 0.8 0.4 0.02 40",
        "title @s actionbar " + snbt({"text": f"☠ You return as a soul: protected for {SOUL_SECONDS}s", "color": "aqua"}),
    ])
    # spreadplayers lands on the highest safe block below y+2 within SOUL_RANGE (so caves work), never in lava
    fn("soul/go", [f"$execute in $(dim) store success score #ok rpg.tmp run spreadplayers $(x) $(z) 0 {SOUL_RANGE} under $(y) false @s"])
    fn("soul/protect", [
        "scoreboard players remove @s rpg.soulp 10",
        "execute at @s run particle minecraft:soul ~ ~0.8 ~ 0.3 0.5 0.3 0.01 4",
        # your dropped things don't despawn while you collect them
        "execute at @s as @e[type=minecraft:item,distance=..24] run data modify entity @s Age set value 0s",
    ])
    fn("soul/uninstall", [f"scoreboard objectives remove {o}" for o in ("rpg.soul", "rpg.soult", "rpg.soulp")])

    write_pets_guide(js)


GUIDE_W = 320
PETS_GUIDE = {  # page -> (button label, colour, [(heading, text)])
    "pets": ("🐾 Pets", "gold", [
        ("Taming", "Almost any non-human mob can be tamed: animals, spiders, creepers, blazes, golems, fish and more. "
                   "Bosses, villagers and other human-like mobs can't. Weaken the mob below 30% health, look at it and "
                   "right-click with a honey bottle. Each try uses one bottle: 30% chance, +4% per Combat level, "
                   "+25% if it's below 10% health. It works → you get a Pet Charm."),
        ("Summoning", "Right-click the charm to call your pet or send it back. One pet can be out at a time. "
                      "Sneak + right-click the charm to see its level, health and damage. Whoever holds a charm owns the pet, "
                      "so you can trade pets."),
        ("Fighting", "Your pet follows you, attacks what you attack and defends you. Your class skills never hurt it."),
        ("Healing", "Right-click your pet with a honey bottle to heal half its health. A dismissed pet heals fully after a minute."),
        ("Fainting", "A pet that dies faints back into its charm and recovers after 3 minutes. Royal Jelly (2 honey bottles + "
                     "a glistering melon slice) revives and heals your most recent pet at once."),
        ("Levels", "Pets gain XP from kills made while they're out and level up to 20: +5% health and +4% damage a level. "
                   "Bigger mobs start stronger, so an iron golem hits much harder than a rabbit."),
        ("Travel", "Your pet comes with you through waystones and /trigger home. If you log off or wander far, it returns to its charm."),
    ]),
    "dinos": ("🦖 Dinosaurs", "green", [
        ("Where", "Raptors, triceratops, stegosaurus and the rare T-Rex roam jungles, savannas and badlands. "
                  "Raptors hunt in packs and attack on sight; the herbivores only fight back. The T-Rex is a world boss."),
        ("Taming", "Raptors, triceratops and stegosaurus tame like any pet: below 30% health, then a honey bottle. "
                   "The T-Rex can't be tamed."),
        ("Eggs", "Dinosaurs sometimes drop their egg and a T-Rex always does. Fossilized random eggs turn up in Excavation "
                 "treasure, ancient ruins and dig sites. A random egg has a 5% chance to be a T-Rex: the only way to get one as a pet."),
        ("Raising", "Hatch eggs in an Incubator (see Nursery), then feed the baby until it's grown. "
                    "Raptors and T-Rexes eat meat; triceratops and stegosaurus eat plants."),
    ]),
    "mounts": ("🪽 Flying mounts", "aqua", [
        ("The mounts", "A griffin, an arcane drake or a great hawk. Any class can ride any of them."),
        ("Eggs", "Griffin eggs: warrior shrines, bandit camps, pillager outposts, woodland mansions. "
                 "Drake eggs: mage shrines, wizard towers, bastions, end cities, Nether fortresses. "
                 "Hawk eggs: hunter shrines, camps, jungle temples, fletcher houses. Ancient ruins can hold any of them."),
        ("Raising", "Hatch the egg in an Incubator and feed the baby meat until it's grown. A grown mount flies off "
                    "to wait for your Sky Horn."),
        ("Sky Horn", "Craft it from a goat horn and any class emblem. Right-click to call your mount and climb on; blow it "
                     "again to send it away. Raised more than one? Sneak + right-click to choose. It leaves 60 seconds after "
                     "you walk away from it, and gives you Slow Falling in case you're high up."),
    ]),
    "nursery": ("🥚 Nursery", "yellow", [
        ("Incubator", "Craft it from 3 glass (top), copper ingot, campfire, copper ingot (middle) and 3 hay blocks (bottom). "
                      "You learn the recipe when you first pick up an egg. Place it like a block."),
        ("Using it", "Right-click with an egg to put it in, and with fuel to warm it. Right-click with anything else to check on it. "
                     "Sneak + right-click with an empty hand, or sneak + hit it, to pick it up (the egg comes along but "
                     "loses its warmth)."),
        ("Fuel", "Coal or charcoal 1 min, dried kelp block 2 min, blaze rod 2½ min, coal block 10 min; up to 20 minutes stored. "
                 "An egg needs 10 minutes of warmth. A cold egg doesn't spoil, it just waits."),
        ("Babies", "The egg hatches into a Pet Charm that belongs to whoever put it in. A baby follows you and can't fight "
                   "or be hurt. Right-click it with food to feed it, with anything else to see how full it is."),
        ("Food", "Meat (raw or cooked beef, pork, mutton, chicken, rabbit, cod, salmon): raptors, T-Rexes and mounts. "
                 "Plants (wheat, carrots, potatoes, beetroot, apples, melon, berries, hay blocks): triceratops, stegosaurus."),
        ("Growing", "A well-fed baby becomes a juvenile after about 15 minutes out, and is grown after about 35. "
                    "A hungry baby stops growing until you feed it."),
    ]),
}


def write_pets_guide(js):
    """rpg:pets_guide, opened from the menu: a page per topic, each with a back button."""
    for page, (label, color, sections) in PETS_GUIDE.items():
        contents = [""]
        for i, (head, text) in enumerate(sections):
            contents += [{"text": f"{head}\n", "color": color, "bold": True},
                         {"text": text + ("" if i == len(sections) - 1 else "\n\n"), "color": "gray"}]
        js(f"data/rpg/dialog/pets_guide/{page}.json", {
            "type": "minecraft:notice", "title": {"text": label, "color": color, "bold": True},
            "body": [{"type": "minecraft:plain_message", "width": GUIDE_W, "contents": contents}],
            "can_close_with_escape": True, "pause": False, "after_action": "none",
            "action": {"label": {"text": "← Guide"}, "width": 120,
                       "action": {"type": "minecraft:show_dialog", "dialog": "rpg:pets_guide"}}})
    js("data/rpg/dialog/pets_guide.json", {
        "type": "minecraft:multi_action", "title": {"text": "🐾 Pets & mounts guide", "color": "gold", "bold": True},
        "body": [{"type": "minecraft:plain_message", "width": GUIDE_W, "contents": {
            "text": "Tame mobs into pets with honey, hatch dinosaurs and flying mounts from eggs, and raise them in the nursery.",
            "color": "gray"}}],
        "columns": 1, "can_close_with_escape": True, "pause": False, "after_action": "none",
        "actions": [{"label": {"text": label, "color": color}, "width": 220,
                     "action": {"type": "minecraft:show_dialog", "dialog": f"rpg:pets_guide/{page}"}}
                    for page, (label, color, _) in PETS_GUIDE.items()],
        "exit_action": {"label": {"text": "← Menu"}, "width": 120,
                        "action": {"type": "minecraft:run_command", "command": "/trigger rpg.menu set 1"}}})
