# RPG Skills: skills, classes and minions

A data pack and resource pack that turn Minecraft Java into a light RPG. No mods: it runs on vanilla **26.4** (the data pack needs 26.4 or newer, so update the game first), single-player or on a server.

**What's in it**

- **6 gathering skills** (mining, woodcutting, excavation, farming, fishing, combat) that level 1 to 10 and unlock perks: area mining, tree felling, double drops, treasure and more.
- **3 classes:** Warrior, Mage and Hunter. Each has 3 base skills, then picks a path at level 10 and again at level 30. That's 72 path skills, ranked up with talent points, plus a 3-slot loadout. Class levels go to **100**, with stat points (Strength, Intellect, Agility, Vitality) and Mastery at Lv 60 and 80.
- **Monster levels 1-80:** monsters get tougher the farther you go from spawn, in harsh biomes and deep caves, and in the Nether and the End. Their level shows in their name, and kills near your level give bonus class XP.
- **Mage wands** that boost spell damage, with elemental wands for each school.
- **Copper-golem minions** that work stations for you and level up through copper, iron, gold, diamond and netherite.
- **16 new structures** across the Overworld: class shrines, ruins, a wizard tower, a hunter's lodge, market stalls, bandit camps, graveyards and smaller details.
- **Waystones** for fast travel, plus a craftable **Home Waystone** and `/trigger home`.
- **Pets:** tame almost any non-human mob with honey and summon it to fight beside you.
- **Dinosaurs:** raptors, triceratops, stegosaurus and a T-Rex roam jungles, savannas and badlands. Tame them, or hatch one from an egg and raise it.
- **Great structures:** a ruined castle, an underground crypt, an arcane academy, a bandit fortress, a sun temple, a jungle ziggurat, a frost giant's hall and a witch coven, each with a named mini-boss.
- **Nursery:** find griffin, drake, hawk and dinosaur eggs, keep them warm in a fuelled Incubator, then feed the baby until it grows up.
- **Well Rested** bonus XP after sleeping, and **floating damage numbers** on skill hits.
- Everything opens from the pause menu: press Esc and click **⚔ RPG Menu**.

Recipes aren't handed out: you find them in recipe books hidden in chests. See [ROADMAP.md](ROADMAP.md) for future plans: bosses, dungeons, quests, pets, dinosaurs and more. Licensed under [MIT](LICENSE).

## Install

Download both zips from the repo's **Releases** page (or build them yourself, see *Tuning or rebuilding*).

