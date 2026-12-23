# Guild effects: draft vocabulary

> **Status: draft for review.** Nothing here is implemented yet. Once agreed, it becomes
> Pydantic models in `src/tl_character_creator/rules/` and hand-curated YAML files.

## Purpose

The extracted guild data (`src/tl_character_creator/data/guilds/`) holds each bonus as
text, e.g. *"They can learn Shield skills at two-thirds cost."* The cost engine and the
character sheet need that as data. This document proposes:

1. a **file layout** for hand-curated effects (an overlay matched to the extracted text),
2. a small set of **building blocks** (values that scale with rank, skill and casting
   selectors, conditions),
3. the **effect types**, each shown with real bonuses from the site,
4. a complete **pilot** for two guilds (Guards, Gladiators) and the Defender ranks,
5. **questions** that need the user's rulings before curation.

The vocabulary was drawn up from all 260 bonus lines currently on the site (35 guilds,
Druid subtypes and options, Defender ranks).

## 1. File layout: the overlay

One hand-written file per guild in `src/tl_character_creator/data/guild_effects/`,
separate from the generated `guilds/` files so re-extraction never overwrites curation.

```yaml
guild: Guards
bonuses:
  - text: "They can learn Shield skills at two-thirds cost."   # must match the site
    effects:
      - type: cost_multiplier
        factor: 2/3
        skills: {group: shields}
advanced_training:
  - text: "Shield skills to Legendary Mastery."
    effects:
      - type: training_access
        skills: {group: shields}
        up_to: Legendary Mastery
requirements:
  - text: "never use any shield other than a small shield."
    effects:
      - type: forbid_skills
        skills: {group: large_shields}
```

- **Matching is by exact text.** Each overlay entry quotes the bonus (or training item,
  or requirement) it describes.
- **Staleness check (a test):**
  - an overlay entry whose text no longer appears on the site is **stale** -> test fails,
    and `/update-rules` reports it, so the curation is reviewed after a rules change;
  - an extracted bonus with no overlay entry is **uncurated** -> listed in a report (not a
    failure), so curation can proceed guild by guild.
- Subtypes, options and ranks get the same treatment (`subtypes: {Tree: {bonuses: [...]}}`,
  `options: {Bear: [...]}`, and a `guild_group_effects/defenders.yaml` for ranks).
- An entry can say `effects: []` with a `note:` when a bonus has no mechanical effect worth
  modelling, so "curated, nothing to do" is distinguishable from "not curated yet".

## 2. Building blocks

### 2.1 Fractions

Cost factors are written as fractions: `1/2`, `2/3`, `3/4`. Applied per purchase, rounded
down, minimum 1 CP (Guilds page), after multi-class averaging.

### 2.2 Scale: values that grow with rank

Many bonuses scale: *"Guild Rank/10"*, *"Guild Rank/5 (rounded up)"*, *"equal to their
Guild Rank"*, *"at Guild Rank 20 ... improves by 1 for every 10 Guild Ranks"*,
*"Starting at Guild Rank 10 and then every 5 Guild Ranks: +1"*.

```yaml
amount: 2                                   # a plain number
amount: {per: guild_rank, every: 10}        # floor(GR / 10)
amount: {per: guild_rank, every: 5, round: up}       # ceil(GR / 5)
amount: {per: guild_rank, every: 1}         # equal to Guild Rank
amount: {per: guild_rank, start: 20, every: 10, initial: 1}
#   0 below GR 20; 1 at GR 20; +1 for every further 10 GR (Tree Charm)
amount: {per: rank, every: 5}               # character Rank, not guild rank (Berserk Rage)
```

`per` is `guild_rank` or `rank` (character Rank). Default rounding is down.

### 2.3 When an effect applies

Optional on any effect:

| Field | Meaning | Example |
| --- | --- | --- |
| `from_guild_rank` | only from this guild rank | Aura of Courage "At Guild Rank 15" |
| `from_rank` | only from this character Rank | Amazon "At Rank 5" |
| `condition` | free-text circumstance (shown, not enforced) | "against Undead attacks", "in natural light", "only in Furs or no armour" |
| `class` | only for these classes (and multi-classes containing them) | Wardens Priest/Mage bonuses |

### 2.4 Skill selectors

Which skills a cost reduction, free skill, access or ban applies to. Any combination:

