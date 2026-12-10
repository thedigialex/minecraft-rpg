# Roadmap

What's done, what might come next, and what's known to be rough. Ideas and bug reports from play-testing are welcome: open an issue.

## Done

- Gathering skills 1–10 with perks, specializations at levels 5 and 10.
- Warrior, Mage and Hunter: base skills, two path choices, 72 path skills, talent ranks, loadouts, Tome of Forgetting.
- Copper-golem minions and work stations, five tiers.
- Recipe books hidden in vanilla chests.
- 16 generated structures, mage wands.
- Waystones, Home Waystone, Well Rested, floating damage numbers.
- Pets, first version: tame with honey, Pet Charms, summon/dismiss, healing, fainting and Royal Jelly, levels 1–20.
- Dinosaurs, first version: raptor, triceratops, stegosaurus and a T-Rex world boss in jungles, savannas and badlands; tameable, and hatchable from eggs.
- Great structures with mini-bosses: Ruined Castle (The Hollow King), Crypt (Morvath the Lich), Arcane Academy (Archmagus Seren) and Bandit Fortress (Warlord Krell), Sun Temple (Sehkara), Jungle Ziggurat (The Vine Warden), Frost Giant's Hall (Jarnvald) and Witch Coven (Mother Grimsel).
- Class levels to 100 with stat points and Mastery at Lv 60 and 80; monster levels 1-80 by distance, biome, depth and dimension; class XP by monster level; fixed boss levels.
- Elite monsters, loot and XP by monster level, maps to great structures, night and storm levels, food buffs, dig sites with lore pages.
- Nursery: mount and dinosaur eggs, a fuelled Incubator, babies that follow you and grow when fed; grown flying mounts are called from their Mount Charm (the Sky Horn was retired). Pet charms show a gold medallion.
- Backpacks, first version: Leather Pouch, Backpack and Traveler's Pack (9/18/27 slots) that swap with your top inventory rows, upgraded in place; contents stay with the pack.
- RPG enchantments, first batch: 15 enchantments (on-hit, defence, class-themed, utility and one curse), found as books in RPG chests and boss drops.
- Dragon lairs: Ember, Blight and Frost wyrms (Lv 60) that circle, dive, breathe and land to fight over a gold hoard holding their egg; the eggs hatch dragon mounts that are bigger, faster and breathe. Mount parts now ride with the mount, so riders sit behind the shoulders instead of trailing into the head.

## Future plans (may or may not happen)

This is a wish list, not a promise. Things get built when there's time, roughly in this order.

### 1. Bosses
Eight mini-bosses guard the great structures (see the README). Next: full bosses: big named enemies with a boss bar, attack phases (for example, summons adds at half health, enrages near the end) and their own loot tables. Each boss drops something you can't get anywhere else: a unique weapon, a wand, or a trophy. Mini-bosses already scale their health with nearby players, have their own boss bars and share the victory; full bosses would do the same.

### 2. Dungeons
Multi-room structures that generate underground or in the Nether and End, built from jigsaw pieces so every run is a little different. They'd have traps, locked doors opened by keys found deeper inside, mob spawner rooms, and a boss room at the end. A dungeon resets for each new player who enters it, so everyone gets the loot.

### 3. New mobs
New enemies made from vanilla mobs with new gear, abilities and display-entity parts: bandit archers and captains, cultists that cast spells, armoured skeleton knights, swamp witches' familiars, and **elite** versions of normal mobs (rare, glowing, named, tougher, better drops). Mobs would appear around the existing structures and in the new dungeons.

### 4. Quests
A **bounty board** in villages and at camps with daily jobs ("kill 10 spiders", "bring 32 wheat", "find the bandit camp to the north"), plus longer quest chains from named villagers. Rewards: XP, coins, rare items and titles. A quest log page in the RPG menu tracks progress.

