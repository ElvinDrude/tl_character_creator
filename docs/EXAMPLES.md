# Rules examples register

Every worked example on the current rules pages (superseded pages left out),
and the test that checks it, or why none does. Generated from
`examples.yaml` by `python -m tl_character_creator.extract.examples`: edit
that file, not this one.

| Status | Meaning | Count |
| --- | --- | --- |
| tested | a test asserts the example's numbers or outcome | 118 |
| partly tested | a test covers part of it (the note says which part isn't) | 16 |
| untested | the app models it, but no test checks the example (the note sketches one) | 0 |
| **fails** | the app gives a different answer from the example | 0 |
| not built | character building the app doesn't model (yet) | 31 |
| out of scope | in-play mechanics, GM, monsters, money, crafting, old rules, flavour | 483 |
| | total | 648 |

## Doubtful examples

Examples that look wrong against their own page, another page, or a ruling.

| Example | Section | Doubt |
| --- | --- | --- |
| [61-3](https://www.bathlarp.co.uk/pages/61) | Path of Balance / Regrow <n> | Says 'After 15 minutes' but Regrow's text says 'Regrowth takes 5 minutes' (61-4 uses 5). https://www.bathlarp.co.uk/pages/61, 'Regrow <n>'. |
| [68-1](https://www.bathlarp.co.uk/pages/68) | Seasonal Sect / Nature Gift <n> | Copied from Life (493): says 'Life Gift', and Cal casts Life-list miracles (Heal Life, Bless) though a Nature Gift recipient must follow the Path of Nature (restriction 5). |
| [72-3](https://www.bathlarp.co.uk/pages/72) | Acquire the Base Item / Potions | https://www.bathlarp.co.uk/pages/72 'Acquire the Base Item': the table puts potion levels 5-9 at Normal (Quick Reference: Common '1 Level 0-9'), so a level 6 potion needs Normal, not Superior, ingredients. |
| [72-5](https://www.bathlarp.co.uk/pages/72) | Acquire the Base Item / Scrolls | https://www.bathlarp.co.uk/pages/72 'Acquire the Base Item': Scroll levels 5-9 are Normal/Common ('1 Level 0-9'), so a level 7 scroll needs Normal, not Superior, paper and ink. |
| [72-8](https://www.bathlarp.co.uk/pages/72) | Embed the Spell or Miracle / Potions | https://www.bathlarp.co.uk/pages/72 'Embed', Potions: Fire Skin 4 is level 3 on the Fire list, so (3+1) = 4 days and half of 4 = 2 Mana, not 5 days and 3 Mana. |
| [72-12](https://www.bathlarp.co.uk/pages/72) | Embed the Spell or Miracle / Single Use | https://www.bathlarp.co.uk/pages/72 'Embed the Spell or Miracle': time is (level + 1) days and Blade Sharp 1 is level 1 (Earth), so 2 days, not 1. |
| [72-18](https://www.bathlarp.co.uk/pages/72) | Embed the Spell or Miracle / Daily | https://www.bathlarp.co.uk/pages/72 'Acquire the Base Item' table and Quick Reference: Daily needs at least Superior quality (Common/Normal: N/A), so a Common Staff can't hold a Daily Heal Wounds 14. |
| [72-20](https://www.bathlarp.co.uk/pages/72) | Embed the Spell or Miracle / Permanent | https://www.bathlarp.co.uk/pages/72 'Acquire the Base Item': Permanent needs Masterwork (Superior: '-' / N/A), so a Superior ('Uncommon') glove can't hold a Permanent Dexterity 1. |
| [72-27](https://www.bathlarp.co.uk/pages/72) | Notes | https://www.bathlarp.co.uk/pages/72 'Acquire the Base Item': Mass Heal Wounds 4 is level 5 (Order), above a Ubiquitous scroll's levels 0-4, yet it's counted among his ubiquitous scrolls. |
| [72-31](https://www.bathlarp.co.uk/pages/72) | Upgrading/Downgrading/Destroying Magic Items | https://www.bathlarp.co.uk/pages/72 'Upgrading/Downgrading': the Order list has no Heal Wounds 8 (4, 9, 14), and the loss should be the difference (Daily HW9 2 or HW4 1 vs HW14 2), not the full 2 Standing. |
| [73-2](https://www.bathlarp.co.uk/pages/73) | Creating Rituals | https://www.bathlarp.co.uk/pages/73 'Modifying Rituals': a character can modify a ritual 'up to twice his ritual skill level', i.e. 6 for Magic Ritual 3, not 8. |
| [73-3](https://www.bathlarp.co.uk/pages/73) | Creating Rituals / Caster | https://www.bathlarp.co.uk/pages/73 'Modifying Rituals': twice Magic Ritual 5 is 10, not 12 (Nefar's example, skill 12 for a level 24 ritual, follows the twice rule). |
| [73-11](https://www.bathlarp.co.uk/pages/73) | Concurrent Castings / All Ritual (same caster) | https://www.bathlarp.co.uk/pages/73 'Concurrent Castings': Magma casts the ritual but the example says 'Iussis has a sharper, flamey sword' (name slip). |
| [73-13](https://www.bathlarp.co.uk/pages/73) | Casting Damage | https://www.bathlarp.co.uk/pages/73 'Casting a Ritual': it 'takes Level + 1 minutes to cast', so a level 6 ritual takes 7 minutes, not 5. |
| [73-16](https://www.bathlarp.co.uk/pages/73) | Casting Damage / Talismans and Holy Symbols | https://www.bathlarp.co.uk/pages/73 'Talismans and Holy Symbols': 129 Life damage, but only 3 x 30 = 90 is assigned to the sacrifices; the other 39 isn't placed. |
| [77-2](https://www.bathlarp.co.uk/pages/77) | CP Reductions and Other Benefits | Confirmed by the user (2026-12-27): a mistake on the Guilds page. The Elf table (533) has Furs/Leather Specialisation at 6 CP for a Warrior, so the Guards' half is 3, not the example's base 3 -> 1. |
| [82-5](https://www.bathlarp.co.uk/pages/82) | Freedom / Bonuses | Confirmed by the user (2026-12-27): a mistake on the Temples page; Speak with Dead 1 is level 1. Speak with Dead 1 is level 1 on the Necromancy table (221), not level 0; at +2 it would be level 3 = 36 CP (72 doubled), not 27/54. Page 82, Temple of Freedom bonuses. |
| [87-4](https://www.bathlarp.co.uk/pages/87) | Sacrifice | Rule text lowers Death Threshold by 1 first, then sets Life to minus Death Thresholds: 2-1 = 1 gives -1, not -2; at -2 with DT 1 he'd already be dead (531: dies below -(DT+Willpower)). Page 87, Sacrifice. |
| [219-2](https://www.bathlarp.co.uk/pages/219) | Weather Sect / Nature Gift <n> | Copied from Life (493): says 'Life Gift', and Cal casts Life-list miracles (Heal Life, Bless) though a Nature Gift recipient must follow the Path of Nature (restriction 5). |
| [221-3](https://www.bathlarp.co.uk/pages/221) | School of Necromancy / Bind the Soul <n> | Body Points 13 chest / 6 others for 20 Life round down; The System (787, 'Life Points, Body Points') rounds up (14/7). From -10, over 40 (not 50) Life would fully heal. |
| [502-4](https://www.bathlarp.co.uk/pages/502) | Undead (new) / Innate Necromantic Spell (5 x ‘Learn Spell’ Base Race (Mage) skill points or 5 x (level + 1) points) | Fear 1 / Fear 2 are levels 1 / 3 (Necromancy 221), so 5 x (level+1) gives 10 + 20 = 30, not 5 + 10 = 15; 496-8 prices Death Fear 1 (level 1) at 10. Page 502, Innate Necromantic Spell. |
| [502-5](https://www.bathlarp.co.uk/pages/502) | Undead (new) / Innate Necromantic Spell (5 x ‘Learn Spell’ Base Race (Mage) skill points or 5 x (level + 1) points) | Same Fear 1 / Fear 2 cost as 502-4 (5 + 10), but they're levels 1 / 3: 10 + 20 = 30. Page 502, Innate Necromantic Spell. |
| [502-13](https://www.bathlarp.co.uk/pages/502) | Ghoul | Typo: says 'the minimum rank that the Skeleton can be' in the Ghoul example. Page 502, Ghoul. |
| [502-14](https://www.bathlarp.co.uk/pages/502) | Shadow | Typo: says 'the Skeleton' in the Shadow example. Page 502, Shadow. |
| [518-1](https://www.bathlarp.co.uk/pages/518) | The Defenders of the Kingdom | Jack 'changes class to Scout': class changes were removed (R11, the example is old); only the branch change still applies. Page 518, The Defenders of the Kingdom. |
| [528-6](https://www.bathlarp.co.uk/pages/528) | Tree Sect / Nature Gift <n> | Copied from Life (493): says 'Life Gift', and Cal casts Life-list miracles (Heal Life, Bless) though a Nature Gift recipient must follow the Path of Nature (restriction 5). |
| [582-3](https://www.bathlarp.co.uk/pages/582) | Acquiring Background Skills | He wants 5 skills, 4 are free at Rank 2 and all 5 are Minor Nobility skills, yet 'too many' leaves him only 2. https://www.bathlarp.co.uk/pages/582, 'Acquiring Background Skills'. |
| [582-4](https://www.bathlarp.co.uk/pages/582) | Acquiring Background Skills | 'Animal Farming' isn't on the Background Skills table (Animal Husbandry is; Nomad: Yes); the app would refuse the name (R124). https://www.bathlarp.co.uk/pages/582, 'Acquiring Background Skills'. |
| [650-4](https://www.bathlarp.co.uk/pages/650) | Adept Skill | Speed Cast was removed (Changelog 213; R5), so the example names a skill that no longer exists. https://www.bathlarp.co.uk/pages/650, 'Adept Skill'. |
| [787-10](https://www.bathlarp.co.uk/pages/787) | Power Damage | Confirmed by the user (2026-12-27): a mistake in the example; Grazer still does Sharp 5. https://www.bathlarp.co.uk/pages/787 'Power Damage': Grazer does 5 in 'Normal Damage' (1H Sharp Proficiency and Strength, 4 + 1) but calls 'Sharp 6' here with no change stated. |
| [787-11](https://www.bathlarp.co.uk/pages/787) | Power Damage | Confirmed by the user (2026-12-27): a mistake in the example; Grazer still does Sharp 5. https://www.bathlarp.co.uk/pages/787 'Power Damage': 'Sharp 6' again, where Grazer does 5 in 'Normal Damage'. |
| [793-9](https://www.bathlarp.co.uk/pages/793) | Principle of Death (New) / Cause Disease <n> | Contradicts R121 (effect chosen when casting, so each level is one ordinary purchase) and the page's new {++...++} text; the per-effect learning paragraph and examples look left over from the old rule. |
| [793-10](https://www.bathlarp.co.uk/pages/793) | Principle of Death (New) / Cause Disease <n> | Contradicts R121 (effect chosen when casting, so each level is one ordinary purchase) and the page's new {++...++} text; the per-effect learning paragraph and examples look left over from the old rule. |
| [793-12](https://www.bathlarp.co.uk/pages/793) | Principle of Death (New) / Cause Disease <n> | Contradicts R121 (effect chosen when casting, so each level is one ordinary purchase) and the page's new {++...++} text; the per-effect learning paragraph and examples look left over from the old rule. |
| [793-13](https://www.bathlarp.co.uk/pages/793) | Principle of Death (New) / Cause Disease <n> | Contradicts R121 (effect chosen when casting, so each level is one ordinary purchase) and the page's new {++...++} text; the per-effect learning paragraph and examples look left over from the old rule. |
| [794-14](https://www.bathlarp.co.uk/pages/794) | Create Trap | The phys-rep table gives Expertise as Yellow / number 3, not 2; and the Trip trap becomes 'the Entangle trap' mid-example (Create Trap section). |
| [794-19](https://www.bathlarp.co.uk/pages/794) | Create Trap / Shrivel Trap | Shrivel Trap affects legs only ('puts one or two legs on half'), and the previous example shrivelled his legs, but this one heals his Chest (copied from Chaos 798 Shrivel). |
| [794-20](https://www.bathlarp.co.uk/pages/794) | Create Trap / Disable Trap <skill> | In the Create Trap phys-rep table a yellow rope is Expertise; Specialisation is orange. |
| [797-5](https://www.bathlarp.co.uk/pages/797) | Down-casting | https://www.bathlarp.co.uk/pages/797 'Down-casting': Fire Skin 2 is level 1 on the Fire list, and a down-cast casting dispels at 'the lower level', so Dispel Magic 1, not 2. |
| [797-17](https://www.bathlarp.co.uk/pages/797) | Types / Optional | https://www.bathlarp.co.uk/pages/797 'Types', Optional: Curse 1 lasts 16 hours in all, so after the first 4 hours 12 are left, not 'the remaining 16 hours'. |
| [797-18](https://www.bathlarp.co.uk/pages/797) | Types / Optional | https://www.bathlarp.co.uk/pages/797 'Types', Optional: Isambard casts Life Shield 3, but the example ends 'for the duration of the Life Shield 2'. |
| [797-24](https://www.bathlarp.co.uk/pages/797) | Dispelling Spells/Miracles | https://www.bathlarp.co.uk/pages/797 'Dispelling Spells/Miracles': uses Aspect of the Schools, which the Changelog (213, 2026) removed ('Removed Aspect of the Schools and Aspect of the Principles'). |
| [797-35](https://www.bathlarp.co.uk/pages/797) | Stacking Defensive Spells/Miracles | https://www.bathlarp.co.uk/pages/797 'Stacking Defensive': calls Troll Studded Leather's protection '1 Power Armour'; 787 'Armour' gives Troll Skin DR 1 [Power] only on 4 of 6 locations, and DR stacks with armour. |
| [797-42](https://www.bathlarp.co.uk/pages/797) | Aspect Spells | https://www.bathlarp.co.uk/pages/797 'Aspect Spells': uses Aspect of the Schools, which the Changelog (213, 2026) removed ('Removed Aspect of the Schools and Aspect of the Principles'). |
| [797-43](https://www.bathlarp.co.uk/pages/797) | Aspect Spells | https://www.bathlarp.co.uk/pages/797 'Aspect Spells': uses Aspect of the Schools, which the Changelog (213, 2026) removed ('Removed Aspect of the Schools and Aspect of the Principles'). |
| [798-4](https://www.bathlarp.co.uk/pages/798) | Principle of Chaos (New) / Poison Touch <n> | Contradicts R121 (effect chosen when casting, so each level is one ordinary purchase) and the page's new {++...++} text; the per-effect learning paragraph and examples look left over from the old rule. |
| [798-5](https://www.bathlarp.co.uk/pages/798) | Principle of Chaos (New) / Poison Touch <n> | Contradicts R121 (effect chosen when casting, so each level is one ordinary purchase) and the page's new {++...++} text; the per-effect learning paragraph and examples look left over from the old rule. |
| [798-7](https://www.bathlarp.co.uk/pages/798) | Principle of Chaos (New) / Poison Touch <n> | Contradicts R121 (effect chosen when casting, so each level is one ordinary purchase) and the page's new {++...++} text; the per-effect learning paragraph and examples look left over from the old rule. |
| [798-8](https://www.bathlarp.co.uk/pages/798) | Principle of Chaos (New) / Poison Touch <n> | Contradicts R121 (effect chosen when casting, so each level is one ordinary purchase) and the page's new {++...++} text; the per-effect learning paragraph and examples look left over from the old rule. |
| [798-11](https://www.bathlarp.co.uk/pages/798) | Principle of Chaos (New) / Chaos Blade <n> | Confirmed by the user (2026-12-27): a mistake in the miracle's description. 2H Sword base 7 (787 Normal Damage) + Specialisation +2 (799) gives 9, not 8; and once the Chaos Blade expires there is no Chaos 2 call: base 6 + 2 = 8, not '7 Chaos 2'. |
| [799-4](https://www.bathlarp.co.uk/pages/799) | Weapons and Shield Skills / Favoured Weapon | R217: the Strength table gives +3 for Triple Strength with a 1H weapon, not 'by 5, instead of the usual 4'. https://www.bathlarp.co.uk/pages/799, 'Favoured Weapon'. |
| [799-5](https://www.bathlarp.co.uk/pages/799) | Weapons and Shield Skills / Favoured Weapon | 'After spending the additional CPs' contradicts R17 (refocusing costs no CP). https://www.bathlarp.co.uk/pages/799, 'Favoured Weapon'. |
| [799-66](https://www.bathlarp.co.uk/pages/799) | Subterfuge Skills / Lethal Strike | True Strike needs a use each of Undodgeable and Through; Bunty's listed skills have neither. https://www.bathlarp.co.uk/pages/799, 'Weapon Adept' (True Strike). |
| [805-2](https://www.bathlarp.co.uk/pages/805) | The Healers (New) / Bonuses | 5 wounds healing at 2:1 is 2.5; the example gives 3 (rounded up), and the Healers bonus (805) states no rounding. |

## By page

### 35 Characters (3)

<https://www.bathlarp.co.uk/pages/35> — tested 2, out of scope 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 35-1 | Characters | Axe, the Half Ogre Warrior, learns Enhance Life at a base cost of 1. As a Half Ogre, his Life Threshold is 57, so the first 57 points of Life only ... | tested | `tests/engine/test_pricing.py::test_threshold_bands`: Half-Ogre Warrior Life at 1, 1, 2, 2, 3 CP across the 57-point bands asserted. |
| 35-2 | Multi-Classes | A Human Warrior buys Dexterity at 9 times level, and a Human Priest buys Dexterity at 12 times level. Kagan a Human Warrior-Priest buy Dexterity at ... | tested | `tests/engine/test_pricing.py::test_multi_class_per_level_costs_average_each_level`: Kagan's Dexterity 10, 21, 31, 42 asserted (R10). |
| 35-3 | GM Experience | A 5.5 hour game gives Player Base 11, Monster Base 6, GM Pool 5 1 GM: Fred 11 2 GM: Fred 9 Bill 8, Fred 10 Bill 7 or however you see fit. 3 GM: Fred ... | out of scope | GM MP awards per game; the app doesn't track games (R3). Arithmetic checks out. |

### 44 Magic (10)

<https://www.bathlarp.co.uk/pages/44> — tested 10

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 44-1 | Schools of Magic | Winterlight, an Elf Mage, has no school-dependent skills, she learns the spell Detect Magic, this makes General her Primary School. She then learns ... | tested | `tests/character/test_schools_and_paths.py::test_winterlight_school_order`: Detect Magic then Magic Ritual (Fire) 0: school order General, Fire, [Air, Earth] asserted. |
| 44-2 | Schools of Magic | Winterlight’s cost for Learn Spell is 2 x (l + 1). This means Detect Magic (level 0) cost her 2 CPs. Winterlight’s cost for Magic Ritual is 8 + l. ... | tested | `tests/engine/test_pricing.py::test_winterlight_school_order`: Detect Magic 2, Magic Ritual (Fire) 0 at 9, Endurance 3 at 6 asserted (also replayed in test_character::test_winterlight_school_order). |
| 44-3 | Elemental Group | When Winterlight made Fire her Secondary School, Earth & Air were automatically made her Tertiary Schools and she cannot learn Water. Hence she could ... | tested | `tests/character/test_schools_and_paths.py::test_winterlight_school_order`: Air & Earth tertiary, Water closed (OPPOSING_SCHOOL block), Air Blast 2 at 6 CP asserted; costs also in test_pricing. |
| 44-4 | Types of Mage | A Pyromancer takes Fire Primary, Air & Earth Secondary, Light Tertiary He cannot take Fire Primary, Light Secondary, Air & Earth Tertiary! He also ... | tested | `tests/character/test_schools_and_paths.py::test_school_runes_set_the_school_order`, `tests/character/test_schools_and_paths.py::test_winterlight_school_order`, `tests/character/test_schools_and_paths.py::test_pyromancer_school_order`: Fire, then Air & Earth; Light after Fire comes third (+2, 6 CP); Water blocked; a Circle Mage at Guild Rank 50 takes Water third. |
| 44-5 | Types of Mage | A Metamancer takes General Primary, Light Secondary, Earth Tertiary, Fire & Water Quaternary | tested | `tests/character/test_schools_and_paths.py::test_metamancer_and_photomancer_school_orders`: General, Light, Earth spells give [[General],[Light],[Earth],[Fire,Water]]; Air and Dark closed. |
| 44-6 | Types of Mage | A Photomancer takes Light Primary, Earth Secondary, Fire & Water Tertiary, General Quaternary | tested | `tests/character/test_schools_and_paths.py::test_metamancer_and_photomancer_school_orders`: Light, Earth, General spells give [[Light],[Earth],[Fire,Water],[General]]; Air and Dark closed. |
| 44-7 | Casting Penalty | Hurl, a Half Orc Mage, wears Chain on his Body and Arms, which totals 12 points of metal armour. His Casting Penalty is hence 2. | tested | `tests/combat/test_armour.py::test_metal_armour_s_casting_penalty`: Chain on Body and Arms (12) -> Casting Penalty 2. |
| 44-8 | Casting Penalty | Hurl, buys superior (increased Normal protection) Chain for his Body and Arms, which totals 15 points of metal armour. His Casting Penalty is now 3. | tested | `tests/combat/test_armour.py::test_superior_metal_armour_s_casting_penalty`: Superior Chain (15) -> 3. |
| 44-9 | Casting Penalty | Hurl learns Transcend Armour 2, which reduces his Casting Penalty to 0. | tested | `tests/combat/test_armour.py::test_transcend_armour_offsets_the_casting_penalty`: Transcend Armour 2 -> 0. |
| 44-10 | Casting Penalty | The following are performing a magic ritual together: Hurl – Transcend Armour 2 – Chain on Body & Arms (12 points) – Casting Penalty 0 Chuck – ... | tested | `tests/combat/test_armour.py::test_transcend_armour_offsets_the_casting_penalty`, `tests/combat/test_armour.py::test_full_plate_s_casting_penalty`, `tests/combat/test_armour.py::test_chain_on_the_body_alone`: Hurl 0, Chuck 6, Lob (Chain on Body, 4 points) penalty 1. The ritual's total of 7 is in play. |

### 45 Religion (6)

<https://www.bathlarp.co.uk/pages/45> — tested 6

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 45-1 | Paths and Principles | Carlsberg, a Human Priest who follows Justice, wishes to learn Heal Wounds 4, a Level 0 miracle of Order. A Human Priest’s base cost to learn a ... | tested | `tests/engine/test_pricing.py::test_non_principle_path_miracles_are_a_level_higher`: Heal Wounds 4 at 4 CP for a Justice Priest; replayed in test_character::test_path_from_the_first_miracle_and_principles. |
| 45-2 | The Path of Nature | Tiddles, a Human Priest, who has joined the Druid guild as an Animal Druid wishes to learn Claw Hand 2, a Level 0 Animal Sect miracle. A Human ... | tested | `tests/engine/test_pricing.py::test_sect_order_for_miracles_and_ceremonies`: Claw Hand 3 (the page's Claw Hand 2, renamed on the Animal list; still level 0) 2 CP, Shillelagh 0 4 CP; Sect order in test_character::test_sect_order. |
| 45-3 | The Path of Nature | A Human Priest’s base cost to learn a ceremony level is (Principles x (8 + level)). Tiddles can learn Religious Ceremony (Path of Nature – Animal) 0 ... | tested | `tests/engine/test_pricing.py::test_sect_order_for_miracles_and_ceremonies`: Religious Ceremony Animal 0 = 8, Tree 0 = 9 asserted. |
| 45-4 | Determining your Path | Carlsberg bought Mend(T), an Order miracle, as his first miracle. However he bought it at Justice cost, determining his path as Justice. | tested | `tests/character/test_schools_and_paths.py::test_path_from_the_first_miracle_and_principles`: A Path named at creation (R26) prices an Order miracle at Justice cost (Heal Wounds 4 = 4, not Mend (T)); without it the first Order miracle sets Order. |
| 45-5 | Changing Path | The CP cost of a miracle for a Human Priest is 2x(l+1). If they change Path, this becomes (2x(l+1)) + 1. | tested | `tests/character/test_schools_and_paths.py::test_path_change`, `tests/character/test_schools_and_paths.py::test_a_path_change_adds_1_to_a_miracle`: Human Life Priest: level 0 / 1 miracles cost 2, 4; a Justice Priest changed to Life pays 3, 5 (+1). |
| 45-6 | Changing Path | A character following the Path of Justice with both 10 Life and 10 Order miracles changes to the Path of Freedom. In addition to the increased cost ... | tested | `tests/character/test_schools_and_paths.py::test_path_change`: Justice to Freedom: Order miracles lost, Life kept, PATH_BALANCE warning until a Chaos miracle is bought. |

### 61 Balance (5)

<https://www.bathlarp.co.uk/pages/61> — out of scope 5

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 61-1 | Regrow <n> | Guardian Sorenar finds an unconscious human on the side of the road on -5 Life, with 25 wounds damage to the chest and 10 to the right arm and casts ... | out of scope | Regrow healing rates while Dying: in play. |
| 61-2 | Regrow <n> | Rubble has been wounded in battle and lost his left leg to a Spike Trap. Rubble has 90 life, so his leg’s maximum wounds would normally be 30. A ... | out of scope | Regrowing a location: in play. |
| 61-3 | Regrow <n> | Trader Joe has found a very unfortunate wounded black knight on the road who no longer has any arms and legs. He casts Regrow 2 down as Regrow 1 to ... | out of scope | Regrowing several locations: in play. |
| 61-4 | Regrow <n> | Later in his adventure, Trader Joe finds a green knight who’s head has apparently fallen off in a decapitation accident. Being still alive, the ... | out of scope | Regrow cast down for head and arm: in play. |
| 61-5 | Balance Gift <n> | Cal has a maximum of 30 Standing, he has cast 5 instant Heal Life 4’s (total 5 Standing) and a Bless 2 for 15 minutes (2 Standing). So he currently ... | out of scope | Standing active in miracles and Balance Gift: in play. |

### 68 Seasonal (1)

<https://www.bathlarp.co.uk/pages/68> — out of scope 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 68-1 | Nature Gift <n> | Cal has a maximum of 30 Standing, he has cast 5 instant Heal Life 4’s (total 5 Standing) and a Bless 2 for 15 minutes (2 Standing). So he currently ... | out of scope | Standing/Mana transfer limits in play. |

### 72 Creating Items (31)

<https://www.bathlarp.co.uk/pages/72> — not built 4, out of scope 27

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 72-1 | Acquire the Base Item | Aniseed decides she wants to make a potion of Heal Wounds 9. This requires ubiquitous components to make and can hold a single dose of Heal Wounds 9. ... | out of scope | Crafting: potion ingredient quality and doses; potions aren't in the inventory model. |
| 72-2 | Potions | A level 2 potion requires Ubiquitous ingredients. | out of scope | Crafting: potion ingredient quality and doses; potions aren't in the inventory model. |
| 72-3 | Potions | A level 6 potion requires Superior ingredients. | out of scope | Crafting: potion ingredient quality. |
| 72-4 | Scrolls | A level 3 scroll requires Ubiquitous paper and Ubiquitous ink. | out of scope | Crafting: scroll paper and ink quality. |
| 72-5 | Scrolls | A level 7 scroll requires Superior paper and Superior ink. | out of scope | Crafting: scroll paper and ink quality. |
| 72-6 | Embed the Spell or Miracle | If an item was first enchanted to Fire, it can never be enchanted to Water. If it is later enchanted to hold Earth as well, it can never be enchanted ... | out of scope | Item enchantment rule (opposite Schools). The inventory records item castings but doesn't check an item's Schools against this; crafting-side. |
| 72-7 | Embed the Spell or Miracle | If an item is consecrated to Justice, it can hold miracles of Life, Order and Justice. | out of scope | Consecration rule (a Path's Principles). The inventory doesn't check a consecrated item's castings against it; crafting-side. |
| 72-8 | Potions | Kemis has Common ingredients. To embed Fire Skin 4 into the potion requires 5 days and 3 Mana. To embed a second Fire Skin 4 into the potion requires ... | out of scope | Crafting: embedding time and Mana. |
| 72-9 | Scrolls | Flake has the paper and ink to hold a spell from the School of Earth up to level 4. He uses this to inscribe the Strength spell (level 2), which ... | out of scope | Crafting: scroll inscription (time, Runes). |
| 72-10 | Scrolls | A Justice priest would write the Bless miracle in Justice Runes. A Life priest would write the Bless miracle in Life Runes. | out of scope | Crafting: scroll inscription (time, Runes). |
| 72-11 | Scrolls | A Tree druid would write the Trip miracle in Tree Runes. | out of scope | Crafting: scroll inscription (time, Runes). |
| 72-12 | Single Use | Murphy has a small stone and decides to embed Blade Sharp 1. This takes 1 day and 1 Mana. | out of scope | Crafting: Single Use embedding. |
| 72-13 | Charged | Olrien has a Common item. He decides to embed this item with ability to hold 4 charges of Death Curse 4, which requires 1 day and 2 Standing. | out of scope | Crafting: Charged item embedding and charging. |
| 72-14 | Charged | Olrien decides to improve his Common item and additionally embeds it with the ability to hold 1 charge (the maximum it can hold, as 4 charges have ... | out of scope | Crafting: Charged item embedding and charging. |
| 72-15 | Charged | After creating the item, Olrien hands it to his superior, who then spends 4 minutes and 2 Standing to add 4 uses of Death Curse 4. | out of scope | Crafting: Charged item embedding and charging. |
| 72-16 | Charged | Typera is charging a Heal Wounds 9 item when she is attacked by a Custard Elemental, taking damage. This breaks her concentration and she loses the 1 ... | out of scope | Charging an item in play (Concentration). |
| 72-17 | Charged | Knight Artificer Johnson is charging the Death Ray of Pharaoh Ozimandias, a charged item of Drain Life 32, which takes 6 minutes per charge. Just ... | out of scope | Charging an item in play (Concentration). |
| 72-18 | Daily | Caffrey has a Common Staff. He then spends 3 consecutive days embedding a Daily Heal Wounds 14, losing 2 Standing in the process. | out of scope | Crafting: Daily item embedding. |
| 72-19 | Daily | Marble has an Amulet of Superior Quality. He then spends 2 consecutive days embedding a Daily Radiate (self), losing (2×2/3=) 2 Mana (with an extra ... | out of scope | Crafting: Daily item embedding (fractional Mana). |
| 72-20 | Permanent | Lomax has a Superior leather glove (which is considered to be an Uncommon item). He then spends 2 consecutive days embedding a Permanent Dexterity 1, ... | out of scope | Crafting: Permanent item embedding. |
| 72-21 | Bound | Jericus discovers a Bound amulet of Animate Dead 64, which animates a body near him once a day as a Death Knight. After realising what the amulet ... | out of scope | Bound / Attaching items acting in play. |
| 72-22 | Bound | Just is given an Amulet by a friendly maiden and told that it contains a permanent Bless 1. Foolishly he claims the item and puts it on before ... | out of scope | Bound / Attaching items acting in play. |
| 72-23 | Attaching | Werlak finds a copper ring on the floor of a Goblin’s gave, picks it up, puts it in his pocket and forgets about it. 24 hours later the Bound ... | out of scope | Bound / Attaching items acting in play. |
| 72-24 | Notes | An item consecrated to Justice with a Life miracle embedded must have an Order miracle embedded before a further Life miracle can be embedded. | out of scope | Consecrated items' embedding order (crafting). |
| 72-25 | Notes | A Human Mage with 42 mana and 20 mana in items who has normally been buying mana at 1 CP, would buy his next point of mana at 2 CPs. | not built | Mana/Standing in items counting towards the threshold isn't tracked: left to the player (R132; PLAN 'Later: Mana / Standing tied up in items'). Threshold pricing itself is modelled. |
| 72-26 | Notes | Tinker has Enchant Item (Earth) 2. She can own a Strength scroll, a Shattering Blow 1 scroll and a Mend (T) scroll. She could also choose to have 6 ... | not built | The cap on Ubiquitous scrolls owned per Enchant/Consecrate Item level is PLAN LATER ('the cap on ubiquitous scrolls'); scrolls aren't in the inventory. |
| 72-27 | Notes | Jury has Consecrate Item (Order) 5. This allows him to own up to 21 casting levels of ubiqutitous scrolls (6+5+4+3+2+1=21). He choses to have 1 Heal ... | not built | The cap on Ubiquitous scrolls owned per Consecrate Item level is PLAN LATER; scrolls aren't in the inventory. |
| 72-28 | Notes | Winterlight has Enchant Item (General) 1 and Enchant Item (Light) 0. She can own a Spell Immunity 1 scroll and a Light (S) scroll, or 3 Detect Magic ... | not built | The cap on Ubiquitous scrolls owned per Enchant/Consecrate Item level is PLAN LATER ('the cap on ubiquitous scrolls'); scrolls aren't in the inventory. |
| 72-29 | Examples | Murphy has his small rock, and immediately spends the next day enchanting it as a Single Use Endurance 3. | out of scope | Crafting: embedding time. |
| 72-30 | Examples | Lorken starts embedding the Level 2 Tree Druid miracle Tree Heal 15 (S). The embedding will take 3 days, however on the second day he is once more ... | out of scope | Crafting: embedding time. |
| 72-31 | Upgrading/Downgrading/Destroying Magic Items | Caffrey has a Staff containing a Daily Heal Wounds 8, which he wants to upgrade to a Daily Heal Wounds 14. He can then upgrade the Heal Wounds 8 to ... | out of scope | Crafting: upgrading an item. |

### 73 Rituals (19)

<https://www.bathlarp.co.uk/pages/73> — partly tested 4, out of scope 15

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 73-1 | Creating Rituals | Simkin has Magic Ritual (Water) 4 and wants to create the new Water ritual Condense, a spell that creates water. The Condense spell is deemed to be ... | out of scope | Research time (weeks) isn't worked out. The ritual-level check for research is tested (test_created_castings.py::test_research_needs_the_ritual_level, R148). |
| 73-2 | Creating Rituals | Simkin has Magic Ritual (Water) 3 and can create Water rituals up to level 3 or modify an existing Water ritual up to level 8. | partly tested | `tests/character/test_created_castings.py::test_research_needs_the_ritual_level`, `tests/character/test_created_castings.py::test_rituals_created_up_to_the_ritual_level`: Simkin, Magic Ritual (Water) 3: level 3 created, level 4 blocked. Modifying rituals isn't modelled (the limit is 6, not 8: the doubt). |
| 73-3 | Caster | Pilgrim has Magic Ritual (Earth) 5. Thus he can: • Create Earth rituals up to level 5. • Modify existing Earth rituals up to level 12. | partly tested | `tests/character/test_created_castings.py::test_research_needs_the_ritual_level`, `tests/character/test_created_castings.py::test_rituals_created_up_to_the_ritual_level`: Pilgrim, Magic Ritual (Earth) 5: level 5 created, level 6 blocked. Modifying rituals isn't modelled (the limit is 10, not 12: the doubt). |
| 73-4 | Sacrifices | Gemdar needs to create a new level 6 ritual, which will take a total of 7 weeks. However, he needs the work completed sooner so he asks his friend ... | out of scope | Ritual creation time with assistants. |
| 73-5 | Modifying Rituals | Archibald has Magic Ritual (Water) 4 and wants to create a Clear Mind(T) ritual. To modify this ritual would normally take 2 hours, but as it has an ... | out of scope | Ritual modification (time, components, circles): ritual design, not a sheet value. |
| 73-6 | Modifying Rituals | Caffrey spends 2 hours modifying the Strength Justice Ceremony for his own use and creates a ritual requiring • 1 Caster: himself. • 1 Standard ... | out of scope | Ritual modification (time, components, circles): ritual design, not a sheet value. |
| 73-7 | Modifying Rituals | Mayhew has decided to redo his Ice Blade 0 ritual as, with his higher level, he no longer needs as many components, focuses, etc. He spends a single ... | out of scope | Ritual modification (time, components, circles): ritual design, not a sheet value. |
| 73-8 | Modifying Rituals | Nefar, a Priest of Death, has finally found the forbidden Ritual of Tek’anhut after years of searching. The ritual is level 24 and is too difficult ... | out of scope | Ritual modification (time, components, circles): ritual design, not a sheet value. |
| 73-9 | Ritual and Instant Cast | Winterlight rituals up Extension 2 (level 2, 3 minutes); just prior to it ending, Pilgrim casts Blade Sharp 1 on Winterlight’s sword and Winterlight ... | out of scope | Concurrent ritual castings in play. |
| 73-10 | All Ritual (same caster) | Iussis wishes to make himself strong for 1 hour. He rituals up a Strength (level 2, 3 minutes) and an Extend 2 (level 2, 3 minutes). After 6 minutes ... | out of scope | Concurrent ritual castings in play. |
| 73-11 | All Ritual (same caster) | Magma wishes to combine Blade Sharp and Flame Blade. He rituals up a Spell Weave 3 (level 3, 4 minutes), a Blade Sharp 3 (level 3, 4 minutes) and a ... | out of scope | Concurrent ritual castings in play; Spell Weave isn't modelled. |
| 73-12 | All Ritual (different casters) | Exhor rituals up an Extend 3 (level 3, 4 minutes) intending to cast it on Iussis’ Strength ritual. After 1 minute, Iussis begins his Strength ritual ... | out of scope | Concurrent ritual castings in play. |
| 73-13 | Casting Damage | Gemdar is casting a level 6 Earth ritual using his Magic Ritual (Earth) skill of 6. This will take 5 minutes and cause 20 Life Points of damage. | partly tested | `tests/gui/test_casting_sheet.py::test_casting_damage`: The sheet's Ritual view: a level 6 ritual at Magic Ritual 6 does 20 Life. Its time follows the rule (L + 1 minutes: 7, the doubt). |
| 73-14 | Components and Focuses | When Gemdar created his level 6 Earth ritual, he specified the use of 1 Standard Component and a Standard Focus. These reduce the damage by 20, so ... | out of scope | Ritual casting damage reductions in play. |
| 73-15 | Circles | As well as the Components and Focuses, Gemdar also specified that his level 6 Earth Ritual requires a level 0 Earth Circle. This increases the amount ... | out of scope | Ritual casting damage reductions in play. |
| 73-16 | Talismans and Holy Symbols | Nefar has a Ceremonial level of 12. Nefar casts the level 24 Ritual of Tek’anhut, which he has modified for the his cult’s use. Nefar is the Caster, ... | partly tested | `tests/gui/test_casting_sheet.py::test_casting_damage`: The casting damage before reductions (the sheet's Ritual view): level 24 at skill 12 is 260 Life and 12 Death Threshold. The reductions and their assignment are in play. |
| 73-17 | Default Casting Damage Distribution | Nab McFeegle decaptiates a Drow Matriarch in the process of casting the ‘Ritual of Eternal Night’, a level 25 Darkness ritual which is 12 levels ... | out of scope | Ritual damage distribution, maintaining and ending rituals in play. |
| 73-18 | Maintaining a Ritual | Mayhew spends 6 minutes casting Mass Rust in preparation for an attack by a tribe of Orcs. By the ritual has been completed the Orcs have not ... | out of scope | Ritual damage distribution, maintaining and ending rituals in play. |
| 73-19 | Ending a Ritual | Archibald is performing a ritual to cast an Ice Blade 4 (5 minutes). He cannot end it after 3 minutes and cast an Ice Blade 2. | out of scope | Ritual damage distribution, maintaining and ending rituals in play. |

### 77 Guilds (5)

<https://www.bathlarp.co.uk/pages/77> — tested 5

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 77-1 | CP Reductions and Other Benefits | A Half-Orc Warrior belonging to the Gladiators can learn all melee weapon skills at half cost. When learning Dagger Proficiency, with a base cost of ... | tested | `tests/engine/test_pricing.py::test_gladiators_half_cost_melee_has_a_minimum_of_1`: Half-Orc Warrior: Dagger Proficiency/Specialisation are 1, 2 without a guild and 1, 1 as a Gladiator (half rounds to 0, minimum 1). |
| 77-2 | CP Reductions and Other Benefits | An Elven Warrior belonging to the Guards can learn all Armour skills at half cost. When learning Leather Specialisation, base cost of 3 CPs, the ... | tested | `tests/character/test_guilds.py::test_leaving_a_guild_ends_its_reductions`, `tests/engine/test_pricing.py::test_guards_half_cost_armour`: Elf Warrior Furs/Leather Specialisation: 6 without a guild, 3 as a Guard. Asserts the Elf table (533), not the page's mistaken 3 -> 1. |
| 77-3 | CP Reductions and Other Benefits | A Human Scout buys Recognise Creature Specialisation (3 CPs) and Recognise Smell Specialisation (3 CPs) for a total of 6 Character Points. If he was ... | tested | `tests/engine/test_pricing.py::test_pathfinders_half_cost_recognise_skills`: Human Scout: Recognise Creature and Smell Specialisation are 3 each without a guild, 1 each as a Pathfinder, 2 in total. |
| 77-4 | CP Reductions and Other Benefits | Enhance Mana usually costs 3 CPs for a Human Priest. A Temple of Freedom member chooses to buy it at half cost. So when they buy their first 60 Mana ... | tested | `tests/engine/test_pricing.py::test_choice_picks_follow_guild_rank_and_class`, `tests/engine/test_pricing.py::test_freedom_half_cost_enhance_mana`: Human Priest Mana at 0/60/120 bought: 3, 4, 5 without a guild; 1, 2, 3 at Temple of Freedom with the Magic-skill pick on Enhance Mana. |
| 77-5 | Joining a Guild | When Yriana, a Priest of Life began her career she joined the Paladins of the North. As she progressed she realised that what she truly wanted was ... | tested | `tests/character/test_stats.py::test_guild_bonuses_and_kept_ones`, `tests/character/test_guilds.py::test_guild_rank_counts_from_joining`, `tests/character/test_stats.py::test_yriana_keeps_the_paladin_protection`: Paladin bonuses at Rank 12; as a Humacti only the Paladin armour is kept; Turn Undead 3 costs 5; the Humacti +1s at Rank 27, not 26. |

### 81 Circle (3)

<https://www.bathlarp.co.uk/pages/81> — tested 2, out of scope 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 81-1 | Bonuses | Cerchio, a Circle Fire Mage, is targeted by a Weaken Will 1 and can see the enemy Water Mage casting a follow up spell. He quickly casts a Fire Dart ... | out of scope | In-play use of the Opposing School dispel ability (shown on the sheet as an ability; nothing to compute). |
| 81-2 | Bonuses | As a Fire Mage, Cerchio has the following Schools by default: Fire: +0 Earth: +1 Air: +1 He’s also learnt the General spell “Spell Immunity”, which ... | tested | `tests/character/test_schools_and_paths.py::test_cerchio_reduces_general_then_light`: Circle Mage: General reduced at Guild Rank 15 / 30, Light at 45; Detect Magic 3, Light (S) 9; an Earth reduction with none learnt warned. |
| 81-3 | Bonuses | At Guild Rank 50, Cerchio gains the ability to learn spells from the School of Water, which makes his Schools and levels Fire: +0 (initially +0) ... | tested | `tests/character/test_schools_and_paths.py::test_cerchio_learns_water_at_guild_rank_50`: Condense blocked (opposing school) at Guild Rank 49; at 50 allowed, 15 CP (+4), Water fifth in the order. |

### 82 Temples (7)

<https://www.bathlarp.co.uk/pages/82> — tested 1, not built 1, out of scope 5

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 82-1 | Bonuses | Mathonwy is a member of the Temple of Justice and has Willpower 4. He casts Detect Lie 1 as Detect Lie 3 (+1 from Willpower and +1 Temple Bonus). He ... | not built | Half the caster's Willpower (rounded down) is added to a casting with the Willpower type, up to double its effect ("Willpower Spells/Miracles", 797): a general casting rule, not a guild ability. The Temple's +1 is shown as casting-modifier text; the sheet doesn't show the boosted call (Detect Lie 1 as 3). |
| 82-2 | Bonuses | Trevellyan is summoned on an urgent patrol with no notice, consisting of himself, a Scout and a Warrior. He casts Life Shield 6 as Life Shield 4 for ... | out of scope | In-play Life Shield Undefined options being assigned by incoming damage. |
| 82-3 | Bonuses | Lilium has Magic Ritual (Fire 0). She uses her Freedom bonus at Guild Rank 10 to learn Magic Ritual (Fire 1) at half cost. She subsequently uses her ... | tested | `tests/character/test_choices.py::test_freedom_halves_a_ritual_level`, `tests/character/test_choices.py::test_lilium_halves_two_ritual_levels`: Picks at Guild Rank 10 and 20 halve Magic Ritual (Fire) 1 and 2; a second pick at Guild Rank 10 is blocked. |
| 82-4 | Bonuses | Dornel has been given permission to access the Temple libraries to learn True Strike. To learn this skill would normally cost Dornel 60 CPs. | out of scope | Freedom libraries (double CP, Ref request) kept as narrative by user ruling R86; a cost override could record it. |
| 82-5 | Bonuses | After convincing both the Temple hierarchy and the local Lieutenant-Commander of the Defenders that she desperately needed the level 0 Necromantic ... | out of scope | Libraries bonus is narrative (R86). |
| 82-6 | Bonuses | Dornel has been given permission to research in the library for information on Shadow Blink 0, a spell from the School of Darkness. This is his ... | out of scope | Libraries bonus is narrative (R86). Numbers check: Shadow Blink 0 at +3 = 9x4 = 36, doubled 72. |
| 82-7 | Bonuses | Dornel did not have 72 CPs to spend learning Shadow Blink 0, so instead used his half-cost skill bonus on the Shadow Blink spell chain to get it for ... | out of scope | Depends on the libraries bonus (narrative, R86); the Freedom Magic pick's selector covers only the six player schools, so a Dark chain pick wouldn't be priced anyway. |

### 86 Paladins (5)

<https://www.bathlarp.co.uk/pages/86> — not built 2, out of scope 3

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 86-1 | Bonuses | Vertonius, a Rank 90 Paladin, casts Cure Disease 9 as Disease Resistance 4 for 48 Hours at the beginning of a long adventure, costing 11 Lay on Hands ... | out of scope | In-play spending of Lay on Hands on a cast-down Cure Disease; the pool (Guild Rank) and Cure Disease 9 are on the sheet. |
| 86-2 | Bonuses | Lucius is a fairly easily swayed Paladin who has no Willpower. As a result, he has no Aura of Courage. | not built | Aura of Courage is listed from GR15 with no level (probe: level None) even with Willpower 0; its level should be the natural Willpower, and none at 0. |
| 86-3 | Bonuses | Darius, a Rank 15 Paladin, has 1 point of Willpower. He has an Aura of Courage 1. After going on several missions fighting vampires, he buys a second ... | not built | Aura level = natural Willpower isn't computed; sheet shows the ability with no level. Sketch once built: Paladin GR15 Willpower 1 -> Aura of Courage 1; buy Willpower 2 -> 2. |
| 86-4 | Bonuses | Lexi, a Humact, is immune to Death and Necromantic Fear. During a mission to fight some Drow Necromancers, she receives a rousing speech from ... | out of scope | In-play resolution of the rousing speech's Fear resistance against immunities. |
| 86-5 | Bonuses | Trevelyan, a Healer, is given a Fear Resistance 1 by Remora. He also has Death Resistance 1 active. He is targeted by Death Fear 2. The Fear ... | out of scope | In-play order of resistances. |

### 87 Bladesingers (4)

<https://www.bathlarp.co.uk/pages/87> — tested 2, out of scope 2

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 87-1 | Bonuses | Agincourt is wielding a 2H Sword and doing 12’s. When fighting a Might Priest with a Harden 4 he decides to cast Mystic Blade 4 and modifies it to ... | tested | `tests/combat/test_guild_combat.py::test_a_bladesinger_trades_mystic_blade_for_normal_damage`: Asserts 12 base, 16 Normal with Mystic Blade 4 traded, and the Power row 12 with Mystic 4. |
| 87-2 | Bonuses | Agincourt is fighting Orcs doing only Normal damage so casts Mystic Armour 4, modify it to provide 8 points of Normal protection. A little later the ... | tested | `tests/combat/test_whatif_armour.py::test_a_bladesinger_s_mystic_armour_trade`: Traded row 8 Normal / 0 Power; untraded Power row 4 Normal + 4 Power. |
| 87-3 | Bonuses | Tinker has a broken arm (which is her most injured location), it has been set with the Set Broken Bone skill. Coseon, a Guild Rank 20 Bladesinger ... | out of scope | In-play Bestow Life healing. |
| 87-4 | Sacrifice | Zalathras has 2 Death Thresholds and uses Sacrifice in response to an enemy Drow breaking his arm with a Special Strike to remain fighting. After 15 ... | out of scope | In-play end of Sacrifice (Life and Death Threshold). |

### 113 Anarchy (8)

<https://www.bathlarp.co.uk/pages/113> — out of scope 8

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 113-1 | Mislead Path | Travesty casts Mislead Path, choosing Justice as the detected Path. For the duration of the miracle, he will glow if targeted by a Discern Order or ... | out of scope | Anarchy list is not for PCs; in-play detection. |
| 113-2 | Dark Bless <n> | Travesty has cast Dark Bless 4 on himself and then attacks an opponent with his Mace, which also has Unholy Strike 3 cast on it. He would normally be ... | out of scope | Anarchy list is not for PCs (monsters later); Dark Bless isn't curated as a weapon effect. |
| 113-3 | Dark Bless <n> | Travesty is in 10 armour and has a Dark Bless 4 cast on him. He now hits for 4 more damage and takes 4 more damage when hit. When attacked by a ... | out of scope | Anarchy list not for PCs; in-play damage taken. |
| 113-4 | Dark Bless <n> | Travesty is in Dex 5 and has a Dark Bless 10 cast on him. When attacked by a bandit doing 8, he takes 13 damage. He’s effectively hitting him for 18 ... | out of scope | Anarchy list not for PCs; in-play damage taken. |
| 113-5 | Dark Bless <n> | Anarchy Priest 1 and Anarchy Priest 2 both cast up Dark Bless 5, Retribution 2 and go at each other with 2H swords (base damage 7). Anarchy Priest 1 ... | out of scope | Anarchy list not for PCs; in-play Retribution exchange. |
| 113-6 | Retribution <n> | Travesty casts Retribution 3 just before a party of do-gooders attack. During the fight, a Mage casts Holy Word 4 on him (the Vampire disguise once ... | out of scope | In-play Retribution choice. |
| 113-7 | Retribution <n> | Penny attacks an anarchist. Penny is hitting for 19 damage, 14 of which is her base damage and 5 of which is her damage bonus from Creature Lore ... | out of scope | In-play Retribution damage vs Creature Lore. |
| 113-8 | Retribution <n> | Liana, a priest, attacks an anarchy priest. Liana is hitting for 13 damage, 8 of which is her base damage and 5 of which is her damage bonus from ... | out of scope | In-play Retribution damage vs Creature Lore. |

### 127 Undead (2)

<https://www.bathlarp.co.uk/pages/127> — out of scope 2

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 127-1 | No Normal Damage (-2/point of Normal damage.) | An Ogre Zombie is created which usually does 4 points of Normal damage (Ogre’s have Strength, so Ogre Zombies have Double Strength). If “No Normal ... | out of scope | Monster Manual: monsters are out of scope for now. Old page, superseded by 502. |
| 127-2 | Resistance (Half Willpower CP cost (rounded down)) | A Human Skeleton uses the Human Warrior skill table and can learn Willpower 1 for 9 CPs and Resistance 1 for 4 CP. Against all mental effects it has ... | out of scope | Monster Manual: monsters are out of scope for now. Old page (same example as 502-10). |

### 128 Unintelligent (2)

<https://www.bathlarp.co.uk/pages/128> — out of scope 2

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 128-1 | Unintelligent Undead | A Necromancer kills a Troll and then decides to animate it as a Skeleton. A basic Troll has an additional 45 Life Points and Strength & Double ... | out of scope | Monster Manual: monsters are out of scope for now. Old page: base Skeleton rank 2 here vs 6.1 on 502. |
| 128-2 | Unintelligent Undead | A Necromancer kills a Troll and then decides to animate it as a Zombie. A basic Troll has an additional 15 Life Points and Double Strength above a ... | out of scope | Monster Manual: monsters are out of scope for now. Old page: base Zombie rank 2 here vs 1.2 on 502. |

### 213 Changelog (12)

<https://www.bathlarp.co.uk/pages/213> — out of scope 12

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 213-1 | Gladiators | Mistral has boosted her Willpower by 2 and her Power Damage by 7 to fight some evil necromancers. However in the process of dealing with regenerating ... | out of scope | Old Changelog (2018): keeping Gladiator boosts going in play. |
| 213-2 | Remove <Strength> Weakness | Harlock has single strength and is under the effects of a double weakness. A friendly light mage casts Reduce Weakness on him. For the next 15 ... | out of scope | Old Changelog: Reduce Weakness in play. |
| 213-3 | 2017-08-14 | Ariel has no Strength and 1H Sword Proficiency, so does 4’s with her normal 1H sword. She casts up Shocking Grasp 39, which requires 2 hands, so she ... | out of scope | Old Changelog: delivering Shocking Grasp through a weapon in play. |
| 213-4 | 2017-06-06 | Archibald (a member of the Towers) sells an item for 5g7f, he pays 5f tax. He next sells an item for 2f, he pays 0f tax. He next sells an item for ... | out of scope | Old Changelog: guild tax (money). |
| 213-5 | 2017-02-20 | A Fetch has Dexterity 2 and Toughness 1. It is hit by a Fire Dart 4, it only takes 1 point of damage. It is hit by a Combust 4, it only takes 2 ... | out of scope | Old Changelog: a Fetch taking damage in play. |
| 213-6 | 2017-02-20 | Fazer McFadden is attacked by a Combust 4. He orders his Fetch to intercept the attack. The Fetch has 1 Toughness (which can be used as Power ... | out of scope | Old Changelog: a Fetch taking damage in play. |
| 213-7 | 2016-06-01 | Vilnius is wearing Studded Thick Leather (giving him 3 Armour) all over his body except his head, which has a Thin Leather hat (giving him 1 Armour). ... | out of scope | Old Changelog: Air Blast damage in play. |
| 213-8 | 2016-06-01 | Kane has the following Body points: Head -1, Chest 7, Left Arm 7, Right Arm -6, Left Leg 4, Right Leg 4. He is hit by a Touch to Range Shocking Grasp ... | out of scope | Old Changelog: location targeting and healing in play (as 797 'Location Specific Effects'). |
| 213-9 | 2016-06-01 | Kane has the following Body points: Head -1 (and hence bleeding), Chest 3, Left Arm 7, Right Arm -6, Left Leg 4, Right Leg 4. He drinks a potion of ... | out of scope | Old Changelog: location targeting and healing in play (as 797 'Location Specific Effects'). |
| 213-10 | 2016-04-01 | An enemy Mage casts Dispel Magic 2 on Magma’s sword, which removes the Blades Sharp 2 AND the associated Spell Weave 3 and Ice Blade 3. | out of scope | Old Changelog: dispelling in play; Spell Weave isn't modelled. |
| 213-11 | 2016-04-01 | Magma downcasts a Spell Weave 3 (lvl 3) on his 1H sword to combine Ice Blade 3 (lvl 3) and Blade Sharp 2 (lvl 2) as a Spell Weave 2 (lvl 2) for 1 ... | out of scope | Old Changelog. Spell Weave (still on the General list) isn't modelled in the weapon what-if (curated note: 'not modelled'), so Blade Sharp + Ice Blade on one weapon isn't offered. |
| 213-12 | 2016-04-01 | Magma has 11 Mana tied up in his 1H sword for an hour. During this time this Mana cannot be rested/meditated/slept back. | out of scope | Old Changelog: Mana tied up in a running casting, in play. |

### 219 Weather (2)

<https://www.bathlarp.co.uk/pages/219> — out of scope 2

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 219-1 | Mass Rust | A party of brave adventurers are fighting a group of Orcs, and have nearly finished defeating them when a Priest of Chaos turns up and casts Mass ... | out of scope | Mass Rust on weapons in play. |
| 219-2 | Nature Gift <n> | Cal has a maximum of 30 Standing, he has cast 5 instant Heal Life 4’s (total 5 Standing) and a Bless 2 for 15 minutes (2 Standing). So he currently ... | out of scope | Standing/Mana transfer limits in play. |

### 221 Necromancy (3)

<https://www.bathlarp.co.uk/pages/221> — out of scope 3

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 221-1 | Detect Undead | Lexi casts Detect Undead 2, before encountering 2 Skeletons and a Death Knight. She calls “Recognise Undead Mastery”. The monsters reply Skeleton and ... | out of scope | Detect Undead / Recognise Undead calls in play. |
| 221-2 | Paralysis <n> | G’Mord, with 2 Toughness, is attacked by a small Ghoul doing Paralysis 2. As his Toughness equals the Paralysis effect, he ignores it and pounds the ... | out of scope | Paralysis resisted by Toughness in play. |
| 221-3 | Bind the Soul <n> | Scarp the Human Necromancer has 30 Life Points and has sacrificed a peasant (also with 30 Life Points) while casting Bind the Soul. Later, he is ... | out of scope | Bind the Soul healing on death is in play; Body Points per location aren't computed (PLAN LATER). |

### 242 Darkness (1)

<https://www.bathlarp.co.uk/pages/242> — out of scope 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 242-1 | <Strength> Shadow Web | Titus is hit by Double Shadow Web and has Strength. He takes 10 seconds to break free. | out of scope | Shadow Web break-free time in play. |

### 250 Dark Druids (1)

<https://www.bathlarp.co.uk/pages/250> — not built 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 250-1 | Dire Form <n> | Dark Thunder Claw has claws that strike for 6 Lightning 1. He casts Dire Form 2 on himself, choosing the above option once. His claws now strike for ... | not built | Dire Form's Animal option (claws strike Unholy at half damage, +2 per extra pick) isn't curated; the weapon what-if can't show Unholy 3/5. Low priority: Dark Druids are not for PCs. |

### 486 Bounty Hunters (1)

<https://www.bathlarp.co.uk/pages/486> — out of scope 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 486-1 | Bonuses | A bounty has been placed on the fugitive ‘The Raven’ for not paying his bar tab at the Salty Seaman. Bounty Hunter Keale (who just has Recognise ... | out of scope | GM-awarded Fugitive Knowledge bonus; in play. |

### 487 Humacti (2)

<https://www.bathlarp.co.uk/pages/487> — not built 1, out of scope 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 487-1 | Bonuses | Cecil casts Detect Undead 2. This grants him the ability to call “Recognise Undead Mastery”. Additionally he decides to gain a Creature Lore bonus ... | out of scope | In-play Creature Lore from Detect Undead; shown as casting-modifier text. |
| 487-2 | Bonuses | Redferne, a a Guild Rank 22 Humacti has 2 natural Willpower, his Humacti bonus gives him an extra 2 Willpower added to Turn Undead. This gives him a ... | not built | Half the caster's Willpower (rounded down) is added to a casting with the Willpower type, up to double its effect ("Willpower Spells/Miracles", 797): a general casting rule, not a guild ability. The Humacti Guild Rank / 10 bonus is shown as the modifier's level (untested); the boosted calls (Turn Undead 1 as 2, 2 as 4, 3 as 5) aren't shown. |

### 488 Druids (6)

<https://www.bathlarp.co.uk/pages/488> — tested 4, partly tested 1, out of scope 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 488-1 | Bonuses | As a Animal Druid, Sy has the following Sect by default: Animal: +0 She’s also learnt the Tree miracle “Tree Heal”, which makes the Tree Sect her ... | tested | `tests/character/test_schools_and_paths.py::test_druid_surcharge_reduction`, `tests/character/test_schools_and_paths.py::test_sy_takes_no_reduction_at_guild_rank_30`, `tests/character/test_schools_and_paths.py::test_sy_reductions_named_at_her_full_guild_rank`: Guild Rank 15, and Sy's whole timeline (fixed in M5c step 1); also as the app records her, each reduction naming its Guild Rank (R251). |
| 488-2 | Tree | Silvanus, a Guild Rank 50 Oak Druid, has an innate Bark Skin 2. If he casts Bark Skin 4, the effects stack, so he is effectively in Bark Skin 6 (The ... | tested | `tests/combat/test_tree_druid_armour.py::test_innate_adds_to_a_cast_bark_skin`: Asserts Bark Skin 6 Normal and the 0 Normal / 3 Power trade; in-between splits (2/2) aren't shown by design. |
| 488-3 | Tree Charm <n> | Sapwood casts Bark Skin 10 as 6 Normal protection and 2 power protection. His dexterity penalty is -6. | partly tested | `tests/combat/test_tree_druid_armour.py::test_innate_adds_to_a_cast_bark_skin`: Full trade (penalty = Normal left) asserted. The 6 Normal / 2 Power split can't be shown: only best-for-Normal and best-for-Power rows exist. |
| 488-4 | Animal | Tiddles has a Fur Skin 10 running and has Dexterity 2. If he has Manoeuvre in Armour 0 he can make no use of his Dexterity. If he has Manoeuvre in ... | tested | `tests/combat/test_whatif_armour.py::test_an_animal_druid_s_fur_skin_penalty`: Fur Skin 10, Dexterity 2, Manoeuvre 0/1/2 gives usable Dexterity 0/1/2. |
| 488-5 | Animal | Tiddles has a Fur Skin 2 running and has Dexterity 5. If he has Manoeuvre in Armour 0 he can use of 3 points of his Dexterity. If he has Manoeuvre in ... | tested | `tests/combat/test_whatif_armour.py::test_an_animal_druid_s_fur_skin_penalty`: Fur Skin 2, Dexterity 5, Manoeuvre 0/1/2 gives Dexterity 3/4/5. |
| 488-6 | Weather | Rhegor can cast Lightning Dart 10 as Lightning Dart 6 against 3 people within 20’ of him. | out of scope | In-play chaining of Lightning Dart; shown as a casting modifier. |

### 492 Animal (5)

<https://www.bathlarp.co.uk/pages/492> — out of scope 5

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 492-1 | Recognise Smell | Sy has no Recognise Smell skill, she casts Recognise Smell and gains Recognise Smell Proficiency for the duration of the miracle. | out of scope | In-play temporary skill from a casting. |
| 492-2 | Recognise Smell | Sy has the Recognise Smell Expertise skill, she casts Recognise Smell and now has Recognise Smell Mastery for the duration of the miracle. | out of scope | In-play temporary skill from a casting. |
| 492-3 | Animal Leap <n> | Thunder Claw is caught in a Grip effect and has no strength. He cannot Animal Leap. | out of scope | In-play Animal Leap conditions. |
| 492-4 | Animal Leap <n> | Later in the day, Thunder Claw has cast Strength and is caught in an Entangle effect. He can choose to Animal Leap and instantly break free of the ... | out of scope | In-play Animal Leap conditions. |
| 492-5 | Nature Gift <n> | Cal has a maximum of 30 Standing, he has cast 5 instant Heal Life 4’s (total 5 Standing) and a Bless 2 for 15 minutes (2 Standing). So he currently ... | out of scope | In-play Standing spent and Life Gift. |

### 493 Life (15)

<https://www.bathlarp.co.uk/pages/493> — partly tested 1, not built 1, out of scope 13

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 493-1 | Detect Undead | Lexi casts Detect Undead 2, before encountering 2 Skeletons and a Death Knight. She calls “Recognise Undead Mastery”. The monsters reply Skeleton and ... | out of scope | Detect Undead / Recognise Undead calls in play. |
| 493-2 | Courage <n> | Carlsberg has a level 5 Holy Symbol of Justice and casts Courage 2 on Eagleson to help him resist the Fear effects of the Conclave of Death Priests ... | out of scope | Holy Symbol boost to Courage in play. |
| 493-3 | Life Shield <n> | Life Shield 5 can be cast as Life Shield 5 (Unholy 5), Life Shield 5 (Ice 4, Fire 4), or Life Shield 4 (Ice 3, Fire 3) for an hour. | partly tested | `tests/combat/test_whatif_armour.py::test_life_shield_is_a_note`: Notes: DR 5 against one type (15 minutes), 'as Life Shield 4' DR 4 (1 hour). Splitting over two types (Ice 4, Fire 4) isn't modelled. |
| 493-4 | Life Shield <n> | Vertonius, a Rank 90 Paladin, has a Life Shield 4 (Bleeding 2, Ice 2, Unholy 2) active, and 9 points of Paladin Protection providing Normal and Power ... | out of scope | Damage taken in play; Life Shield is a what-if note (R193), Paladin protection on the sheet. |
| 493-5 | Life Shield <n> | Carlsberg has Willpower 2 and 10 Death Thresholds (giving a notional Death Threshold of 12). He casts Life Shield 2 on himself. His notional Death ... | not built | Minor: the sheet has Death Threshold and Willpower but not the Life at which the character dies (-(DT+WP), 787), nor Life Shield's +n to it in the what-if notes. |
| 493-6 | Cure Disease <n> | Rubble has 2 points of Toughness and has a Level 3 Disease (Drain Life 20). A Cure Disease 1 would be needed to cure them. | out of scope | Cure Disease level vs natural Toughness in play. |
| 493-7 | Cure Disease <n> | Beecham has learnt Cure Disease 5. He can cast this as Disease Resistance 1, lasting for 24 hours, or Disease Resistance 0, lasting for 48 hours. | out of scope | Down-casting Cure Disease as Disease Resistance: in-play duration, not a combat value. |
| 493-8 | Cure Disease <n> | Early in their career, Wychwood and his patrol have been attacked by two types of plague zombie. A guard has a Cause Disease (Demoralise 2) and a ... | out of scope | Disease cures (base + active component) in play. |
| 493-9 | Life Gift <n> | Cal has a maximum of 30 Standing, he has cast 5 instant Heal Life 4’s (total 5 Standing) and a Bless 2 for 15 minutes (2 Standing). So he currently ... | out of scope | Standing/Mana transfer limits in play. |
| 493-10 | Miracle Gift <n> | Just, a Human Priest of Justice can use Miracle Gift 1 to transfer Heal Life 9 to any character who does not follow the Path of Nature. For 15 ... | out of scope | Miracle Gift's temporary loss of the chain in play. |
| 493-11 | Life Lace <n> | A Death follower is in 3 Power Armour and hit by a Life Lace 8. Therefore they are drained of 5 Standing. If they were a Might follower they would be ... | out of scope | Life Lace Standing drain in play. |
| 493-12 | Turn Undead <n> | Bregan has a level 3 Holy Symbol of Life and a Willpower of 2. He is attacked by a Zombie and quickly casts Turn Undead 2, adding his Willpower ... | out of scope | Turn Undead with Willpower / Holy Symbol in play. |
| 493-13 | Turn Undead <n> | Bregan knows that the Skeletons attacking the group must have a Willpower less than 1 as otherwise they would have been able to cross his Undead Ward ... | out of scope | Turn Undead cast as Destroy Undead in play. |
| 493-14 | Death Ward <n> | Just casts Death Ward 1 across a doorway, which blocks a large group of Skeletons. Though blocked, one of the Skeletons uses a bow to shoot arrows at ... | out of scope | Death Ward in play. |
| 493-15 | Strike Resistance <n> | Rubble the Guard is in 18 armour which is his only protection and has a Strike Resistance 5 active. He is hit for the following: | out of scope | Strike Resistance vs special strikes in play. |

### 496 Monster Manual (new) (13)

<https://www.bathlarp.co.uk/pages/496> — out of scope 13

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 496-1 | How to use this manual | A GM is putting an encounter of some wolves and a bear into a game. They decide that the wolves as pack hunter creatures specialising in backstab ... | out of scope | Monster Manual: monsters are out of scope for now. GM guidance. |
| 496-2 | How to use this manual | A GM puts Clay Sand Elements onto a game and decides that they take damage from Gale effects and double damage from Air Blast as the air. This should ... | out of scope | Monster Manual: monsters are out of scope for now. GM guidance. |
| 496-3 | How to use this manual | A GM puts an Undead ghost into a game. In addition to all the base traits and features of Undead, it also gains the Incorporeal ability. If a GM ... | out of scope | Monster Manual: monsters are out of scope for now. GM guidance. |
| 496-4 | Monster Casting Options | A Will-o-the-wisp cannot talk, but can make distracting noises and whistling noises to cast Command effects to lure people into the swamp to drown. | out of scope | Monster Manual: monsters are out of scope for now. |
| 496-5 | Monster Casting Options | A Dark Elemental has access to Darkness castings but is otherwise unable or unwilling to speak. They can speak whilst casting, for example “The Dark ... | out of scope | Monster Manual: monsters are out of scope for now. |
| 496-6 | Monster Casting Options | A Zombie is inherently stupid but also terrifying. Some Zombies have Innate Fear effects. | out of scope | Monster Manual: monsters are out of scope for now. |
| 496-7 | Monster Casting Options | A Vampire is innately vampyric and has Innate Steal Life. | out of scope | Monster Manual: monsters are out of scope for now. |
| 496-8 | Innate/Natural Casting Use Limits and Costs | Zombies buy Innate Fear at 5 x Level +1 points. A GM purchases Innate Death Fear 1, a Level 1 Death Miracle, for 10 points, giving the Zombie 1 use ... | out of scope | Monster Manual: monsters are out of scope for now. Numbers check (Death Fear 1 level 1 = 10; +2+3 uses). |
| 496-9 | Monster Skill Limitations | Drew’s Mercenaries are lead by Drew, survivor of many battles. Whilst the rank and file of Drew’s mercenaries only have Weapon Expertise, Drew ... | out of scope | Monster Manual: monsters are out of scope for now. |
| 496-10 | Monster Skill Limitations | All Demons have access to both Chaos miracles and spells from their element to any level and require no teacher. | out of scope | Monster Manual: monsters are out of scope for now. |
| 496-11 | Monster Skill Limitations | All members of the extraplanar groups serving “The Princess” are members of a Guild equivalent to the Defenders of the Kingdom. | out of scope | Monster Manual: monsters are out of scope for now. |
| 496-12 | Monsters and Kingdom Favour | The Griffin Empire, a large polity on Bader, has been known to grant ‘Empire Boons’ to its champions. | out of scope | Monster Manual: monsters are out of scope for now. Flavour. |
| 496-13 | Monsters and Kingdom Favour | Shadow Wolf, Guildmaster of the Darkblades, has been observed to be totally immune to the Speak With Dead Miracle by methods unknown. This is a Hero ... | out of scope | Monster Manual: monsters are out of scope for now. Flavour. |

### 502 Undead (14)

<https://www.bathlarp.co.uk/pages/502> — out of scope 14

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 502-1 | Possess Living Body <n> (30 + (10 x level) points) | Human Possession Ghost Possess Living Body 2: 40 (Possess Living Body 1) + 50 (Possess Living Body 2) = 90 Points. | out of scope | Monster Manual: monsters are out of scope for now. Numbers check. |
| 502-2 | Innate Death Miracle (5 x ‘Learn Miracle’ Base Race (Priest) skill points or 5 x (level + 1) points) | Human Skeleton Drain Life 9: 5 (Drain Life 4) + 10 (Drain Life 9) = 15 Points. Cause Disease 0 [Drain Life 4]: 30 Points. | out of scope | Monster Manual: monsters are out of scope for now. Drain Life 4/9 are levels 0/1: 5 + 10 checks. |
| 502-3 | Innate Death Miracle (5 x ‘Learn Miracle’ Base Race (Priest) skill points or 5 x (level + 1) points) | Orc Skeleton Drain Life 9: 5 (Drain Life 4) + 10 (Drain Life 9) = 15 Points. Cause Disease 0 [Drain Life 4]: 60 Points. | out of scope | Monster Manual: monsters are out of scope for now. |
| 502-4 | Innate Necromantic Spell (5 x ‘Learn Spell’ Base Race (Mage) skill points or 5 x (level + 1) points) | Human Skeleton Fear 2: 5 (Fear 1) + 10 (Fear 2) = 15 Points Paralysis 2: 45 (Paralysis 1) + 75 (Paralysis 2) = 120 Points | out of scope | Monster Manual: monsters are out of scope for now. Paralysis checks (Human Mage 3 x (l+1) x 5). |
| 502-5 | Innate Necromantic Spell (5 x ‘Learn Spell’ Base Race (Mage) skill points or 5 x (level + 1) points) | Orc Skeleton Fear 2: 5 (Fear 1) + 10 (Fear 2) = 15 Points Paralysis 2: 75 (Paralysis 1) + 125 (Paralysis 2) = 200 Points | out of scope | Monster Manual: monsters are out of scope for now. |
| 502-6 | Natural Command, Suggestion or Charm <n> (1 x (level + 1) points) | Human Vampire Natural Charm 2: 6 (Natural Charm 1) + 8 (Natural Charm 2) = 14 points | out of scope | Monster Manual: monsters are out of scope for now. Charm 1/2 are levels 5/7: 6 + 8 checks. |
| 502-7 | Innate Steal Life <n> (5 x (level + 1) points) | Human Vampire Innate Steal Life 8: 15 (Innate Steal Life 4) + 20 (Innate Steal Life 8) = 35 points | out of scope | Monster Manual: monsters are out of scope for now. Steal Life 4/8 are levels 2/3: 15 + 20 checks. |
| 502-8 | Natural Weakness <n> (15 x level points) | Human Shadow Natural Triple Weakness: 15 (Natural Weakness) + 30 (Natural Double Weakness) + 45 (Natural Triple Weakness) = 90 points | out of scope | Monster Manual: monsters are out of scope for now. |
| 502-9 | Natural Paralysis <n> (5 x level points) | Human Ghoul Natural Paralysis 2: 5 (Natural Paralysis 1) + 10 (Natural Paralysis 2) = 15 points | out of scope | Monster Manual: monsters are out of scope for now. |
| 502-10 | Resistance (Half Willpower CP cost (rounded down)) | A Human Skeleton uses the Human Warrior skill table and can learn Willpower 1 for 9 CPs and Resistance 1 for 4 CP. Against all mental effects it has ... | out of scope | Monster Manual: monsters are out of scope for now. Willpower 1 = 9 (Human Warrior), half = 4 checks. |
| 502-11 | Zombie | A Necromancer kills a Troll and then decides to animate it as a Zombie. A basic Troll has an additional 15 Life Points and Double Strength above a ... | out of scope | Monster Manual: monsters are out of scope for now. |
| 502-12 | Skeleton | A Necromancer kills a Troll and then decides to animate it as a Skeleton. A basic Troll has an additional 45 Life Points and Strength & Double ... | out of scope | Monster Manual: monsters are out of scope for now. |
| 502-13 | Ghoul | A Necromancer kills a Troll and then decides to animate it as a Ghoul. A basic Troll has an additional 45 Life Points above a base Ghoul. As Trolls ... | out of scope | Monster Manual: monsters are out of scope for now. |
| 502-14 | Shadow | A Necromancer kills a Troll and then decides to animate it as a Shadow. A basic Troll has an additional 45 Life Points above a base Shadow. As Trolls ... | out of scope | Monster Manual: monsters are out of scope for now. |

### 504 Arcane (3)

<https://www.bathlarp.co.uk/pages/504> — out of scope 3

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 504-1 | Innate <School> Spell (2 x (level + 1) points for Elementals or 10 x (level + 1) points for Demon/Devil/Angels) | Earth Elemental Endurance 6: 2 (Endurance 3) + 4 (Endurance 6) = 6 Points | out of scope | Monster Manual: monsters are out of scope for now. Numbers check. |
| 504-2 | Innate <Path> Miracle (5 x (level + 1) points) | Demon Drain Wounds 9: 5 (Drain Wounds 4) + 10 (Drain Wounds 9) = 15 Points Chaos Blade 4: 5 (Chaos Blade 1) + 10 (Chaos Blade 2) + 15 (Chaos Blade 3) ... | out of scope | Monster Manual: monsters are out of scope for now. Numbers check. |
| 504-3 | Disruptive Touch (5 x level points) | Demon Disruptive Touch 2: 5 (Disruptive Touch 1) + 10 (Disruptive Touch 2) = 15 Points | out of scope | Monster Manual: monsters are out of scope for now. |

### 505 Plant (1)

<https://www.bathlarp.co.uk/pages/505> — out of scope 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 505-1 | Innate Tree Miracle (10 x (level + 1) points) | Treant Tree Recall 1: 10 (Tree Recall 0) + 20 (Tree Recall 1) = 30 Points | out of scope | Monster Manual: monsters are out of scope for now. Numbers check. |

### 516 Artificers (2)

<https://www.bathlarp.co.uk/pages/516> — partly tested 1, out of scope 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 516-1 | Bonuses | Normally the Quality of a Potion limits the level of effect that can be embedded are: Ubiqutious: 0 – 4 Common: 5 – 9 Superior: 10 – 14 Masterwork: ... | partly tested | `tests/character/test_choices.py::test_artificer_expertise_per_five_item_levels`: Second pick blocked at 9 levels, allowed at 10; a third blocked. Potion quality limits are crafting, not tracked. |
| 516-2 | Bonuses | A Daily item requires a superior item to make, which allows 1 effect to be embedded in it. Dracen has improved his expertise in Daily items once. ... | out of scope | Crafting/embedding effects into items isn't tracked; the expertise pick itself is modelled. |

### 517 Gladiators (10)

<https://www.bathlarp.co.uk/pages/517> — tested 6, out of scope 4

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 517-1 | Gladiator Points | Mattias spends 3 Gladiator Points to do 3 Power Damage. He must now do 3 Power damage with any weapons he uses for the next 15 minutes. He cannot ... | out of scope | In-play: a running Gladiator Point boost can't be lowered. |
| 517-2 | Gladiator Points | Nightshade has 5 Dexterity, 2 Willpower and 1 Toughness. He has a first Daily Power Armour threshold of 5 (at 1 GP per point), a second of 2 (at 2 GP ... | tested | `tests/combat/test_gladiator_armour.py::test_daily_power_armour_thresholds`: Asserts costs 5/9/12/16 for 5/7/8/9 points with stats (2, 1, 5). |
| 517-3 | Gladiator Points | Marius has 3 Dexterity, 3 Willpower and 3 Toughness. He has a first Daily Power Armour threshold of 3 (at 1 GP per point), a second of 3 (at 2 GP per ... | tested | `tests/combat/test_gladiator_armour.py::test_daily_power_armour_thresholds`: Asserts 9 points cost 18 with (3, 3, 3); the 4 GP beyond 9 is only asserted for Nightshade. |
| 517-4 | Gladiator Points | Mattias has 4 Willpower, 4 Toughness and 0 Dexterity. He has a first Daily Power Armour threshold of 4 (at 1 GP per point), a second of 4 (at 2 GP ... | tested | `tests/combat/test_gladiator_armour.py::test_a_zero_third_threshold`: Willpower 4, Toughness 4: Daily Power Armour 8 costs 12, 9 costs 16. |
| 517-5 | Gladiator Points | Brend has Double Strength. He spends 3 Gladiator points to boost this to Triple Strength (or 6 Gladiator points to boost this to Quadruple Strength ... | tested | `tests/combat/test_guild_combat.py::test_gladiator_points_split_for_the_most_normal_damage`: Indirect: the 30-point split asserts +2 Strength for 6 points (3 GP a level). |
| 517-6 | Gladiator Points | Cyrus has Willpower 2 and is targeted by a Fear 4. He immediately spends 4 Gladiator Points to boost to Willpower 4 temporarily, shaking off the ... | out of scope | In-play Resist Willpower against one casting; not a what-if value. |
| 517-7 | Gladiator Points | Cyrus has Willpower 2. He spends 6 Gladiator Points to boost this to Willpower 4 for 15 minutes. | out of scope | Boost Willpower isn't a point_boost (no Willpower what-if; user scoped the what-ifs to damage, Power armour and Toughness). |
| 517-8 | Overuse | Mistral spends 10 Gladiator Points to do 10 Power Damage for 15 minutes. To do 11 Power Damage it would cost 12 Gladiator Points, 20 Power Damage 30 ... | tested | `tests/combat/test_guild_combat.py::test_gladiator_points_all_on_mystic_damage`, `tests/combat/test_guild_combat.py::test_power_damage_overuse`, `tests/combat/test_guild_combat.py::test_mystic_damage_for_the_points`: Power damage costs 10/12/30/33 for 10/11/20/21 points; what-if: 10 GP Mystic 10, 11 GP still 10, 12 GP 11. |
| 517-9 | Overuse | Mistral has Strength. To boost this to Quadruple Strength would cost 9 Gladiator Points, Quintuple Strength 13 Gladiator Points. | tested | `tests/combat/test_guild_combat.py::test_strength_overuse`: Strength boost: 3 levels (to Quadruple) cost 9, 4 levels (Quintuple) cost 13. |
| 517-10 | Extension | Mistral has boosted her Willpower by 2 and her Power Damage by 7 to fight some evil necromancers. However in the process of dealing with regenerating ... | out of scope | In-play Extension of boosts. |

### 518 Defenders (8)

<https://www.bathlarp.co.uk/pages/518> — tested 5, partly tested 1, out of scope 2

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 518-1 | The Defenders of the Kingdom | Jack, a Guild Rank 22 Guard Corporal, changes class to Scout and joins the Pathfinders. His title becomes Pathfinder Corporal. | tested | `tests/character/test_titles.py::test_a_change_of_branch_keeps_the_title`: Guard Corporal at Guild Rank 22 joins the Pathfinders: 'Pathfinder Corporal'. The class change is left out (R11). |
| 518-2 | Ranks | At Guild Rank 45, Kelvor become a Sergeant and gains the appropriate bonuses. However realizing the NCO route is not for him, he requests transfer to ... | tested | `tests/character/test_ranks.py::test_officer_bonuses_come_one_title_late`, `tests/character/test_ranks.py::test_one_title_at_a_time`: Kelvor: Lieutenant gains nothing, keeps Sergeant's; Captain gains the Lieutenant's. The transfer ends the Sergeant title (R248). |
| 518-3 | Non Commissioned Officer (NCO) Ranks | Marduk is Rank 50, at Guild Rank 45, he becomes a Sergeant, and is awarded 10 bonus CPs which he spends on various skills. However, he is still ... | tested | `tests/character/test_ranks.py::test_promotions_give_bonus_cp`, `tests/character/test_ranks.py::test_bonus_cp_dont_count_for_rank`: Joined at Rank 5, Rank 50, Corporal then Sergeant: Rank 50, Guild Rank 45, 15 bonus CP. |
| 518-4 | Non Commissioned Officer (NCO) Ranks | After a particular event in which several Kingdom citizens die, Marduk is demoted to Corporal. After a few more heroic adventures, he is once more ... | tested | `tests/character/test_ranks.py::test_bonus_cp_once_per_title`: Re-promotion to Sergeant gives no more bonus CP. |
| 518-5 | Non Commissioned Officer (NCO) Ranks | Marduk is leading two other Defenders, a Guard and a Warden, when they are attacked by a Priest of Death and the Undead he has controlled. During the ... | out of scope | In-play use of the Rally / Remove Fear ability (its uses are on the sheet). |
| 518-6 | Inspire | Captain Fireheart gives a speech to Inspire the three Defenders, including a Lieutenant under his command. This is a rousing speech concerning the ... | out of scope | In-play speech and who benefits; a Captain's Inspire Willpower 1 on the sheet is asserted via test_officer_bonuses_come_one_title_late. |
| 518-7 | Self Preservation | Issuis is a Guild Rank 5 Defender, who’s rich parents don’t want him fighting amongst the common plebians so they buy him a Lieutenant’s Commission ... | tested | `tests/character/test_ranks.py::test_bought_commission`: Asserts the note 'at least 45 Groats' for a bought Lieutenant commission. |
| 518-8 | Self Preservation | Issuis could buy an Overcaptain’s Commission by spending 100 Groats. Or he could become a Guild Rank 110 Overcaptain by spending 110 Groats. | partly tested | `tests/character/test_ranks.py::test_bought_overcaptain_commission`: Bought Overcaptain at Guild Rank 5: 'at least 100 Groats' and a request warning. The 110 Groats variant isn't modelled (Groats aren't tracked). |

### 519 Light (7)

<https://www.bathlarp.co.uk/pages/519> — out of scope 7

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 519-1 | Disguise <n> | Aurinyan only needs Disguise Specialisation to disguise himself as a Goblin, but would need Disguise Expertise to disguise himself as a Fire Goblin. | out of scope | Disguise level by creature, in play. |
| 519-2 | Disguise <n> | Aurinyan (an Elf) casts Disguise Specialisation (Orc). He then wanders down a path to talk to some Orcs. As he approaches the Orcs, they call ... | out of scope | Disguise vs Recognise Creature calls in play. |
| 519-3 | Disguise <n> | Aurinyan (an Elf) casts Disguise Expertise (Orc). He then wanders down a path to talk to some Orcs. As he approaches the Orcs, they call “Recognise ... | out of scope | Disguise vs Recognise Creature calls in play. |
| 519-4 | Disguise <n> | Aurinyan (an Elf) casts Disguise Proficiency (Elf). He then wanders down a path to talk to some Orcs. As he approaches the Orcs, they call “Recognise ... | out of scope | Disguise vs Recognise Creature calls in play. |
| 519-5 | Disguise <n> | Aurinyan (an Elf) casts Disguise Legendary Mastery (Orc dressed as a Dark Blade). He then wanders down a path to talk to some Orcs. As he approaches ... | out of scope | Disguise vs Recognise Creature calls in play. |
| 519-6 | Clear Sight (T)/(R) | Orchid is attacked by a drow who casts Blindness 1 on him, as he has no Willpower he is blinded. Fortunately, a nice Light Mage casts Clear Sight on ... | out of scope | Clear Sight removing Blindness in play. |
| 519-7 | Reduce <Strength> Weakness | Harlock has single strength and is under the effects of a double weakness. A friendly light mage casts Reduce Weakness on him. For the next 15 ... | out of scope | Reduce Weakness in play. |

### 520 Air (10)

<https://www.bathlarp.co.uk/pages/520> — out of scope 10

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 520-1 | Air Blast <n> | Vilnius is wearing Studded Leather (giving him 3 Armour) all over his body except his head, which has a Leather hat (giving him 2 Armour). He is hit ... | out of scope | Air Blast damage taken in play. |
| 520-2 | Wall of Air <n> | Breeze casts Wall of Air 6 in a circle around himself, while also protected by Harden 3. He is then attacked by an Orc with a 1H Axe, doing 9 points ... | out of scope | Wall of Air protects those behind it (curated: not the character's own armour); damage in play. |
| 520-3 | Wall of Air <n> | Breeze is behind a Wall Of Air 4. If hit for 10 he will take 6. If hit for Piercing 10 he will take Piercing 6. If hit for Swift 10 he will take ... | out of scope | Wall of Air vs special strikes in play. |
| 520-4 | Wall of Air <n> | Breeze is behind a Wall of Air 2 and has a Gale cast up. He is attacked by an arrow doing Swift Piercing 12. If the arrow goes through the Wall of ... | out of scope | Wall of Air with Gale vs missiles in play. |
| 520-5 | Shocking Grasp <n> | Ariel has no Strength and 1H Sharp Proficiency, so does 4’s with her normal 1H sword. She casts up Shocking Grasp 39, which requires 2 hands, so she ... | out of scope | `tests/combat/test_weapons.py::test_proficiency_and_strength`: Shocking Grasp release is in play (curated: an attack of its own). The 1H Sharp Proficiency base 4 is the sheet's weapon damage, asserted as 4+1 in the cited test. |
| 520-6 | Blink <n> | Thalassa casts Blink 3 and takes 2 players with her 20 paces. | out of scope | Blink in play. |
| 520-7 | Blink <n> | Thalassa casts Blink 4 and takes 2 players with her 20 paces, and all can go though solid objects. | out of scope | Blink in play. |
| 520-8 | Blink <n> | Thalassa casts Blink 5 and takes 2 players with her 20 paces, and all can go though solid objects and change their facing at the end. | out of scope | Blink in play. |
| 520-9 | Recall <n> | Faliece has a charged item containing 2 charges of Recall 0. He uses the first charge to set a recall point. He then gives the item to Thalassa who ... | out of scope | Recall from a charged item in play. |
| 520-10 | Recall <n> | Thalassa is about to enter what looks like a goblin invested cave, so she decides to set up an escape route. Locating a likely spot just off the ... | out of scope | Recall / Extension in play. |

### 521 Water (2)

<https://www.bathlarp.co.uk/pages/521> — out of scope 2

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 521-1 | Clear Mind (T)/(R) | Twinkle has a Fear 2 and a Charm 1 running on her. Bunty casts Clear Mind on Twinkle specifying that the Fear is removed. | out of scope | Clear Mind in play. |
| 521-2 | Mass Rust | A party of brave adventurers are fighting a group of Orcs, and have nearly finished defeating them when a Priest of Chaos turns up and casts Mass ... | out of scope | Mass Rust in play. |

### 522 Fire (6)

<https://www.bathlarp.co.uk/pages/522> — out of scope 6

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 522-1 | Combust <n> | Breeze is in a Storm Skin 3 when he is targeted by a Combust 6 spell. The Storm Skin reduces this by 3, so Breeze only takes 3 Life Point damage and ... | out of scope | Combust vs Storm Skin damage in play. |
| 522-2 | Mass Destroy | A party of brave adventurers are fighting a group of Orcs, and have nearly finished defeating them when a Priest of Chaos turns up and casts Mass ... | out of scope | Mass Destroy in play. |
| 522-3 | Heat Metal (T)/(R) | Mara casts Heat Metal on a metal breastplate. The Fire Power damage at end of each minute is as follows: 1, 2, 3, 4, 5, 6, 7, 8, 7, 6, 5, 4, 3, 2, 1. | out of scope | Heat Metal damage over time in play. |
| 522-4 | Heat Metal (T)/(R) | Mara casts Heat Metal on a metal breastplate and cancels it after 5 minutes. The Fire Power damage at end of each minute is as follows: 1, 2, 3, 4, ... | out of scope | Heat Metal damage over time in play. |
| 522-5 | Heat Metal (T)/(R) | Mara casts Heat Metal on a metal breastplate and extends it to an hour duration. The Fire Power damage at end of each minute is as follows: 1, 2, 3, ... | out of scope | Heat Metal damage over time in play. |
| 522-6 | Heat Metal (T)/(R) | Mara creates a permanent item of Heat Metal. As soon as it is created it begins to heat up. The Fire Power damage at end of each minute is as ... | out of scope | Heat Metal item damage over time in play. |

### 523 Earth (6)

<https://www.bathlarp.co.uk/pages/523> — out of scope 6

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 523-1 | Endurance <n> | Tinker, an Elven Earth Mage, casts Endurance 9 on herself just before she is hit for 4 points of damage by a Goblin. This causes her no damage, but ... | out of scope | Endurance damage buffer in play (not curated as armour). |
| 523-2 | Endurance <n> | Later on Tinker is again involved in battle, this time against an enemy Fire Mage, and quickly casts her Endurance 9. She is almost immediately hit ... | out of scope | Endurance damage buffer in play. |
| 523-3 | Endurance <n> | Tinker wants to recast Endurance 9, but the previous one is still in effect. She can either wait for 15 minutes or cast Dispel 2 on the old Endurance ... | out of scope | Recasting / dispelling Endurance in play. |
| 523-4 | Endurance <n> | Tinker has 2 points of Normal Armour. She is attacked by a monster doing 6 Lethal 5, thus she would normally take 4 Body Points to the head and 4 ... | out of scope | Endurance vs Lethal bleeding in play. |
| 523-5 | Endurance <n> | This time Tinker is attacked by a ghoul doing 6 Paralysis 2. She would normally lose 4 Body and Life Points, then be paralysed if her Toughness is ... | out of scope | Endurance vs Paralysis in play. |
| 523-6 | Mass Warp | A party of brave adventurers are fighting a group of Orcs, and have nearly finished defeating them when a Priest of Chaos turns up and casts Mass ... | out of scope | Mass Warp in play. |

### 524 General (31)

<https://www.bathlarp.co.uk/pages/524> — not built 3, out of scope 28

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 524-1 | Dispel Magic <n> | “Dispel Magic on that Fire Blade” Cast on a particular spell running on a weapon. If the Dispel Magic is not of sufficient level, it will have no ... | out of scope | Dispel Magic targeting in play. |
| 524-2 | Dispel Magic <n> | “Dispel Magic on your body” Cast on a target’s body to remove the highest level magical protection possible by the Dispel Magic. | out of scope | Dispel Magic targeting in play. |
| 524-3 | Dispel Magic <n> | “Dispel Magic on you” (this is the default if nothing is specified) Cast on a target or any of his carried items to remove the highest level magical ... | out of scope | Dispel Magic targeting in play. |
| 524-4 | Mass Dispel Magic <n> | “Mass Dispel Magic on all Fire Blades” Cast on a particular spell running on all weapons with 10’ of the target point. If the Dispel Magic is not of ... | out of scope | Mass Dispel Magic targeting in play. |
| 524-5 | Mass Dispel Magic <n> | “Mass Dispel Magic on all bodies” Cast on all target’s bodies with 10’ of the target point to remove the highest level magical protection possible by ... | out of scope | Mass Dispel Magic targeting in play. |
| 524-6 | Mass Dispel Magic <n> | “Mass Dispel Magic on all people” (this is the default if nothing is specified) Cast on all target’s or any of their carried items with 10’ of the ... | out of scope | Mass Dispel Magic targeting in play. |
| 524-7 | Spell Prime <n> | Worried about taking on a Chaos Priest with Weakness miracles, Arctus casts Spell Prime 2 followed by Strength with the condition of “when I’m weak”. | out of scope | Spell Prime trigger in play. |
| 524-8 | Spell Prime <n> | Arctus casts Spell Prime 4 followed by Blink 2 (specifying Go through solid objects & Increase distance by 10 paces) with the condition “when I shout ... | out of scope | Spell Prime trigger in play. |
| 524-9 | Mana Gift <n> | Mara, a Fire Mage, can use Mana Gift to transfer 2 points of Mana per minute to another Fire Mage or to transfer 1 point of Mana per minute to an ... | out of scope | Mana Gift transfer rates in play. |
| 524-10 | Mana Gift <n> | Akkarin has a maximum of 30 Mana, he has cast 5 instant Trip’s (total 5 Mana) and an Ice Blade 1 for 15 minutes (2 Mana). So he currently has 23 ... | out of scope | Standing/Mana transfer limits in play. |
| 524-11 | Spell Gift <n> | Mara can use Spell Gift 1 to transfer Fire Dart 2 to any character who is not a Water Mage. For 15 minutes, she loses all knowledge of Fire Dart 4, ... | out of scope | Spell Gift's temporary loss of the chain in play (the chain prerequisite itself is R35). |
| 524-12 | Spell Weave <n> | Magma has proficiency with a 1H sword and no Strength. He casts Spell Weave 3 (lvl 3) to combine Ice Blade 3 (lvl 3) and Blade Sharp 2 (lvl 2). His ... | not built | No combined 'Sharp 6, Ice 3' row: Blade Sharp and Ice Blade are shown side by side (R174, test_spells_from_two_schools_dont_stack). Curated note mentions only protective spells, page also covers weapon spells. Mana in play. |
| 524-13 | Spell Weave <n> | Magma has no armour. He casts Spell Weave 2 (lvl 2) to combine Fire Skin 3 (lvl 2) and Iron Skin 4 (lvl 2), gaining 4 points of Normal protection and ... | not built | No combined Fire Skin 3 + Iron Skin 4 row (4 Normal, 3 Power): two Schools are shown side by side (test_whatif_armour.py::test_two_schools_side_by_side). Mana in play. |
| 524-14 | Spell Weave <n> | An enemy Mage casts Dispel Magic 2 on Magma’s sword, which removes the Blades Sharp 2 AND the associated Spell Weave 3 and Ice Blade 3. | out of scope | Dispelling a weave in play. |
| 524-15 | Spell Weave <n> | Magma downcasts a Spell Weave 3 (lvl 3) on his 1H sword to combine Ice Blade 3 (lvl 3) and Blade Sharp 2 (lvl 2) as a Spell Weave 2 (lvl 2) for 1 ... | not built | Down-cast weave ('Sharp 5, Ice 2' for 1 hour) needs Spell Weave in the weapon what-if; not modelled. |
| 524-16 | Spell Weave <n> | Magma has 11 Mana tied up in his 1H sword for an hour. During this time this Mana cannot be rested/meditated/slept back. | out of scope | Mana tied up in a weave, in play. |
| 524-17 | Magic Pool <n> | Albert, a Fire Mage, and Barbarella, a Water Mage, both cast Magic Pool 2 and join hands. Albert can now cast up to level 2 spells known by ... | out of scope | Magic Pool in play. |
| 524-18 | Magic Pool <n> | Albert and Barbarella are joined by Cade, an Air mage. Each one casts Magic Pool 2, cast down to Magic Pool 1, to create a Pool with all three of ... | out of scope | Magic Pool down-cast for more casters, in play. |
| 524-19 | Magic Pool <n> | Albert uses Cade’s knowledge of Recall to cast Recall 0 to prepare a Recall point. Cade can never Recall to this point. | out of scope | Magic Pool / Recall in play. |
| 524-20 | Spell Immunity <n> | Zephyra casts Spell Immunity (Water-Ice Dart) on herself and can thus ignore any Ice Dart spell. | out of scope | Spell Immunity in play. |
| 524-21 | Spell Immunity <n> | Spell Immunity (Water-Ice Dart) gives you immunity to Ice Dart 2, Ice Dart 4, Ice Dart 6, Ice Dart 8, Ice Dart 10 etc. | out of scope | Spell Immunity scope in play. |
| 524-22 | Spell Immunity <n> | Spell Immunity (Fire-Flash) gives you immunity to Flash 1, Flash 2 etc. | out of scope | Spell Immunity scope in play. |
| 524-23 | Spell Immunity <n> | Spell Immunity (Earth-Grip) gives you immunity to Grip, Double Grip, Triple Grip etc. | out of scope | Spell Immunity scope in play. |
| 524-24 | Spell Immunity <n> | Spell Immunity (Chaos-Drain Wounds) gives you immunity to Drain Wounds 4 and Mass Drain Wounds 4. | out of scope | Spell Immunity scope in play. |
| 524-25 | Spell Immunity <n> | Spell Immunity (Death-Drain Life) gives you immunity to Drain Life 4, Drain Life 8, Drain Life 14, Drain Life 20 etc., it does not give you immunity ... | out of scope | Spell Immunity scope in play. |
| 524-26 | Spell Immunity <n> | Spell Immunity (Water-Command) gives you immunity to Command 1, Command 2, Mass Command 1 etc., it does not give you immunity to Suggestion & Charm. | out of scope | Spell Immunity scope in play. |
| 524-27 | Spell Immunity <n> | Spell Immunity (Fire-Flash) gives you immunity to Flash from the Fire list, it does not give you immunity to Flash from the Light list. | out of scope | Spell Immunity scope in play. |
| 524-28 | Spell Immunity <n> | If you are in a Grip, casting Spell Immunity (Earth-Grip) will not release you from it. | out of scope | Spell Immunity in play. |
| 524-29 | Spell Immunity <n> | Spell Immunity (Air-Gale) will not stop you being affected by a Gale spell. | out of scope | Spell Immunity in play. |
| 524-30 | Spell Immunity <n> | Spell Immunity (Death-Repel Life) will not stop you being affected by a Repel Life miracle. | out of scope | Spell Immunity in play. |
| 524-31 | Spell Immunity <n> | Spell Immunity (Fire-Flaming Hands) will not stop you being affected by a Flaming Hands spell. | out of scope | Spell Immunity in play. |

### 528 Tree (6)

<https://www.bathlarp.co.uk/pages/528> — tested 1, out of scope 5

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 528-1 | Miracle Gift <n> | Greyash can use Miracle Gift 1 to transfer Tree Heal (S) 10 to any character who has not learnt any non-Druidic miracles. For 15 minutes, he loses ... | out of scope | Miracle Gift's temporary loss of the chain in play. |
| 528-2 | Tree Recall <n> | Faliece has a charged item containing 2 charges of Recall 0. He uses the first charge to set a recall point. He then gives the item to Thalassa who ... | out of scope | Recall from a charged item in play. |
| 528-3 | Tree Recall <n> | Bones is about to enter what looks like a goblin invested cave, so he decides to set up an escape route. Locating a likely spot just off the path, he ... | out of scope | Tree Recall down-cast / distance in play. |
| 528-4 | Mass Warp | A party of brave adventurers are fighting a group of Orcs, and have nearly finished defeating them when a Priest of Chaos turns up and casts Mass ... | out of scope | Mass Warp in play. |
| 528-5 | Shillelagh <n> | Silvanus uses a wooden club with which is he proficient, thus causing 3 points per blow. When he casts Shillelagh 2 on the weapon he can chose to ... | tested | `tests/combat/test_whatif_weapons.py::test_shillelagh_power_is_capped_at_the_base_with_quality`, `tests/combat/test_whatif_weapons.py::test_silvanus_s_shillelagh`: Proficient 1H Club with Shillelagh 2: Normal row 5; Power row 3 plus Sap 2. |
| 528-6 | Nature Gift <n> | Cal has a maximum of 30 Standing, he has cast 5 instant Heal Life 4’s (total 5 Standing) and a Bless 2 for 15 minutes (2 Standing). So he currently ... | out of scope | Standing/Mana transfer limits in play. |

### 530 Spiritual Influences (3)

<https://www.bathlarp.co.uk/pages/530> — tested 2, out of scope 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 530-1 | Rules | Vertonius went on a patrol in which he was turned into the size of a pea. As a result he gained a spiritual influence as follows: Name: Touched by ... | tested | `tests/character/test_heroes.py::test_spiritual_influences_last_a_time_or_uses`: Touched by the Hand of Pod, Tree, level 1 recorded and on the sheet. |
| 530-2 | Rules | Being “Touched by the Hand of Pod”, Vertonius can use Plant Walk (S) once a day, a level 1 Tree miracle. | tested | `tests/character/test_heroes.py::test_spiritual_influences_last_a_time_or_uses`: Its once-a-day Plant Walk is a free-text Hero Ability from the influence, listed on the sheet. |
| 530-3 | Removing Spiritual Influences | George the Defender was the sole survivor of an assault by the Temple of Death and gained the Spiritual Influence “Run and Live” which is a level 1 ... | out of scope | Removal ritual, components and the GM's plot. Removing an influence (RemoveInfluence) is modelled and tested in test_heroes. |

### 537 Amazons (5)

<https://www.bathlarp.co.uk/pages/537> — tested 3, out of scope 2

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 537-1 | Fabled Enemy | The Prime Amazons have had an ongoing feud with the Trader Joe Universal Product Storage, and as a result all Prime Amazons can claim Trader Joe and ... | out of scope | Tribe lore; the app records only the Fabled Enemy category pick. |
| 537-2 | Fabled Enemy | The River Watchers are regularly harried by goblinoid creatures from Water Goblins to Trolls in their travels along the rivers of the jungle. They ... | out of scope | Tribe lore; picking the Goblinoids category is the modelled part (tested with Undead in test_character.py). |
| 537-3 | Bonuses | The Amazon Tribe of the Woodshire Exiles have been plagued by Wood Ghouls through the ages and have claimed them as their tribes Fabled Enemy. At ... | tested | `tests/character/test_choices.py::test_amazon_immunity_shows_on_the_sheet`: One immunity at Rank 10, Paralysis shown on the sheet. |
| 537-4 | Bonuses | Restless Hunter, of the Woodshire Exiles, has taken to hunting down and destroying Wood Ghouls. At Rank 20 they choose Tree Recall 2 as their ... | tested | `tests/character/test_choices.py::test_amazon_ability_level_set_by_the_rank_when_chosen`: Tree Recall 2 at Rank 20 allowed; level 4 or Rank 19 blocked. |
| 537-5 | Bonuses | Laughs at Death, of a tribe that have a continual dispute with the Temple of Death, chooses Heal Life 39 at Rank 60 to counter Enervate, as their ... | tested | `tests/character/test_choices.py::test_laughs_at_death_takes_a_level_6_ability`: Heal Life 39 (level 6) as a Fabled ability: allowed at Rank 60, blocked at 59. |

### 538 Barbarians (18)

<https://www.bathlarp.co.uk/pages/538> — tested 5, out of scope 13

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 538-1 | Bonuses | Ferrus, a Rank 50 Barbarian, has 10 uses of Rage per day. Upon his camp being attacked by a group of Drow, he flies into a Greater Rage to attack the ... | tested | `tests/character/test_stats.py::test_sheet_abilities_scale_with_rank`: Berserk Rage uses per day: 9 at Rank 45, 10 at Rank 50 (Ferrus). Spending them is in play. |
| 538-2 | Bonuses | Fazer McFadden is a Rank 5 Witch Doctor. At the beginning of the day he decides to borrow Toughness 1 from his Fetch. His Fetch is subsequently ... | out of scope | In-play borrowing and Life loss. |
| 538-3 | Bonuses | Fazer McFadden decides to teach his Fetch the level 1 Fire spell Combust 2. He performs a Fire ritual to cast the Combust 2, but instead of casting ... | out of scope | Teaching the Fetch a spell is an in-play ritual; the sheet shows slot levels only. |
| 538-4 | Bonuses | Fazer McFadden decides to teach his Fetch the level 2 Fire spell Fire Dart 4. The Fetch does not need to know Fire Dart 2. | out of scope | Fetch spell-store contents aren't recorded (slots only). |
| 538-5 | Bonuses | Fazer McFadden is attacked by an Orc doing Sharp 7 Fire 4. He asks his Fetch to intercept the attack, which means that he takes the Sharp 7. His ... | out of scope | In-play interception. |
| 538-6 | Bonuses | Fazer McFadden is attacked by a Combust 4. He orders his Fetch to intercept the attack. The Fetch has 1 Toughness (which can be used as Power ... | out of scope | In-play interception. |
| 538-7 | Bonuses | Fazer McFadden is attacked by a Unholy 6 Coma 1. He orders his Fetch to intercept the attack. The Fetch takes the Unholy 6 and is immune to the Coma ... | out of scope | In-play interception. |
| 538-8 | Fetches | Fazer McFadden, now a Rank 9 Witch Doctor, has been on a mighty adventure and has earned 20 CPs. He decides to transfer 10 of these to his Fetch, ... | tested | `tests/character/test_companions.py::test_fazer_transfers_ten_cp`: Costs 2 and 8, Rank 11, Fetch Willpower 2 and slots asserted. |
| 538-9 | Fetches | Dexterity 3 costs 24 CPs, it does NOT cost 8 CPs. | tested | `tests/character/test_companions.py::test_the_next_level_costs_in_full`, `tests/gui/test_companion.py::test_a_ladder_buys_up_to_a_level_and_takes_off_from_one`: Fetch Dexterity 3 costs 24 (and Basics offers it at that price). |
| 538-10 | Fetches | A Fetch has Dexterity 2 and Toughness 1. It is hit by a Fire Dart 4, it only takes 1 point of damage. It is hit by a Combust 4, it only takes 2 ... | out of scope | In-play damage to a Fetch. |
| 538-11 | Notes | If a Witch Doctor is in 2 power protection and their Fetch has 3 Toughness (effectively 3 power protection). The Witch Doctor is then hit for power ... | out of scope | In-play interception. |
| 538-12 | Bonuses | Morrigan von Angstine is a Rank 5 Shaman. At the beginning of the day she decides to borrow Toughness 1 from her Spirit Guide. Her Spirit Guide is ... | out of scope | In-play borrowing and Life loss. |
| 538-13 | Bonuses | Morrigan von Angstine is attacked by an Orc doing Sharp 7, Fire 4, Unholy 4. She asks her Spirit Guide to intercept the attack, which means that she ... | out of scope | In-play interception. |
| 538-14 | Bonuses | Morrigan von Angstine is attacked by a Unholy 6 Coma 1. She orders her Spirit Guide to intercept the attack. The Spirit Guide takes the Unholy 6 and ... | out of scope | In-play interception. |
| 538-15 | Spirit Guides | Morrigan von Angstine, now a Rank 14 Shaman, has conquered several foes and has earned 20 CPs. She decides to spend 8 of these giving her Spirit ... | tested | `tests/character/test_companions.py::test_morrigan_improves_her_spirit_guide`: 8 CP for Willpower 1, Rank 16. |
| 538-16 | Spirit Guides | Toughness 3 costs 27 CPs, it does NOT cost 9 CPs. | tested | `tests/character/test_companions.py::test_the_next_level_costs_in_full`: Spirit Guide Toughness 3 costs 27. |
| 538-17 | Spirit Guides | A Spirit Guide has Toughness 1. It is hit by a Disruption 2, it only takes 1 point of damage. | out of scope | In-play damage to a Spirit Guide. |
| 538-18 | Notes | If a Shaman is in 2 power protection and their Spirit Guide has 3 Toughness (effectively 3 power protection). The Shaman is then hit for Chaos 6, but ... | out of scope | In-play interception. |

### 545 Equipment Costs (2)

<https://www.bathlarp.co.uk/pages/545> — out of scope 2

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 545-1 | Ritual/Ceremony Items | Guard Throk the Mirrorsmasher received a Curse 5 for 4096 hours after an unfortunate dispute with an Anarchic Plane of Mirrors. He spends 1f to hire ... | out of scope | Hiring a ceremonialist: money and services. |
| 545-2 | Ritual/Ceremony Items | Arch Hydromancer Maximillian, a 13th circle water Ritualist, is deluged with requests for long term Ice Blade and Willpower castings. Due to his many ... | out of scope | Flavour about a ritualist's requests. |

### 546 Money (1)

<https://www.bathlarp.co.uk/pages/546> — out of scope 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 546-1 | Tax | Archibald (a member of the Towers) sells an item for 5g7f, he pays 5f tax. He next sells an item for 2f, he pays 0f tax. He next sells an item for ... | out of scope | Tax on sales: money. |

### 549 Items (13)

<https://www.bathlarp.co.uk/pages/549> — tested 3, out of scope 10

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 549-1 | Potions | G’Mord is given two vials, one containing two doses of Fire Skin 4 and the other containing a Heal Wounds 14 and a Heal Life 14. Drinking half of the ... | out of scope | Drinking potions in play; potions aren't in the inventory model. |
| 549-2 | Scrolls | Caffrey has been given a Scroll consecrated to Justice (and hence written in Justice Runes) which contains the level 5 miracle Bless 6. When he uses ... | out of scope | Using a scroll in play. |
| 549-3 | Scrolls | If a Life priest through some hero ability knew Death Runes (not usually possible), he still wouldn’t be able to use a Summon Undead Servant 1 Scroll ... | out of scope | Using a scroll in play. |
| 549-4 | Charged | Craise has an Amulet of Drain Wounds 9, with 3 charges. When used, Craise thinks about the Drain Wounds, touches the amulet and says “Item do thy ... | out of scope | Activating a Charged item in play. Charges left are recorded and tested (test_magic_items.py::test_a_charged_item_needs_a_charge). |
| 549-5 | Permanent | G’Mord finds a Sword with a Permanent Flame Blade 4. As the effect target’s the item, he gains the benefit of the effect immediately when he uses the ... | tested | `tests/combat/test_magic_items.py::test_a_permanent_flame_blade_on_its_sword`: Fire 4 with that sword on the plain sheet, not with another sword (R237). |
| 549-6 | Permanent | G’Mord has a Sword with a Permanent Flame Blade 4. During combat, his Flaming Sword is affected by a Dispel 4. This suppresses the Flame Blade 4 for ... | out of scope | Dispel suppressing an item's casting in play. |
| 549-7 | Permanent | Reena has a Permanent Item of Mighty Blow 1. In a fight she uses a Mighty Blow against an enemy. An hour later she can use Mighty Blow from the item ... | out of scope | Using an item's Mighty Blow in play. |
| 549-8 | Attunement | G’Mord has been given a Ring of Dexterity 2. Before he gains the benefit of the item he needs to claim it, put it on and then spend 24 hours with it ... | tested | `tests/combat/test_magic_items.py::test_a_ring_on_its_wearer`: The ring's Dexterity 2 on its wearer is asserted; the 24-hour attunement isn't tracked (every item taken as attuned, R235). |
| 549-9 | Using Items | Kavara creates a Daily item of Fire Skin 4 and attunes to it, she can then cast this as Fire Skin 4 or a Fire Skin 3 for an hour etc. once per day. ... | tested | `tests/combat/test_magic_items.py::test_a_daily_item_at_full_strength_only`: Physara's Daily Fire Skin 4 at full strength only is asserted; Kavara's down-cast as its maker isn't modelled (R236: the lead embedder isn't recorded). |
| 549-10 | Using Items | Physara has a Daily item of Blink 2. Once per day she can cast Blink 2 as as a 30 pace blink, a blink going through solid objects and changing facing ... | out of scope | Blink's options in play. |
| 549-11 | Using Items | Physara has a Permanent item of Spell Immunity 1. When she first attunes to the item, she chooses to be immune to Ice Dart. This cannot be changed. | out of scope | Spell Immunity's chosen spell isn't a combat value; item castings don't record options. |
| 549-12 | Destroying Items | Churl has a Common copper ring with a Daily Harden 1. In a fight with a Chaos Priest, the ring is destroyed. As the degradation time for a Level 1 ... | out of scope | Item destruction and degradation in play. |
| 549-13 | Destroying Items | Vertonius has a Permanent Item of Bless 1 with 1 level of the Hidden Feature and Consecrate Item (Life) 1. Before upgrading the item to a Permanent ... | out of scope | Upgrading an item (crafting). |

### 550 Spellsword (1)

<https://www.bathlarp.co.uk/pages/550> — not built 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 550-1 | Mystic Life <n> | Coseon has a maximum of 27 Life and is fully healed. He casts Mystic Life 12 increasing his maximum Life to 39 with the associated maximum Body of 26 ... | not built | Mystic Life isn't curated and Body Points per location aren't modelled (PLAN 'LATER': ceil(Life/3), chest ceil(2 Life/3)). Sketch once built: max Life 27 + Mystic Life 12 -> 39, chest 26, others 13. |

### 582 Backgrounds (33)

<https://www.bathlarp.co.uk/pages/582> — tested 4, out of scope 29

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 582-1 | Using Background Skills | A Patrol goes to Port Pilchard to fight some Sea Goblins and board a ship to attack the Goblin pirates. In the process, Broko has to sail a boat to a ... | out of scope | Using a background skill in play (Nomad has Sailing: test_backgrounds::test_the_background_table_is_data). |
| 582-2 | Using Background Skills | A Patrol is lost in the desert and are running low on water. A clever Pathfinder uses their Transport skill to guide the group along known trails ... | out of scope | Using background skills in play. |
| 582-3 | Acquiring Background Skills | Carabas is the grandson of a Marquis, but has become a Seeker. He want to be able to Swim, Gamble, Ride, Scribe and know maths. This is too many ... | tested | `tests/character/test_guilds.py::test_free_background_skills`, `tests/character/test_backgrounds.py::test_carabas_four_free_skills_at_rank_2`: Minor Nobility at Rank 2: 4 of his 5 skills free, the 5th warned (corrected, the doubt); Scribing and Accounting alone are fine. |
| 582-4 | Acquiring Background Skills | Crowfoot is a Nomad. At rank 2.0 he picks up 4 background skills, Swimming Proficiency, Riding Proficiency, Animal Farming Proficiency, Tanning ... | tested | `tests/character/test_guilds.py::test_free_background_skills`: A Nomad's 4 free picks at Rank 2 accepted (other skill names). |
| 582-5 | Acquiring Background Skills | Ivan is from a mining village in the mountains. He decides to take the background skills of Masonry Proficiency and Accounting Proficiency at a cost ... | tested | `tests/character/test_backgrounds.py::test_free_skills_come_from_the_background`, `tests/character/test_backgrounds.py::test_ivan_buys_two_more_skills`: Villager with 4 free skills buys Masonry and Accounting at 5 CP each. |
| 582-6 | Acquiring Background Skills | Ketch is a rank 40ish Justice priest who never chose a background. He meets some other characters that makes him interested in Carpentry. He can ... | tested | `tests/character/test_backgrounds.py::test_free_skills_come_from_the_background`, `tests/character/test_backgrounds.py::test_ketch_chooses_a_background_later`: A Rank 40 Justice Priest chooses Villager late; free Carpentry has no findings. |
| 582-7 | Accounting | Judge Felicity has the Accounting skill. On a patrol, she acquires the books from a Trader Joe trading post, and can understand the complicated and ... | out of scope | Using Accounting in play. |
| 582-8 | Animal husbandry | A patrol is sent to deal with some cattle rustling goblins. Because Runt has the Animal Husbandry skill, she can guide the stolen cows to safety ... | out of scope | Using Animal Husbandry in play. |
| 582-9 | Barding | A patrol need to sneak past a checkpoint. Whilst Gaheris uses his abilities to sneak past some guards, Nate uses his Barding skill to distract the ... | out of scope | Using Barding in play. |
| 582-10 | Blacksmithing | Smithy is investigating a dungeon and finds a gate that’s been rusted closed blocking the patrol’s path. Using his Blacksmithing skills, he manages ... | out of scope | Using Blacksmithing in play. |
| 582-11 | Brewing | Grogmaster Epifanio has been sent to jail for trying to learn forbidden magic. He uses his Brewing skill to make grog to bribe the guards with. | out of scope | Using Brewing in play. |
| 582-12 | Carpentry | A patrol have to cross a rickety bridge on their travels. Using his Carpentry skill, Lucius makes the bridge stable enough to cross at speed. | out of scope | Using Carpentry in play. |
| 582-13 | Climbing | Brightleaf is out hunting with her bow. She uses her Climbing skill to climb a tree for a better shot. Later she finds a sheer cliff, and using her ... | out of scope | Using Climbing in play. |
| 582-14 | Cooking | Master Reena wants to make a good impression on a local noble to encourage them to sponsor a branch of the Temple of Might. Using her Cooking skill, ... | out of scope | Using Cooking in play. |
| 582-15 | Crop Farming | Darius Goldwood wants to encourage the growth of the Great Golden Wood to gain favour with his god. Using his Crop Farming skill, he prepares the ... | out of scope | Using Crop Farming in play. |
| 582-16 | Gambling | Snipe has nearly died in an unfortunate accident involving a Balance Ceremony. She manages to win her soul back intact in a game of cards with a ... | out of scope | Using Gambling in play. |
| 582-17 | Hunter-Gathering | Crowfoot is an Amazon Outrider of no fixed abode. During his travel between patrols, he uses his Hunter-gatherer skill to catch small rabbits to eat. | out of scope | Using Hunter-Gathering in play. |
| 582-18 | Lock Picking | A patrol find a locked treasure chest on a pirate ship. Using his Lock Picking skill, Syrdan manages to retrieve the delicate contents without ... | out of scope | Using Lock Picking in play. |
| 582-19 | Masonry | Rubble has been asked to fortify a location. Using his Masonry skill he makes a wall out of a pile of rubble he found. | out of scope | Using Masonry in play. |
| 582-20 | Mining | The Defenders are beseiging a Hassani stronghold. To bring down the wall, Singe is ordered to use his Mining skill to get underneath it and set fires. | out of scope | Using Mining in play. |
| 582-21 | Pick-pocketing | Tinker is being targeted by the Darkblades for assassination. One gets up close and offers to shake her hand in preparation to slit her throat, but ... | out of scope | Using Pick-pocketing in play. |
| 582-22 | Pottery | A patrol have found a partially completed golem in a pyramid. Using her Pottery skill, Nemesis makes a replacement ugly face for the golem. | out of scope | Using Pottery in play. |
| 582-23 | Riding | Nab has tamed a Griffon. Using his Riding skill, he could ride this creature, but chooses not to. | out of scope | Using Riding in play. |
| 582-24 | Rowing | A large sea monster has started to move inland at speed. Harlock uses his Rowing skills to keep up and ferry his patrol on top of it. | out of scope | Using Rowing in play. |
| 582-25 | Sailing | Archibald owns a houseboat, but is generally lazy. He uses his Sailing skill to move it most of the time. | out of scope | Using Sailing in play. |
| 582-26 | Scribing | Judge Jury has arrested some bandits on a patrol. He uses his Scribing skill to make sure they are convicted despite being sponsored for high priced ... | out of scope | Using Scribing in play. |
| 582-27 | Service | Judge Jeeves is visiting a local Lord. He uses his Service skill to fit in with the staff and make a pleasant impression. | out of scope | Using Service in play. |
| 582-28 | Skiing | Paladin Flash sees villagers in danger at the bottom of a mountain. Being a nimble and heroic fellow, he uses his skis to get there with extreme ... | out of scope | Using Skiing in play. |
| 582-29 | Squiring | Gerrard uses his Squiring skill to clean and oil his armour after a patrol. Whilst in a haunted house, he also uses it to fix some animated suits of ... | out of scope | Using Squiring in play. |
| 582-30 | Swimming | A patrol come across a river they need to cross. Eorith uses her Swimming skill to swim across, despite a significant current. | out of scope | Using Swimming in play. |
| 582-31 | Tailoring | A patrol find a torn tapestry on a patrol documenting early Hassani history. Using the Tailoring skill Axel can repair it to a readable state. | out of scope | Using Tailoring in play. |
| 582-32 | Tanning | Smyrna has killed a troll and taken it’s hide. She uses the Tanning skill to make it’s head into a terrifying display piece. | out of scope | Using Tanning in play. |
| 582-33 | Transport | Overcaptain Helyanwë is in the far north with the Barbarians when she gets word of an Orc invasion on the Kingdom. Using her Transport skill she ... | out of scope | Using Transport in play. |

### 650 Kingdom Favour (15)

<https://www.bathlarp.co.uk/pages/650> — tested 8, partly tested 1, not built 3, out of scope 3

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 650-1 | Kingdom Favour | Baron Gustaf Van Heusen defended the West gate of Heusenberg for 24 hours straight against an entire orc tribe seeking to breech the walls and ... | tested | `tests/character/test_heroes.py::test_hero_abilities_from_favour_and_gms`: Bulwark of the Westgate spent from Kingdom Favour, kept as an unknown free-text Hero Ability (R130). |
| 650-2 | Kingdom Favour | During the Royal Tournament of Arms, Marshall Eorith insulted the Baron openly to his face during the award ceremony. As a result, her next point of ... | partly tested | `tests/character/test_favour.py::test_favour_due_adjusted_and_spent`, `tests/character/test_favour.py::test_delayed_favour_is_an_adjustment`: A delay is AdjustFavour(-1) with a note: due 2, adjustment -1, balance 1. Holding Favour back for 10 Ranks isn't modelled (R133). |
| 650-3 | Adept Skill | Tinker has 4 Kingdom Favour points. She chooses to exchange this for 1 use of Piercing (2H Spear) costing 1 Point and 1 use of Through (2H Spear) ... | tested | `tests/character/test_favour.py::test_adept_skill_is_free_at_its_level`, `tests/character/test_favour.py::test_tinker_takes_two_adepts`: With 4 Favour: Piercing 1 and Through 3 cost 0 CP, spent [1, 3], balance 0. |
| 650-4 | Adept Skill | Seeker Chaucer has learnt the Shadow Spell “Darksight” and wants to learn the Speed Cast adept to not be overheard casting it. However no Kingdom ... | not built | 'A legal Kingdom guild must give access to the adept' is only a note on Adept Skill: nothing checks which guild offers it (e.g. no Dark spell adepts). |
| 650-5 | Gift of Wealth | Redferne, a Humacti, has acquired a superior sword from a Death Knight whilst patrolling and attempts to trade this in for a masterwork sword. The ... | not built | Gift of Wealth trade-ins (pay the difference; +1 KF for an item got elsewhere) aren't modelled: the player enters the Favour, and the Rank check follows that number. |
| 650-6 | Gift of Wealth | Brend, a Gladiator, won a Masterwork sword in a Tournament of Arms in his journeyman days. Deciding he needs something more suited to the level of ... | not built | Trade-in not modelled: Legendary (3) - Masterwork (2) + 1 = 2 KF; entered as favour=2, the equipment Rank check would use Rank 60, not Legendary's 100. |
| 650-7 | Gift of Wealth | Vertonius, a Life Paladin, can make Life items up to Level 1. He wants a permanent item of Displacement 4 (Level 3) but does not know any Light ... | out of scope | Trading magic items and Standing put into items (R132): item creation. |
| 650-8 | Gift of Wealth | Trader Joe uses Gift of Wealth to purchase a single use Resurrection item (Value 18 groats). He does not keep the remaining 3 groats, despite his ... | out of scope | Money (the unspent 3 groats); 21 groats per KF is shown on the ledger (test_favour). |
| 650-9 | Gift of Wealth | Later in his career Trader Joe uses Gift of Wealth again to purchase a Daily Revive (T) item (Value 33 groats 9 florins). He spends 12 groats and 9 ... | out of scope | Money added to a Gift of Wealth. |
| 650-10 | Arcane Tuition | Archibald, a Human Mage, knows the Death Miracle “Control Undead 1” which he purchased at a cost of 18 Character Points as a follower of Might. He ... | tested | `tests/character/test_favour.py::test_arcane_tuition_archibald`: Control Undead 1 costs 18, 2 by tuition 10 (30 bought); tuition for Control Undead 3 (level 5) needs a request. |
| 650-11 | Battle Tuition | Caled, an Elf Warden, gets half cost weapon skills by virtue of being a member of the Wardens. He wishes to buy 2 Handed Axe Expertise. He may either ... | tested | `tests/character/test_favour.py::test_battle_tuition_caled`: 60 with the Wardens' half cost, 40 with Battle Tuition, not 20. |
| 650-12 | Special Tutition (Restricted) | Giselle has been a very good Paladin and asks the Kingdom very nicely for level 5 Earth spells. They can learn Earth spells to Level 5, but not Water ... | tested | `tests/character/test_favour.py::test_restricted_tuition_for_a_level_of_a_school`: Tuition for Earth level 5: Endurance 18 taught; Endurance 21 (level 6) and Ice Dart 10 (Water) still not. |
| 650-13 | Special Tutition (Restricted) | Biscuit has been a very good Artificer and asks the Kingdom for teaching in Dispel Miracle. They can learn Dispel Miracle to level 10. | tested | `tests/character/test_favour.py::test_restricted_tuition_for_a_chain`: Dispel Miracle 5-10 not taught without the tuition, taught with it. |
| 650-14 | Special Tutition (Restricted) | Warden Elvin is an Earth Warden and has access to Earth Spells to level 10. He has learned to Spell Weave Bladesharp and Flameblade. In order to do ... | tested | `tests/character/test_favour.py::test_restricted_tuition_for_three_castings`: Earth Warden: Spell Weave 6, 7 and Flame Blade 6 taught by the tuition; Spell Weave 5 and Flame Blade 5 still not. |
| 650-15 | Restoration of the Spirit | Paladin Vertonius is suffering from the influence “Soulbound to an Elder Vampire” which risks him being possessed by an undead abomination. As a hero ... | tested | `tests/character/test_heroes.py::test_spiritual_influences_last_a_time_or_uses`: RestorationOfTheSpirit: Refs warning, influence removed from the sheet. |

### 685 Demon Hunters (2)

<https://www.bathlarp.co.uk/pages/685> — not built 1, out of scope 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 685-1 | Bonuses | Naismith, a a Guild Rank 22 Demon Hunter has 2 natural Willpower, his Demon Hunter bonus gives him an extra 2 Willpower added to Dismiss Demon. This ... | not built | Half the caster's Willpower (rounded down) is added to a casting with the Willpower type, up to double its effect ("Willpower Spells/Miracles", 797): a general casting rule, not a guild ability. The Demon Hunter Guild Rank / 10 bonus is shown as the modifier's level (untested); the boosted calls (Dismiss Demon 1 as 2, 2 as 4, 3 as 5) aren't shown. |
| 685-2 | Detect Demon | Naismith casts Detect Demon 2, before encountering 2 Fire Demons and an Earth Devil. He calls “Recognise Demon Mastery”. The monsters reply Dextrous ... | out of scope | In-play Detect Demon / Recognise call. |

### 742 Example Hero Abilities (1)

<https://www.bathlarp.co.uk/pages/742> — out of scope 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 742-1 | Treads Carefully | Spike Trap 15 is reduced to Spike Trap 10. Double Shrivel Trap is reduced to Shrivel Trap. Glowing Mark Trap 1 is not reduced. Mass Scare Trap 2 is ... | out of scope | Treads Carefully's effect on traps: in play. |

### 783 Monster Only Effects (1)

<https://www.bathlarp.co.uk/pages/783> — out of scope 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 783-1 | Rejuvenation | Tiny the Troll has no Toughness and Rejuvenation. They regain 5 Life and 5 Intelligent Wounds per minute. Their father, Jinormous the Troll, has 5 ... | out of scope | Monster Manual: monsters are out of scope for now. Monster-only Rejuvenation; numbers check. |

### 787 The System (New) (42)

<https://www.bathlarp.co.uk/pages/787> — tested 14, partly tested 1, out of scope 27

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 787-1 | Broken Locations | Kendall is undamaged and in no armour and takes a total of 14 damage to his Right Arm, taking it to -4 and thus breaking it. Mathonwy uses the Set ... | out of scope | Breaking, setting and healing locations in play. |
| 787-2 | Severed/Crushed Locations | An uninjured un-armoured mage has 27 life (9 body points on each limb). He is hit for Sharp 25 on the arm. This takes the arm to -10 and does 19 ... | out of scope | Severing in play (body points per location aren't on the sheet). |
| 787-3 | Character Death | Jed has been very unlucky. He is on -2 Life Points, chest is on -3 and both arms have been severed. He will lose 1 Life Point per minute, until his ... | out of scope | Dying in play. |
| 787-4 | Normal Damage | Traci currently has a Double Strength spell cast up. She finds a superior 1H sword, which currently has a Strengthen 2 running on it. If she had the ... | tested | `tests/combat/test_whatif_weapons.py::test_traci`, `tests/combat/test_whatif_weapons.py::test_traci_with_the_skill`: Unskilled 4; with 1H Sharp Proficiency the 15-minute Strengthen 2 row is 9. |
| 787-5 | Normal Damage | Grazer, a character with the 1H Sharp Proficiency and Strength skills causes (4 + 1 =) 5 points of damage on a successful attack. When the player ... | tested | `tests/combat/test_weapons.py::test_proficiency_and_strength`: 4 + 1 = 5. |
| 787-6 | Weapon Material | Reena has 1H Sharp Proficiency and Strength. She has been loaned a Superior Cold Iron 1H Sword to battle the Fae known as Mr Sparkles. When attacking ... | partly tested | `tests/combat/test_weapons.py::test_quality_and_no_skill`, `tests/combat/test_whatif_weapons.py::test_reena_s_cold_iron_sword_with_a_flame_blade`: Damage 6, the Cold Iron sword, Flame Blade 2 call 'Fire 2'. The material is in the item's name, not in the call. |
| 787-7 | Weapon Material | Reena is attacking an Orc with the Superior Cold Iron 1H Sword. As she knows it has no special effect on Orcs, she just calls “6” as usual. | out of scope | Call wording in play. |
| 787-8 | Subdue Damage | Carrack has 30 life and 10 Death Thresholds, he takes 20 Normal Damage and then 15 Subdue Damage, this puts him on 0 life and he is unconscious. | out of scope | Subdue damage in play. |
| 787-9 | Subdue Damage | Carrack has 30 life and 10 Death Thresholds, he takes 25 Subdue Damage and then 7 minutes later 6 Normal Damage, this puts him on -1 life, he is ... | out of scope | Subdue damage in play. |
| 787-10 | Power Damage | During a combat, Blaze casts a Flame Blade 2 on Grazer’s sword, which causes it to do an additional 2 points of Fire damage. Grazer’s player now ... | tested | `tests/combat/test_whatif_weapons.py::test_grazer_s_flame_blade`: 15-minute row: damage 5 (the corrected Sharp 5) plus Fire 2. |
| 787-11 | Power Damage | Carlsberg casts Bless 4 on Grazer’s sword, which still has the Flame Blade 2 active. Grazer’s player now calls “Sharp 6, Fire 2, Holy 4”. If he hits ... | tested | `tests/combat/test_whatif_weapons.py::test_grazer_s_flame_blade_and_bless`: One row calls Fire 2 and Holy 4 (damage 5, the corrected Sharp 5). Fixed in M5c step 6: a tie went to the row with fewer calls. |
| 787-12 | Piercing | Lucius has Toughness 2 and is wearing Plate (providing 6 points of Normal protection on all locations). He is hit for Piercing 10 Fire 5. He takes 11 ... | out of scope | Special strikes (Piercing, Through, True Strike) resolved in play. |
| 787-13 | Piercing | Lucius gets a Fire Skin 2. He is hit for Piercing 10 Fire 5 again. Now he only takes 9 points of damage. | out of scope | Special strikes (Piercing, Through, True Strike) resolved in play. |
| 787-14 | Through | Lucius has Toughness 2, is wearing Plate (providing 6 points of Normal protection on all locations) and has a Fire Skin 2 running. He is hit for ... | out of scope | Special strikes (Piercing, Through, True Strike) resolved in play. |
| 787-15 | True Strike | Lucius has Toughness 2, is wearing Plate (providing 6 points of Normal protection on all locations) and has a Fire Skin 2 running. He is hit for ... | out of scope | Special strikes (Piercing, Through, True Strike) resolved in play. |
| 787-16 | Avoiding Damage | G’Mord is wearing Studded Leather which, with his Specialisation skill, gives him 4 points of Armour and he also has 4 points of Toughness. He thus ... | tested | `tests/combat/test_armour.py::test_studded_leather_with_specialisation`, `tests/combat/test_armour.py::test_toughness_adds_to_the_armour`: 4 armour and 8 Protection + Body asserted; the bruising bands are in play. |
| 787-17 | Avoiding Damage | G’Mord now learns Dexterity 1 (with sufficient Manoeuvre in Armour). When struck by a blow doing 3 points of Normal damage, his Dexterity is used to ... | out of scope | Damage resolution in play; effective Dexterity with Manoeuvre in Armour is tested elsewhere (test_armour.py::test_manoeuvre_in_armour_offsets_the_penalty). |
| 787-18 | Avoiding Damage | G’Mord is left weaponless and has to fall back on his Double Strength and Fist Specialisation. He is fighting an armoured Orc wearing Banded mail, ... | tested | `tests/combat/test_weapons.py::test_fists_do_soft_damage`: Soft fist damage 5 asserted; the blows against Banded are in play. |
| 787-19 | Damage Reduction | Ariel is in Air Form, giving her DR 2 (Normal). A friendly Light Mage casts Displacement 2 on her. As this also gives DR (Normal), it provides no ... | tested | `tests/combat/test_whatif_armour.py::test_damage_reduction_is_the_best_of_each_type`: Air Form 1 plus Displacement 2: DR Normal 2 and Lightning 2; no row has Normal DR above 2. |
| 787-20 | Damage Reduction | A skeleton has DR 10 (Sharp). It uses the necromantic spell Immune to Normal to gain DR 10 (Normal). It now has DR 10 (Normal), DR 20 (Sharp). | out of scope | A monster's DR. Note: the app keeps the best DR of each type apart; it doesn't add a general type onto a more specific one ('does with more specific types'). |
| 787-21 | Armour | Grunhilda finds a suit of superior Chain Mail covering her Body, Arms and Legs which currently has a Strengthen 2 running on those locations. If she ... | tested | `tests/combat/test_whatif_armour.py::test_strengthen_on_each_piece`, `tests/combat/test_whatif_armour.py::test_strengthen_without_skill_is_halved_too`: With Chain Proficiency 7 and penalty 5; without, 3 and penalty 9. |
| 787-22 | Armour Quality | A Master Chain shirt covering Body and Arms can give one of the following bonuses: • +2 Normal armour: This would provide 6 points of Normal armour, ... | tested | `tests/combat/test_armour.py::test_quality_spent_on_a_penalty_doesn_t_protect`, `tests/combat/test_armour.py::test_quality_lowering_the_dexterity_penalty`, `tests/combat/test_armour.py::test_a_master_chain_shirt_s_bonuses`: All six Master Chain options: Normal armour, Dexterity and Casting points, with no problems. |
| 787-23 | Dexterity Penalty | Grazer is wearing Chain on his Body and Legs, which totals 12 points of armour. His Dexterity Penalty is thus 2. | tested | `tests/combat/test_armour.py::test_the_average_armour_rounded_up`: 12 points, penalty 2. |
| 787-24 | Dexterity Penalty | Grazer improves his armour by adding a Thick Leather jacket, which covers his Body and Arms and increases his total armour points to 18. His ... | tested | `tests/combat/test_armour.py::test_layers_add_to_the_penalty`: Penalty 3 with the jacket. |
| 787-25 | Dexterity Penalty | Dingly-del, an Earth Mage, casts Iron Skin 2 on himself. This gives him a total of 12 points of armour and thus a Dexterity Penalty of 2 (the same as ... | tested | `tests/combat/test_whatif_armour.py::test_iron_skin_s_dexterity_penalty`: Penalty 2 from Iron Skin 2. |
| 787-26 | Dexterity Penalty | In a vicious fight with a Fire Troll, Grazer has a Harden 4 cast on him by a friendly Order Priest. The Dexterity Penalty from the Harden is 4, which ... | tested | `tests/combat/test_whatif_armour.py::test_the_worse_penalty_counts`: Harden 4's penalty 4 over the armour's 3. |
| 787-27 | Dexterity Penalty | Grazer buys a Superior Chain shirt that provides 5 points of Normal protection to his Body and Legs. This increases his total armour points to 21 and ... | tested | `tests/combat/test_armour.py::test_superior_protection_adds_to_the_penalty`: 21 points, penalty 4. |
| 787-28 | Dodge | Nifft has a Dexterity of 4. When attacked by a Ghoul doing “Unholy 3, Paralysis 3”, the player calls “Dodge” to indicate to the Ghoul player that his ... | out of scope | Avoidance calls in play. |
| 787-29 | Bounce | A Zombie in 8 points of Normal Armour is being attacked by a Warrior with a 1H Sword doing “Sharp 6”. As this damage is not sufficient to break ... | out of scope | Avoidance calls in play. |
| 787-30 | Bounce | Eric has Coma 2 cast on him by an enemy Mage. However, as his Willpower is 3 the spell has no effect and the player calls “Bounce” to indicate that ... | out of scope | Avoidance calls in play. |
| 787-31 | Dodge Bounce | Nifft is fighting a more powerful Ghoul doing “Unholy 6, Paralysis 4”. Fortunately for him, a Life Priest has cast “Bless 3” on him, which means that ... | out of scope | Avoidance calls in play. |
| 787-32 | No Effect | Nifft disguises himself as a Zombie in order to infiltrate a necromantic cult. On the way he runs into a Priest of Life, who immediately tries to ... | out of scope | Avoidance calls in play. |
| 787-33 | No Effect | A stranger is approaching the party dressed all in black. Not knowing his intentions, a party Mage casts “Command 3 – Halt” on him. However, the ... | out of scope | Avoidance calls in play. |
| 787-34 | Innate | A Demon attacks the party calling “Innate Fire Dart 6” and WinterLight quickly casts “Spell Immunity 1 – Fire Dart” on herself. She can no longer be ... | out of scope | Spell Immunity against Innate / Natural attacks in play. |
| 787-35 | Natural | A party encounter a large Lizard-like creature that attacks using its fiery breath, calling “Natural Fireball 6”. This time WinterLight’s “Spell ... | out of scope | Spell Immunity against Innate / Natural attacks in play. |
| 787-36 | Paralysis | Illson has a Toughness of 3. A Ghoul attacks him with Paralysis 2 but as his Toughness is more than the Paralysis level, he is not effected. Later a ... | out of scope | Resisting Paralysis with Toughness in play. |
| 787-37 | Recovering Mana/Standing/Life | Barel has 50 mana, and casts an Ice Blade 4 as an Ice Blade 2 for 4 hours, requiring 5 mana, her current maximum will be 45. Barel can decide to ... | out of scope | Mana/Standing held by running castings, in play. |
| 787-38 | Recovering Mana/Standing/Life | So, if instead Barel casts Ice Blade 2 (3 mana) and Extension 3 (4 mana), her maximum mana will be 43 until the Ice Blade either runs out, is ... | out of scope | Mana/Standing held by running castings, in play. |
| 787-39 | Recovering Mana/Standing/Life | Alternatively, Winterlight has 60 mana. Barel casts an Ice Blade 2 (3 mana) on Winterlight’s sword and Winterlight casts an Extension 4 (5 mana) to ... | out of scope | Mana/Standing held by running castings, in play. |
| 787-40 | Recovering Mana/Standing/Life | If you cast Cure Disease 5 as Disease Resistance 1, then it counts as still being in effect for the whole 24 hours and the character will not recover ... | out of scope | Mana/Standing held by running castings, in play. |
| 787-41 | Rest | Archibald rests for 15 minutes he gains back 1 Mana and 1 Standing. | out of scope | Recovery by rest and sleep in play. |
| 787-42 | Sleep | Breeze has 3 Death Thresholds, he overcasts leaving him temporarily reduced to only 1 Death Threshold. After sleeping that night he goes up to 2 ... | out of scope | Recovery by rest and sleep in play. |

### 790 Order (New) (9)

<https://www.bathlarp.co.uk/pages/790> — tested 2, out of scope 7

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 790-1 | Protection | Exhor casts Strengthen 1 and Protection on Katrin’s shield. The Strengthen 1 increases its breakage value by 1. The Protection does not increase the ... | tested | `tests/combat/test_whatif_shields.py::test_strengthen_on_a_shield`, `tests/combat/test_whatif_shields.py::test_protection_adds_nothing_to_a_shield`: Strengthen 1 plus Protection on a shield (12) gives 13; Protection isn't counted. |
| 790-2 | Strengthen <n> | Castlemaine wears a suit of Studded Thick Leather armour, base 3, which covers his body and both arms. With Strengthen 4 he has the following ... | tested | `tests/combat/test_whatif_armour.py::test_strengthen_on_one_piece_at_most_its_base`: Also test_strengthen_on_the_suit (+2) and test_strengthen_down_cast_on_the_suit (Strengthen 2 for 4 hours, +1). Dispel levels are in play; struck-out options are old text. |
| 790-3 | Neutralise Poison <n> | Rubble has 2 points of Toughness and has a Level 3 Poison (Drain Wounds 20). A Neutralise Poison 1 would be needed to cure them. | out of scope | Neutralise Poison level vs Toughness in play. |
| 790-4 | Neutralise Poison <n> | Just has learnt Neutralise Poison 6. He can cast this as Poison Resistance 2, lasting for 24 hours, Poison Resistance 1, lasting for 48 hours, or ... | out of scope | Down-cast as Poison Resistance: in-play duration. |
| 790-5 | Neutralise Poison <n> | Early in their career, Wychwood and his patrol have been attacked by two types of giant spider. A Guard has a Poison Touch 2 (Weakness) and a ... | out of scope | Poison cures in play. |
| 790-6 | Order Gift <n> | Cal has a maximum of 30 Standing, he has cast 5 instant Heal Life 4’s (total 5 Standing) and a Bless 2 for 15 minutes (2 Standing). So he currently ... | out of scope | Standing/Mana transfer limits in play. |
| 790-7 | Miracle Gift <n> | Just, a Human Priest of Justice can use Miracle Gift 1 to transfer Heal Wounds 9 to any character who does not follow the Path of Nature. For 15 ... | out of scope | Miracle Gift's temporary loss of the chain in play. |
| 790-8 | Order Lace <n> | A Chaos follower is in 3 Power Armour and hit by an Order Lace 8. Therefore they are drained of 5 Standing. If they were a Freedom follower they ... | out of scope | Order Lace Standing drain in play. |
| 790-9 | Order Lace <n> | A Demon is in 3 Power Armour and hit by an Order Lace 8. They take 5 points of Life damage. | out of scope | Order Lace on a Demon in play. |

### 791 Player-created Castings (New) (2)

<https://www.bathlarp.co.uk/pages/791> — partly tested 1, not built 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 791-1 | Reinforce <n> | Caled wears a suit of Studded Thick Leather armour, base 3, which covers his body and both arms. With Reinforce 4 he has the following options: 1. ... | partly tested | `tests/combat/test_whatif_shields.py::test_reinforce_on_armour`, `tests/combat/test_whatif_shields.py::test_caled_s_reinforce`: Studded Thick Leather with Reinforce 4: 6 on each piece (capped), 5 on the suit. 'Reinforce 2 for 4 hours' isn't shown: a created Reinforce has no down-cast rows. |
| 791-2 | Aspect of the Forge | Epifanio has a 1 Handed sword (Base 4) with a Bladesharp 4 active, hitting for Sharp 8. He casts Aspect of the Forge on the sword. His damage call is ... | not built | Aspect of the Forge (a created-casting example) isn't curated: halving Blade Sharp/Bludgeon and swapping Sharp/Blunt isn't modelled. Low value: it lowers damage, so the what-if's best rows wouldn't use it. |

### 793 Death (New) (23)

<https://www.bathlarp.co.uk/pages/793> — not built 1, out of scope 22

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 793-1 | Detect Undead <n> | Lexi casts Detect Undead 2, before encountering 2 Skeletons and a Death Knight. She calls “Recognise Undead Mastery”. The monsters reply Skeleton and ... | out of scope | Detect Undead / Recognise Undead calls in play. |
| 793-2 | Enervate (T)/(R) | Dunno has 60 Life Points and is currently in a Bless 4 when he is struck by an Enervate. His Life Points immediately drop to 34. After fighting for a ... | out of scope | Enervate in play. |
| 793-3 | Enervate (T)/(R) | Dunno is healed by his friendly, neighbourhood Justice Priest, but until the effect of the Enervate wears off, his Life Points cannot go above 30. | out of scope | Enervate healing cap in play. |
| 793-4 | Enervate (T)/(R) | During the fight, Dunno is reduced to -3 Life Points. He then bled for a further 5 minutes, putting him on -8 Life Points, when the Enervate ended. ... | out of scope | Enervate and bleeding in play. |
| 793-5 | Permanent Enervate | If you have 30 life, are permanent enervated, giving you effectively 15 life for ever. If you subsequently buy 6 more life, you are effectively on 18 ... | not built | Lasting conditions are PLAN LATER ('Permanent Enervate halves max Life'): changes.py records lasting Life changes, but no halving that tracks later Life purchases (30 -> 15; +6 -> 18). |
| 793-6 | Death Curse <n> | Katrin has a Death Curse 4 on her. A Heal Life 4 is cast on her, this provides no Life healing. A Heal Life 9 is cast on her, this only provides 5 ... | out of scope | Death Curse vs healing in play. |
| 793-7 | Death Curse <n> | Katrin has a Death Curse 4 on her. A Tree Heal 5 is cast on her, this provides 1 Life healing (but still provides 5 Body healing). A Tree Heal 25 is ... | out of scope | Death Curse vs Tree Heal in play. |
| 793-8 | Death Curse <n> | Katrin has a Death Curse 4 on her. Malleus uses his Lay on Hands 10 ability on her, this provides 6 Life healing & 10 Body healing to each location. | out of scope | Death Curse vs Lay on Hands in play. |
| 793-9 | Cause Disease <n> | Muerte learns Cause Disease (Death Curse 4), a miracle he has already learnt, after checking with the Character Ref that this is allowed. During an ... | out of scope | Under R121 the disease effect is chosen when casting (in play); per-effect learning isn't modelled. |
| 793-10 | Cause Disease <n> | Muerte wants to improve his disease creation abilities. He can improve his Death Curse disease by learning Cause Disease 1 (Death Curse 9), he can ... | out of scope | Under R121 Cause Disease is bought once per level; extra per-effect copies aren't modelled. |
| 793-11 | Cause Disease <n> | Muerte has learnt Cause Disease 0 (Drain Life 4), and casts this on an opponent. Every hour the target will take {--4--} {++5++} Life Points of ... | out of scope | Disease damage per hour in play. |
| 793-12 | Cause Disease <n> | Muerte has also learnt Weakness and decides to use this effect in a disease. He must learn Cause Disease 0 (Weakness) [no effect] and Cause Disease 1 ... | out of scope | Per-effect Cause Disease chains with [no effect] steps aren't modelled (R121). |
| 793-13 | Cause Disease <n> | Muerte decides to create a Cause Disease that combines Sleep 1 with Death Curse 4. This requires a Cause Disease 2 (Sleep 1, Death Curse 4). In order ... | out of scope | Combined-effect Cause Disease chains aren't modelled (R121). |
| 793-14 | Cause Disease <n> | Muerte has learnt Cause Disease 3 (Death Curse 20), and can cast this miracle as Cause Disease 2 (Death Curse 14) with a base duration of 48 hours, ... | out of scope | Down-cast disease durations in play. |
| 793-15 | Cause Disease <n> | Carlsberg is talking to Eagleson, who unknown to both is suffering from a Contagious Disease. About two minutes into the conversation Fiddilo, who ... | out of scope | Contagious disease spread in play. |
| 793-16 | Cause Disease <n> | Muerte casts Cause Disease 4 (Mass Death Curse 4) as a contagious Cause Disease 0 (Death Curse 4). G’Mord is infected by the disease, and quickly ... | out of scope | Contagious disease in play. |
| 793-17 | Cause Disease <n> | An evil Death Priest casts Cause Disease 6 ( {--Drain Life 39--}) as a Cause Plague 0 ( {--Drain Life 4--}) on some would be cultists and tells them ... | out of scope | Plague carriers in play. |
| 793-18 | Fear <n> | Grom has a level 5 Holy Symbol of Might and a Willpower of 2. He is attacked by an Elf and quickly casts Fear 2, adding half of his Willpower, as ... | out of scope | Fear with Willpower / Holy Symbol in play. |
| 793-19 | Death Gift <n> | Cal has a maximum of 30 Standing, he has cast 5 instant Heal Life 4’s (total 5 Standing) and a Bless 2 for 15 minutes (2 Standing). So he currently ... | out of scope | Standing/Mana transfer limits in play. |
| 793-20 | Death Lace <n> | A Life follower is in 3 Power Armour and hit by a Death Lace 8. Therefore they are drained of 5 Standing. If they were a Justice follower they would ... | out of scope | Death Lace Standing drain in play. |
| 793-21 | Life Ward <n> | Muerte casts Life Ward 3 across a doorway, which blocks the party from reaching him. However, the party Mage continues casting spells at him so he ... | out of scope | Life Ward in play. |
| 793-22 | Summon Undead Servant <n> | Muerte (played by Henry) attempts to learn Summon Undead Servant 1, but is deemed by the Powers of Death (Character Ref) not to be devoted enough to ... | out of scope | `tests/character/test_changes.py::test_summon_undead_servant_takes_its_life`: Refused grant settled with the Character Refs (R6). The Life sacrificed on learning is tested in the cited test. |
| 793-23 | Bolster Undead <n> | Tulas has a level 4 Holy Symbol of Death and casts Bolster Undead 2 on a Skeleton to help it resist the Turn Undead effects of the Humacti group they ... | out of scope | Bolster Undead with Holy Symbol in play. |

### 794 Scouting Lore (New) (21)

<https://www.bathlarp.co.uk/pages/794> — not built 1, out of scope 20

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 794-1 | Forager Lore | Penny has collected a Stasis 1 Salve and a Sleep 1 Salve. She spends 10 seconds applying the salve to her sword before attacking an enemy and drinks ... | out of scope | Salves in play. |
| 794-2 | Forager Lore | Prospera finds a wounded Drow while patrolling. Thinking quickly, she offers to apply a healing salve to not be slain on the spot. Foolishly, the ... | out of scope | Salves in play. |
| 794-3 | Forager Lore | Brightleaf is tracking an enemy scout and wants to stop them from reporting back to their bandit leader. She applies a Sleep 2 Salve to her bow. She ... | out of scope | Salve on an arrow vs Dexterity in play. |
| 794-4 | Forager Lore | Clive finds 3 bottles on a Darkblade he’s just shot. Using his Recognise Smell Proficiency skill, he can tell they are some variety of salve. Clive ... | out of scope | Identifying salves by Forager Lore level in play. |
| 794-5 | Regrow Salve <n> | Rubble has been wounded in battle and lost his left leg to a Spike Trap. Rubble has 90 life, so his leg’s maximum wounds would normally be 30. A ... | out of scope | Regrow in play; Body Points per location (90 Life -> 30 leg) aren't computed (PLAN LATER). |
| 794-6 | Reduce <Strength> Weakness Salve | Harlock has single strength and is under the effects of a double weakness. A friendly light mage casts Reduce Weakness on him. For the next 15 ... | out of scope | Reduce Weakness in play. |
| 794-7 | Destroy Salve | Clive applies a Destroy Salve to his daggers and attacks a Guard. Even though the Guard blocks his attack with his shield, the shield is destroyed. ... | out of scope | Destroy Salve in play. |
| 794-8 | Clear Mind Salve | Twinkle has a Fear 2 and a Charm 1 running on her. Bunty casts Clear Mind on Twinkle specifying that the Fear is removed. | out of scope | Clear Mind Salve in play. |
| 794-9 | Clear Sight Salve | Orchid is attacked by a Drow who casts Blindness 1 on him, as he has no Willpower he is blinded. Fortunately, a nice Light Mage casts Clear Sight on ... | out of scope | Clear Sight Salve in play. |
| 794-10 | Enervate Salve | Dunno has 60 Life Points and is currently in a Bless 4 when he is struck by an Enervate. His Life Points immediately drop to 34. After fighting for a ... | out of scope | Enervate Salve in play. |
| 794-11 | Enervate Salve | Dunno is healed by his friendly, neighbourhood Justice Priest, but until the effect of the Enervate Salve wears off, his Life Points cannot go above ... | out of scope | Enervate Salve healing cap in play. |
| 794-12 | Enervate Salve | During the fight, Dunno is reduced to -3 Life Points. He then bled for a further 5 minutes, putting him on -8 Life Points, when the Enervate ended. ... | out of scope | Enervate Salve and bleeding in play. |
| 794-13 | Permanent Enervate Salve | If you have 30 life, are permanent enervated, giving you effectively 15 life for ever. If you subsequently buy 6 more life, you are effectively on 18 ... | not built | Same as Death 793 Permanent Enervate: lasting max-Life halving is PLAN LATER. |
| 794-14 | Create Trap | Watcher, who has Recognise Tracks Mastery, sets up a Trip trap in the middle of the path, and wants it to be easy to see, and so chooses to set a ... | out of scope | Choosing a laid trap's difficulty in play. |
| 794-15 | Create Trap | Nate has Rec Tracks Mastery. He finds a Entangle Trap, needing Rec Tracks proficiency, when patrolling. | out of scope | Identifying traps with Recognise Tracks in play. |
| 794-16 | Create Trap | Epifanio is trying to sneak into the treasure hold of a pirate ship whilst under the effects of Invisibility. One-Eye the trap-maker has left a Trip ... | out of scope | Triggering traps in play. |
| 794-17 | Create Trap | Nemesis is fleeing towards the party from an angry Troll she’s insulted. Brightleaf warned Nemesis of her traps ahead of time and decides not to ... | out of scope | Triggering traps in play. |
| 794-18 | Shrivel Trap | Aramis has 28 Body Points on his legs and is currently in a Harden 3, when he is struck by a Shrivel Trap to his legs. The Body Points on these ... | out of scope | Shrivel Trap in play. |
| 794-19 | Shrivel Trap | Aramis decides he needs to fix his Chest and casts Heal Wounds 20 on it. However, due to the Shrivel, he can only raise the Body Points on this ... | out of scope | Healing a Shrivelled location in play. |
| 794-20 | Disable Trap <skill> | Gaheris sees a Red trap rope on the path, representing a Spike Trap 20. As this only requires Proficiency to see, he can disable it with his Disable ... | out of scope | Disable Trap in play. |
| 794-21 | Disable Trap <skill> | Ramson has laid 5 Spike Trap 15s in close proximity to defeat a megalomaniacal fae Lord Emperor. If the fae used Disable Trap, they would remove all ... | out of scope | Disable Trap area in play. |

### 797 Castings (New) (77)

<https://www.bathlarp.co.uk/pages/797> — tested 11, partly tested 1, not built 2, out of scope 63

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 797-1 | Learning Spells/Miracles | In order to learn Combust 4, Flare must first learn Ignite and Combust 2. | tested | `tests/extract/test_casting_data.py::test_row_chain_includes_name_changes`: The chain Ignite, Combust 2, Combust 4 is asserted; the replay's block on a missing chain step is tested on Fire Dart (test_character.py::test_casting_rows_are_chains). |
| 797-2 | Learning Spells/Miracles | In order to learn Holy Word 4, Gerant must first learn Holy Word 2. | tested | `tests/engine/test_access.py::test_holy_word_4_needs_holy_word_2`: Holy Word 4 bought first is blocked ('needs Holy Word 2 first'); Holy Word 2 then 4 gives no findings. |
| 797-3 | Learning Spells/Miracles | You can only request a level 5 spell/miracle if you have already spent at least 150 CPs on other skills for that character. So, if a level 5 ... | tested | `tests/engine/test_access.py::test_rank_to_learn_by_kind`, `tests/character/test_replay.py::test_rank_to_learn_uses_cp_spent_before_the_purchase`: Level 5 needs Rank 15 with its CP already spent; blocked without. |
| 797-4 | Casting Requirements | Barel has Spell Immunity (Dark-Fear) cast up. An evil Death priest casts Fear 1 at her by using the following vocals “Run Death Fear 1”. Barel cannot ... | out of scope | Vocals and Spell Immunity in play. |
| 797-5 | Down-casting | Fire Skin 3 provides 3 points of Power Armour for 15 minutes. The same spell could be cast as if were one level lower (i.e. a Fire Skin 2) in which ... | partly tested | `tests/combat/test_whatif_armour.py::test_fire_skin_down_cast`: 15 minutes Power 3; 1 hour 'Fire Skin 3 as Fire Skin 2' Power 2. The Dispel Magic level (doubted) isn't shown. |
| 797-6 | Down-casting | Double Strength is a level 4 Earth Spell. It can be cast as one level of effect lower as Strength in which case it will last for 1 hour (Note that ... | tested | `tests/combat/test_whatif_weapons.py::test_claws_and_a_cast_strength`: Implicitly: the claws' 1-hour row (4 = Claw Hand 3 + 1) is Double Strength down-cast to Strength. |
| 797-7 | Over-casting | Jecub, an elven fire mage, has 3 Death Thresholds and currently no Mana left. He is attacked by an Orc and in order to save his life decides to cast ... | out of scope | Over-casting in play. |
| 797-8 | Over-casting | Iussis, a human order priest, has 10 Death Thresholds and currently has 1 Standing. He is Entangled and decides to cast the level 2 miracle Strength ... | out of scope | Over-casting in play. |
| 797-9 | Over-casting | Breeze, an elven air mage, has 3 Death Thresholds and currently no Mana left. He really wants to kill the Drow who is beating up Aurinyan and accepts ... | out of scope | Over-casting in play. |
| 797-10 | Cancelling Spells/Miracles | Mara, a Fire Mage, is preparing to cast Fire Dart 12 at a particularly good looking Human who’s making mincemeat of the party, when he turns towards ... | out of scope | Cancelling castings in play. |
| 797-11 | Cancelling Spells/Miracles | Kane has cast several extended Harden miracles and cannot remember exactly who he has cast on. Eorith is dying, so Kane Concentrates on her and his ... | out of scope | Cancelling castings in play. |
| 797-12 | Using Talismans/Holy Symbols with Spells/Miracles | The Raven, a Priest of Justice has Willpower 6 and Holy Symbol 13. So he can cast Turn Undead 2 at a maximum of Turn Undead 6 = Turn Undead 2 + 2 ... | not built | Half Willpower and a quarter of the Talisman / Holy Symbol level boost a casting's call, each limited to its base effect (797): general casting rules, not guild abilities. The sheet doesn't show boosted calls. |
| 797-13 | Spell/Miracle Details | Klink has cast a Drain Life 14 and is rushing towards an opponent when he is entangled. As he doesn’t want to get pummelled into the ground, he ... | out of scope | Touch and Mass casting delivery in play. |
| 797-14 | Spell/Miracle Details | If you have Claw Hands 4 running and cast Rust(T). Then you can either just call “Rust” (this is analogous to casting the Rust without having Claw ... | out of scope | Touch and Mass casting delivery in play. |
| 797-15 | Spell/Miracle Details | Mathonwy casts Mass Heal Life 14, centred on G’Mord who is fighting in a line against a group of Ogres. All character’s within 10’ are effected by a ... | out of scope | Touch and Mass casting delivery in play. |
| 797-16 | Spell/Miracle Details | Mass Drain Life 4 will effect everyone in the area. | out of scope | Touch and Mass casting delivery in play. |
| 797-17 | Optional | During Curse Festival, Biscuit has Curse 1 (Normal) for 16 hours, Curse 4 (Power) for 4 hours and Curse 9 (Power) for 15 minutes cast on them. For ... | out of scope | Optional castings (Curse) on a target in play. |
| 797-18 | Optional | Ja’ssin casts Life Shield 1 (Bleeding) on themselves at the start of the day. Later, during fighting a dragon, Isambard casts Life Shield 3 (Fire, ... | out of scope | Optional castings on a target in play; Life Shield is a note in the what-if (R193). |
| 797-19 | Obvious | Singe has cast Radiate (S). His Recognise Creature Proficiency result is now “Radiating Human” | out of scope | Obvious type: flavour. |
| 797-20 | Dispelling Spells/Miracles | Fiddelo is effected by an Entangle (R), a level 2 spell. As Entangle (T) is level 1, only a Dispel Magic 1 is required to release him. | out of scope | Dispel levels in play. |
| 797-21 | Dispelling Spells/Miracles | Fiddelo, Scar and Rath are all effected by a Mass Entangle, a level 6 spell. To release each of the characters, 3 Dispel Magic 1 spells are required. | out of scope | Dispel levels in play. |
| 797-22 | Dispelling Spells/Miracles | Archibald has 4 natural Willpower and can cast Coma 2 as Coma 4 using his Willpower. If this effects the target then it dispels as a Coma 4 (level 7). | out of scope | Dispel levels in play. |
| 797-23 | Dispelling Spells/Miracles | The Raven, a Priest of Justice has Holy Symbol 13. He can cast Turn Undead 2 as Turn Undead 4 using his Holy Symbol. If this effects the target then ... | out of scope | Dispel levels in play. |
| 797-24 | Dispelling Spells/Miracles | Tinker casts an Iron Skin 6 on Tarkus and follows this up with an Aspect of the Schools (Fire) modifing the Iron Skin to provide 4 Normal protection ... | out of scope | Dispelling in play. |
| 797-25 | Disruptive Aura/Anti Magic Shell | Biscuit has a Disruptive Aura 1. He is attacked with a Mass Entangle, a level 6 spell, but his Disruptive Aura protects him from the spell effecting ... | out of scope | Disruptive Aura in play. |
| 797-26 | Breaking Objects | Flare casts Destroy(T) and then has 30 seconds to target an object. He reaches out and touches a 1H Sword. Unfortunately the Sword is protected, so ... | out of scope | Breaking objects in play. |
| 797-27 | Breaking Objects | Flare once again casts Destroy(T), and this time uses it against a 2H Club being swung at him by an Ogre. The Club is not protected and is thus ... | out of scope | Breaking objects in play. |
| 797-28 | Stacking Spells/Miracles | Orchid has a Death Curse 9 on him. Another Death Curse 9 is cast on him, this replace the original Death Curse 9, meaning Orchid has a further 15 ... | out of scope | Stacking the same casting on a target, and dispelling, in play. |
| 797-29 | Stacking Spells/Miracles | Barel casts Ice Blade 2 for an hour on her sword. After 20 minutes she realises she need to be doing more damage briefly, so casts an Ice Blade 3 on ... | out of scope | Stacking the same casting on a target, and dispelling, in play. |
| 797-30 | Stacking Spells/Miracles | G’Mord has 1 Willpower. | out of scope | Stacking the same casting on a target, and dispelling, in play. |
| 797-31 | Stacking Spells/Miracles | G’Mord has a Dispel Miracle 5 “Fear” cast on him. This removes all the Fears on him except the one from Ragnar (since it is a spell). | out of scope | Stacking the same casting on a target, and dispelling, in play. |
| 797-32 | Stacking Spells/Miracles | Barel has a Dispel Magic 3 “Ice Blade” cast on her sword. This removes all the Ice Blades on it. | out of scope | Stacking the same casting on a target, and dispelling, in play. |
| 797-33 | Stacking Defensive Spells/Miracles | G’mord has an Iron Skin 4 cast on him, giving him 4 points of Normal Armour. A Bless 3 is then cast on him, which gives him 6 points of Normal Armour ... | tested | `tests/combat/test_whatif_armour.py::test_bless_on_a_person_is_a_note`, `tests/combat/test_whatif_armour.py::test_iron_skin_and_bless_together`: One row with Iron Skin 4 (Normal 4) and Bless 3's notes: 6 Normal and 3 Power armour against Undead. |
| 797-34 | Stacking Defensive Spells/Miracles | Myrtal, a Priestess of Freedom, is preparing herself to face some rather nasty Skeletons. She casts Bless 4 and Life Shield 1 which are both from the ... | tested | `tests/combat/test_whatif_armour.py::test_bless_and_life_shield_together`: Freedom priest: Bless 4 and Life Shield 1 in one 15-minute row, with notes for both. |
| 797-35 | Stacking Defensive Spells/Miracles | Aramis is wearing Troll Studded Leather, giving him 3 Normal Armour points and 1 Power Armour points when he casts Harden 2. His Normal Armour points ... | tested | `tests/combat/test_whatif_armour.py::test_physical_normal_and_cast_power`: 3 Normal and 2 Power asserted (Troll Skin on one location, so no DR). |
| 797-36 | Stacking Defensive Spells/Miracles | Dapple, a Light Mage, is under the effects of the defensive Earth spell Iron Skin 6 when she casts the Light spell Displacement 3 on herself. As ... | tested | `tests/combat/test_whatif_armour.py::test_damage_reduction_is_defensive`: Iron Skin 6 plus Displacement 3: first row Iron Skin 6; no row holds both. |
| 797-37 | Stacking Weapon Spells/Miracles | Caffrey is involved in a fight with Skeletons led by an Orc Shaman. He has cast Bless 3 on his Staff and a friendly Mage has also cast Ice Blade 2 on ... | tested | `tests/combat/test_whatif_weapons.py::test_caffrey_s_bless_and_ice_blade`: One 15-minute row calls Holy 3 and Ice 2. Fixed in M5c step 6: a tie went to the row with fewer calls. |
| 797-38 | Stacking Weapon Spells/Miracles | Cedric, a Humacti, has a mace with a permanent Bless 1. If he casts Bless 3 on it, for 15 minutes the Bless 1 is displaced. If the Bless 3 is ... | tested | `tests/combat/test_magic_items.py::test_cedrics_bless_displaces_his_maces`: (fixed in M5c step 1) |
| 797-39 | Blade Effects | Tinker has a standard 2H Spear (Head: Metal, Haft: Wood) with a Flame Blade 2 cast on it. This means she can do Fire 2 power damage with both ends of ... | out of scope | What a Blade effect protects and destroys, in play. |
| 797-40 | Blade Effects | Gerrard has a standard 1H Mace (Head: Metal, Haft: Wood) with an Ice Blade 2 cast on it. When the Ice Blade expires, the head is destroyed, but the ... | out of scope | What a Blade effect protects and destroys, in play. |
| 797-41 | Blade Effects and Bows | Hawkeye casts Flame Blade 2 on his longbow. Whilst this is in effect he can add “Fire 2” to any arrow he shoots. | tested | `tests/combat/test_whatif_weapons.py::test_a_flame_blade_on_a_longbow`: Longbow with Proficiency and Flame Blade 2: 15-minute row, call Fire 2. |
| 797-42 | Aspect Spells | Tyrion uses an item made by Tinker that he has attuned to, to cast an Iron Skin 10 on himself. Tyrion then casts Aspect of the Schools (Ice) to ... | out of scope | Aspect of the Schools isn't modelled (removed casting). |
| 797-43 | Aspect Spells | Tinker casts an Iron Skin 10 on herself. Tyrion then uses his Magic Adept ‘Self To Touch’ to cast Aspect of the Schools (Ice) on Tinker to modify the ... | out of scope | Aspect of the Schools isn't modelled (removed casting). |
| 797-44 | Willpower Spells/Miracles | When Archibald casts Coma 1 against an opponent, he can add half his Willpower of 2 to the spell, calling “Coma 2”. If his opponent has a Willpower ... | not built | Half the caster's Willpower (rounded down) is added to a casting with the Willpower type, up to double its effect ("Willpower Spells/Miracles", 797): a general casting rule, not a guild ability. The sheet doesn't show boosted calls. |
| 797-45 | Willpower Spells/Miracles | Archibald casts Mass Coma 1 on a group of Goblins, focusing on their leader so he can add his Willpower against him. He calls “Mass Coma 1, Coma 2 on ... | out of scope | Willpower boosts to castings' calls in play. |
| 797-46 | Willpower Spells/Miracles | Traci has 2 Willpower. She casts up Willpower 2 to give her a total of 4 Willpower. When casting she can only add her own 2 Willpower (halved to 1) ... | out of scope | Willpower boosts to castings' calls in play. |
| 797-47 | Willpower Spells/Miracles | Traci has 2 Willpower. She casts up Willpower 2 to give her a total of 4 Willpower. She is then hit by a Demoralise 2, reducing her Willpower by 2. ... | out of scope | Willpower boosts to castings' calls in play. |
| 797-48 | Willpower Spells/Miracles | Traci has 2 Willpower. She is hit by a Demoralise 2, reducing her Willpower by 2 to 0. She then casts up Willpower 2 to give her a total of 2 ... | out of scope | Willpower boosts to castings' calls in play. |
| 797-49 | Multiple Spells/Miracles that reduce physical damage | Illuminati Opal and Sage Stefano are attacked by a bandit, who hits each of them for 4. Thinking quickly, Stefano casts Pacify 1 on their assailant, ... | out of scope | Damage-reducing debuffs in play. |
| 797-50 | Multiple Spells/Miracles that reduce physical damage | Lysander hits for 16 with his main hand and 8 with his off hand, since he does not have Ambidexterity. He steps on a Dazzle 4 trap, reducing his ... | out of scope | Damage-reducing debuffs in play. |
| 797-51 | Resisting Spells/Miracles with Dexterity, Toughness and Willpower | Trip can be avoided by Dexterity 4. So you also need to have at least Dexterity 4 and that must be usable, i.e. you cannot have a Dexterity Penalty ... | out of scope | Resisting Trip in play; effective Dexterity after the armour penalty is tested (test_armour.py::test_the_penalty_comes_off_dexterity). |
| 797-52 | Resisting Spells/Miracles with Dexterity, Toughness and Willpower | G’Mord has Willpower 1. An evil death priest casts a Fear 2 at him and he runs away like a big girl. If Archibald subsequently casts an Enhance Will ... | out of scope | Resisting Fear in play. |
| 797-53 | Poison and Disease | An evil priest casts a Cause Disease (Weakness) at Tinker, as she doesn’t have any strength, she falls to the ground straight away. | out of scope | Poison and disease in play. |
| 797-54 | Poison and Disease | An evil priest casts a Cause Disease {++0++} ( {--Drain Life 4--}) at Tinker, after an hour she will record that she has taken {--4--} {++5++} points ... | out of scope | Poison and disease in play. |
| 797-55 | Poison and Disease | Tinker has been suffering from a Cause Disease {++0++} ( {--Drain Life 4--}) for 1 minute when it is cured. She should record that she has taken 1 ... | out of scope | Poison and disease in play. |
| 797-56 | Poison and Disease | Tinker has been suffering from a Cause Disease {++0++} ( {--Drain Life 4--}) for 16 minutes when it is cured. She should record that she has taken 2 ... | out of scope | Poison and disease in play. |
| 797-57 | Poison and Disease | Tinker is suffering from a Cause Disease {++0++} ( {--Drain Life 4--}). An evil priest casts another Cause Disease {++0++} ( {--Drain Life 4--}) at ... | out of scope | Poison and disease in play. |
| 797-58 | Poison and Disease | Tinker is suffering from a Cause Disease {++0++} ( {--Drain Life 4--}). Then 20 minutes later an evil priest casts a Cause Disease {++1++} ( {--Drain ... | out of scope | Poison and disease in play. |
| 797-59 | Poison and Disease | Tinker is suffering from a Cause Disease {++0++} ( {--Drain Life 4--}). An evil priest casts a Cause Disease (Weakness) at her and she suffers the ... | out of scope | Poison and disease in play. |
| 797-60 | Poison and Disease | Tinker is suffering from a Cause Disease (Weakness). An evil priest cast a Poison Touch (Weakness) at her. This does not have any additional effect ... | out of scope | Poison and disease in play. |
| 797-61 | Poison and Disease | Tinker is suffering from a Cause Disease {++0++} ( {--Drain Life 4--}). An evil priest cast a Poison Touch {++0++} ( {--Drain Life 4--}) at her. She ... | out of scope | Poison and disease in play. |
| 797-62 | Poison and Disease | Tinker is suffering from a Cause Disease {++0++} ( {--Drain Life 4--}). She cast cast/pray/meditate as normal. | out of scope | Poison and disease in play. |
| 797-63 | Poison and Disease | Tinker is suffering from a Cause Disease (Sleep 1). As she does not have any Toughness, she falls asleep straight away. She is spotted 20mins later ... | out of scope | Poison and disease in play. |
| 797-64 | Poison and Disease | Tinker is given a Disruptive Aura 2. This will prevent a Cause Disease {++0++} ( {--Drain Life 4--}) and a Poison Touch {++0++} ( {--Drain Life ... | out of scope | Poison and disease in play. |
| 797-65 | Poison and Disease | Tinker is given a Spell Immunity (Cause Disease [Sleep]). This will prevent any Sleep disease from affecting her, but it will not prevent a Cause ... | out of scope | Poison and disease in play. |
| 797-66 | Special Attacks | Kelvor has 1 toughness and is in 4 points of armour. He is attacked by a ghoul doing “2 Paralysis 3”. As the claws only cause bruising damage, he is ... | out of scope | Special attacks in play. |
| 797-67 | Special Attacks | Kelvor is in 2 points of power protection. He is attacked by a shadow doing “Unholy 2 Weakness”. Kelvor calls “bounce”, as his power protection ... | out of scope | Special attacks in play. |
| 797-68 | Special Attacks | Kelvor has 1 toughness and is in 4 points of armour. He is attacked by an assassin with a dagger doing “True Strike 2 Poison Touch (Weakness)”. He ... | out of scope | Special attacks in play. |
| 797-69 | Special Attacks | Kelvor has 1 toughness and is in 4 points of armour, with an Endurance 3 cast up. He is attacked by a ghoul doing “6 Paralysis 3”. The Endurance ... | out of scope | Special attacks in play. |
| 797-70 | Location Specific Effects | Kane has the following Body points: Head -1, Chest 7, Left Arm 7, Right Arm -6, Left Leg 4, Right Leg 4. He is hit by a Touch to Range Shocking Grasp ... | out of scope | Location-specific effects in play. |
| 797-71 | Location Specific Effects | Kane has the following Body points: Head -1 (and hence bleeding), Chest 3, Left Arm 7, Right Arm -6, Left Leg 4, Right Leg 4. He drinks a potion of ... | out of scope | Location-specific effects in play. |
| 797-72 | Spell/Miracle Ordering | Tyrion has no miracles running on him except a Chaos Resistance 2 and an Unholy Strike 1 on his Sword. He is the target of a Dispel Miracle 3. The ... | out of scope | Spell / miracle ordering in play. |
| 797-73 | Spell/Miracle Ordering | Tyrion has a Chaos Resistance 1 running on him and a Spell Immunity 2 (Disruption). He is the target of a Disruption 4; his Spell Immunity protects ... | out of scope | Spell / miracle ordering in play. |
| 797-74 | Refine a Spell/Miracle | Jecub has Ritual Magic (Fire) 4. He has researched a new level 0 Fire ritual “Sear Flesh 4”. To refine this as an instant-cast spell will take him 44 ... | out of scope | Refining weeks aren't worked out (R149). Research and the created chain are tested (test_created_castings.py: research_needs_the_ritual_level, a_created_chain_is_learnt_in_order). |
| 797-75 | Refine a Spell/Miracle | Jecub has successfully refined Sear Flesh 4 and also researched the subsequent level 1 Fire ritual “Sear Flesh 9”. To refine this as an instant-cast ... | out of scope | Refining weeks aren't worked out (R149). Research and the created chain are tested (test_created_castings.py: research_needs_the_ritual_level, a_created_chain_is_learnt_in_order). |
| 797-76 | Refine a Spell/Miracle | Jecub has successfully refined Sear Flesh 9 and also researched the subsequent level 2 Fire ritual “Sear Flesh 14”. To refine this as an instant-cast ... | out of scope | Refining weeks aren't worked out (R149). Research and the created chain are tested (test_created_castings.py: research_needs_the_ritual_level, a_created_chain_is_learnt_in_order). |
| 797-77 | Refine a Spell/Miracle | Jecub has successfully refined Sear Flesh 14 and also researched the subsequent level 3 Fire ritual “Sear Flesh 20” with the aid of Physara who also ... | out of scope | Refining weeks aren't worked out (R149). Research and the created chain are tested (test_created_castings.py: research_needs_the_ritual_level, a_created_chain_is_learnt_in_order). |

### 798 Chaos (New) (24)

<https://www.bathlarp.co.uk/pages/798> — partly tested 1, out of scope 23

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 798-1 | Shrivel (T)/(R) | Aramis has 28 Body Points on his Chest and is currently in a Harden 3, when he is struck by a Shrivel to his Chest. The Body Points on this location ... | out of scope | Shrivel in play. |
| 798-2 | Shrivel (T)/(R) | Aramis decides he needs to fix his Chest and casts Heal Wounds 20 on it. However, due to the Shrivel, he can only raise the Body Points on this ... | out of scope | Healing a Shrivelled location in play. |
| 798-3 | Mass Destroy | A party of brave adventurers are fighting a group of Orcs, and have nearly finished defeating them when a Priest of Chaos turns up and casts Mass ... | out of scope | Mass Destroy in play. |
| 798-4 | Poison Touch <n> | Muerte learns Poison Touch 0 ([Normal/Power] Curse 1), a miracle he has already learnt, after checking with the Character Ref that this is allowed. ... | out of scope | Under R121 the poison effect is chosen when casting (in play); per-effect learning isn't modelled. |
| 798-5 | Poison Touch <n> | Muerte wants to improve his poison creation abilities. He can improve his Curse poison by learning Poison Touch 1 ([Normal/Power] Curse 2), he can ... | out of scope | Under R121 Poison Touch is bought once per level; extra per-effect copies aren't modelled. |
| 798-6 | Poison Touch <n> | Muerte has learnt Poison Touch 0 ( {--Drain Wounds 4--}), and casts this on an opponent. Every hour the target will take {--4--} {++6++} Body Points ... | out of scope | Poison damage per hour in play. |
| 798-7 | Poison Touch <n> | Muerte has also learnt Weakness and decides to use this effect in a poison. He must learn Poison Touch 0 (Weakness) [no effect] and Poison Touch 1 ... | out of scope | Per-effect Poison Touch chains with [no effect] steps aren't modelled (R121). |
| 798-8 | Poison Touch <n> | Muerte decides to create a Poison Touch that combines Sleep 1 with Curse 1. This requires a Poison Touch 2 (Sleep 1, Curse 1). In order to learn this ... | out of scope | Combined-effect Poison Touch chains aren't modelled (R121). |
| 798-9 | Poison Touch <n> | Muerte has learnt Poison Touch 3 ( {--Drain Wounds 20--}), and can cast this miracle as Poison Touch 2 ( {--Drain Wounds 14--}) with a base duration ... | out of scope | Down-cast poison durations in play. |
| 798-10 | Poison Touch <n> | An evil Chaos Priest casts Poison Touch 8 (Quadruple Weakness) as a Cause Venom 2 (Weakness) on some Trolls and tells them to go cause mayhem. The ... | out of scope | Cause Venom in play. |
| 798-11 | Chaos Blade <n> | The Raven wields a normal 2H sword with Specialisation and no Strength. Calamity casts a standard (15 minute duration) Chaos Blade 2 on it. Hence The ... | partly tested | `tests/combat/test_whatif_weapons.py::test_a_chaos_blade`: 2H Sword with Specialisation and Chaos Blade 2: 9 plus Chaos 2 (the corrected value). Base loss after expiry isn't modelled. |
| 798-12 | Chaos Blade <n> | The Raven’s 2H sword is currently down to a base of 2. The Mend spell is cast on it, taking it back up to a base of 7. Calamity again down-casts a ... | out of scope | Weapon wear from Chaos Blade over days, and protection from it, in play (curated note: not modelled); a 64-hour down-cast is beyond the what-if's 16 hours. |
| 798-13 | Dispel Miracle <n> | “Dispel Miracle on that Chaos Blade” Cast on a particular miracle running on a weapon. If the Dispel Miracle is not of sufficient level, it will have ... | out of scope | Dispel Miracle targeting in play. |
| 798-14 | Dispel Miracle <n> | “Dispel Miracle on your body” Cast on a target’s body to remove the highest level miraculous protection possible by the Dispel Miracle. | out of scope | Dispel Miracle targeting in play. |
| 798-15 | Dispel Miracle <n> | “Dispel Miracle on you” (this is the default if nothing is specified) Cast on a target or any of his carried items to remove the highest level ... | out of scope | Dispel Miracle targeting in play. |
| 798-16 | Mass Dispel Miracle <n> | “Mass Dispel Miracle on all Chaos Blades” Cast on a particular miracle running on all weapons with 10’ of the target point. If the Dispel Miracle is ... | out of scope | Mass Dispel Miracle targeting in play. |
| 798-17 | Mass Dispel Miracle <n> | “Mass Dispel Miracle on all bodies” Cast on all target’s bodies with 10’ of the target point to remove the highest level miraculous protection ... | out of scope | Mass Dispel Miracle targeting in play. |
| 798-18 | Mass Dispel Miracle <n> | “Mass Dispel Miracle on all people” (this is the default if nothing is specified) Cast on all target’s or any of their carried items with 10’ of the ... | out of scope | Mass Dispel Miracle targeting in play. |
| 798-19 | Disruptive Aura <n> | Disruptive Aura 2 will not stop you being affected by a Gale spell. | out of scope | Disruptive Aura in play. |
| 798-20 | Disruptive Aura <n> | Disruptive Aura 2 will not stop you being affected by a Repel Life miracle. | out of scope | Disruptive Aura in play. |
| 798-21 | Disruptive Aura <n> | Disruptive Aura 4 will not stop you being affected by a Flaming Hands 6 spell. | out of scope | Disruptive Aura in play. |
| 798-22 | Chaos Gift <n> | Cal has a maximum of 30 Standing, he has cast 5 instant Heal Life 4’s (total 5 Standing) and a Bless 2 for 15 minutes (2 Standing). So he currently ... | out of scope | Standing/Mana transfer limits in play. |
| 798-23 | Miracle Gift <n> | Glyph, a Human Priest of Anarchy can use Miracle Gift 1 to transfer Drain Wounds 9 to any character who does not follow the Path of Nature. For 15 ... | out of scope | Miracle Gift's temporary loss of the chain in play. |
| 798-24 | Chaos Lace <n> | An Order follower is in 3 Power Armour and hit by a Chaos Lace 8. Therefore they are drained of 5 Standing. If they were a Justice follower they ... | out of scope | Chaos Lace Standing drain in play. |

### 799 Skills (New) (67)

<https://www.bathlarp.co.uk/pages/799> — tested 22, partly tested 3, not built 5, out of scope 37

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 799-1 | <Melee Weapon> Proficiency | A mace that is 4’0" long can be easily wielded one-handed. However, a mace that is 5’0" long requires the character to have at least Double Strength ... | not built | Weapon length isn't recorded, so the Strength needed to wield a long weapon (Proficiency length table) isn't checked; a shield's area is (R203). |
| 799-2 | <Melee Weapon> Proficiency | A 7’6" sword requires at least Double Strength to be wielded two-handed (and an unfeasible level of Septuple Strength to be wielded one-handed). | not built | Weapon length isn't recorded, so the Strength needed to wield a long weapon (Proficiency length table) isn't checked; a shield's area is (R203). |
| 799-3 | <Melee Weapon> Proficiency | A 7’6" staff requires at least Strength to be wielded two-handed and cannot be wielded with one hand. | not built | Weapon length isn't recorded, so the Strength needed to wield a long weapon (Proficiency length table) isn't checked; a shield's area is (R203). |
| 799-4 | Favoured Weapon | Tyrel has chosen a Sword as his Favoured Weapon, and now does a base damage of 5 when using it. As he also has Triple Strength, he can further ... | tested | `tests/combat/test_weapons.py::test_favoured_and_chosen_weapons`: Favoured sword base 5 asserted; with Triple Strength the test expects 8 (5 + 3, per R217), not the example's 10. |
| 799-5 | Favoured Weapon | Tyrel finds a Masterwork Sword and, having used it for several adventures, decides to make it his new Favoured Weapon. After spending the additional ... | tested | `tests/character/test_identity.py::test_refocus_moves_favoured_and_chosen_at_no_cp`, `tests/character/test_identity.py::test_tyrels_new_favoured_weapon_does_7`: The refocused Masterwork Sword does 7 (4 + 2 + 1), the old one 4; no CP for refocusing (R17). |
| 799-6 | Favoured Weapon | If you have a sword doing base damage 4, Favoured Weapon allows you to do base damage 5, the most you can cast on it is still a Strengthen 4/Blade ... | tested | `tests/combat/test_whatif_weapons.py::test_a_cast_on_a_favoured_weapon_is_limited_to_its_own_base`: Favoured sword with Blade Sharp 5 known: Normal row 9 (4 + 1 + 4). |
| 799-7 | Favoured Weapon | Uklor’s Revenge an Axe/Mace weapon, you must state Favoured Weapon – Uklor’s Revenge – Mace. Or for Lightblighter a bastard sword, you must state ... | tested | `tests/character/test_identity.py::test_favoured_weapons_at_most_two`, `tests/character/test_identity.py::test_one_favoured_weapon_in_two_styles`: Lightblighter Favoured as 1H Sharp and 2H Sharp: no findings; a third purchase is a duplicate. |
| 799-8 | Chosen Weapon | Macey has a Mace as his Favoured Weapon, and chooses to improve his skill with it to make it his Chosen Weapon. Its base damage is increased from 4 ... | tested | `tests/combat/test_weapons.py::test_favoured_and_chosen_weapons`: Chosen Mace 11 (7 + 4 Quadruple Strength) and the Sword 6 asserted. |
| 799-9 | Weapon Adept | Brend has Legendary Mastery with a 1H Sword. If he bought a use of Disarm, he can call “Disarm Legendary Mastery” and if the disarm attempt is ... | out of scope | Disarm call against a skill level: in play. |
| 799-10 | Weapon Adept | G’Mord has Triple Strength naturally. If he bought a use of Knockback he can call “Triple Knockback”. However if he was suffering from a Double ... | out of scope | Knockback call with Strength and Weakness: in play. |
| 799-11 | Weapon Adept | Marius has bought 1 use of Shattering Blow. He can use Shattering Blow 1 once an hour, increasing his damage by 5 on one attack agaist a shield. | out of scope | Shattering Blow uses per hour: in play (buying Weapon Adept uses is priced). |
| 799-12 | Weapon Adept | Marius buys a second use of Shattering Blow. He can either perform 2 Shattering Blow 1 attacks an hour, or one Shattering Blow 2. | out of scope | Combining Shattering Blow uses: in play. |
| 799-13 | Subdue Proficiency | Grazer has taken 1H Sharp Subdue Proficiency. So when using this skill he calls “Subdue Sharp 4”. | not built | The sheet shows no Subdue call; Subdue damage equals the character's damage with the weapon (Subdue Proficiency itself is priced and checked). |
| 799-14 | <Armour> Expertise | Grunhilda has a suit of Fur, which would normally provides 1 point of Normal protection. Having the Fur Specialisation skill means it provides her ... | tested | `tests/combat/test_armour.py::test_fur_specialisation_reaches_the_cap`: Fur with Expertise bought still gives 2 (cap double the base). |
| 799-15 | <Armour> Expertise | Grunhilda subsequently finds a set of superior Fur, which would normally provides 2 points of Normal protection. If she learnt Fur Expertise, it ... | tested | `tests/combat/test_armour.py::test_superior_fur_with_expertise`: Superior Fur with Expertise: 4. |
| 799-16 | Combination | Grunhilda wears Chain & Thick Leather and has learnt the skills Leather Expertise and Chain Expertise. When wearing Chain & Thick Leather, she has (4 ... | tested | `tests/combat/test_armour.py::test_combination_adds_one`: 11 with Combination; the 10 without in test_two_layers_add_up. |
| 799-17 | Combination | Grunhilda, with the skills Leather Expertise and Chain Expertise could wear just Thick Leather, just Chain, Thick Leather on Chain or Chain on Thick ... | tested | `tests/combat/test_armour.py::test_two_layers_add_up`, `tests/combat/test_armour.py::test_one_layer_or_two_either_way`: Leather alone 4, Chain alone 6, Leather on Chain and Chain on Leather both 10. |
| 799-18 | Combination | Grunhilda wants to wear Thick Leather on Thick Leather. She needs to buy the Leather Proficiency skill again. For her Combination skill to be ... | tested | `tests/combat/test_armour.py::test_one_armour_twice_needs_its_second_layer`: Second Leather layer needs its own skill; Combination on two layers of one armour in test_identity::test_combination_needs_two_armours_at_expertise. |
| 799-19 | Enhanced Combination | Grunhilda has improved her skills and learnt Leather Mastery, Chain Mastery and Enhanced Combination (Leather & Chain). When wearing Thick Leather & ... | tested | `tests/combat/test_armour.py::test_enhanced_combination_adds_two`: 13 with Enhanced Combination (Leather & Chain). |
| 799-20 | Armour Adept | Blayz has Plate Proficiency and one use of Ablative Armour. She is hit in the right arm by a Zombie for 20, against which she has 6 protection. This ... | out of scope | Ablative Armour use: in play. |
| 799-21 | Armour Adept | Mattias is wearing Plate on his arms and legs, and no armour on his chest. He is struck in the chest for 6. This would cause 6 Damage. He uses ... | out of scope | Redirection use: in play. |
| 799-22 | Armour Adept | Mattias is wearing Plate on his arms and legs, and no armour on his chest. He is struck in the chest for Piercing 6 Coma 2 by a scout. This would ... | out of scope | Redirection with Piercing and Coma: in play. |
| 799-23 | Armour Adept | Blayz has Fireskin 4 active giving 4 points of Power Armour and one use of Arcane Surge. She is hit by Fire Dart 8. Using her Arcane Surge, Blayz ... | out of scope | Arcane Surge use: in play. |
| 799-24 | Armour Adept | Hel has Leather Expertise, has three uses of Improved Evasion and is struck for Undodgeable 6 twice from behind. She uses all three of her Improved ... | out of scope | Improved Evasion uses: in play. |
| 799-25 | Armour Adept | Gerrard has Chain Mastery, has three uses of Heavy Armour and is struck for Through 6 twice from behind. He uses all three of his Heavy Armour uses, ... | out of scope | Heavy Armour uses: in play. |
| 799-26 | Ambidexterity | Halamar has Weapon Expertise (1H {--Sword--} {++Sharp++}) and does not have Ambidexterity. With a sword he does 8 in his main hand and 4 in his off ... | partly tested | `tests/combat/test_weapons.py::test_weapon_skill_steps`: Main hand 8 asserted. Off-hand 4 isn't shown without Ambidexterity (R166). |
| 799-27 | Ambidexterity | Halamar does not have Weapon Proficiency (1H {--Mace--} {++Blunt++}) and does not have Ambidexterity. With a mace he does 2 in his main hand and 2 in ... | partly tested | `tests/combat/test_weapons.py::test_a_mace_without_skill`: Unskilled 1H Mace: damage 2, not skilled. Off hand isn't shown (R166). |
| 799-28 | <Strength> Strength | G’Mord has Triple Strength and hence can do up to +6 additional damage with a weapon. With a Dagger (base 2) he can do a total of 4 damage. With a 1H ... | tested | `tests/combat/test_weapons.py::test_strength_is_limited_to_the_base`, `tests/combat/test_weapons.py::test_favoured_and_chosen_weapons`, `tests/combat/test_weapons.py::test_strength_with_a_two_handed_sword`: Triple Strength: Dagger 4, 1H Sword 7, 2H Sword 13. |
| 799-29 | Manoeuvre in Armour | Karn has Dexterity 3 and usually wears Thin Leather that provides 1 point of Normal armour to his Body, Arms and Legs. His Dexterity Penalty is -1. ... | tested | `tests/combat/test_armour.py::test_manoeuvre_in_armour_offsets_the_penalty`: Penalty 1 (test_the_penalty_comes_off_dexterity), removed by Manoeuvre in Armour 1. Thin Leather is Padded now (Changelog). |
| 799-30 | Willpower | Kelvor, an Elven Warrior, has a Death Threshold of 2 (having lost one in an unfortunate incident with a Goblin and a large spoon) and a Willpower of ... | not built | Death Threshold (and its loss, test_changes) and Willpower are on the sheet separately; the Life floor -(DT + Willpower), here -4, isn't shown. Dying itself is in play. |
| 799-31 | Read/Write School Runes | a Pyromancer can learn Fire, Earth, Air, Light & General runes, but not Water (unless he was a member of the Circle and at a Rank when can learn an ... | tested | `tests/character/test_schools_and_paths.py::test_school_runes_set_the_school_order`, `tests/character/test_schools_and_paths.py::test_pyromancer_school_runes`: Fire, Earth, Air, Light, General runes fine; Water blocked; a Circle Mage's Water runes allowed from Guild Rank 50. |
| 799-32 | Multicast | Flare, an Elf Mage has spent 8 CPs on Glowing Mark 2 and 4 CPs on Fire Dart 2. The cost for learning Multicast (Glowing Mark 2, Fire Dart 2) is 12 ... | tested | `tests/character/test_replay.py::test_multicast_costs_what_was_paid`, `tests/character/test_replay.py::test_flares_multicast`: Elf Mage: Glowing Mark 2 costs 8, Fire Dart 2 costs 4, their Multicast 12. |
| 799-33 | Multicast | Faliece wants the spell Shocking Grasp 9 to be on his hands after casting Blink 0. So he learns the Multicast (Blink 0, Shocking Grasp 9). N.B. if he ... | out of scope | The order of a Multicast matters in play; the app keeps the parts' order but nothing depends on it. |
| 799-34 | Magic Adept | To learn Entangle(R) extended to 40’, you just need to know Entangle(R), you don’t have to learn Entangle(T) extended to range. | tested | `tests/engine/test_access.py::test_extending_entangle_r_needs_only_entangle_r`: The page gives this example twice (Magic Adept, Miracle Adept). Extend Range on Entangle (R) needs nothing on Entangle (T), but Entangle must be known (checked since M5c step 6). |
| 799-35 | Magic Adept | Flare has bought Extend Range twice for the Fire Dart chain of spells. In a fight he can cast spells at the standard range of 20’, at a range of 40’, ... | out of scope | Extended range per use and its effective level: in play. |
| 799-36 | Create Talisman | Adiuvo an elven mage has the skill Create Talisman 3 (which cost him 3CPs + 4CPs + 5CPs = 12CPs). He creates his first Talisman which takes 1 day and ... | partly tested | `tests/engine/test_pricing.py::test_talisman_levels_cost_n_plus_level`: Each level [3, 4, 5] and the 12 total asserted. Not tested: making times (crafting) and the lost Death Threshold (a manual stat change). |
| 799-37 | Create Talisman | Adiuvo subsequently buys the skill Create Holy Symbol 1 and creates his first Holy Symbol. Which he loses, so he creates his second Holy Symbol which ... | out of scope | Making and losing Holy Symbols in play; any Death Threshold lost is entered as ChangeStat(TALISMAN). |
| 799-38 | Read/Write Path Runes | Just is a Priest of Justice and hence the first set of Path Runes he learns must be those of Justice. After that he could learn the Path Runes for ... | tested | `tests/character/test_schools_and_paths.py::test_path_runes_own_path_first_then_adjacent`: Just: Justice Runes, then Life -> no blocks. |
| 799-39 | Read/Write Path Runes | Flint is a Priest of Order and hence the first set of Path Runes he learns must be those of Order. After that he could learn the Path Runes for ... | tested | `tests/character/test_schools_and_paths.py::test_path_runes_own_path_first_then_adjacent`: Flint: Order first (Justice before it blocked), then Balance; diagonal Freedom blocked. Might not bought. |
| 799-40 | Combined Prayer | Biscuit, a Human Chaos Priest has spent 10 CPs on Dispel 4 and 4 CPs on Destroy (R). The cost for learning Combined Prayer (Dispel 4, Destroy (R)) is ... | tested | `tests/engine/test_pricing.py::test_combined_prayer_costs_its_parts`: Dispel Miracle 4 (10) + Destroy (R) (4) = 14 (Dispel is now Dispel Miracle). |
| 799-41 | Miracle Adept | To learn Entangle(R) extended to 40’, you just need to know Entangle(R), you don’t have to learn Entangle(T) extended to range. | tested | `tests/engine/test_access.py::test_extending_entangle_r_needs_only_entangle_r`: The page gives this example twice (Magic Adept, Miracle Adept). Extend Range on Entangle (R) needs nothing on Entangle (T), but Entangle must be known (checked since M5c step 6). |
| 799-42 | Miracle Adept | Rhegor has bought Extend Range twice for the Lightning Dart chain of miracles. In a fight he can cast miracles at the standard range of 20’, at a ... | out of scope | Extended range per use and its effective level: in play. |
| 799-43 | Create Holy Symbol | Trantis, a human priest, has the skill Create Holy Symbol 3 (which cost him 3CPs + 4CPs + 5CPs = 12CPs). He creates his first Holy Symbol which takes ... | tested | `tests/engine/test_pricing.py::test_holy_symbol_levels_cost_n_plus_level`: Trantis, Human Priest: Create Holy Symbol 1, 2, 3 cost [3, 4, 5], 12 in total; making times and the lost Death Threshold are outside pricing. |
| 799-44 | Create Holy Symbol | Trantis subsequently buys the skill Create Talisman 1 and creates his first Talisman. Which he loses, so he creates his second Talisman which is ... | out of scope | Making and losing Talismans in play; any Death Threshold lost is entered as ChangeStat(TALISMAN). |
| 799-45 | Recognise Creature Proficiency | The powerful Lich [Mage] ‘Klaxx the Maligned’ is roaming the lands killing all in his wake. Brightleaf calls “Recognise Creature Proficiency”, Klaxx ... | out of scope | The GM's answer to a Recognise call: in play. |
| 799-46 | Recognise Creature Proficiency | Syrdan meets a group of Orcs and calls “Recognise Creature Proficiency”, the Orcs respond “Goblinoid”. After an initial stand-off, the Orcs appear ... | out of scope | The GM's answer to a Recognise call: in play. |
| 799-47 | Recognise Creature Specialisation | Brightleaf calls “Recognise Creature Specialisation”, Klaxx responds “Skeleton”. | out of scope | The GM's answer to a Recognise call: in play. |
| 799-48 | Recognise Creature Expertise | Brightleaf calls “Recognise Creature Expertise”, Klaxx responds “Death Knight”. | out of scope | The GM's answer to a Recognise call: in play. |
| 799-49 | Recognise Creature Mastery | Brightleaf calls “Recognise Creature Mastery”, Klaxx responds “Lich”. | out of scope | The GM's answer to a Recognise call: in play. |
| 799-50 | Recognise Creature Advanced Mastery | Brightleaf calls “Recognise Creature Advanced Mastery”, Klaxx responds “Lich [Mage]”. | out of scope | The GM's answer to a Recognise call: in play. |
| 799-51 | Recognise Creature Legendary Mastery | Brightleaf calls “Recognise Creature Legendary Mastery”, Klaxx responds “Lich [Mage] ‘Klaxx the Maligned’”. | out of scope | The GM's answer to a Recognise call: in play. |
| 799-52 | Recognise Smell Proficiency | A Goblin war band consisting of 2 Fire Goblins [Mage], 6 Goblins [Scout] and their Goblin chieftain ‘BoneCracker’ [Priest] is hiding in a cave. ... | out of scope | The GM's answer to a Recognise call: in play. |
| 799-53 | Recognise Smell Specialisation | Gaheris calls “Recognise Smell Specialisation”. The GM responds “Goblin”. | out of scope | The GM's answer to a Recognise call: in play. |
| 799-54 | Recognise Smell Expertise | Gaheris calls “Recognise Smell Expertise”. The GM responds “Goblin and Fire Goblin”. | out of scope | The GM's answer to a Recognise call: in play. |
| 799-55 | Recognise Smell Mastery | Gaheris calls “Recognise Smell Mastery”. The GM responds “Goblin and Fire Goblin”. | out of scope | The GM's answer to a Recognise call: in play. |
| 799-56 | Recognise Smell Advanced Mastery | Gaheris calls “Recognise Smell Advanced Mastery”. The GM responds “Goblin [Scout & Priest] and Fire Goblin [Mage]”. | out of scope | The GM's answer to a Recognise call: in play. |
| 799-57 | Recognise Smell Legendary Mastery | Gaheris calls “Recognise Smell Legendary Mastery”. The GM responds “Goblin Chieftain [Priest] ‘BoneCracker’, Goblin [Scout] and Fire Goblin [Mage]”. | out of scope | The GM's answer to a Recognise call: in play. |
| 799-58 | Recognise Tracks Proficiency | A Half-Orc Dark Blade [Warrior] and his 2 Dire Wolves have captured 3 Human peasants [Scout] from a village. Nate spots their tracks leaving the ... | out of scope | The GM's answer to a Recognise call: in play. |
| 799-59 | Recognise Tracks Specialisation | Nate calls “Recognise Tracks Specialisation”. The GM responds “Half-Orc, Human and Wolf”. | out of scope | The GM's answer to a Recognise call: in play. |
| 799-60 | Recognise Tracks Expertise | Nate calls “Recognise Tracks Expertise”. The GM responds “Half-Orc, Human and Dire Wolf”. | out of scope | The GM's answer to a Recognise call: in play. |
| 799-61 | Recognise Tracks Mastery | Nate calls “Recognise Tracks Mastery”. The GM responds “Half-Orc, Human and Dire Wolf”. | out of scope | The GM's answer to a Recognise call: in play. |
| 799-62 | Recognise Tracks Advanced Mastery | Nate calls “Recognise Tracks Advanced Mastery”. The GM responds “Half-Orc [Warrior], Human [Scout] and Dire Wolf”. | out of scope | The GM's answer to a Recognise call: in play. |
| 799-63 | Recognise Tracks Legendary Mastery | Nate calls “Recognise Tracks Legendary Mastery”. The GM responds “Half-Orc Dark Blade [Warrior], Human [Scout] and Dire Wolf”. | out of scope | The GM's answer to a Recognise call: in play. |
| 799-64 | Lethal Strike | Bunty, an Elven Scout with Dagger Proficiency and Ambidexterity and 2 uses of Lethal Strike attempts to perform Lethal Strike on an Ogre whose only ... | out of scope | Lethal Strike against an Ogre's Toughness: in play. |
| 799-65 | Lethal Strike | Later in her career, Bunty has learned Backstab Specialisation and has purchased 2 uses of Lethal Strike in addition to her Dagger Proficiency. She ... | tested | `tests/combat/test_weapons.py::test_backstab_with_a_dagger`: The 8 (dagger 2 + Backstab Specialisation 6) asserted; Lethal 2 or Lethal 1 twice an hour are in-play calls. |
| 799-66 | Lethal Strike | A seasoned patrolee, Bunty has gained a use of the Weapon Adept ‘Truestrike’ in addition to her Backstab Specialisation, 2 uses of Lethal Strike and ... | out of scope | Truestrike with Lethal Strike: in-play call (the 8 is tested in test_combat::test_backstab_with_a_dagger). |
| 799-67 | Lethal Strike | Billy the Snitch is tied up in a Darkblade hideout and unable to move. The rest of his cell attack him with daggers, calling Lethal Strike on each ... | out of scope | Lethal Strike on a helpless target: in play. |

### 805 Healers (New) (6)

<https://www.bathlarp.co.uk/pages/805> — out of scope 6

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 805-1 | Bonuses | A villager was in range of a terrible Fireball 12, taking 12 points of Life damage and 12 Wounds damage to all locations, breaking their arms, legs ... | out of scope | Healer healing conversion in play. |
| 805-2 | Bonuses | Iona finds an injured villager who’s taken 10 points of life damage. She casts Tree Heal (T) 5, choosing to convert the 5 points of intelligent ... | out of scope | Healer healing conversion in play. |
| 805-3 | Bonuses | Dara and Iona run into a villager with two broken legs. Dara uses Set Broken Bone and casts Heal Life 20. The bone is fixed. Meanwhile Iona uses Set ... | out of scope | Healer bone setting in play. |
| 805-4 | Bonuses | Dara owns a Heal Wounds 20 item. When activating this, she can choose to convert the wounds healing to life healing. Dara later makes and sells a ... | out of scope | Healer conversion with items in play. |
| 805-5 | Triage <n> | During the combat Dara sees Master Harlock take a Drain Life effect from one of the enemy priests. She calls “Harlock, Miraculous Quick Discern ... | out of scope | Triage in play. |
| 805-6 | Asylum <n> | Dara casts Heal Life 14 as Wounds healing within an Asylum 2. This gives 9 Wounds healing (14/2 + 2) | out of scope | Asylum healing bonus in play. |

### 829 Animal (4)

<https://www.bathlarp.co.uk/pages/829> — not built 3, out of scope 1

| Id | Where | Example | Status | Test / note |
| --- | --- | --- | --- | --- |
| 829-1 | Natural <Spell/Miracle> (2 x (level + 1) points) | Lion Natural Animal Leap 1: 2 (Natural Animal Leap 0) + 6 (Natural Animal Leap 1) = 8 points | out of scope | Animal (monster) skill points for Natural castings; monsters are PLAN LATER. |
| 829-2 | Were (40 points) | Physara has been bitten by a pure-blood Werewolf. The minimum rank of a Wolf is 8.6 (see Wolf stats below), so the minimum Rank of a Werewolf is 8.6 ... | not built | Were-creature PCs (second form at the same Rank, minimum Rank = animal's + 4.0) are PLAN LATER ('Monsters'). |
| 829-3 | Were (40 points) | On the night of Physara’s first transformation into Wolf form she is Rank 10. As the mimimum Rank for a Werewolf is 12.6. She dies during the ... | not built | Were-creature PCs are PLAN LATER: death below the minimum Rank and points to spend (Rank 15 - 12.6 = 24) aren't modelled. |
| 829-4 | Were (40 points) | Physara at Rank 15 has the skill Double Strength. With the 24 points she has to spend on Wolf stats, she should first buy the Double Strength skill ... | not built | Were-creature PCs are PLAN LATER: buying matching skills first in Animal form isn't modelled. |
