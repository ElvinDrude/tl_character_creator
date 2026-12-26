# Guild effects: draft vocabulary

> **Status: agreed and implemented** in `src/tl_character_creator/rules/effects.py`
> (vocabulary), `selectors.py` (resolving selectors) and `curation.py` (overlay and
> checks). Curated files live in `src/tl_character_creator/data/curated/`. Run
> `python -m tl_character_creator.rules` for the stale / invalid / uncurated report.
>
> Field names differ slightly from the first draft, to avoid Python keywords: `classes`
> (not `class`) restricts an effect to classes; `as_class` names the class whose cost is
> used; `choose: {count, skills}` (not `from`); `casting_list` (not `list`). Training
> access caps skill chains with the selector's `up_to`, and casting levels with the
> effect's `up_to`.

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

One hand-written file per guild in `src/tl_character_creator/data/curated/guilds/`,
separate from the generated `guilds/` files so re-extraction never overwrites curation.
Class sections that share most of their text (the Amazon and Barbarian classes) may instead
share one file holding a list of curations, with the shared items written once as YAML
anchors and aliases. A choice repeated that way keeps its id; the check only rejects one id
given two different definitions. Group ranks go in `data/curated/guild_groups/`, skill groups in
`data/curated/skill_groups.yaml`.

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
- Subtypes, options and ranks get the same treatment (`subtypes: {Tree: {bonuses: [...],
  options: {Bear: [...]}}}`, and `data/curated/guild_groups/defenders.yaml` for ranks).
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
amount: {per: guild_rank, start: 5, every: 10, maximum: 10}   # capped (Paladin dedication)
amount: {per: rank, every: 20, step: 2, maximum: 10}          # +2 per 20 Ranks (Amazon abilities)
```

`per` is `guild_rank` or `rank` (character Rank). Default rounding is down; `step` (default
1) is how much each `every` adds.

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
castings: {lists: [Order], chains: [Mend]}           # chains WITHIN lists (both given)
castings: {chains: [Mend], casting_kind: spell}      # spells only (Temple of Order)
```