### 5. Story
A storyline that ties the bosses together: lore books, tablets in ruins and villager dialogue that slowly reveal who the bosses are and why they're here. Each boss is a chapter; beating one points you toward the next. The ending unlocks a final boss and a special reward.

*Started:* the **ruined castle** near spawn (one per world) is the story's home. Story markers (`rpg.castle_<spot>`) stand at its throne, hall, chapel, library, dungeon and other spots, ready for NPCs, dialogue and quest triggers.

### 6. More for pets
The first version is in (see the README). Next: a special ability per mob family (spiders web enemies, blazes throw fire, bears roar), a Pets page in the RPG menu, renaming, a second pet slot, and utility pets (a fox that finds treasure, a parrot that marks nearby ores).

### 7. More dinosaurs
The first four are in (see the README). Next: **riding** the big ones, more species (pterosaurs, ankylosaurus, brachiosaurus), rare "lost world" structures with nests, and a lab station that revives fossils dug up with Excavation.

### 8. Backpacks
The first version is in (see the README). Next: wearing a pack on your back, a dyeable colour, a pickup filter that sends chosen items straight into the pack, and an enchanted pack tier.

### 9. RPG enchantments
The first batch is in (see the README). Next: enchantments only one class's gear can take, more curses with an upside, damage numbers for bleed and chain lightning, and recipe-book pages that point to where each one is found.

### Other ideas
- **Discovery XP:** XP and a title card the first time you enter each biome or find each RPG structure.
- **Titles:** earned for milestones (max a skill, beat a boss, find every waystone), shown before your name in chat and the tab list.
- **Gear rarity:** common to legendary drops with random bonus stats and coloured names.
- **More classes:** Rogue (stealth, poisons, backstabs) and Cleric (healing and holy magic), using the same path system.
- **Parties:** group up with friends to share quest progress and XP from kills nearby.
- **World events:** a blood moon night with stronger mobs and better loot, wandering merchant caravans, meteor showers that drop rare ores.
- **Professions:** cooking (buff foods), alchemy (custom potions) and smithing (upgrade gear) as new skills.
- **Codex:** an in-game book that fills in as you meet mobs, bosses, structures and items.
- **Hand-drawn art** to replace the remaining placeholder icons.

## Known issues

- Waystones that generated before the waystone update can't be clicked. New ones can, and `/function rpg:admin/waystone` builds a working one.
- The recipe-book chest loot replaces some vanilla chest tables, so another data pack that also changes those tables will conflict with it.
- Damage numbers only show for class skills, not ordinary sword swings or bow shots.
- Waystone clicks, the Home Waystone, Well Rested and pets were tested with scripted stand-ins, not yet in a full multiplayer session.
- A pet is its mob riding an invisible wolf, so it moves like a wolf, and some mobs may not animate their legs while it walks.
- The great structures and their bosses were tested with scripted stand-ins and placed on a flat test world. How they sit on real hills, and how hard the fights feel, still need play-testing.
- The Nursery was tested with scripted stand-ins. Clicking the Incubator and babies, feeding, and Mount Charms haven't been tried by a real player yet. Assist XP, party-scaled boss health and the mob-farm guard also need a real multiplayer session. The dragon wyrms' dives, bites and breath on players, and riding a dragon, have only been tested with stand-ins (no player on the test server).
- Class levels 51-100, stats and monster levels were tested with scripted stand-ins. The XP curve and how hard Lv 60-80 monsters hit still need play-testing. World spawn is assumed to be near 0,0.
- Dinosaurs were tested with scripted stand-ins only. Their models may sit a little high or low, or clip into the ground on slopes, until they've been looked at in game.
- Backpacks and RPG enchantments were tested with scripted stand-ins (mobs wearing the gear, minecarts in place of a player's inventory). Right-clicking a pack, Ward, Wellspring, Clarity, Insight and Packleader on a real player still need a play-test. Monsters killed by Bleed or Stormcall don't count as your kill for skill XP.