```yaml
skills: {names: [Toughness]}                         # exact skills (chain = every level)
skills: {category: Medical}                          # a race-table category
skills: {group: melee_weapons}                       # a curated group (see 2.6)
skills: {chain: Dagger}                              # one weapon/armour chain
skills: {group: weapons, steps: basic}               # basic steps only (see below)
skills: {names: [Recognise Creature], up_to: Mastery}
skills: {group: armour, include: [Combination, Enhanced Combination]}
skills: {group: weapons, exclude: [Weapon Adept]}
```

- `steps: basic` = Proficiency to Legendary Mastery, Subdue Proficiency, Favoured Weapon,
  Chosen Weapon (the site's "basic weapon skills"). `steps: all` adds Weapon Adepts.
- `up_to` caps the chain ("up to and including the Mastery skill").

### 2.5 Casting selectors

For spells/miracles (level shifts, half-cost castings, access):

```yaml
castings: {lists: [Order]}                           # every casting in a list
castings: {own_primary_school: true}                 # Towers
castings: {chains: [Detect Undead]}                  # chain names, any list
castings: {chains: [Grip, Coma, Freeze, Trip, Sleep, Halt, Weakness]}   # Bounty Hunters
castings: {tag: healing}                             # a curated casting tag (see Q5)
castings: {kind: trap}                               # Create Trap (traps are castings-like)
```

### 2.6 Curated skill groups

A small hand-written table, because the site uses these phrases without defining them.
**The edges need rulings (see Questions).** Proposed:

| Group | Chains |
| --- | --- |
| `melee_weapons` | 1H Weapon, 2H Weapon, Fist, Dagger, Staff (+ Claw for monsters) (user-confirmed) |
| `missile_weapons` | Throwing, Longbow, 1H Crossbow, 2H Crossbow (Throwing is missile: user-confirmed) |
| `weapons` | all of the above |
| `shields` | Small Shield, Large Shield |
| `large_shields` | Large Shield |
| `light_armour` | Furs/Leather, Reinforced Leather |
| `heavy_armour` | Chain, Banded, Plate |
| `armour` | light + heavy armour chains; never Manoeuvre in Armour (user-confirmed) |
| `subdue_weapons` | = `melee_weapons`: all melee attacks can Subdue, missile cannot (user-confirmed) |

## 3. Effect types

### 3.1 Costs and purchases (used by the cost engine)

| Type | Fields | Real examples |
| --- | --- | --- |
| `cost_multiplier` | `factor`, `skills` or `castings`, optional `floor_class` | Guards armour 1/2; Foresters Forager Lore 3/4; Bladesingers Enhance Life 1/2 "cannot take the cost below Warrior cost" (`floor_class: Warrior`) |
| `level_shift` | `castings`, `shift` (e.g. -1), `level_zero: half_cost` | Towers own school "as if one level less. Level 0 spells are at half cost"; Healers healing castings; Brethren traps |
| `order_surcharge` | `lists` or `kind`, `shift` | Justice "Order miracles as if one level lower (this cancels out the effective level increase)" |
| `order_surcharge_reduction` | `every` guild ranks, `kind` (school/sect) | Circle / Druids "Every 15 Guild Ranks ... reduce the level increase ... by 1" (a choice each time) |
| `cost_as_class` | `skills`, `class` | Paladins "Favoured and Chosen Weapon skills at the Warrior cost" |
| `free_skill` | `skills` or `choose: {count, from}`, optional `when` (trigger) | Guards "two Armour Proficiencies of their choice"; Healers Discern Wounds + Bind Wounds; Bounty Hunters free Subdue Proficiency `when` buying Weapon Specialisation |
| `bonus_cp` | `amount` | Defender ranks "Bonus 5 CPs" |
| `temporary_skills` | `count` (Scale), `factor` | Temple of Chaos: learn skills temporarily at half cost, Guild Rank/10 of them |

### 3.2 Access and restrictions

| Type | Fields | Real examples |
| --- | --- | --- |
| `training_access` | `skills` or `castings`, `up_to` (level or step) | Advanced Training "Shield skills to Legendary Mastery", "Spells ... to level 5" |
| `casting_list_access` | `list` | Bladesingers "access to the Spellsword spell list"; Circle opposing Elemental School from GR 50 |
| `extra_castings` | `list`, `extends` | Illuminati extra Light spells (already in the casting data; this links the bonus to it) |
| `forbid_skills` | `skills` or `castings` | Gladiators "never learn any magic, religious or subterfuge skills"; Pathfinders "never use any shield other than a small shield" |
| `requirement` | `text` only (shown, not enforced) | "never refuse a challenge to combat" |

### 3.3 Stats and protection (used by the character sheet)

| Type | Fields | Real examples |
| --- | --- | --- |
| `stat_bonus` | `stat` (life, mana, standing, willpower, toughness, dexterity, strength), `amount`, `condition` | Circle Mana = Guild Rank; Temple of Order Standing = Guild Rank; Wildcat Dexterity GR/20 in Furs; Bear Strength steps |
| `race_stat_change` | `stat`, `start` and/or `threshold` | Barbarian Berserker "Life Point Threshold to 45", "Base Life Points of 33" |
| `armour` | `normal`, `power` (Scale), `condition`, `stacks_with_castings`, `dexterity_penalty: false` | Temple of Order GR/5 rounded up; Humacti GR/10 "only against Undead"; Paladins per 10 GR, not stacking |
| `resistance` | `against`, `amount` | Demon Hunters "Demon Resistance equal to Guild Rank/10 (Rounded up)" |
| `immunity` | `to`, `condition` | Paladins "immune to all fear inducing spells, miracles and effects"; Snake "Immunity to Poison" |

### 3.4 Abilities and castings

| Type | Fields | Real examples |
| --- | --- | --- |
| `innate_casting` | `casting`, `level` (Scale), `uses_per_day` (Scale), `natural: bool`, `target` | Tree Druids "Innate Plant Walk"; "Innate Tree Charm 1 once/day at Guild Rank 20 ... improves by 1 for every 10"; Corporal "Remove Fear(R) on one Defender 1/day" |
| `casting_modifier` | `casting` (selector), `change` (text), optional `level_bonus` (Scale) | Temple of Death "All Fear miracles gain a bonus of Guild Rank/15"; Humacti "+GR/10 Willpower added to Turn/Destroy Undead"; Weather Druid Lightning Dart chaining |
| `ability` | `name`, `uses` (Scale), `pool` (Scale), `text` | Paladins Lay on Hands (pool = Guild Rank); Gladiator Points; Bladesinger Self Healing; Berserk Rage (uses = Rank/5) |
| `treated_as_having` | `skill`, `scope` | Towers "Work with Cabal skill with other members of their Tower" |
| `equipment` | `choose` (items), `quality` | Defender Lieutenant "a Superior weapon, Superior shield or a suit of Superior armour" |
| `title` | `titles`: list of `{title, from_guild_rank / from_rank}` | Druids "Acolyte up to GR 10, Druid above GR 10 and Hierophant above GR 100" |
| `narrative` | `text` | Healers extra salve when foraging; Temple of Freedom libraries |

### 3.5 Choices

When a bonus offers options, the effects sit inside a `choice`:

```yaml
- type: choice
  id: pathfinder_weapon_chain          # saved on the character
  made: on_joining                     # on_joining | each_time | at_guild_rank
  options:
    - label: Dagger
      effects: [{type: cost_multiplier, factor: 1/2, skills: {chain: Dagger, steps: basic}}]
    - label: One Handed Weapon
      effects: [{type: cost_multiplier, factor: 1/2, skills: {chain: 1H Weapon, steps: basic}}]
    - label: Throwing
      effects: [{type: cost_multiplier, factor: 1/2, skills: {chain: Throwing, steps: basic}}]
```

The Planner tries each option and uses the cheapest (agreed earlier). The character
editor asks the player.

## 4. Pilot curation

### 4.1 Guards (`guild_effects/guards.yaml`)

```yaml
guild: Guards
bonuses:
  - text: "Title appropriate to their Guild Rank."
    effects:
      - type: title
        source: group_ranks          # titles come from the Defenders rank list
  - text: "They gain two Armour Proficiencies of their choice."
    effects:
      - type: free_skill
        choose: {count: 2, from: {group: armour, steps: [Proficiency]}}
  - text: "They can learn Armour skills (including Combination/Enhanced Combination) at half cost."
    effects:
      - type: cost_multiplier
        factor: 1/2
        skills: {group: armour, include: [Combination, Enhanced Combination]}
  - text: "They can learn Shield skills at two-thirds cost."
    effects:
      - type: cost_multiplier
        factor: 2/3
        skills: {group: shields}
  - text: "They can learn Toughness skills at three-quarter cost."
    effects:
      - type: cost_multiplier
        factor: 3/4
        skills: {names: [Toughness]}
advanced_training:
  - text: "Melee Weapon skills to Legendary Mastery."
    effects: [{type: training_access, skills: {group: melee_weapons}, up_to: Legendary Mastery}]
  - text: "Melee Weapon Adepts."
    effects: [{type: training_access, skills: {group: melee_weapons, names: [Weapon Adept]}}]
  - text: "Missile Weapon skills to Advanced Mastery (provided by the Archers)."
    effects: [{type: training_access, skills: {group: missile_weapons}, up_to: Advanced Mastery}]
  - text: "Shield skills to Legendary Mastery."
    effects: [{type: training_access, skills: {group: shields}, up_to: Legendary Mastery}]
  - text: "Armour skills to Legendary Mastery."
    effects: [{type: training_access, skills: {group: armour}, up_to: Legendary Mastery}]
  - text: "Armour Adepts."
    effects: [{type: training_access, skills: {names: [Armour Adept]}}]
  - text: "Miracles and Religious Ceremony in the Path of Order/Justice/Life/Freedom/Might/Balance to level 5 (provided by the Wardens)."
    effects:
      - type: training_access
        castings: {lists: [Order, Justice, Life, Freedom, Might, Balance]}
        skills: {names: [Religious Ceremony]}
        up_to: 5
  # ... remaining items follow the same pattern
requirements:
  - text: "defend all subjects of the Kingdom (can be overridden by a higher ranking Defender)."
    effects: [{type: requirement}]
  - text: "never flee battle if it places or leaves a subject of the Kingdom in danger (can be overridden by a higher ranking Defender)."
    effects: [{type: requirement}]
```

### 4.2 Gladiators (`guild_effects/gladiators.yaml`)

```yaml
guild: Gladiators
bonuses:
  - text: "May use the title Gladiator up to Rank 15, Champion above Rank 15."
    effects:
      - type: title
        titles: [{title: Gladiator}, {title: Champion, from_rank: 16}]   # character Rank (Q7)
  - text: "Learn all melee (not thrown or missile) weapon skills at half CP cost, including specialist skills (Subdue, Weapon Adepts, Favoured/Chosen Weapon etc.)."
    effects:
      - type: cost_multiplier
        factor: 1/2
        skills: {group: melee_weapons, steps: all}
  - text: "The Gladiator gains Gladiator Points to use on exceptional physical & mental feats."
    effects:
      - type: ability
        name: Gladiator Points
        pool: {per: guild_rank, every: 3}   # "one Gladiator point for every 3 Guild Ranks"
requirements:
  - text: "never refuse a challenge to combat."
    effects: [{type: requirement}]
  - text: "never learn any magic, religious or subterfuge skills."
    effects:
      - type: forbid_skills
        skills: {category: [Magic, Religious, Subterfuge]}
  # the two "never allow ... enhance their natural fighting abilities" items: requirement
advanced_training:
  - text: "Melee Weapon skills to Legendary Mastery."
    effects: [{type: training_access, skills: {group: melee_weapons}, up_to: Legendary Mastery}]
  # ... as for Guards
```

### 4.3 Defender ranks (`guild_group_effects/defenders.yaml`)

```yaml
group: Defenders
ranks:
  Corporal:
    - text: "Bonus 5 CPs."
      effects: [{type: bonus_cp, amount: 5}]
    - text: "Remove Fear(R) on one Defender – 1/day."     # site text keeps its dash
      effects:
        - type: innate_casting
          casting: Remove Fear (R)
          uses_per_day: 1
          target: one Defender
  Lieutenant:
    - text: "The character gains a Superior weapon, Superior shield or a suit of Superior armour."
      effects:
        - type: equipment
          quality: Superior
          choose: [weapon, shield, suit of armour]
```

## 5. Rulings so far (user)

**Bonuses vs Advanced Training.** A bonus's cheaper cost applies only to the skills it
names. Other skills in the chain can still be bought, at full cost (e.g. Pathfinders and
Wardens get "Proficiency...Advanced Mastery" at half cost; Legendary Mastery is still
available, at full cost, through Advanced Training).

**Read bonuses literally.** Each bonus covers exactly what it says, and no more:

| Bonus | Covers |
| --- | --- |
| Dark Blades "all one handed weapon skills" | the 1H Weapon chain only |
| Bounty Hunters "Weapon skills for weapons capable of performing Subdue attacks" (3/4) | the melee weapon chains; Subdue Proficiency is covered by the next bonus (free with Weapon Specialisation) |
| Artisans Weaponsmith "Melee Weapon Skills & Shield Skills" (3/4) | the chains; not Weapon Adepts, not Favoured/Chosen Weapon |
| Artisans Bowyer "Missile Weapon Skills" (3/4) | the chains; not Favoured/Chosen Weapon |
| Archers "Longbow, 1H Crossbow or 2H Crossbow skills ... including Weapon Adepts" (1/2) | the chosen chain and its Adepts; not Favoured/Chosen Weapon |
| Guards "Armour skills (including Combination/Enhanced Combination)" (1/2) | armour chains + Combination + Enhanced Combination; not Armour Adepts |
| Foresters "Fur/Leather Armour skills" (2/3) | the Furs and Leather chains only |
| Artisans Armoursmith / Leather-worker armour skills (3/4) | the named chains only |

**Advanced Training wording.** "Melee Weapon skills to Legendary Mastery" covers the chains
plus Subdue and Favoured/Chosen Weapon; Weapon Adepts need their own item ("Melee Weapon
Adepts"). Likewise "Armour skills" covers the chains plus Combination; Armour Adepts need
their own item.

**Furs/Leather is one skill for buying purposes.** Furs (base armour 1) and Leather (base
armour 2) are different armours in play, but they cost the same, so the app keeps the race
tables' single "Furs/Leather" chain. A free proficiency "from: Fur, Leather and Reinforced
Leather" is therefore a choice of Furs/Leather or Reinforced Leather.

**Two layers of armour.** A character can wear two stacking layers. To wear two layers of the
same armour (e.g. two layers of Leather) they must buy that armour skill twice, at full cost
each time. So an armour skill can be bought up to twice.

**Literal readings may change.** Where a bonus doesn't mention Subdue or Favoured/Chosen Weapon
(Bounty Hunters' Favoured/Chosen, Artisans Weaponsmith's Subdue), they're not included. The user
expects some interpretations to be corrected later, so keep each one easy to find and change.

**Casting kinds.** No general tag list is needed. Healers, Wardens and Bounty Hunters name their
castings on the page; Temple of Order's "spells which repair or mend" is the Earth Mend chain
(Mend (T), Mend (R), Gather and Mend, Mass Mend), named in its overlay entry. The Temple of
Chaos / Anarchy "damage directly" bonuses are proscribed (monster) guilds and wait for the
monster work.

## 6. Questions for the user

1. ~~Melee vs thrown vs missile~~: answered (Throwing is missile; Fist, Dagger, Staff melee).
2. ~~What "weapon skills" include~~: answered per bonus, see section 5.
3. ~~Armour skills~~: answered per bonus, see section 5 (never Manoeuvre in Armour).
4. ~~Subdue weapons~~: answered (all melee; no missile).
5. ~~Casting tags~~: answered, see section 5.
6. **"Cannot take the cost below Warrior/Mage/Scout cost."** Is that the cost for the same
   race (Bladesingers are Elves, so the Elf Warrior cost)?
7. **Rank vs Guild Rank in titles.** Gladiators: "up to Rank 15, Champion above Rank 15"
   says *Rank*, not *Guild Rank*. Is that character Rank, as written, or a site slip?
8. **Requirements as data.** Should `forbid_skills` from requirements (e.g. Gladiators' "never
   learn magic, religious or subterfuge skills") be enforced as *warnings* on a character,
   like `[RESTRICTED]` skills? And `requirement` items just shown?
9. **Granularity of `ability`.** Bespoke abilities (Lay on Hands, Gladiator Points, Berserk
   Rage, Bestow Life, Fetch / Spirit Guide) would get their numbers (pool, uses per day) as
   data and the rest as text. Is that enough, or do any need full modelling now?
