# Talent system design (draft for review)

Nothing here is built yet. Items marked **(decide)** are my defaults; change anything you like.

## 1. Class levels and paths

- **Max class level: 50** (was 30). The XP curve keeps its shape, so Lv 50 needs about 2.8× the XP of Lv 30.
- **Lv 1–9: Base tier.** Every class starts with 3 base skills at rank 1.
- **Lv 10: Path I.** Right-click your tier-1 seal and a menu asks you to pick **1 of 3 paths**. Each path gives 3 new skills (rank 1) and 2 buffs (rank 0), and its name becomes your job title.
- **Lv 30: Path II.** Same again with your tier-2 seal: pick 1 of 3 more paths.
- **(decide)** Path II choices are the same 3 whatever you picked at Lv 10, so any Path I can combine with any Path II (9 builds per class). Making them depend on Path I would mean 27 sets per class.

## 2. Skill points and ranks

- **You get 1 point per class level-up.** Each point goes to the tier that level belongs to and can only be spent there:

  | Levels | Points | Spent on | Ranks available |
  |---|---|---|---|
  | 2–9 | 8 | 3 base skills (rank 1→5) | 12 |
  | 10–29 | 20 | 3 Path I skills (1→5) + 2 Path I buffs (0→5) | 22 |
  | 30–50 | 21 | 3 Path II skills (1→5) + 2 Path II buffs (0→5) | 22 |

  There are always fewer points than ranks, so two players at the same level end up different.
- **Each skill rank above 1:** +15% power (damage, healing, duration or radius) and −6% cooldown.
  - Rank 5 = +60% power and −24% cooldown.
  - This replaces today's "Charge/Blink scale with class level" rule.
- **Buff ranks** are flat bonuses per rank, for example +1 armor per rank.

## 3. Skill loadout (new menu)

- You can know up to 9 skills (3 base + 3 Path I + 3 Path II), but **only 3 are equipped**. Right-click casts the selected skill; F cycles through the 3 equipped skills only.
- **`/trigger rpg.menu` → Skills** opens a new page. Each known skill shows its rank and a short description, with buttons:
  - **[+]**: spend a point;
  - **[1] [2] [3]**: put the skill in that slot.

  The header shows your unspent points per tier.
- You can change your loadout at any time for free. Only skill points are locked in.
- **(decide)** **Sky Mount leaves the skill list.** At Lv 30 every class gets a **Sky Whistle** item: right-click it to summon or dismiss your mount. It doesn't take a loadout slot, and hunters no longer cast it by drawing the bow.

## 4. Respec: Tome of Forgetting

- A rare written-book item found in chests:
  - stronghold library 15%;
  - ancient city, end city and woodland mansion 10%;
  - bastion treasure 8%.
- Right-click it, then right-click again within 5s to confirm. It's used up and:
  - refunds every class skill point (skills go back to rank 1, buffs to rank 0);
  - clears both path choices, so you pick again from the menu (no new seals needed; your level already qualifies);
  - clears your gathering specializations.
- `/function rpg:admin/give_class_items` will include one for testing.

## 5. Paths and skills

> **Superseded.** This was the first draft. The final roster (4 skills per path, typed single / area / movement / buff) is in README.md under *Every skill*, generated from classes.py.

Mana costs and cooldowns are first guesses; I'll balance them while building. Skills marked *(existing)* already exist and move into their slot.

### Warrior
**Base:** Cleave *(existing)* · Charge *(existing)* · Shield Wall *(existing)*

| Path I (Lv 10) | Skills | Buffs (per rank) |
|---|---|---|
| **Knight**, defender | **Shield Bash**: knock back and stun (Slowness V) the target · **Taunt**: nearby mobs target you; you get Resistance I · **Bulwark**: absorption hearts for you and allies near you | +1 armor · +4% knockback resistance |
| **Berserker**, all-out offense | **Whirlwind**: spin for 3s, hitting everything around you · **Bloodrage**: costs 3 hearts; Strength II and lifesteal for 8s · **Leap Slam**: jump forward and hit the landing area | +3% attack speed · +4% damage below half health |
| **Warlord**, battlefield control | **War Cry**: allies get Strength, enemies Weakness · **Rally Banner**: place a banner that gives Regeneration nearby for 10s · **Ground Slam**: Slowness III to everything around you | +1 max health heart · +2% damage per ally nearby |

| Path II (Lv 30) | Skills | Buffs |
|---|---|---|
| **Paladin**, holy | Holy Smite *(existing)* · **Consecration**: holy ground that burns undead and heals you · **Divine Shield**: 3s of invulnerability | +1 heart · +5% healing received |
| **Juggernaut**, unstoppable | **Earthquake**: a shockwave in a line ahead · **Titan Form**: grow to 1.5× size with +reach and knockback resistance for 10s · **Avalanche**: a long Charge that knocks everything up | +1 armor toughness · +3% knockback resistance |
| **Blademaster**, precision | **Blade Storm**: 5 rapid hits on your target · **Execute**: big damage to targets under 30% health · **Riposte**: block the next hit and strike back | +3% crit-like bonus damage · +3% attack speed |

### Mage
**Base:** Firebolt *(existing)* · Frost Nova *(existing)* · Blink *(existing)*

