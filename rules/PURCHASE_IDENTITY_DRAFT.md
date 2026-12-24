# Purchase identity: draft for review

> Status: **draft for review** (M4b step 2, 2026-12-24). Nothing here is built yet.
> Questions for the user are in section 8.

## 1. The problem

A purchase today names a race-table row and a level (`SkillPurchase(skill, level,
weapon_chain, casting_list, principles)`), and `CharacterState.owns()` compares those.
One row often covers several distinct things a character can own separately, so the app
can't tell them apart. It then mis-checks prerequisites, misses duplicates, and loses
detail the character sheet needs.

| Row (race table) | What a player actually buys | Today |
| --- | --- | --- |
| `1H Weapon Proficiency` … | 1H **Sharp** or 1H **Blunt** chain (also 2H Sharp / Blunt / Polearm, Throwing Sharp / Blunt) | one chain: 1H Sharp Proficiency satisfies 1H Blunt Specialisation |
| `Chain Proficiency` … | the first or **second layer** of Chain (R22) | can't buy a second layer; a second Proficiency looks like a duplicate |
| `Enhanced Combination` | for **two specific armours** (Leather & Chain) | no pair recorded |
| `Weapon / Magic / Miracle / Armour Adept` | an **ability** (Swift, Through, Self to Touch …) for a **weapon type** or **spell chain**; each purchase is one use per hour | only a level; ability and subject lost |
| `Favoured / Chosen Weapon` | a **particular weapon** and **style** ("Uklor's Revenge – Mace"); at most two each; can be refocused | only the chain |
| `Background Skills` | a **named** skill (Climbing) at a level | name lost |
| `Summon Undead Servant <n>` (Death miracle) | one chain **per servant**: "if a character has only learnt this miracle once they cannot animate multiple corpses" | a second servant looks like a duplicate |
| any casting | — | nothing stops buying it twice |

The same gap affects guild choices with a free value (section 6). It also blocks the
prerequisites *between* skills (section 5).

## 2. Proposal in one paragraph

Every purchase keeps its race-table row and level, which set the **price**. Purchases
that need it gain one **`detail`**, which sets the **identity**: a small typed record
saying which weapon type, armour copy, ability, chain, weapon or name it's for. Which
detail a row needs is fixed by the rules, not chosen per purchase. Ownership,
prerequisites, duplicate checks and the character sheet compare row + level + detail.
Prices are unchanged. Guild effects keep targeting rows and chains (Q4).

## 3. The details

One detail type per family. In saved data each is told apart by its `kind`, like
purchases and events are now.

```yaml
# 1H Sharp Specialisation
{kind: skill, skill: 1H Weapon Specialisation, detail: {kind: weapon, type: 1H Sharp}}

# the second layer of Chain, Proficiency
{kind: skill, skill: Chain Proficiency, detail: {kind: armour, copy: 2, label: lower body}}

# Enhanced Combination for Furs/Leather and Chain
{kind: skill, skill: Enhanced Combination, detail: {kind: armour_pair, armours: [Furs/Leather, Chain]}}

# one use of Through with 2H Polearm (level 3 comes from the ability)
{kind: skill, skill: Weapon Adept, level: 3, detail: {kind: adept, ability: Through, type: 2H Polearm}}

# one use of Self to Touch for the Fire Dart chain
{kind: skill, skill: Magic Adept, level: 2,
 detail: {kind: adept, ability: Self to Touch, casting_list: Fire, chain: Fire Dart}}

# Favoured Weapon: a particular weapon and its style
{kind: skill, skill: Favoured Weapon, detail: {kind: favoured, weapon: Uklor's Revenge, type: 1H Blunt}}

# a background skill level
{kind: skill, skill: Background Skills, level: 1, detail: {kind: background, name: Climbing}}

# the second Undead Servant's first level
{kind: casting, casting_list: Death, entry: Summon Undead Servant 1, copy: 2}
```