Traps are bought with the Create Trap skill, so trap effects use
`skills: {names: [Create Trap]}` with the trap level as `up_to` / `shift`.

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
| `training_access` | `skills` or `castings`, `up_to` (level or step), `adjacent_paths` | Advanced Training "Shield skills to Legendary Mastery", "Spells ... to level 5". `adjacent_paths: true`: the skills may also be learnt for the Paths beside the character's own on the Religion page's grid, at order surcharge +1 (Artificers' Consecrate Item; user ruling) |
| `training_from_guild` | `guild` | Archers "Advanced Training from one other Branch of the Defenders" (inside a choice) |
| `casting_list_access` | `list` | Bladesingers "access to the Spellsword spell list"; Circle opposing Elemental School from GR 50 |
| `extra_castings` | `list`, `extends` | Illuminati extra Light spells (already in the casting data; this links the bonus to it) |
| `forbid_skills` | `skills` or `castings` | Gladiators "never learn any magic, religious or subterfuge skills"; Pathfinders "never use any shield other than a small shield" |
| `forbid_equipment` | `heavy_armour`, `metal_armour`, `metal_weapons`, `small_shields_only`, `standard_quality_only`, optional `rule` (the name the sheet gives it) | Checked against the inventory: a problem on the sheet, or a note for Reinforced Leather that may be studded. Pathfinders "never wear heavy armour"; Foresters "not wear metal armour (this includes studded leather)"; Druids "not use/manufacturer any metal weapon"; the Paladins' Vow of Poverty (R60, R225-R227) |
| `forbid_boons` | `boons` (Kingdom Favour boon kinds), `rule` | A warning on spending Favour on one: the Vow of Poverty "may not choose the 'Gift of Wealth' Kingdom Favour option" (R227) |
| `restricted` | `skills` or `castings`, `above` (level) | OutKingdom classes: what the race "does not have access to" ("Weapon skills above Mastery", "Nature Miracles above level 4"). Like the race tables' `[RESTRICTED]`: the class's `training_access` lifts it |
| `require_path` | `paths` | "be a follower of the Path of Justice": a hard block, but a character with no Path may join, as the Guilds page says (R210) |
| `require_race` | `races` | Bladesingers "be an Elf" |
| `school_balance` | `measure` (spell_levels / ritual_levels), `rule` (primary_at_least / none_above), `ratio` | Towers: primary school at least 3x the others; Circle: no school above 2x the others |
| `requirement` | `text` only (shown, not enforced) | "never refuse a challenge to combat" |

### 3.3 Stats and protection (used by the character sheet)

| Type | Fields | Real examples |
| --- | --- | --- |
| `stat_bonus` | `stat` (life, mana, standing, willpower, toughness, dexterity, strength), `amount`, `condition` | Circle Mana = Guild Rank; Temple of Order Standing = Guild Rank; Wildcat Dexterity GR/20 in Furs; Bear Strength steps |
| `race_stat_change` | `stat`, `start` and/or `threshold` | Barbarian Berserker "Life Point Threshold to 45", "Base Life Points of 33" |
| `armour` | `normal`, `power` (Scale), `condition`, `stacks_with_castings`, `dexterity_penalty: false`, `castings` (selector: the castings it's an innate version of, added to one when cast), `trade` (`gives`: normal or power, `ratio`: given as the other kind) | Temple of Order GR/5 rounded up; Humacti GR/10 "only against Undead"; Paladins per 10 GR, not stacking; Tree Druid innate Bark Skin (`castings`, `trade: {gives: normal, ratio: 2}`: R234) |
| `resistance` | `against`, `amount` | Demon Hunters "Demon Resistance equal to Guild Rank/10 (Rounded up)" |
| `immunity` | `to`, `condition` | Paladins "immune to all fear inducing spells, miracles and effects"; Snake "Immunity to Poison" |

### 3.4 Abilities and castings

| Type | Fields | Real examples |
| --- | --- | --- |
| `innate_casting` | `casting`, `level` (Scale), `uses_per_day` (Scale), `natural: bool`, `target` | Tree Druids "Innate Plant Walk"; "Innate Tree Charm 1 once/day at Guild Rank 20 ... improves by 1 for every 10"; Corporal "Remove Fear(R) on one Defender 1/day" |
| `casting_modifier` | `casting` (selector), `change` (text), optional `level_bonus` (Scale), optional `option` (another way to cast it on a weapon: a casting effects option), optional `trade` (`gives`, `ratio`: its protection may be given as the other kind) | Temple of Death "All Fear miracles gain a bonus of Guild Rank/15"; Humacti "+GR/10 Willpower added to Turn/Destroy Undead"; Weather Druid Lightning Dart chaining; Bladesinger Mystic Blade as Normal damage (`option`); Bladesinger Mystic Armour Power to Normal 1:1 and Tree Druid Barkskin bonus Normal to Power 2:1 (`trade`) |
| `ability` | `name`, `level` (Scale), `uses_per_day` (Scale), `pool` (Scale), `text` | Paladins Lay on Hands (pool = Guild Rank); Gladiator Points; Bladesinger Self Healing; Berserk Rage (uses = Rank/5) |
| `point_boost` | `ability` (whose pool pays), `boost` (normal_damage, power_damage, strength, power_armour, toughness), `cost`, `overuse`, `call` (Power damage only), `duration` | Gladiator Points: Normal Damage, Power Damage, Boost Strength, Temporary Power Armour, Boost Toughness |
| `daily_power_armour` | `ability`, `stats` (the physical stats setting the thresholds), `beyond` (points per point past them) | Gladiator Points' Daily Power Armour, in an `any_time` choice whose `level` value is the amount (R232) |
| `own_power_armour_only` | `ability` | Gladiators: their only Power armour is Gladiator Points' (R233) |
| `stat_while` | `ability`, `stat` (strength, toughness, dexterity), `levels`, `duration`, `supersedes` (abilities it improves on), `minimum` (the stat is at least `levels`, not raised by them) | Berserk Rage +1 Strength category, Greater Berserk Rage +2 and +2 Toughness; Noble / Heroic / Supreme Sacrifice's Dexterity and Toughness (Heroic supersedes Noble) and Strength (`minimum`: Noble's Double Strength); Self Preservation's |
| `dedicated_weapon` | `ability` (the ability whose level it takes), `casting_list`, `casting` (a curated casting effects title), `plus`, `qualities` (list of `{from_level, quality}`) | Paladin dedicated weapon: Strengthen <n>, or Bless <n+1>; Superior, Master at level 5, Legendary at 10 |
| `treated_as_having` | `skill`, `scope` | Towers "Work with Cabal skill with other members of their Tower" |
| `equipment` | `choose` (items), `quality` | Defender Lieutenant "a Superior weapon, Superior shield or a suit of Superior armour" |
| `title` | `titles`: list of `{title, from_guild_rank / from_rank}` | Druids "Acolyte up to GR 10, Druid above GR 10 and Hierophant above GR 100" |
| `narrative` | `text` | Healers extra salve when foraging; Temple of Freedom libraries |

### 3.5 Choices

When a bonus offers options, the effects sit inside a `choice`:

```yaml
- type: choice
  id: pathfinder_weapon_chain          # saved on the character
  made: on_joining                     # on_joining | each_time | at_guild_rank | any_time (the latest pick replaces the earlier)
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

A choice that several bonuses depend on (e.g. a Defender officer's Inspire or Self
Preservation, which improves rank by rank) is **declared once** in the file's `choices`
list, and each dependent effect says `requires_choice: {id, option}`:

```yaml
choices:
  - id: defender_officer_style
    made: on_gaining              # at the first officer rank
    options: [{label: Inspire}, {label: Self Preservation}]
ranks:
  Captain:
    - text: "Inspire – Willpower 1 – 2/day"
      effects:
        - type: ability
          name: "Inspire: Willpower 1"
          uses_per_day: 2
          requires_choice: {id: defender_officer_style, option: Inspire}
```

The curation check reports a `requires_choice` naming an undeclared choice or option.

A choice can be made several times with `count:` (an amount or scale), e.g. the Temple of
Freedom's "one skill ... at half the normal cost ... for every 10 Guild Ranks" is
`count: {per: guild_rank, every: 10}`.

**Conditions on cost effects need the player to confirm.** A `condition` is free text the
engine can't check ("Knockback only", "the chosen skill only"), so an effect with a condition
that would change a cost is offered to the player rather than applied automatically.

A choice option can be limited to classes with `classes:` (e.g. the Wardens' Priest options
are open to Priests, Scouts and Warriors; their Mage options to Mages, Scouts and Warriors).

**Choices whose picks name a value** (M4b step 2). `value:` says each pick also names
something the options can't list; the character records it with the pick
(`MakeChoice.value`). A choice may have only a value and no options.

| Field | Meaning | Example |
| --- | --- | --- |
| `value` | `text` (free text), `chain` (a list and chain), `skill` (a skill, a ritual / Enchant Item level, a spell chain, or a level of a list's spells), `level` (a number alone) | Artificer item type; Towers chain; Temple of Freedom pick; Gladiator Daily Power Armour |
| `effects` | effects of each pick, whatever its option, shown with its value | Towers' +1 for the chosen chain; an Amazon immunity |
| `level` | each pick names a level, at most this (an `Amount`) when it's made | Amazon abilities: `{per: rank, every: 20, step: 2, maximum: 10}` |
| `count_from` | the count is one per `every` levels of these skills (all lists) | Artificers: `{skills: [Enchant Item, Consecrate Item], every: 5}` |
| `chain_known_to` | a picked chain must be known to this level (the chain itself, R126) | Towers: 4, then 8 |
| `primary_school` | a picked chain must be of the primary school | Towers |
| `same_as` | must name the same value as another choice | Towers' mastered chain |
| `from_guild_rank` / `from_rank` | on a choice: the pick can't be made earlier | Paladin vows (5, 10) |

A cost effect inside an option can say `only_chosen: true`: it applies only to what the
pick's value names (Temple of Freedom: "one skill ... at half the normal cost"; a chain is
the chain itself, not its mass versions, R127). Each pick unfolds on its own, so two picks
of one option give the option's effects twice (Illuminati: two Shadow Web reductions).

## 4. Pilot curation

### 4.1 Guards (`data/curated/guilds/guards.yaml`, abridged; see the file)

```yaml
guild: Guards
bonuses:
  - text: "Title appropriate to their Guild Rank."
    effects:
      - type: title
        from_group_ranks: true       # titles come from the Defenders rank list
  - text: "They gain two Armour Proficiencies of their choice."
    effects:
      - type: free_skill
        choose: {count: 2, skills: {group: armour, steps: [Proficiency]}}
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
    effects: [{type: training_access, skills: {group: melee_weapons, steps: basic}}]
  - text: "Melee Weapon Adepts."
    effects: [{type: training_access, skills: {group: melee_weapons, names: [Weapon Adept]}}]
  - text: "Missile Weapon skills to Advanced Mastery (provided by the Archers)."
    effects: [{type: training_access, skills: {group: missile_weapons, steps: basic, up_to: Advanced Mastery}}]
  - text: "Shield skills to Legendary Mastery."
    effects: [{type: training_access, skills: {group: shields}}]
  - text: "Armour skills to Legendary Mastery."
    effects: [{type: training_access, skills: {group: armour, include: [Combination, Enhanced Combination]}}]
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

### 4.2 Gladiators (`data/curated/guilds/gladiators.yaml`, abridged)

```yaml
guild: Gladiators
bonuses:
  - text: "May use the title Gladiator up to Rank 15, Champion above Rank 15."
    effects:
      - type: title
        titles: [{title: Gladiator}, {title: Champion, from_guild_rank: 16}]   # Guild Rank (Q7)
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
    effects: [{type: training_access, skills: {group: melee_weapons, steps: basic}}]
  # ... as for Guards
```

### 4.3 Defender ranks (`data/curated/guild_groups/defenders.yaml`, abridged)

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
tracks:                       # promotion rules per track (site's track name)
  Commissioned Officer (CO) Ranks:
    request: true             # promotion must be requested from the Character Ref
    purchasable: true         # can be bought with Groats; then all later ones must be
    style_choice: defender_officer_style   # a change restarts at the first title
```

The curation check reports a track that doesn't exist (stale) and a `style_choice` that
isn't declared in `choices` (invalid). How the character model applies them: `ranks.py`.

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

**OutKingdom classes are curated like guilds.** OutKingdom characters can't join guilds, so
each class section is their guild (user ruling). What the race "does not have access to" is a
`restricted` effect (needs Advanced Training, unlike `forbid_skills`, which is a "never learn"
warning); what the class "has access to" is its Advanced Training.

**Gladiator ban covers whole blocks.** "never learn any magic, religious or subterfuge skills"
means the entire Magic, Religious and Subterfuge blocks of the skill tables (user ruling).

**Armour skills can be owned in any number.** The same armour skill can be chosen or bought
twice (two layers of the same armour), and a character may own more than two armour skills,
because different body locations can wear different layers (e.g. plate and chain on the chest,
leather and chain on the legs: plate, chain and leather skills).

**Gladiator Points** come from the page's separate "Gladiator Points" section: one point per 3
Guild Ranks (user-confirmed).

**Literal readings may change.** Where a bonus doesn't mention Subdue or Favoured/Chosen Weapon
(Bounty Hunters' Favoured/Chosen, Artisans Weaponsmith's Subdue), they're not included. The user
expects some interpretations to be corrected later, so keep each one easy to find and change.

**Casting kinds.** No general tag list is needed. Healers, Wardens and Bounty Hunters name their
castings on the page; Temple of Order's "spells which repair or mend" is the Earth Mend chain
(Mend (T), Mend (R), Gather and Mend, Mass Mend), named in its overlay entry. The Temple of
Chaos / Anarchy "spells that destroy or cause damage directly" aren't listed on the site:
they're curated as the schools' spells with a `condition`, so the player confirms each
purchase (user decision).

**"Masteries" are Adepts.** Older pages say "Miracle Masteries" / "Armour Masteries"; the skill
tables call them Miracle Adept / Armour Adept (the Changelog's "Added Armour Masteries").

**Monster-only races wait for the monster work.** Shadow Masters' "be a Drow" is a shown
`requirement` until races like Drow, Demons, Golems and Fae exist (user decision).

## 6. Questions for the user

1. ~~Melee vs thrown vs missile~~: answered (Throwing is missile; Fist, Dagger, Staff melee).
2. ~~What "weapon skills" include~~: answered per bonus, see section 5.
3. ~~Armour skills~~: answered per bonus, see section 5 (never Manoeuvre in Armour).
4. ~~Subdue weapons~~: answered (all melee; no missile).
5. ~~Casting tags~~: answered, see section 5.
6. ~~Cost floor~~: answered. "Cannot take the cost below Warrior cost" means the Warrior cost
   for the character's own race (Bladesingers are Elves: the Elf Warrior cost). `floor_class`
   always uses the character's race.
7. ~~Rank vs Guild Rank~~: answered. The Gladiator titles mean **Guild Rank** (the site's
   "Rank" is a slip): Champion from Guild Rank 16.
8. ~~Requirements as data~~: answered. `forbid_skills` gives a **warning** on the character (like
   `[RESTRICTED]` skills); `requirement` items are shown, not enforced.
9. ~~Granularity of `ability`~~: answered. Bespoke abilities store their numbers (pool, uses per
   day) as data and the rest as text.