1. **Data pack:** put `rpg_skills_datapack.zip` in `saves/<world>/datapacks/` (in the world list: Edit → Open World Folder). Then run `/reload`, or reopen the world. On a server it goes in `world/datapacks/`.
2. **Resource pack:** put `rpg_skills_resources.zip` in `%APPDATA%\.minecraft\resourcepacks\` and turn it on in Options → Resource Packs. It supplies the icons, wand and minion textures. Without it, those show as missing textures. It does **not** go in the world's `datapacks` folder: Minecraft shows it there as "Incompatible" and ignores it.

## Using it

- **Menu:** press Esc and click **⚔ RPG Menu**, or type `/trigger rpg.menu`. It opens the RPG menu: **Character & skills** (your class screen), gathering skills, specializations, **Skill perks** (one screen with every skill's level, what its perks give you now and the next one), the area-mode toggle, the minion guide and the **Pets & mounts guide** (pets, dinosaurs, flying mounts and the nursery). The Character button shows ✦ and a number when you have skill points to spend, or ⚑ when a path choice is waiting. The chat command version also shows live badges on the Character button.
- **Area mode:** the menu's **Area mode** button (or `/trigger rpg.toggle`) cycles **square → line → off**. Square breaks a 3×3 or 5×5 face around the block you mine; line breaks a straight line of 5 or 9 blocks going away from you, in the direction you're looking. While you hold a pickaxe or shovel with the perk, a light-blue particle outline shows exactly which blocks will break. Tree felling and area harvest work in both square and line mode.
- **Sneak while breaking** to skip area mining, area digging, area harvest or tree felling for that block.
- **Blocks you placed yourself give no XP** when you break them, to block place-and-break XP farming.
- **Creative mode** gives no XP and triggers no perks.
- **Handbook:** you get an **RPG Handbook** the first time you join. It explains skills, classes and minions, but has no recipes.

## Recipe books (finding the recipes)

The pack's recipes aren't handed out. They're written in 4 books hidden in structure chests. Carrying a book (anywhere in your inventory or offhand) teaches its recipes and adds them to your recipe book. You can still craft a recipe you know without the book; the recipe book only shows what you've learned.

| Book | Teaches | Found in (chance per chest) |
|---|---|---|
| The Way of Arms | class emblems, starter weapons | weaponsmith 30%, fletcher, temple and pillager outpost 25%, dungeon 20%, stronghold library 20%, mineshaft 10% |
| Rites of Ascension | job seals | stronghold library 50%, mansion, bastion treasure 30%, ancient city, jungle temple, end city 20%, desert pyramid 12%, stronghold corridor 10% |
| Golemancy | minions and upgrades | toolsmith 20%, dungeon, trial chamber supply 15%, mineshaft 12%, trial chamber corridor, ruined portal 10% |
| The Workshop Ledger | work stations | toolsmith 30%, mason, fisher 25%, butcher 20%, shipwreck supply 15%, village houses and mineshaft 10% |

Books can be copied in a crafting table (book and quill + written book) to share with friends.

The chest tables are copies of the vanilla ones with a book pool added. Another data pack that also replaces these tables will conflict; whichever loads last wins.

Players from older versions lose the recipes they were given for free, and their old RPG Guide becomes the Handbook. Testing: `/function rpg:admin/learn_all` teaches everything, and `give_class_items` also gives all 4 books.

## Testing commands (need cheats or op)

The pack turns off command feedback once (`send_command_feedback`), so menu clicks don't print "Triggered [RPG Class]" in chat. Run `/gamerule send_command_feedback true` to see command results again; the pack won't turn it back off.

```
/function rpg:admin/set_level {skill:"mining",level:10}
/function rpg:admin/max_all
/function rpg:admin/reset_me
```
Skill names: `mining`, `woodcutting`, `excavation`, `farming`, `fishing`, `combat`.

To remove the pack completely, run `/function rpg:admin/uninstall`. Then delete the data pack zip.

## Classes (Phase 2)

**To pick a class,** craft that class's emblem and right-click it. You don't get a weapon: craft your class weapon yourself. The emblem recipes are in the book *The Way of Arms*; the menu's **Classes & emblems** page says where to look.

Every emblem and seal is a plus shape: one item on top, the same item on both sides, one in the centre and one below. All other slots stay empty.

| Emblem | Top | Sides | Centre | Below |
|---|---|---|---|---|
| Warrior | iron sword | iron ingot | gold ingot | shield |
| Mage | book | lapis lazuli | gold ingot | amethyst shard |
| Hunter | bow | leather | gold ingot | arrow |

Using a **different** emblem switches class. You lose your class, job and class level. The first right-click only warns you; right-click again within 5 seconds to confirm.

**To choose a path,** craft the right seal and right-click it once you reach the class level. It opens a choice of three paths (see *Talents and paths* below):

| Seal | Needs | Top and below | Sides | Centre |
|---|---|---|---|---|
| Warrior's / Mage's / Hunter's Seal of Paths | class Lv 10 | diamond | iron block / lapis block / rabbit's foot | gold ingot |
| Seal of Mastery (one per class) | class Lv 30 | netherite scrap | golden apple / eye of ender / breeze rod | block of diamond |

**Starter weapons:**
- **Training Blade** (Warrior): an iron sword with Unbreaking I. Recipe: 2 iron ingots and a stick on a diagonal.
- **Hunter's Bow** (Hunter): a bow with Power I and Unbreaking I. Recipe: a bow in the centre, string on both sides, leather above and below.
- **Apprentice Staff** (Mage): an amethyst shard and 2 sticks on a diagonal.

| Class | Weapon | Base skills |
|---|---|---|
| Warrior | any sword or axe | Cleave, Charge, Shield Wall |
| Mage | Apprentice Staff (amethyst shard + 2 sticks in a diagonal) | Firebolt, Frost Nova, Blink |
| Hunter | bow or crossbow | Power Shot, Volley, Evasive Roll |

- **Warrior and Mage:** right-click with the class weapon to cast the selected skill.
- **Hunter:** shoot normally. The selected skill powers up that shot. Hunters also have **permanent Speed I** at every job.
- **Hunter's Evasive Roll:** select it and start drawing your bow to dash backwards.
- **Mount Charm** (5s cooldown, no mana): when a flying mount you raised from an egg is fully grown, its charm becomes a Mount Charm (a **griffin**, an **arcane drake**, a **great hawk** or a **dragon**, with flapping wings). Right-click it to call the mount and climb on; right-click again while it's out to send it away. You sit just behind the creature's shoulders. **Dragons** (Ember, Blight or Frost, hatched from eggs found in [dragon lairs](#dragon-lairs)) are larger and 40% faster, and while you ride one, right-clicking its charm breathes fire (sets mobs alight), poison or frost along your line of sight (16 damage, every 2.5 seconds). Any class can ride any of them, and whoever holds the charm can call that mount. It flies twice as fast as a normal happy ghast. It stays while you ride it or stand within 8 blocks of it. Once you're farther away it leaves after 60 seconds, and you get Slow Falling for 15 seconds in case you're high up. The Sky Horn is gone: old horns still work, and players who had already raised mounts get a charm for each one.
- **Charge and Blink grow with class level:** range goes from 6 to 12 blocks (Charge) and 12 to 24 blocks (Blink), and their cooldown drops to half at class Lv 30.
- **F (swap hands)** with your class weapon cycles through your 3 equipped skills.
- **Skills cost a little hunger** as well as mana: about ¼ of a hunger point for a 10-mana skill, up to about 1½ points for Meteor (60 mana).
- **Class XP** comes from everything: combat XP ×2, half of your gathering XP, and every vanilla experience point you pick up (mobs, ore, smelting, trading, breeding, fishing). Each class level gives +4 max mana, +1.5% skill power and stat points (see *Stats and mastery*). Killing monsters near your level adds bonus class XP (see *Monster levels*).
- When you reach Lv 10 or Lv 30, right-click the matching seal. The skill list shows which seal comes next; hover over it to see where the recipe is.
- To reset your class, open the menu (`/trigger rpg.menu`) and use **Reset class**. Your gathering skills are kept, and you need a new emblem to pick a class again.

Testing commands:
```
/function rpg:admin/class_level {level:30}
/function rpg:admin/set_path {tier:1,path:2}
/function rpg:admin/max_ranks
/function rpg:admin/full_mana
/function rpg:admin/give_class_items
```
`set_path` picks a path without a seal: tier 1 or 2, path 1–3 in the order the path menu lists them. `max_ranks` puts every skill and buff you have at rank 5. `give_class_items` gives every emblem, seal and starter weapon, and a Tome of Forgetting, plus the Handbook and all 4 recipe books. `/function rpg:admin/give_books` gives just the books. (Data packs can't add items to the creative inventory, so this is the way to review them.)

### Mage wands

Any wand works like the Apprentice Staff (right-click to cast, F to switch spell, repair with amethyst shards in an anvil) and adds spell damage. Elemental wands also add +30% to spells of their school. Elementalist spells count as every school. The recipes are in *The Way of Arms*. Each is a diagonal, like the staff: top item, then middle, then bottom.

| Wand | Spell damage | Durability | Recipe (top / middle / bottom) |
|---|---|---|---|
| Copper Wand | +10% | 350 | amethyst shard / copper ingot / stick |
| Golden Wand | +20% | 400 | amethyst shard / gold ingot / stick |
| Diamond Wand | +35% | 800 | diamond / amethyst shard / breeze rod |
| Archmage's Staff | +50% | 1500 | netherite ingot / amethyst block / breeze rod |
| Ember Wand | +20%, +50% Fire | 800 | fire charge / amethyst shard / breeze rod |
| Frostbite Wand | +20%, +50% Frost | 800 | blue ice / amethyst shard / breeze rod |
| Stormcaller's Rod | +20%, +50% Lightning | 800 | lightning rod / amethyst shard / breeze rod |
| Void Wand | +20%, +50% Arcane | 800 | ender eye / amethyst shard / breeze rod |
| Bone Wand | +20%, +50% Shadow | 800 | echo shard / amethyst shard / breeze rod |

Schools: Fire = Firebolt and Pyromancer, Frost = Frost Nova and Cryomancer, Lightning = Stormcaller, Arcane = Archmage, Shadow = Necromancer. Elemental wands also turn up in mage shrine, wizard tower and ancient ruin chests. `/function rpg:admin/give_wands` gives one of each.

## Talents and paths

Class levels go up to **100**. Levels 2 to 55 give **1 skill point** each. Points belong to the stage you earned them in:

| Class levels | Points go to |
|---|---|
| 2–9 | your 3 base skills |
| 10–29 | your Path I skills and buffs |
| 30–55 | your Path II skills and buffs |

Every level also gives stat points: see *Stats and mastery* below.

- **Ranks:** a skill starts at rank 1 when you get it and goes up to rank 5. Each rank above 1 gives **+15% power** (damage, healing, range or duration) and **−6% cooldown**. A buff starts at rank 0 and needs points to switch on.
- **Paths:** at class Lv 10 the seal lets you pick 1 of 3 paths. At Lv 30 the Seal of Mastery lets you pick a second path from a different set of 3. Each path has 4 skills (one single-target attack, one area attack, one movement skill and one buff) and 2 passive buffs. The two choices are independent: any Path I goes with any Path II.
- **Loadout:** you can know up to 11 skills but equip only 3. F cycles through those 3.

**Screens** (menu → **Character & skills**):

| Screen | What it does |
|---|---|
| Character | Class level and XP bar, mana, both paths, your 3 equipped skills, and buttons for everything below. A **⚑ Choose your path** button appears when a choice is waiting. |
| Skills & upgrades | Every skill and buff you have, grouped under *Basics* and each path with how many points that group has. **▲ upgrade** marks the ones you can raise now. Paths you haven't reached say when they open. |
| Skill details | Click any skill: what it does, its rank, and *Now* / *Next* (power and cooldown, or the buff's total). **Upgrade** spends 1 point; **Put in slot 1/2/3** equips it. Nothing is spent until you press Upgrade. |
| Loadout | Three dropdowns (Slot 1, 2, 3) and **Save**. A skill can only sit in one slot; a slot can be left empty. |
| Choose path | The three paths with a one-line summary. Click one to read all its skills and buffs, then **Become a …** or go back to compare. |
| How classes work | A one-page explanation of levels, points, paths, ranks, the loadout and the Tome. |

Each level-up says where the new point went ("+1 Knight point") with an **[Upgrade skills]** link.
- **Tome of Forgetting** (rare): right-click it to refund every skill point, clear both paths and your gathering specializations, and choose again. Found in chests: stronghold library 15%, ancient city, end city and woodland mansion 10%, bastion treasure 8%.
- **Older characters** keep what they had: the old first and second jobs become the matching path, the old skills stay at rank 1, and points you already earned are ready to spend. A message in chat says so the first time you join.

### Every skill

Each path has 4 skills, one of each type, and 2 passive buffs:

| Icon | Type |
|---|---|
| ⚔ | Single-target attack |
| ✹ | Area attack |
| ➶ | Movement |
| ✚ | Buff |
| ◇ | Passive buff (always on once it has a rank) |

Hunter skills marked *(next arrow)* power up the next arrow you shoot. Ones marked *(start drawing)* fire as soon as you start drawing the bow.

**Warrior** basics: ✹ Cleave · ➶ Charge · ✚ Shield Wall

| Warrior Path I (Lv 10) | Skills | Passive buffs |
|---|---|---|
| **Knight** | ⚔ **Shield Bash**: Bash your target: knockback and a 2s stun<br>✹ **Taunt**: Every monster within 10 blocks takes a hit and turns on you; you gain Resistance I<br>➶ **Intercept**: Dash up to 8 blocks and stop at the first enemy: it's knocked back and stunned<br>✚ **Bulwark**: Absorption hearts for you and allies near you | ◇ Iron Hide · ◇ Steadfast |
| **Berserker** | ⚔ **Reckless Blow**: A huge blow that hits harder the more health you're missing (up to triple)<br>✹ **Whirlwind**: Spin for 3s, hitting everything around you<br>➶ **Leap Slam**: Leap up to 8 blocks forward and slam the ground<br>✚ **Bloodrage**: Costs 3 hearts: Strength II and Regeneration I for 8s | ◇ Frenzy · ◇ Last Stand |
| **Warlord** | ⚔ **Spear Throw**: Hurl a spear at your target: damage, and it's pinned in place for 2s<br>✹ **Ground Slam**: Slam the ground: damage and Slowness III around you<br>➶ **Rally Banner**: Throw your banner up to 12 blocks ahead and leap to it; allies near it regenerate for 10s<br>✚ **War Cry**: Allies gain Strength, nearby monsters Weakness | ◇ Vigor · ◇ Commander |

| Warrior Path II (Lv 30) | Skills | Passive buffs |
|---|---|---|
| **Paladin** | ⚔ **Holy Smite**: Strike your target with holy light and heal yourself<br>✹ **Consecration**: Holy ground for 6s: burns undead, heals allies in it<br>➶ **Lightstep**: Flash up to 12 blocks ahead; allies where you left and where you land are healed<br>✚ **Divine Shield**: 3s of invulnerability | ◇ Devotion · ◇ Blessed |
| **Juggernaut** | ⚔ **Piledriver**: Hoist your target into the air, then drive it into the ground a second later<br>✹ **Earthquake**: A shockwave rolls 10 blocks ahead, launching enemies<br>➶ **Avalanche**: Charge up to 16 blocks, launching everything in your path<br>✚ **Titan Form**: Grow to 1.5x size with longer reach and knockback resistance for 10s | ◇ Titan Bones · ◇ Immovable |
| **Blademaster** | ⚔ **Execute**: Heavy strike; triple damage on targets under 30% health<br>✹ **Blade Storm**: 5 rapid slashes at every enemy within 4 blocks over 2.5s<br>➶ **Wind Step**: Dash 8 blocks exactly where you look: up, down or mid-air<br>✚ **Riposte**: For 3s, block the next hit and strike back at everything around you | ◇ Precision · ◇ Flurry |

**Mage** basics: ⚔ Firebolt · ✹ Frost Nova · ➶ Blink

| Mage Path I (Lv 10) | Skills | Passive buffs |
|---|---|---|
| **Pyromancer** | ⚔ **Immolate**: Set your target ablaze: 5 bursts of fire over 2.5s<br>✹ **Flame Wave**: A widening wave of fire rolls 8 blocks ahead, burning everything<br>➶ **Flame Dash**: Dash 8 blocks, leaving a trail of fire that burns monsters for 4s<br>✚ **Blazing Aura**: For 8s, monsters within 3 blocks burn every second; you resist fire | ◇ Fire Mastery · ◇ Kindling |
| **Cryomancer** | ⚔ **Ice Lance**: A fast spear of ice: double damage to slowed or frozen targets<br>✹ **Blizzard**: A blizzard rages where you look for 6s: damage and Slowness every second<br>➶ **Frost Glide**: Slide 10 blocks on a frozen path, chilling monsters you pass; water you cross freezes<br>✚ **Frost Armor**: For 10s: absorption hearts, and whatever hits you is frozen and slowed | ◇ Frost Mastery · ◇ Ice Skin |
| **Stormcaller** | ⚔ **Thunderbolt**: Lightning strikes the target you look at: heavy damage and a 1s stun<br>✹ **Chain Lightning**: Lightning arcs from your target to more enemies nearby (more with rank)<br>➶ **Lightning Rush**: Become lightning and zap up to 14 blocks ahead, shocking enemies on the way<br>✚ **Overcharge**: For 8s, skills cost half mana and cooldowns run twice as fast | ◇ Storm Mastery · ◇ Quickening |

| Mage Path II (Lv 30) | Skills | Passive buffs |
|---|---|---|
| **Archmage** | ⚔ **Arcane Missiles**: 5 arcane missiles streak into your target over 2.5s<br>✹ **Meteor**: Call down a meteor on the spot you look at<br>➶ **Time Warp**: Leave a time rune. Cast again within 10s to snap back to it<br>✚ **Mana Shield**: Absorption hearts (more with rank) and Resistance I for 15s | ◇ Arcane Reserve · ◇ Arcane Power |
| **Necromancer** | ⚔ **Life Drain**: Drain your target over 2s: 4 hits that each heal you<br>✹ **Soul Burst**: Rip at every soul within 5 blocks: damage and Wither; you heal for each one hit<br>➶ **Corpse Swap**: Swap places with the monster you look at (20 blocks); it's dazed<br>✚ **Raise Dead**: 3 skull spirits circle you for 15s, firing at monsters within 8 blocks | ◇ Soul Siphon · ◇ Bone Armor |
| **Elementalist** | ⚔ **Prismatic Bolt**: A bolt of a random element: fire burns, frost slows, storm stuns<br>✹ **Elemental Storm**: Rings of fire, then frost, then lightning burst out from you<br>➶ **Earthen Pillar**: A stone pillar lifts you 5 blocks; it crumbles after 8s<br>✚ **Prism Shield**: For 10s: absorption, Fire Resistance, and whatever hits you is scorched | ◇ Attunement · ◇ Mana Flow |

**Hunter** basics: ⚔ Power Shot · ✹ Volley · ➶ Evasive Roll

| Hunter Path I (Lv 10) | Skills | Passive buffs |
|---|---|---|
| **Ranger** | ⚔ **Piercing Shot** *(next arrow)*: Next arrow pierces every enemy in its path and deals +50% damage<br>✹ **Explosive Arrow** *(next arrow)*: Next arrow explodes on impact (no block damage)<br>➶ **Grapple Arrow** *(next arrow)*: Next arrow is a grappling line: you're pulled to where it lands<br>✚ **Wind Arrows** *(start drawing)*: Start drawing: for 10s your arrows fly dead straight and 50% faster | ◇ Sharp Arrows · ◇ Fleet |
| **Trapper** | ⚔ **Poison Arrow** *(next arrow)*: Next arrow injects venom: damage every second for 6s (even undead) and Weakness<br>✹ **Net Arrow** *(next arrow)*: Next arrow bursts into a net where it lands: monsters within 4 blocks are rooted for 3s<br>➶ **Caltrop Dash** *(start drawing)*: Start drawing: Speed III for 3s, scattering caltrops that slow and hurt monsters<br>✚ **Predator Instinct** *(start drawing)*: Start drawing: for 15s, Night Vision, Speed I, and every monster within 32 blocks glows | ◇ Cunning · ◇ Predator |
| **Beastmaster** | ⚔ **Hawk Talon** *(next arrow)*: A hawk dives on whatever your next arrow hits: extra damage and Blindness<br>✹ **Feral Roar** *(start drawing)*: Start drawing: monsters within 6 blocks are hurt, weakened and shoved away; your wolves get Strength<br>➶ **Pounce** *(start drawing)*: Start drawing: leap 8 blocks forward; your wolves leap with you<br>✚ **Call the Pack** *(start drawing)*: Start drawing: 2 wolves (3 from rank 4) fight for you for 30s | ◇ Pack Health · ◇ Pack Fury |

| Hunter Path II (Lv 30) | Skills | Passive buffs |
|---|---|---|
| **Marksman** | ⚔ **Headshot** *(next arrow)*: Next arrow hits 50% harder and keeps gaining damage the longer it flies (up to +260%)<br>✹ **Rain of Arrows** *(next arrow)*: Next arrow calls a rain of arrows where it lands<br>➶ **Eagle Leap** *(start drawing)*: Start drawing: launch high into the air and glide down slowly<br>✚ **Deadeye** *(start drawing)*: Start drawing: for 8s every arrow is a piercing critical shot with +50% damage | ◇ Steady Aim · ◇ Eagle Eye |
| **Shadow Stalker** | ⚔ **Assassinate** *(next arrow)*: Next arrow deals triple damage while you're invisible, double otherwise<br>✹ **Smoke Bomb** *(start drawing)*: Start drawing: smoke bursts at your feet, hurting and blinding monsters within 5 blocks; you vanish for 3s<br>➶ **Shadow Step** *(start drawing)*: Start drawing: teleport behind the monster you look at (20 blocks)<br>✚ **Vanish** *(start drawing)*: Start drawing: 6s of invisibility and Speed II | ◇ Shadow Speed · ◇ Backstab |
| **Wild Warden** | ⚔ **Vine Grasp** *(next arrow)*: Next arrow roots its target in vines for 3s, hurting it every second<br>✹ **Spore Arrow** *(next arrow)*: Next arrow bursts into a spore cloud for 5s: Poison and Nausea<br>➶ **Rootwalk** *(start drawing)*: Start drawing: sink into the ground and burst up where you look (16 blocks), tossing monsters there<br>✚ **Nature's Blessing** *(start drawing)*: Start drawing: for 10s you and allies within 6 blocks regenerate and gain Resistance I | ◇ Wild Heart · ◇ Renewal |

**Skills update (talent version 2):** paths went from 3 skills to 4, so existing characters are moved over once, the first time they join. Your passive buffs keep their ranks. Every path skill goes back to rank 1 and the points you'd spent on them are refunded to spend again. Any loadout slot holding a skill that moved is emptied. A chat message says so.

### Gathering specializations

At level 5 and level 10 of each gathering skill you choose 1 of 2 specializations (chat buttons, or the **Specializations** menu page). The Tome of Forgetting resets them.

| Skill | Lv 5 | Lv 10 |
|---|---|---|
| Mining | Prospector (+15% double drops) / Tunneler (Haste I with a pickaxe) | Geologist (3% gem chance) / Demolitionist (line mode reaches 13 blocks) |
| Woodcutting | Lumberjack (+15% double logs) / Arborist (felled trees drop extra apples and sticks) | Forester (felled trees replant half-grown) / Timber Titan (Haste II with an axe) |
| Excavation | Archaeologist (+5% treasure) / Earthmover (+20% shovel speed) | Relic Hunter (treasure can be a rare relic) / Landscaper (area digging costs no durability) |
| Farming | Harvester (+15% double crops) / Green Thumb (fertile aura, half speed) | Rancher (breeding: double XP, 25% twins) / Botanist (harvesting grows nearby crops a stage) |
| Fishing | Angler (+15% bonus fish) / Treasure Diver (+5% bonus treasure) | Sea Legs (Dolphin's Grace + Conduit Power with a rod) / Lucky Lure (+2 Luck with a rod) |
| Combat | Brawler (+1 attack damage) / Survivor (+2 hearts) | Executioner (kills give Strength I for 5s) / Bulwark (Resistance I below half health) |

## Stats and mastery

Every class level from 2 to 50 gives **1 stat point**, and every level from 51 to 100 gives **2** (149 in all). Spend them in **Character → 📊 Stats**:

| Stat | Each point gives | Also |
|---|---|---|
| ⚔ Strength | +1% melee damage | Warrior skill power +1% |
| ✦ Intellect | +3 max mana | Mage skill power +1% |
| ➶ Agility | +0.2% move speed, +0.5% attack speed | Hunter skill power +1% |
| ❤ Vitality | +0.3 max health | |

Past 50 points in one stat, each extra point counts half. **Mastery I** (class Lv 60) and **Mastery II** (Lv 80) each give +10% skill power, +2 hearts and +25 max mana. A Tome of Forgetting or a class reset gives your stat points back.

## Monster levels

Every hostile monster gets a level from 1 to 80 the moment it appears, shown in its name when you look at it ("[Lv 34] Zombie", coloured by tier):

- **Overworld:** about 1 level per 80 blocks from 0,0, up to Lv 55. Jungles, badlands, swamps, dark forests, pale gardens, snowy peaks and ice spikes add 5; below y=0 adds 5 more, and below y=-32 another 5. The deep dark adds 15.
- **Nether:** Lv 40 and up (1 per 50 blocks, up to 60, plus 5 in soul sand valleys and basalt deltas).
- **End:** Lv 65 and up (1 per 250 blocks from the main island, up to 77).
- **Night and storms:** Overworld monsters that appear at night are 3 levels higher, and 6 higher in a thunderstorm.
- Every monster rolls ±3 on top, then the result is kept between 1 and 80.

Each level above 1 adds **+8% health**, **+2.5% melee and arrow damage** and **+1 armor per 8 levels**, so a Lv 20 zombie has about 2.5× the health, and a Lv 80 zombie about 7× the health and 3× the damage. Explosions, fireballs and potions aren't scaled. The Ender Dragon and the Wither keep their vanilla stats.

**Class XP by level:** a kill adds bonus class XP by the monster's band of 10 levels: 20 for Lv 1-10, 60 for 11-20, up to 300 for 71-80. Monsters two or more bands below you give no bonus (from class Lv 71 on, Lv 61-80 monsters always count). The usual combat XP is still added.

**Playing together:** other players within 24 blocks of a kill get half its class XP bonus as an assist (half the elite bonus too), so healers and support classes level with the group.

**Mob farms:** each kill heats up a counter that cools at about 20 kills a minute. Kill much faster than that for long (an AFK farm) and the level bonuses pause until you slow down: no band XP, no elite bonus, no treasure or maps. Normal drops and vanilla XP still come.

The great-structure bosses have fixed levels: The Hollow King 20, The Vine Warden 30, Warlord Krell 35, Sehkara 45, Morvath 50, Archmagus Seren 55, Mother Grimsel 60, Jarnvald 70. Bosses scale at half the normal rate, and their helpers fight at the boss's level.

**Elites:** about 1 monster in 50 is an elite: glowing, 2 levels higher, +50% health, with a gold "★" name and one trait: **Swift** (35% faster), **Armored** (+8 armor, +4 toughness, hard to knock back), **Vampiric** (keeps regenerating, +25% damage) or **Brute** (bigger, +40% damage). An elite drops its loot three times plus a treasure roll, and killing one gives 20 XP points and 100 class XP.

**Loot by level:** monsters drop more the higher their level. From Lv 20, 40 and 60, each step adds a 35% chance of another roll of their normal drops. When you kill them yourself, Lv 25+ monsters also have a small chance (3-12% total by Lv 70) to drop treasure (an enchanted book, diamond, emeralds, a golden apple, bottles o' enchanting, gold or a name tag), and Overworld monsters of Lv 30+ have a 1.5% chance to drop a **Map to a Great Structure** marking the nearest one you haven't found. Every kill also gives 2 extra XP points per level band (2 for Lv 1-10, up to 16 for Lv 71-80).

Testing: `/function rpg:admin/mob_level {level:40}` changes the level of the nearest monster within 16 blocks, and `/function rpg:admin/class_level {level:80}` sets your class level.

## Food buffs

Some cooked foods give a short buff when you eat them (on top of their normal food value):

| Food | Buff |
|---|---|
| Rabbit stew | Health Boost (+2 hearts) for 5 minutes |
| Mushroom stew | Regeneration for 20 seconds |
| Beetroot soup | Resistance for 2 minutes |
| Pumpkin pie | Haste for 3 minutes |
| Cookie | Speed for 1 minute |
| Golden carrot | Night Vision for 3 minutes (and mana for classes) |
| Cooked salmon or cod | Water Breathing for 1 minute |
| A slice of cake | Luck for 5 minutes |

## Dig sites

Great structures (except the witch coven) and ancient ruins hide a few patches of **suspicious sand or gravel** in their floors. Brush them for pottery sherds, emeralds, gold, the odd diamond, fossilized dinosaur eggs, a rare enchanted golden apple, and a **Torn Page**: a short piece of that place's story (The Hollow King, Morvath, Archmagus Seren, Warlord Krell, Sehkara, The Vine Warden, Jarnvald, and the older kingdom behind the ruins).

## Class display and mana

- **Boss bar:** while you have a class, a bar at the top of the screen always shows your path, class level and mana (for example "Sorcerer Lv 12 ◆ 50 / 194 mana"), in your class colour. It fills with your mana.
- **Action bar:** while you hold your class weapon, the line above the hotbar shows all 3 slots with the selected one marked (`1 Cleave · ▸2 Taunt◂ · 3 Bulwark`), your mana, whether the selected skill is ready, cooling down or needs more mana, and ✦ with a number if you have points to spend.
- **Staff durability:** the Apprentice Staff has 250 durability and loses 1 per cast, like the other classes' weapons wear down. Repair it with amethyst shards in an anvil. Older staffs get durability the first time you hold them.
- **Food restores mana:**

  | Food | Mana |
  |---|---|
  | sweet berries, melon slice | 5 |
  | glow berries | 10 |
  | honey bottle, chorus fruit | 15 |
  | golden carrot, suspicious stew | 20 |
  | golden apple | 40 |
  | enchanted golden apple | 100 |

## Minions and work stations (Phase 3)

1. **Craft a station:** put a barrel in the centre and a tool on top, then surround it:

   | Station | Surrounding item | Tool on top |
   |---|---|---|
   | Mining | cobblestone | iron pickaxe |
   | Lumber | logs | iron axe |
   | Farming | wheat | iron hoe |
   | Fishing | string | fishing rod |
   | Excavation | gravel | iron shovel |
   | Hunting | bones | iron sword |

   Then place the station. A label appears above it.
2. **Craft a Copper Minion:** a lightning rod on top, soul sand in the centre, and copper ingots filling the other 6 slots.
3. **Assign it:** look at the station and right-click while holding the minion. A copper golem appears next to the barrel and starts working. The barrel's inventory also opens; press Esc to close it.
4. **Give it a tool:** right-click the golem with a tool that matches its station. If it already had one, you get the old tool back. Right-click it with an empty hand to take the tool back. Right-click with anything else to see its status.
5. **Collect:** open the barrel, or hook up a hopper.

**Upgrading:** put a minion in the centre of a crafting grid and surround it with 8 of the next material.

| Minion | How to make it | Works every | Golem colour |
|---|---|---|---|
| Copper | lightning rod, soul sand, 6 copper ingots | 60s | copper |
| Iron | Copper Minion + 8 iron ingots | 40s | iron |
| Gold | Iron Minion + 8 gold ingots | 25s | gold |
| Diamond | Gold Minion + 8 diamonds | 15s | diamond |
| Netherite | Diamond Minion + 8 netherite scrap | 10s | diamond, with a soul-fire glow |

A **Netherite Minion always finds netherite-tier (level 5) loot**, with or without a tool. A tool still adds speed. There is no fifth golem weathering stage to repaint, so it uses the diamond look plus soul-fire particles.

If you use a plain music disc in place of the real lower-tier minion, the pack takes the crafted minion back and returns your materials.

**Tools decide what a minion finds, and add speed:**

| Tool | Level | Speed | Mining finds | Lumber finds | Farming finds |
|---|---|---|---|---|---|
| none | 0 | – | cobblestone, gravel, flint | oak logs, sticks, apples | seeds, wheat |
| wood / gold | 1 | +10% / +30% | + coal | + birch, spruce, saplings | + carrots, potatoes, beetroot |
| stone / copper | 2 | +15% / +20% | + raw copper, raw iron, lapis, amethyst | + dark oak, jungle, acacia | + pumpkins, melons, sugar cane |
| iron | 3 | +25% | + raw gold, redstone, diamonds, emeralds | + cherry, mangrove | + cocoa, berries, honeycomb, eggs |
| diamond | 4 | +35% | + obsidian, more diamonds | + pale oak, golden apples | + golden carrots, glistering melon |
| netherite | 5 | +45% | + ancient debris | + crimson and warped stems | + nether wart |

- **Efficiency:** each level adds +5% speed.
- **Fishing station:** a rod counts as level 2, and each level of Luck of the Sea adds 1. Each level of Lure adds +10% speed.
- **Speed cap:** speed from the tool is capped at +70%.
- **Excavation station (shovel):** dirt, gravel and sand. Better shovels add flint, clay, red sand, mud, soul sand and soil, gold nuggets, pottery sherds and emeralds. Netherite adds sniffer eggs and diamonds.
- **Hunting station (sword):** rotten flesh and bones. Better swords add string, feathers, leather, raw meat, arrows, gunpowder, spider eyes, ender pearls, slime balls, blaze rods, ghast tears and phantom membranes. Netherite adds wither skeleton skulls and shulker shells.
- **Tools never wear out.**

**Other rules:**
- **Your skill boosts it:** each level of the matching skill (Mining, Woodcutting, Farming, Fishing, Excavation or Combat) makes the station 3% faster. The bonus is fixed when you assign the minion.
- **Full barrel:** the station stops and its label turns red.
- **Time away:** if the area unloads, the station catches up on up to 30 missed cycles when you return.
- **Moving a station:** break it and you get the station, its minion and its tool back.
- **Night:** minions sleep from dusk to dawn (day time 13000–23000) and the label says "Sleeping until morning". Night time doesn't build up a backlog, so they don't catch up on it in the morning.
- **Older stations:** stations assigned in an older version, with the little worker, turn into golems automatically. Old minion items still work for assigning, but can't be used in upgrade recipes.
- **Wild golems change too:** the resource pack repaints the vanilla copper golem's weathering stages, so wild copper golems and golem statues also look iron, gold or diamond as they weather.
- **Help in-game:** `/trigger rpg.menu` → **Minion guide**.

To test without crafting: `/function rpg:admin/give_minion_kit` gives all 6 stations and all 5 minion tiers.

## World structures

New places generate in **newly explored chunks** of the Overworld (areas you've already loaded stay as they are). About one RPG structure every few hundred blocks, with small decorations more often. They avoid villages.

| Group | Structures | What's there |
|---|---|---|
| Landmarks | Warrior Shrine, Mage Shrine, Hunter Shrine, Ancient Ruins | A chest with class loot: a chance of that class's emblem, recipe books, and a Tome of Forgetting. The ruins are crumbling and may hold a Seal of Paths. |
| Camps | Hunter's Lodge, Wizard Tower, Market Stalls, Homestead | Villagers who live and trade there (fletcher, librarian, farmer, armorer and others), animals, and a chest or barrel of supplies. |
| Danger | Bandit Camp, Graveyard, Monster Den | Pillagers and a vindicator guard the bandit camp and keep spawning there. Zombies and skeletons rise in the graveyard at night, and its crypt has a spawner. The den has a spider or skeleton spawner. Each has a loot chest. |
| Dressing | Fallen Log, Standing Stones, Rest Spot, Well, Waystone | Small decorations. The rest spot has a lit campfire and a barrel with a few supplies. Waystones are spaced out on their own (about one every 450 blocks, never closer than about 220) and are fast-travel points (below): a round stone shrine with a tall obelisk crowned by a sea lantern, soul-lantern posts, and a column of light above it that shows from up to 96 blocks away. |

Testing commands:
```
/locate structure rpg:wizard_tower
/place structure rpg:bandit_camp ~ ~ ~
```
The names are `warrior_shrine`, `mage_shrine`, `hunter_shrine`, `ancient_ruins`, `hunters_lodge`, `wizard_tower`, `merchant_stalls`, `homestead`, `bandit_camp`, `graveyard`, `monster_den`, `fallen_log`, `standing_stones`, `rest_spot`, `well` and `waystone`.

### Great structures

Eight big places, rarer than the others (about one every 600 blocks), each in its own biomes and guarded by a **named mini-boss**. The boss wakes when you get close: a boss bar shows its health to everyone within 40 blocks (each boss has its own bar, so two groups can fight the same kind of boss at once), and at half health it enters a second, angrier phase. A boss gets +50% health for each extra player within 48 blocks when it wakes (up to 3 extra). When it falls, everyone within 48 blocks of the killer shares the victory and its 10 levels of XP.

| Structure | Where | What's there | Boss |
|---|---|---|---|
| **Ruined Castle** (35×35) | plains, meadows, forests, windswept hills, snowy plains | Curtain walls with a wall walk, four round towers with skeleton archers, a gatehouse, a courtyard with a well and smithy, and a three-floor keep: throne room, barracks, and a treasury behind bars. | **The Hollow King** (wither skeleton): calls skeleton guards; at half health he gains Strength and Speed. Drops the **Hollow King's Blade**, maybe the **Hollow Crown**. |
| **Crypt** (31×31, 11 blocks underground) | dark forests, pale gardens, swamps, taiga, plains | A mausoleum with a spiral stair down to an entry hall, an ossuary, a tomb hall, a library of the dead (each with a spawner) and the lich's sanctum with the vault. | **Morvath the Lich** (stray): raises zombies and chills everyone nearby (Slowness, Darkness); at half health he drains life from close players to heal himself. Drops the **Lich's Phylactery** (a totem), maybe **Gravecaller**. |
| **Arcane Academy** (33×29) | forests, birch and flower forests, cherry groves, meadows | A library hall on a stone terrace, an observatory tower with a glass dome, an alchemy wing and a garden with a fountain. A trapdoor in the library floor leads to a **hidden archive**. | **Archmagus Seren** (evoker): Arcane Pulse lifts and hurts everyone close to her; at half health she summons vexes. Drops the **Archmagus Robe** and an elemental wand. |
| **Bandit Fortress** (35×31) | taiga, savanna, badlands, groves | A log palisade with four watchtowers manned by pillagers, the warlord's hall, barracks, a stable and a loot tent. | **Warlord Krell** (vindicator): blows the war horn to call pillagers; at half health he whistles for a ravager. Drops the **Warlord's Crossbow**, maybe **Krell's Cleaver**. |
| **Sun Temple** (33×37) | deserts, badlands | A stepped sandstone pyramid. A grand stair climbs the south face to a summit shrine; side tunnels lead into a pillared hall with husk spawners and the vault. | **Sehkara, the Sun Queen** (husk): Sandstorm blinds and slows everyone nearby; at half health she calls a scarab swarm (silverfish). Drops **Sunfang**, maybe the **Sun Crown**. |
| **Jungle Ziggurat** (31×31) | jungles, bamboo jungles | Overgrown terraces with vines and moss, a stair cut into the south face, and a temple on top. A ladder shaft drops from the temple into the hidden serpent hall. | **The Vine Warden** (bogged): Strangling Vines poisons and roots you, cave spiders join in; at half health it gains Resistance and Speed. Drops the **Serpent's Fang** trident, often a dinosaur egg. |
| **Frost Giant's Hall** (35×31) | snowy plains, snowy taiga, ice spikes, groves | A huge timber longhouse with a blue-fire hearth, feast tables, weapon racks and an ice throne, plus a storehouse, an open forge and a frozen pond. | **Jarnvald the Frostbound** (giant zombie with a mace): Frost Nova freezes and slows you, strays back him up; at half health he gains Strength and Speed. Drops **Frostbreaker** (a mace), maybe **Frostward Boots**. |
| **Witch Coven** (33×33, on stilts) | swamps, mangrove swamps | A coven hall and four witch huts on stilts above the water, joined by railed walkways. Ladders lead up from the water. | **Mother Grimsel** (witch): Hex weakens and poisons you and summons slimes; at half health she calls two more witches. Drops 3 **Coven Elixirs** (Strength II, Speed II, Regeneration II) and an elemental wand. |

Each boss also drops gold, emeralds or XP, and has a chance at a Seal of Paths, an emblem or a mount egg. Whoever lands the killing blow gets 10 XP levels, and the whole server hears about it. The chests in these places are richer than anywhere else (enchanted books, diamonds, seals, mount eggs).

Testing:
```
/locate structure rpg:castle_keep
/place structure rpg:crypt ~ ~ ~
/function rpg:admin/boss {id:"castle"}
```
The structures are `castle_keep`, `crypt`, `arcane_academy`, `bandit_fortress`, `sun_temple`, `jungle_ziggurat`, `frost_hall` and `witch_coven`; `admin/boss` spawns a boss 5 blocks in front of you (`castle`, `crypt`, `academy`, `fortress`, `temple`, `ziggurat`, `frost`, `coven`). The crypt digs 11 blocks down and the coven's stilts 3, so test those in a normal world, not a superflat one.

### Dragon lairs

Rare domed caves (about one every 700 blocks where their biome is), each with a wyrm asleep on a heap of gold. They are weaker than the Ender Dragon but still Lv 60 (about 700 health, more with friends).

| Lair | Where | Wyrm | Breath |
|---|---|---|---|
| **Ember lair** (lava pools, basalt) | badlands, stony peaks, windswept hills | **Vharzul the Ember Wyrm** (red) | fire: heavy damage |
| **Blight lair** (moss, mud, pools) | jungles, swamps, mangrove swamps | **Sythrax the Blight Wyrm** (green) | poison, and a lingering poison cloud |
| **Frost lair** (packed ice) | snowy slopes, frozen and jagged peaks, ice spikes, snowy plains, groves | **Ysolde the Frost Wyrm** (white) | frost: Slowness and freezing |

The wyrm wakes when you walk into its cave. It rises off its hoard and circles the chamber, breathing at whoever is nearest every few seconds. Every so often it dives at someone, and every third move it lands to bite whoever is in front of it and tail-swipe whoever is behind it. Hit it with bows and skills while it flies, and with everything you have when it lands. At half health it flies faster, lands for less time and breathes more often. The hoard chest always holds that lair's **dragon egg**; two smaller heaps have treasure chests. The wyrm drops scale mail (**Emberscale**, **Blightscale** or **Frostscale Mail**), maybe a fang weapon (**Emberfang**, **Blightstring**, **Rimefang**), gold, diamonds and a chance at a second egg.

Testing: `/place structure rpg:dragon_lair_red ~ ~ ~` (or `_green`, `_white`) and `/function rpg:admin/dragon {v:"red"}` (spawns a wyrm 6 blocks ahead; it circles around where it appeared).

### The ruined castle

Every world has exactly one, about 100 to 250 blocks from the world's centre, so it's a short walk from spawn. It's the future home of the story, so nothing hostile is placed in it. It's large (72 × 72 blocks):

- **Curtain walls** you can walk along, with four round corner towers (the north-east one has fallen), two square towers on the side walls, and breaches with rubble spilled through.
- **Gatehouse** with a raised portcullis. The road runs from the gate up to the great hall.
- **Outer bailey:** barracks with old bunks, stables, a smithy (anvil, blast furnaces, grindstone), a training yard and a well.
- **Inner ward,** through a second gate:
  - **Great hall:** a throne on a dais, pillars, long tables and a half-collapsed upper floor.
  - **Cellar dungeon** under the hall, down a stair in its corner, with a row of barred cells.
  - **Chapel** with stained glass and an altar.
  - **Library** full of bookshelves and lecterns.

A few chests hold supplies, lore and a chance at a tome.

For later story work, invisible markers stand at the places a quest can use. Each is tagged `rpg.story` plus `rpg.castle_<spot>`, where the spot is `gate`, `courtyard`, `well`, `hall`, `throne`, `chapel`, `library`, `dungeon`, `barracks` or `watchtower`. For example, `execute at @e[type=minecraft:marker,tag=rpg.castle_throne] run …` runs something at the throne.

Finding it: `/locate structure rpg:ruined_castle`. Only new chunks get it: in an existing world it appears only if the area where it would go hasn't been explored yet. Testing: `/place structure rpg:ruined_castle ~ ~ ~`.

## Backpacks

A data pack can't open a chest screen from an item, so a pack **swaps** instead: right-click it and its contents trade places with the top rows of your inventory (never the hotbar). Right-click again to swap back. Whatever is in those rows when you swap is what the pack holds.

| Pack | Slots | Swaps with | How to get it |
|---|---|---|---|
| Leather Pouch | 9 | your top inventory row | Crafted: string, leather, string / leather, gap, leather / three leather. You learn it the first time you pick up leather. |
| Backpack | 18 | your top two rows | Upgrade a pouch: hold it, put 8 leather in your off hand, sneak + right-click. Also in camps, markets and bandit camps. |
| Traveler's Pack | 27 | your whole inventory above the hotbar | Upgrade a backpack with 6 iron ingots the same way. Also in the castle treasury and crypt vaults. |

- Contents are kept in the world's save, keyed to the pack, so they survive death and travel with the item: hand a full pack to a friend and they get what's inside. The pack's tooltip shows how many stacks it holds.
- Sneak + right-click without the upgrade material shows what's inside.
- Hold the pack in your main hand or off hand. Packs can go inside other packs.
- `/function rpg:admin/give_packs` gives one of each.

## RPG enchantments

New enchantments in the vanilla style. They never show up at the enchanting table: enchanted books turn up in RPG structure chests (15% per chest), and every boss drops two. Apply them with an anvil as usual.

| Enchantment | Max | Goes on | Effect |
|---|---|---|---|
| Lifesteal | III | swords, axes, maces, spears, bows, crossbows, tridents | 6% chance per level on hit to heal 2 hearts |
| Bleed | III | same | Hits make the target bleed for 1 damage every half second, for 2-4 pulses |
| Frostbite | II | same | Hits slow the target (Slowness I/II for 2/4 s). Not with Fire Aspect |
| Stormcall | III | same | 7% chance per level for lightning to arc to up to 3 monsters within 5 blocks (4 damage each) |
| Executioner | III | melee weapons | +2 damage per level against targets at 30% health or less. Not with Sharpness, Smite or similar |
| Evasion | III | boots | 5% chance per level to dodge a hit from a mob or player |
| Retaliation | III | chestplates | Melee attackers take 1-1.5 damage per level, every hit. Not with Thorns |
| Ward | III | chestplates | After 8 seconds without taking damage, gain 2 absorption hearts per level |
| Wellspring | III | helmets | +1 mana per regeneration pulse per level. Not with Clarity |
| Clarity | III | helmets | -5% skill cooldowns per level. Not with Wellspring |
| Packleader | III | leggings | Your pet deals +15% damage per level (applies when you summon it or it levels up) |
| Forgefire | I | pickaxes | Raw iron, gold, copper and ancient debris drop already smelted. Not with Silk Touch |
| Insight | III | tools, fishing rods | +20% gathering-skill XP per level |
| Magnetism | II | leggings | Pulls dropped items to you from 5/8 blocks. Sneak to turn it off |
| Curse of Bloodlust | II | melee weapons | +1.5 damage per level, but every hit makes you hungry |

## Travel, rest and combat feedback

- **Waystones:** right-click a waystone's obelisk to discover it. Waystones that generated before the shrine update are rebuilt into shrines the first time their area loads; your discovered list is kept. Right-click any waystone you've found to open a list of the others and travel to one. Each trip costs 1 XP level (free in creative), and waystones recharge for 30 seconds after you use one. Only waystones generated after this update can be clicked; `/function rpg:admin/waystone` builds a working one a few blocks in front of you.
- **Home Waystone:** discovering your first waystone unlocks the recipe: an ender pearl on top, stone brick / compass / stone brick in the middle, three stone bricks on the bottom. Right-click it to build your personal waystone two blocks in front of you (it needs solid ground and a clear 1x4 space, and works in any dimension). Then:
  - every waystone's travel list has a **⌂ Home** button;
  - `/trigger home` takes you home from anywhere after standing still for 3 seconds (moving cancels it);
  - both cost 1 XP level and share the 30-second recharge;
  - right-clicking your home stone opens the travel list; sneak + right-click picks it back up;
  - placing another home waystone moves your home (the old pillar stays until you pick it up).
  `/function rpg:admin/give_home` gives one.
- **Well Rested:** sleeping in a bed gives +50% skill XP and class XP for the next 10 minutes of play. XP messages show "☾ rested" while it lasts, and chat tells you when it wears off.
- **Damage numbers:** class skill hits show the damage dealt in large numbers floating above the target. Colours: purple magic, aqua frost, yellow lightning, gold explosions, green arrows, white physical.

## Pets

Almost any non-human mob can become a pet: animals, spiders, creepers, blazes, ghasts, golems, fish and more. Humans and human-like mobs can't (zombies, skeletons, villagers, illagers, piglins, witches, vexes), and neither can bosses (Ender Dragon, Wither, Warden, Elder Guardian), copper golems, creakings or tadpoles.

- **Taming:** weaken the mob below 30% health, then look at it and tap right-click with a **honey bottle**. Each try uses one bottle. The chance is 30%, +4% per Combat level, +25% if it's below 10% health. If it works, you get a **Pet Charm**: a gold medallion with the mob's egg on its face (with the resource pack).
- **Summon / dismiss:** right-click the charm. One pet can be out at a time; summoning another sends the first one back. Sneak + right-click the charm to see its level, XP, health and damage. Whoever holds a charm can summon that pet, so you can trade pets with friends.
- **Fighting:** your pet follows you, attacks what you attack, and defends you when something hits you. Your class skills don't hurt it.
- **Healing:** tap right-click on your pet with a honey bottle to heal half its health. A dismissed pet heals fully after resting for a minute.
- **Fainting and reviving:** a pet that dies faints and returns to its charm. It recovers on its own after 3 minutes. **Royal Jelly** (2 honey bottles + a glistering melon slice, shapeless; the recipe unlocks when you tame your first pet) revives and fully heals your most recent pet at once.
- **Levels:** pets gain XP from kills made while they're out, by you or by them, and level up to 20. Each level adds 5% health and 4% damage. Base health and damage come from the mob itself, so an iron golem hits much harder than a rabbit.
- **Friendly fire:** you can't hurt your own pet. Your hits and arrows don't damage it, push it back or set it alight, and your skills already skip it.
- **Travel:** your pet comes with you through waystones and `/trigger home`. If you log off or get far away, it goes back to its charm.

Testing: `/function rpg:admin/give_pet_items` gives 8 honey bottles and 2 Royal Jelly.

## Dinosaurs

Four dinosaurs, built from display-entity models with walking legs:

| Dinosaur | Health | Hits for | Behaviour |
|---|---|---|---|
| Raptor | 20 | 5 | Fast, hunts in packs of up to 3, attacks on sight |
| Triceratops | 60 | 7 | Herds of up to 2, fights back when attacked |
| Stegosaurus | 50 | 6 | Herds of up to 2, fights back when attacked |
| **T-Rex** | 150 | 12 | World boss with a boss bar, attacks on sight. Only one near you at a time |

- **Where:** dinosaurs appear 20–40 blocks from players standing in **jungle, savanna or badlands** biomes, at most 4 within 80 blocks of you. They wander off (despawn) when nobody is within 96 blocks.
- **Taming:** raptors, triceratops and stegosaurus tame exactly like pets: weaken them below 30% health and feed a honey bottle. The T-Rex can't be tamed.
- **Dinosaur eggs:** raptors sometimes drop their egg (6%), triceratops and stegosaurus more often (8%), and a T-Rex always drops one. Fossilized **random eggs** also turn up in Excavation treasure and in ancient ruins chests. Hatch them in an Incubator (see [Nursery](#nursery)). A random egg is usually a raptor, triceratops or stegosaurus, with a 5% chance of a **T-Rex**, the only way to get one as a pet.
- **As pets:** dinosaur pets work like every other pet (charm, healing, fainting, Royal Jelly, levels), walk with animated legs and are smaller than the wild ones.

Testing: `/function rpg:admin/give_dino_eggs` gives one egg of each kind (hatch them in the [Nursery](#nursery)), and `/function rpg:admin/spawn_dino {sp:"raptor"}` spawns one in front of you (`raptor`, `triceratops`, `stegosaurus`, `trex`).

## Nursery

Flying mounts and dinosaurs both start as eggs. Keep the egg warm until it hatches, then feed the baby until it grows up.

- **Eggs:** griffin eggs turn up in warrior shrines, bandit camps, pillager outposts and woodland mansions; drake eggs in mage shrines, wizard towers, bastions, end cities and Nether fortresses; hawk eggs in hunter shrines, camps, jungle temples and fletcher houses. Ancient ruins can hold any of them. Dinosaur eggs come from dinosaurs, Excavation and ancient ruins (see [Dinosaurs](#dinosaurs)). You can't tell which dinosaur a fossilized egg holds until it's in the Incubator.
- **Incubator:** crafted from 3 glass (top), copper ingot, campfire, copper ingot (middle) and 3 hay blocks (bottom). You learn the recipe the first time you pick up an egg. Place it like a block. Right-click it with an egg to put the egg in, and with fuel to warm it. Right-click with anything else to see how it's doing, and sneak + right-click with an empty hand, or sneak + hit it, to pick it up (the egg comes with it, but its warmth progress is lost). The label above it shows the egg, its progress, whether it's warm and how long the fuel lasts.
- **Fuel:** coal or charcoal (1 minute), dried kelp block (2 minutes), blaze rod (2½ minutes) or coal block (10 minutes). It holds up to 20 minutes of heat. An egg needs **10 minutes of warmth** to hatch. A cold egg doesn't spoil; it just stops until you add more fuel.
- **Hatching:** the egg pops out as a Pet Charm ("Baby Griffin" and so on). It belongs to whoever put the egg in. Summon it with the charm like any pet.
- **Babies:** a baby follows you around and can't fight or be hurt. Right-click it with food to feed it: **meat** for raptors, T-Rexes and all three mounts (raw or cooked beef, pork, mutton, chicken, rabbit, cod or salmon), **plants** for triceratops and stegosaurus (wheat, carrots, potatoes, beetroot, apples, melon slices, sweet or glow berries, hay blocks). Right-click with anything else to see how full it is and how close it is to growing. A full baby grows while it's out; a hungry one stops growing and tells you it's hungry.
- **Growing up:** after about **15 minutes** of being fed it becomes a juvenile (bigger), and after about **35 minutes** in all it's grown. A grown dinosaur becomes a normal dinosaur pet. A grown mount's charm becomes a [Mount Charm](#classes-phase-2) that calls it to ride.

Testing: `/function rpg:admin/give_nursery` gives an Incubator, one egg of each kind, coal, beef, wheat and a Mount Charm for each flying mount. `/function rpg:admin/hatch_now` makes the nearest egg hatch in a few seconds, and `/function rpg:admin/grow_now` moves your baby to the next stage.

### Editing the dinosaur models in Blockbench

Each dinosaur is a body model plus one model per leg. The legs are separate so they can swing. A model saved as `art/dino_models/<species>_<part>.json` replaces the built-in part. The build prints `custom dinosaur models: ...` so you can see which of your files it used. Delete your file to go back to the original.

1. Run `python dinos.py starter`. It writes the current models to `art/dino_models/starter/assets/rpg/models/item/` (for example `trex_body.json` and `trex_leg0.json`), laid out like a resource pack so Blockbench finds their colour texture.
2. In [Blockbench](https://www.blockbench.net/) (free), choose **File → Open Model** and pick a starter file. You can also paint your own texture: Blockbench can create one, or use **Create Texture** with a template.
3. Edit it. Keep these rules or the model will sit in the wrong place:
   - **Body:** stands on the floor grid (y = 0), centred on the grid's middle (x 8, z 8), with the **head toward north** (-z, the side the compass marker in the bottom left calls N).
   - **Legs:** the **hip is at (8, 0, 8)** and the leg hangs down **below** the floor. The leg swings around that point. Where each hip sits on the body is set in `dinos.py` (the `"legs"` entries, in the same pixels as the body: x/z measured from the centre, y from the floor).
   - **Size limit:** Minecraft only draws models within -16..32 sideways and -24..24 up/down from the floor in Blockbench, so the build stops with a message if a model is bigger. Model at a comfortable size, and set the in-game size with the species `"scale"` in `dinos.py`.
4. Choose **File → Export → Export Block/Item Model** and save it as `art/dino_models/trex_body.json` (or whichever part it is). Put your texture PNGs next to it or in `art/dino_models/textures/`. Each texture's file name must match the name in the Textures panel.
5. Run `python build.py`, copy `dist/rpg_skills_resources.zip` to your resource packs, then press **F3+T** in game to reload. If only the resource pack changed, you don't need to reinstall the data pack.

You can change any part on its own. The Pet Charm icon is assembled from the body and legs automatically and set on the gold medallion.

## Animations

Nearby players can see these too.

| When | What you see |
|---|---|
| Gathering skill level up | A ring of light bursts outward, a spiral in the skill's colour, and "Mining 5" floats up over your head |
| Class level up | A ring of light and "Class Lv 12" floating up |
| Picking a class | Your emblem rises and spins above your head, then bursts; a spiral in the class colour |
| Choosing a path | The seal rises and spins, with a ring of sparks and a spiral in the class colour |
| Using a Tome of Forgetting | The book spins above you in a swirl of portal particles |
| Learning a recipe book | The book spins above you and enchanting glyphs pour into you |
| Second Wind, bonus/treasure catch, dig/harvest treasure | A short floating label ("✦" pops off the treasure drop) |
| Minion working | Each time it works, an item drops into its barrel (only when a player is within 24 blocks) |
| Minion asleep | Little "z"s drift up from the golem |
| Minion assigned | A ring of copper sparks |
| Sky Mount | The creature grows in when summoned and shrinks away when it leaves |
| Sky Mount flying | Hovers with slow wingbeats, flaps harder to climb, glides on a dive, banks into turns and tips its nose up or down (`anim.py`) |
| Lair wyrm | Flaps and glides while it circles, banking into the turn; tucks its wings to dive; folds them and breathes slowly on its hoard |
| Dinosaurs | Head and tail swing and the body rocks with each step; standing still, it breathes slowly |
| Winged hatchling | Now and then stretches its folded wings out and folds them again |

The animations are display entities that remove themselves after a few seconds (`fx.py`; `/function rpg:admin/uninstall` clears any left over). The item a minion drops is for show; what lands in the barrel still comes from the station's loot table.

## Tuning or rebuilding

All XP values, level thresholds, perk numbers and descriptions are in the tables at the top of `build.py`. After editing them, rebuild:

```
python build.py <path-to-vanilla-generated-data>
```
The vanilla data path is only needed to regenerate the crop loot tables and check block and mob IDs. Without it, the build keeps the crop loot tables from the last build.

### Art

The Sky Mount creatures are 3D models built from boxes in `mounts.py` (body + two wings each, with a palette texture; the dragons come from one function in three colours). Edit the box lists there and rebuild.


The textures come from two sprite sheets in `art/`. Each sheet has a `.psp` (Pixel Studio project) and a `.png`:

- **`icons_16`** (128×48, 16×16 cells):
  - Row 1: mining, woodcutting, excavation, farming, fishing, combat, warrior, mage.
  - Row 2: hunter, staff, the copper, iron, gold, diamond and netherite minions, then the warrior emblem.
  - Row 3: mage emblem, hunter emblem, first-job seal, second-job seal. The rest of the row is spare.
  - An empty cell falls back to the code-drawn placeholder.
- **`golems`** (256×64): the copper golem texture in its copper, iron, gold and diamond versions, left to right. These replace the vanilla fresh, exposed, weathered and oxidized golem textures.

To change the art:

1. Edit the `.psp` in Pixel Studio.
2. Save it as PNG over the `.png` with the same name.
3. Rerun `build.py`. It cuts the sheets into the resource pack.
4. Copy the new resource pack zip, then press F3+T in game to reload it.

`placeholder_art.py` regenerates the original placeholder drafts if you ever want them back. Pass it the vanilla `copper_golem.png` to redraw the golem sheet.

## Perks

| Lv | Mining | Woodcutting | Excavation | Farming | Fishing | Combat |
|---|---|---|---|---|---|---|
| 2 | +10% speed | +10% speed | +10% speed | 10% double crops | 10% bonus fish | +0.5 dmg |
| 3 | 10% double drops | 10% double logs | 10% double drops | Auto-replant | +1 Luck | +1 heart |
| 4 | +20% speed | +20% speed | Treasure 3%, +20% | Harvest treasure 3% | 5% treasure | +1 dmg |
| 5 | Wood pick mines iron tier, 35% double | **Tree felling**, 35% double | 35% double, 5% treasure | 35% double crops | 35% bonus fish | Bloodlust (regen on kill) |
| 6 | Night vision underground | Felling replants sapling | +30% speed | 3x3 hoe harvest | +2 Luck | +2 hearts |
| 7 | **3x3 area**, +30% | +30% speed | **3x3 area dig** | Treasure 6% | 10% treasure | +1.5 dmg, KB resist |
| 8 | 50% double | 50% double logs | 50% double, 8% treasure | 50% double crops | 50% bonus fish | Second Wind |
| 9 | **5x5 area**, +40% | +40% speed | +40% speed | 5x5 hoe harvest | Water breathing | +3 hearts |
| 10 | Area mining costs no durability | Felling costs no durability | **5x5 area dig** | Fertile aura | 15% treasure, +3 Luck | +2 dmg, stronger Bloodlust |

XP to reach each level (total): 100 · 300 · 650 · 1,200 · 2,000 · 3,200 · 5,000 · 7,500 · 11,000.