| Detail | Fields | Rows that need it |
| --- | --- | --- |
| `weapon` | `type`: one of 1H Sharp, 1H Blunt, 2H Sharp, 2H Blunt, 2H Polearm, Fist, Dagger, Staff, Throwing Sharp, Throwing Blunt, Longbow, 1H Crossbow, 2H Crossbow (Skills page lists) | every weapon chain step; Subdue Proficiency |
| `armour` | `copy`: 1 or 2 (the layer); `label`: free text shown on the sheet ("upper body"), not part of the identity (Q1) | every armour chain step |
| `armour_pair` | `armours`: two armour chains (may be the same armour twice?) | Enhanced Combination |
| `adept` | `ability` (from the adept table, section 4); plus `type` (Weapon Adept), or `casting_list` + `chain` (Magic / Miracle Adept), or nothing (Armour Adept) | the four Adept rows |
| `favoured` | `weapon` (free-text name of the particular weapon), `type` (its style, a weapon type) | Favoured Weapon, Chosen Weapon |
| `background` | `name` (free text until the background tables are data, M4b step 5) | Background Skills |
| casting `copy` | `copy`: 1, 2, … on `CastingPurchase` | castings that may be learnt more than once (only Summon Undead Servant so far) |

The weapon type also gives the chain used for "As Weapon Expertise" prices (Favoured,
Chosen, Subdue). It replaces today's `weapon_chain` field: 1H Sharp → the 1H Weapon
row.

**How many of each a character may own** (blocks when exceeded):

| What | Limit | Source |
| --- | --- | --- |
| a weapon chain step, per weapon type | once | Skills page |
| an armour chain step | once per copy; copies 1 and 2 | R22 (two layers) |
| Combination | once | |
| Enhanced Combination | once per pair | |
| an Adept ability | any number (each is one use per hour) | Skills page |
| Lethal Strike | any number (uses) | Skills page |
| Favoured Weapon / Chosen Weapon | two each | Skills page |
| a background skill level | once per name and level | |
| a casting | once (per `copy` for Summon Undead Servant) | new check |
| Multicast / Combined Prayer / Multitrap | once per set of parts | |

## 4. Adept abilities as data

The Skills page lists each Adept ability in a regular layout: a name, `Level: n` and
`Prerequisites: …`. The extractor reads them into the data set (`adepts`: adept row,
ability, level, prerequisite text), like the casting lists. A small curated overlay turns
the prerequisite text into checks, and the curation check flags text that changes:

```yaml
# data/curated/adepts.yaml
Weapon Adept:
  Undodgeable: {uses_of: [Swift]}             # "for each use of Undodgeable … a use of Swift"
  Through: {uses_of: [Piercing]}
  True Strike: {uses_of: [Undodgeable, Through]}
  Disarm: {not_for: [Fist]}                   # "(excluding Disarm) can be bought for Fist or Claw"
  _missile: {skip: [Swift, Piercing]}         # missiles skip learning Swift and Piercing
Armour Adept:
  Ablative Armour: {needs_any: [<armour> Proficiency]}
  Redirection: {needs_any: [<armour> Expertise]}
  Improved Evasion: {needs_any: [Furs/Leather Expertise, Reinforced Leather Expertise, Dexterity 4]}
  Heavy Armour: {needs_any: [Chain Expertise, Banded Expertise, Plate Expertise]}
Magic Adept:
  Undodgeable: {uses_of: [Swift]}
Miracle Adept:
  Undodgeable: {uses_of: [Swift]}
```

`uses_of` counts uses for the same weapon type or chain: a third Undodgeable with the
2H Polearm needs three Swifts with the 2H Polearm. A purchase's `level` must equal its
ability's level, so the price follows from the ability.

## 5. Prerequisites between skills

Most are stated on the Skills page in one fixed sentence: "The skill X must already have
been taken" (Creature Lore Proficiency needs Recognise Creature Specialisation; Forager
Lore X needs Recognise Smell X; each chain step needs the previous one "in the weapon
type" / "in the armour type"). The extractor reads those sentences into the data set,
so a rules change to them is picked up automatically. The prose ones are curated:

- Subdue Proficiency needs that weapon type's Proficiency.
- Lethal Strike needs Dagger Proficiency (and the Path rule, M4b step 5).
- Chosen Weapon needs Favoured Weapon for the same weapon and style.
- The Adept rules of section 4.