| Path I (Lv 10) | Skills | Buffs |
|---|---|---|
| **Pyromancer** | **Fireball**: an exploding bolt (no block damage) · **Flame Wave**: a cone of fire · **Living Bomb**: the target explodes after 3s | +5% fire damage · burning enemies take +3% damage |
| **Cryomancer** | **Ice Lance**: piercing; extra damage on slowed targets · **Blizzard**: area Slowness and damage for 6s · **Frost Armor**: attackers get slowed | +5% frost damage · +1 armor |
| **Stormcaller** | **Chain Lightning**: jumps to 4 targets · **Thunderclap**: a lightning strike where you look · **Static Field**: zaps nearby enemies every second for 6s | +5% lightning damage · +3% movement speed |

| Path II (Lv 30) | Skills | Buffs |
|---|---|---|
| **Archmage** | Meteor *(existing)* · **Arcane Barrage**: 5 homing bolts · **Time Warp**: slows all enemies near you; your cooldowns tick twice as fast for 5s | +10 max mana · +4% spell damage |
| **Necromancer** | **Raise Dead**: summon 2 skeleton allies for 30s · **Life Drain**: damage the target and heal yourself · **Bone Shield**: absorption hearts that grow with kills | +1 summon duration step · +3% lifesteal on spells |
| **Elementalist** | **Elemental Storm**: fire, ice and lightning on an area · **Summon Elemental**: a snow golem or blaze ally (by biome) · **Prism Shield**: reflect projectiles for 5s | +3% all spell damage · +1 mana regen step |

### Hunter
**Base:** Power Shot *(existing)* · Volley *(existing)* · **Evasive Roll** (new): dash backward and gain Speed

| Path I (Lv 10) | Skills | Buffs |
|---|---|---|
| **Ranger** | Explosive Arrow *(existing)* · **Piercing Shot**: the arrow passes through enemies · **Camouflage**: invisible until your next shot; that shot deals bonus damage | +0.5 arrow damage · +2% movement speed |
| **Trapper** | **Snare Trap**: a cobweb trap · **Poison Arrow**: Poison II · **Bear Trap**: roots and damages the first mob that steps on it | +1 trap duration step · +5% damage to slowed targets |
| **Beastmaster** | **Call Wolves**: 2 wolf allies for 30s · **Hawk Eye**: mobs near you glow for 10s · **Feral Bond**: you and your pets get Strength and Regeneration | +1 pet health heart · +3% pet damage |

| Path II (Lv 30) | Skills | Buffs |
|---|---|---|
| **Marksman** | Rain of Arrows *(existing)* · **Headshot**: a long-range, very high-damage shot · **Mark Target**: the target takes +25% damage from everyone | +0.5 arrow damage · +3% damage at long range |
| **Shadow Stalker** | **Shadow Step**: teleport behind the target · **Smoke Bomb**: Blindness to enemies, invisibility for you · **Assassinate**: big damage from behind | +3% movement speed · +4% damage from behind |
| **Wild Warden** | **Summon Bear**: a polar bear ally for 30s · **Vine Grasp**: roots enemies in an area · **Nature's Blessing**: heal yourself and allies around you | +1 heart · +1 regeneration step |

**Count:** 63 skills in total. 13 already exist; about 50 are new.

## 6. Gathering specializations

At Lv 5 and Lv 10 of each gathering skill, pick 1 of 2. The current perks stay.

| Skill | Lv 5 | Lv 10 |
|---|---|---|
| Mining | **Prospector**: +15% double ore drops · **Tunneler**: area mining costs no hunger | **Geologist**: 3% chance of gems from stone · **Demolitionist**: line mode reaches 4 blocks farther |
| Woodcutting | **Lumberjack**: +15% double logs · **Arborist**: felled trees drop extra apples and sticks | **Forester**: felling replants and bonemeals the sapling · **Timber Titan**: Haste II while holding an axe |
| Excavation | **Archaeologist**: +5% treasure · **Earthmover**: +20% shovel speed | **Relic Hunter**: treasure can roll rare loot · **Landscaper**: area digging costs no durability |
| Farming | **Harvester**: +15% double crops · **Green Thumb**: fertile aura starts now (at half speed) | **Rancher**: breeding gives double XP and sometimes twins · **Botanist**: harvesting bonemeals the crops around it |
| Fishing | **Angler**: +15% bonus fish · **Treasure Diver**: +5% treasure | **Sea Legs**: Dolphin's Grace and Conduit Power while holding a rod · **Lucky Lure**: +2 Luck and faster bites |
| Combat | **Brawler**: +1 attack damage · **Survivor**: +2 hearts | **Executioner**: kills give Strength I for 5s · **Bulwark**: Resistance I below half health |

When you reach Lv 5 or 10, a chat message with clickable buttons asks you to pick. You can also pick on the menu's Skills page.

## 7. Existing characters (migration)

- Your class and class level are kept. You get the skill points your current level has earned, unspent.
- Old jobs map to paths: Knight → Knight, Paladin → Paladin, Ranger → Ranger, Marksman → Marksman, Archmage → Archmage.
  - Sorcerer has no direct match, so a Sorcerer picks a Path I from the menu.
  - Anyone below Lv 30 who already has a final job keeps the Path II skills for free.
- Your loadout starts with your first 3 skills.
- Old seals still work as the "choose your path" items.

## 8. Build order (decide)

The whole system is far too big to build and test in one go, so I'd build it in this order:

1. **Framework:**
   - Lv 50 and the XP curve;
   - points and ranks;
   - the loadout menu;
   - the path-choice menu;
   - the Tome of Forgetting;
   - the Sky Whistle;
   - migration;
   - the gathering specializations;
   - **Warrior complete** (all 21 skills), so you can play-test how it feels.
2. **Mage** complete.
3. **Hunter** complete.

After each step you play-test, and we adjust numbers before starting the next class.