Chain steps then match on the detail: 1H Blunt Specialisation needs 1H Blunt
Proficiency, and the second layer's Chain Expertise needs the second layer's Chain
Specialisation.

## 6. Guild choices with a free value

`MakeChoice` records an option label. Some choices also need a value the guild data
can't list. Proposal: `MakeChoice` gains an optional `target`, using the same detail
records:

| Choice | Target | What the app can then check |
| --- | --- | --- |
| Towers: specialised (then mastered) chain | `{casting_list, chain}` | it's the primary school's; all of it up to level 4 (8) is known; the sheet shows the +1 (+2) |
| Temple of Freedom: half-cost pick per 10 Guild Ranks | the option (Medical / Magic / …) + `{skill}` or `{casting_list, chain}` | the half cost applies automatically to that skill only (no more "the player confirms") |
| Amazon Fabled Enemy | the option, plus the Rank it was chosen at | the level fixed by that Rank |
| Artificer item expertise, per 5 levels | `{name: Potion}` | no more picks than 5-level steps |
| Paladin Vows | `{name: …}` | shown on the sheet; permanent (no later change) |
| Illuminati picks | to check what exactly is picked | |

The Pathfinders' and Archers' chain choices already work: their options are rows (Q4).

## 7. What changes, and what doesn't

- **Prices:** unchanged. The row and level price a purchase; the detail only identifies
  it.
- **Engine:** `SkillPurchase.detail` and `CastingPurchase.copy`; `weapon_chain` goes
  (the weapon type gives it). The Planner prices wish lists as now; a wish can leave the
  detail out ("any 1H Weapon").
- **Character model:** `owns()` and every prerequisite match on the detail; new blocks
  for limits (section 3) and missing details; a `Refocus` event changes a Favoured /
  Chosen Weapon's weapon at no CP (R17), both together
  ("this refocussing happens concurrently").
- **Sheets:** the bracketed text the parser now treats as a description becomes the
  detail where it can: "(Sword)" → 1H Sharp, "(Mace)" → 1H Blunt, "(Through)" → the
  ability, "(Climbing)" → the name, "(upper body)" → a copy's label. The sheet guide
  (`tests/characters/README.md`) gets the new forms.
- **Save format (M6):** nothing is saved yet except the example sheets, so no migration
  is needed now. The detail is part of the first save format.
- **Character sheet (later):** weapon damage per weapon type, armour per layer, adept
  uses per hour, the Favoured Weapon's name.

## 8. Questions for the user

1. **Armour layers.** Several sheets buy "Banded (upper body)" and "Banded (lower body)"
   separately at full cost. Is that the club's practice (an armour skill per body half),
   or the sheets' way of naming the two copies for two layers (R22)? The proposal treats
   the label as a note on copy 1 or 2.
2. **Combination / Enhanced Combination.** The page says Expertise (Mastery) in both
   armours is needed "for it to be effective". Is that a prerequisite for buying it
   (block), or only for it to work (shown on the sheet)? And can Enhanced Combination's
   pair be the same armour twice (two layers of Chain)?
3. **Cause Disease / Poison Touch.** The new text chooses the disease or poison when
   casting (damaging, or a known non-damaging casting), not when learning. So each is an
   ordinary casting bought once per level, with no detail. Agreed? (The review listed
   them as needing one chain per effect, from the old text.)
4. **Guild bonuses on a split row.** A bonus naming a row, e.g. the Pathfinders'
   "One Handed Weapon" chain at half cost, covers both 1H Sharp and 1H Blunt. Agreed?
5. **Purchases with no detail** in old sheets or quick entries: allowed with a warning
   ("say which weapon type") that can't be approved away, or a block? The proposal
   suggests the warning, so old sheets still load. New purchases in the editor would
   always ask.
6. **Background skill names:** free text until the background tables are extracted
   (M4b step 5), then checked against them?
7. **Claw:** Weapon Adepts "can be bought for Fist or Claw". Is Claw a separate weapon
   type for player characters (via the Claw Hand miracle), or part of Fist?
