# TonyLARP Character Creator: plan history (to the first release)

> **Archive.** This is the plan as it stood on 2026-12-30, just before the first
> release: the progress log, the milestone steps (M1-M8), the review rounds and the
> design inputs, kept as written. It is not kept up to date: some status notes in it are
> stale (e.g. "written, awaiting review" for work since committed) and some designs were
> later replaced. The current plan, open questions and decisions are in `docs/PLAN.md`;
> the rulings in `docs/RULINGS.md`. Where this file disagrees with them, they win.
>
> References elsewhere to a section of `docs/PLAN.md` by milestone or step (e.g. "M5b",
> "M7 step 7", "Kingdom Favour") mean the section of that name here.

## Goal

A character (and later monster) creator for the TonyLARP rules used by BathLARP. It
calculates CP costs for skills from Race, Class (or multi-class), and Guild, and checks
restrictions. The rules change over time, so they must be easy to re-fetch and re-check.

## Architecture layers

Each layer depends only on the layers above it. Nothing below the GUI imports Qt.

1. **Rules data**: races, classes, skills/spells/miracles/traps with cost formulas,
   prerequisites, restrictions, guilds. Generated from the `rules/` snapshot plus hand-curated
   YAML for irregular rules. Versioned (`schema_version`, `rules_snapshot`).
2. **Cost engine** (pure functions): the price of one item for a given race / class(es) /
   guild / current state (e.g. thresholds bought so far).
3. **Character model with history** (user requirement 1a): a character is a *timeline of events*
   (created, bought X, joined/left guild, changed class, spent MP, adjustment …).
   Each event is applied in order, so a purchase is priced by whatever guild/class held
   at that point ("at rank X joined this guild; at rank Y joined that one").
   This also fits the guild bonus tags: `[KEEP]`, `[KEEP BOUGHT]`, `[LOSE]`.
4. **Persistence** (user requirement 2b): YAML save files validated by Pydantic models, with a
   schema version from day one.
5. **GUI** (requirements 2, 2a): character editor (skill browser, stats / character sheet) and the
   **Planner**, which prices a wish list across races, classes and guilds.

## Stages so far

1. **Rules snapshot** (done): `rules/` holds HTML + Markdown of all 122 System-menu
   pages, a manifest, and "(New)" precedence. See `rules/README.md`.
2. **Rules-refresh Skill** (done): `/update-rules` (`.claude/skills/update-rules/SKILL.md`)
   re-downloads, reports changes against the last commit, regenerates
   `PREREQUISITE_GAPS.md` and the bundled data set, runs the tests, and asks before committing.
3. **Old app examined** (done): see "Old app review" below.
4. Then the milestones in **Implementation plan** below (M1 onwards).

## Rules understanding

Confirmed by the user unless marked otherwise.

**Character basics** (`35-characters`; read from the page, not yet checked with the user)
- Start with 20 CP. New players get 80 MP; MP can raise a new character to 100 CP.
- MP→CP conversion worsens with rank (1:1 up to Rank 10, 2:1 up to 20, …). At most
  30 CP gained from MP between games (not enforced: see Decisions, "No game tracking").
- Rank = floor(total CP ÷ 10). Unspent CP still count. Guild bonus CP do not.

**Races**: Human, Elf, Half-Elf, Half-Orc, Half-Ogre (Kingdom), plus Amazon and Barbarian
(OutKingdom). Each has a starting Death Threshold, and starting Life / Mana / Standing each
with a *threshold*.
- Enhance Life / Enhance Mana / Improve Standing: the cost per point goes up by +1 for
  each full threshold block bought. Guild-granted points don't count. Any guild
  reduction is applied *before* adding the threshold increment.
- **OutKingdom**: Amazons and Barbarians have their own classes (Amazon Battlestrider /
  Wildshaper / Outrider; Barbarian Berserker / Witch Doctor / Shaman), their own cost tables,
  and cannot multi-class.

**Classes**: Warrior, Priest, Scout, Mage. "Mage (Fire)" (Characters page) means a Mage whose
**primary school** is Fire (a Pyromancer; see Magic page "Types of Mage"). A multi-class must
combine two *different* base classes: Mage (Fire) + Mage (Earth) is not allowed. Priests work the
same way: a Priest has a single **primary Path**, so Priest + Priest is not allowed either.
- Multi-class cost = floor(mean of the two class costs), minimum 1. For "n × level"
  skills, average per level. Any guild reduction comes after the averaging.

**Skill costs** (race pages 532-538, one column per class). Formula forms found (all parsed by
`rules/formulas.py`):
- flat number; `free`; `-` (class cannot learn it)
- `n x level` (Dexterity, Toughness, Willpower, Adepts, …)
- `n x (l + 1)` (Learn Spell / Miracle, Create Trap; l = level)
- `n + l` (Create Talisman, Transcend Armour, Enchant Item, Magic Ritual, …)
- `p x (n + l)` (Consecrate Item, Religious Ceremony; p = number of principles)
- references: "As Weapon Specialisation", "As Weapon Expertise", "As Advanced Weapon Mastery"
- `Variable` (Multicast = total of the relevant Learn Spell CPs; Combined Prayer, Multitrap)
- Weapon/armour chains: Proficiency → Specialisation → Expertise → Mastery →
  Advanced Mastery → Legendary Mastery
- Rows are marked `[RESTRICTED]` (Guild must teach) or `[REQUEST]` (Character Ref approval),
  for the whole skill or from level N.

**Guilds** (`77-guilds` + per-guild pages; read from the pages, details still to be confirmed)
- Normally one guild. Cost reductions (½, ⅔, ¾ …) round down, minimum 1.
- "Advanced Training" lists which restricted skills/levels the guild gives access to.
- Bonuses are tagged `[KEEP]`, `[KEEP BOUGHT]` or `[LOSE]` (what survives leaving the guild).
- Some give free skills (e.g. Guards: two Armour Proficiencies) or bonus CP by guild rank.
- Some reductions involve a choice (e.g. Pathfinders: one weapon chain at half cost;
  Wardens: healing *or* defensive miracles).

## Example characters (`tests/example_characters/example_characters.xlsx`)

The user's personal workbook (deleted after its data was extracted in M3b; this section is
kept as a record):
20 tabs, mostly one character each. Older tabs may use outdated costs, but the mechanisms are
correct. It shows how players build characters today: a long list of skills, a sum, and a check
against total CP.

**Layouts**
- *Formula template* (Elvin, Kelvor, Gaheris, Matthias ×3, Percy, Terciel, Bastian): race / class /
  guild header, CP, Rank, an MP-spending table by rank band, Death Threshold / Life / Mana /
  Standing (with race thresholds noted), then blocks for innate attributes, improvements,
  talismans, weapons, armour, other skills, and spells/miracles with a school/path order.
  Costs are formulas.
- *Basic list* (Bryce ×3, Bryntag, Adamas Prints): "does not calculate anything automatically
  except how much CP you have left". It's a flat Skill | Cost list, with the reminder *"if you buy a
  higher level spell remember to include its lower levels too"* (the prerequisite chain, done by hand).
- *Monsters* (Zephyrus the Air Demon, DemonMatthias, UndeadMatthias): point-buy lists with
  monster-only skills (Immune to Normal, Power Armour n, DR10, Regeneration, Natural/Innate
  castings). Rank = total spent.
- *Other*: "Game record" (games, CP/MP earned, pay; the user's own tracking), "Sheet5" (line-by-line
  comparison of two versions of the Demon skill cost table), "Bryntag maths" (armour / Dex penalty /
  protection calculator).

**Mechanics confirmed by the formulas** (all match the rules pages)
- `n x level` skills are summed over levels: Elf Mage Dexterity `8 x level` → `4·G·(G+1)` for level G.
  `n + l` skills likewise (Talisman `2 + l` → `½L(L+1) + 2L`).
- Spell cost = race/class base × (level + **school-order modifier** + 1). Primary +0, secondary +1,
  tertiary +2, … (Magic page). The elemental group makes both adjacent schools secondary
  automatically. Miracles have the same column for **Path order**.
  - **Miracles** (Religion page, user-confirmed): a non-Principle Path (Justice, Freedom,
    Balance, Might) draws on its two adjacent Principles, which act like automatic secondary Paths:
    each miracle from them is learnt at level + 1. E.g. Might = Order + Death, so Gaheris's Heal
    Wounds (Order) has +1. The Path's own miracles are at base level. The **Path of Nature** uses
    a Sect order (primary +0, secondary +1, …), exactly like schools.
  - **Principle alternation rule:** a non-Principle Path priest who has learnt a miracle from one
    Principle can't learn another from it until they've learnt one from every other Principle of
    the Path. Purchase **order** matters, so the timeline must check it. Decisions: it applies to
    **any class** buying miracles, not just priests. On a character it's a **warning**, not a block.
    In the **Planner** it's allowed, with a warning at the end that the miracle choices across
    Principles are unbalanced.
- **Spell Weave** is a General-school spell (Spell Weave 0-10). **"Self to Touch"** is a *Magic
  Adept* ability (level 2, Skills page): bought per spell chain, at the race/class Magic Adept
  `n x level` cost. Each purchase gives one use per hour, and it can be bought repeatedly.
- **Off-rules adjustments** (user-confirmed): one-off rewards like "+7 Destiny" (from a particular
  game), "Half cost double str from Baron's", playtest cost changes. The app needs a general
  *adjustment* mechanism: bonus CP to the budget, or a manual cost override on a purchase,
  each with a note.
- Guild "one level lower" bonuses (Wardens) appear as modifier −1; level 0 at half cost.
- Multi-class averaging (Gaheris, Human Warrior/Scout): the sheet averages the per-level
  rate (Dexterity `7 x level`, Willpower `10 x level`, Toughness `12 x level`). The Characters
  page averages each level's cost instead (Kagan's 10, 21, 31, 42); the app follows the page
  (see M3b).
- Guild discounts: Pathfinders' half-cost Dagger chain (1, 2, 4, 8) and a free Leather Proficiency.
- Bonus CP added to the budget: Defenders NCO ranks (5 Corporal, 10 Sergeant, 15 Lead Sergeant).
- Hand-entered overrides exist (a cost typed over the formula; notes like "Changed cost for
  summer 2018 playtest", "Half cost double str from Baron's").

**Things players track beyond CP:** money, armour per location, Dex penalty / Manoeuvre, wish lists
("Definite Wants", planned purchases with subtotals), Hero Abilities, notes on spell choices.

## Old app review (`BathLARP-Character-Creator`, C# WinForms, 2019-2022)

An early prototype, about 3,000 lines (window title "Monster Generator"). Costs are years out of
date and correctness isn't guaranteed, so it's a source of *ideas*, not of truth.

**What it does**
- JSON data files: `Skills.json` (categories → skills with a *purchase type*), `Spells.json` /
  `Miracles.json` (school/path → spell chains → levels), `Races.json` (Human only: Death Threshold,
  Life/Mana/Standing base + threshold).
- Purchase types: `Levels` (Prof…Legendary), `Threshold` (Enhance Life/Mana), `Once` (Ambidexterity),
  `CostPlusLevel` (Talisman), `CostTimesLevel` (Willpower), `CostTimesLevelPlusOne` (spells).
- **Cumulative pricing**: choosing a level sums all lower levels in the chain (weapon Mastery =
  Prof + Spec + Exp + Mastery; Fire Dart 6 = Fire Dart 2 + 4 + 6). This is the implicit
  prerequisite chain. Per-level skills use the triangular sum; thresholds step the cost up by +1 per block.
- GUI: a group box per category with add-a-row controls, a live CP total ("Rank"), and a text
  "character sheet" with derived stats: weapon damage (base by weapon type + 2 per skill level
  above Prof + Strength, capped at base damage, doubled for two-handed), shield break (13, +3 per
  level), total armour, Life = race base + bought.

**What it lacks:** class or race dimension in costs (one cost column), guilds, multi-class, school
or path order, restrictions, prerequisites beyond the chain, save/load. Data is loaded from a
hard-coded absolute path.

**Bugs not to repeat:** cost logic lives inside GUI controls (`FindForm()` casts); "Enhance
Standing" vs "Improve Standing" name mismatch (would throw); spell-level lists accumulate on
reselect; re-picking a spell level re-`Add`s the same dictionary key (throws).

**Already out of date:** weapon base damage is now per specific weapon (The System (New) weapon
table: Dagger 2, Club 3, Sword 4 …), not per weapon type. Shields break on more than 12 damage.

**Carry forward:** data-driven files, the purchase-type taxonomy (expanded), cumulative chain
pricing, live totals, and a character sheet with derived stats.

## Implementation plan

Each milestone ends with passing tests (pytest, ruff, strict pyright). The code is then left
uncommitted for the user to review. Ask the user before settling any rule interpretation.

**Progress**
- M1/M2 first slice done (reviewed and committed): races + race skill-cost tables.
  - `rules/formulas.py`: cost formula types parsed from table text (`9`, `free`, `n x level`,
    `n + l`, `n x (l + k)`, `p x (n + l)`, `As <skill>`, `Variable`, `-`), each with `step_cost()`.
    The form is a `FormulaKind` enum.
  - `rules/models.py`: `Race`, `StatBlock`, `SkillCost`, `Restriction` (`RestrictionKind`; whole skill
    or from level N), `DataSet` (`schema_version` + `rules_snapshot`). `rules/loading.py`: YAML
    load/save.
  - `extract/race_tables.py`: builds the data set from the snapshot
    (`python -m tl_character_creator.extract`) → `src/tl_character_creator/data/` (7 races ×
    196 skill rows). A test fails if the bundled data is stale relative to `rules/`.
  - Findings: Barbarian starting stats equal Human's (as on the site). The Amazon page marks the
    whole Learn Spell row `[REQUEST]`, so every Amazon spell needs Ref approval (user: intended).
    OutKingdom "Read/Write Runes" / "Read/Write Temple Runes" are the same skills as
    "Read/Write School Runes" / "Read/Write Path Runes" (user-confirmed). They're stored under the
    Kingdom name with a `site_name`. The site's "Beserker" is corrected to **Berserker** on
    extraction (user decision).

- M1/M2 second slice (committed `b1877bc`): casting lists.
  - `rules/castings.py`: `CastingList` (kind spell/miracle; list kind school/path/sect/guild;
    availability player/guild-only/not-for-PCs; guild; `extends`), `CastingLine` (a prerequisite
    chain), `CastingEntry` (name, level, restrictions, description title), `CastingDescription`
    (header fields), `RankToLearn`. `DataSet` moved to `rules/dataset.py` and now also holds the
    casting lists, `nature_sects`, and the general rank-to-learn table.
  - `extract/casting_tables.py`: 29 lists, 2001 entries. Low/High rows linked by chain name
    (variant breaks ties). Struck entries dropped. Descriptions found by link, else by name.
    Shared helpers moved to `extract/pages.py`; `extract/dataset.py` assembles the data set.
  - Findings: the per-list "Rank to learn" rows are copies of one general table on Castings (New)
    (levels 0-4 Rank 2, 5→15, 6→20, 7→30, 8→40, 9→55, 10→70; rituals continue to level 15 at
    Rank 160). It's stored once, and the extractor fails if a list disagrees. That page also
    confirms the row-chain rule ("to learn Combust 4 … must first learn Ignite and Combust 2").
    Site quirks handled: Mass Clear Sight links to a misspelt id; some headings have no id.

- M1/M2 third slice (committed `716b74f`): guild text.
  - `rules/guilds.py`: `Guild` (kind guild / OutKingdom class section; availability; group;
    guildmaster, joining, leaving, requirements, restrictions, tax, advanced training, bonuses,
    subtypes), `GuildBonus` (tag, text, kept-while restrictions, nested items, details),
    `GuildSubtype` + `GuildOption` (Druid Sects; Animal/Season choices), `GuildGroup` +
    `GuildRank` (Defenders NCO/officer titles), `TextItem` (nested bullets), `BonusTag`.
  - `extract/guild_pages.py`: 35 guilds and 5 groups from 23 pages (Temples and Defenders pages
    hold several guilds; proscribed guilds flagged not-for-PCs). In tagged bonus lists, an untagged
    bullet after a bonus is a nested point of it (Artisan trades, Paladin aura notes).
- M1/M2 fourth slice (committed `0521033`): guild effects overlay, agreed in
  `docs/GUILD_EFFECTS_DRAFT.md`.
  - `rules/effects.py`: the vocabulary (26 effect types, `EffectType` enum), `Factor` (fractions),
    `Scale` (values growing with guild rank / Rank), `SkillSelector`, `CastingSelector`, `Choice`.
  - `rules/selectors.py`: resolve selectors to race-table skills / casting entries, with the
    curated `SkillGroups`. `rules/names.py`: `chain_name()` (moved out of the extractor) and
    mastery steps.
  - `rules/curation.py`: overlay models, loader, and `check_curation()` (stale / uncurated /
    invalid). `python -m tl_character_creator.rules` prints the report; `/update-rules` runs it.
  - `data/curated/`: `skill_groups.yaml` (user rulings) and the pilot: Guards, Gladiators,
    Defender ranks, fully curated. 33 guilds left to curate.
  - Also fixed: casting description values that started with ": " (colon outside the label).
- Guild curation in batches (done; every guild is curated):
  - Curated (all 35 guilds + Defender ranks): Guards, Gladiators, Pathfinders, Wardens, Archers, the six
    player Temples, Towers, Circle, Illuminati, Bladesingers, Artificers, Paladins, Humacti,
    Healers, Demon Hunters, Druids (all subtypes, animal and season choices), Artisans (trade
    declared once as a choice), Bounty Hunters, Foresters, and the six OutKingdom classes
    (Amazon Battlestrider / Outrider / Wildshaper in `amazons.yaml`; Barbarian Berserker /
    Shamans / Witch Doctors in `barbarians.yaml`; shared text as YAML anchors).
  - OutKingdom classes are curated like guilds, since OutKingdom characters can't join guilds
    (user ruling). Their restrictions use the new `restricted` effect (needs Advanced
    Training, like `[RESTRICTED]`), lifted by the class's `training_access`.
  - The proscribed guilds (Shadow Masters, Brethren, Dark Blades, Dark Druids, Temples of
    Death / Chaos / Anarchy). The site's "Masteries" are the skill tables' Adepts. Rulings: the
    Chaos/Anarchy "spells that destroy or cause damage directly" are the schools' spells with a
    condition the player confirms; Dark Blades' "not be a follower of Order, Justice, Life or
    Freedom" is shown, not enforced; Dark Druids follow Nature with Death as primary Sect.
  - Waiting for the monster work: Shadow Masters' "be a Drow" is a shown requirement until
    monster-only races (Drow, Demons, Golems, Fae, ...) exist; Temple of Death's return as
    Undead is narrative.
  - OutKingdom prep: the combined "Amazon Battlestrider/Outrider/Wildshaper" section is split
    into one guild per class (37 guilds now). Each page's skills section is extracted: what the
    race "does not have access to" becomes every class's restrictions, and what each class "has
    access to" becomes its Advanced Training. The site's conditions on two of those lists
    ("Witch Doctors with a Fetch", "Shaman with a Spirit Guide") are ignored: every Witch
    Doctor gains a Fetch, and every Shaman a Spirit Guide, at the required rank (user ruling).
    A curated guild file may hold a list of curations sharing YAML anchors, for the class
    sections.
  - Vocabulary added while curating: `training_from_guild`, `require_path`, `require_race`,
    `school_balance`, `restricted`; choices declared once (`choices`, `requires_choice`), choice option
    `classes`, choice `count`; casting selector `casting_kind` and `other_than_primary_school`
    (lists + chains = intersection); `Scale.maximum`; `ability.level`. All in
    `docs/GUILD_EFFECTS_DRAFT.md`.
  - Data fixes: Seasonal Druid options extracted (one-paragraph layout); Demon Hunters casting
    list split into Dismiss Demon (spells, General) and Detect Demon (miracle, any player Path).
  - Check: `python -m tl_character_creator.rules` (stale / invalid / uncurated). A "follower of
    the Path" requirement must have `require_path`.
  - Incident: a generated file (`data/castings/tree.yaml`) had one flipped bit after it was
    written; git didn't notice (same size/mtime). Restored by regenerating. If data looks wrong,
    check every tracked file with `git hash-object` against `git ls-files -s`.

- M3 first slice (committed `d85bd00`): the cost engine's pricing, `engine/pricing.py`.
  - `CostEngine(dataset, curation).price(purchase, context) -> Price` (cost, breakdown,
    conditional offers). `PricingContext`: race, classes (1-2), Rank, current
    `GuildMembership` (guild, Guild Rank, subtype, choices), casting order surcharges.
    Purchases: `SkillPurchase` (level, p, weapon chain for "As Weapon ...", list for
    school/Sect dependent skills), `CastingPurchase`, `StatPurchase` (threshold stats),
    `CombinedPurchase` (Multicast / Combined Prayer / Multitrap).
  - Guild effects priced: `cost_multiplier` (with `floor_class`), `level_shift` (level 0 at
    half cost), `order_surcharge`, `cost_as_class`; choices, subtypes, `requires_choice`,
    rank/class gating. Choice picks are checked (unknown option, option for another class,
    more picks than the choice's count).
  - Tests: the rules pages' worked examples (Winterlight, Carlsberg, Tiddles, Axe, Adiuvo,
    Biscuit) and the workbook's Gaheris / Pathfinder numbers, plus guild cases.
- M3 second slice (committed `454c5ab`): access checks, `engine/access.py`.
  - The engine is split into `context.py` (context and purchases), `base.py` (effects in
    force, targets, selector matching), `pricing.py`, `access.py`; `CostEngine` offers both
    `price()` and `check()`.
  - `check(purchase, context) -> AccessResult` of `Finding`s (block / warning / note): Rank
    to learn, not taught, request, taught-if (unchecked training condition), forbidden by
    the guild, closed casting lists. `training_from_guild` and `casting_list_access` count.
  - OutKingdom characters' class section is always in force as their guild; naming any
    other guild is an error.
  - Not yet: prerequisites (need the character's purchases), membership checks
    (`require_race`, `require_path`, `school_balance`), the school order itself and
    `order_surcharge_reduction` (the timeline's job, M4), free skills.

- M3b (done, committed `4cebe86`, `45cb7e6`): example characters as test data.
  - `tests/characters/`: one YAML file per character (format guide in its README, written for
    club members to contribute their own sheets); `monsters/` holds the three monster tabs as
    data for later. 14 player sheets from the workbook (Elvin, Kelvor, Gaheris, Terciel,
    Percy, Bastian, Matthias x3, Bryce x3, Bryntag, Adamas Prints).
  - `tl_character_creator.sheets`: reads a sheet (lines like `Dagger Proficiency to Mastery:
    30`, `Magic Ritual (Fire) 0 to 2: 27`) and compares every recorded cost with the engine
    (`python -m tl_character_creator.sheets tests/characters`). A test checks every line is
    understood; cost differences are reported, not failed (they're questions for the user).
  - First run: 515 lines match, 31 differ. Every difference is now explained on its line
    (`differs:`): sheet mistakes and old costs (user), Gaheris averaging the per-level rate
    (7 x level) where the Characters page averages each level's cost (Kagan's 10, 21, 31,
    42), the 2025 shield and trap cost changes, an off-rules "half cost from Baron's". The
    test fails on any unexplained difference, or a reason no longer needed.
  - Found an engine bug: a skill free for both classes of a multi-class cost 1 (the
    minimum); it now stays free.
  - The workbook is deleted (user); Bryce's old Rank 100 plan was discarded (user).

- M4 first slice (committed `413d4f1`): the character model, `character/`.
  - `events.py`: a `Character` is a name and a timeline of events: `Created` (race, classes,
    background, Path, guild at creation), `EarnCP`, `SpendMP`, `Adjustment` (off-rules CP,
    not counting for Rank unless it says), `Buy` (a purchase, approved warnings, an agreed
    cost override), `GrantFree`, `JoinGuild`, `LeaveGuild`, `MakeChoice`. Saved as plain
    data (purchases carry a `kind`).
  - `replay.py`: `Replayer.replay(character)` applies the events in order to a
    `CharacterState` and returns each event's cost and findings. It works out Rank, CP
    available, MP conversion (point by point at the Rank's rate), Guild Rank, the school
    order (Elemental Group neighbours learnt together, opposite schools closed unless the
    guild teaches them), the Path (from creation, or the first miracle, ceremony,
    Consecrate Item or Read/Write Path Runes bought: Runes lock the Path too (user);
    other Paths blocked) and Sect order, threshold points bought, prerequisites (chain steps, previous
    levels, casting rows, Recognise Tracks for traps, Favoured before Chosen Weapon,
    combined parts) and "not enough CP". Engine findings come with each purchase.
  - `rules/paths.py`: Path Principles, the Elemental neighbours and opposite schools.
- M4 second slice (committed `1be300c`): guild rules, free skills, stats.
  - The package is split: `state.py` (state, findings), `checks.py`, `stats.py`,
    `replay.py`.
  - `Promoted` event: a guild group rank (Defender Corporal, ...), checked against the
    guild's group; its bonus CP are added (kept after leaving); a note if gained before
    the Guild Rank it's usually gained at.
  - `GrantFree` has a `source` (guild, background, other): a guild's free skills must be
    ones it gives, no more of them than it gives (and "with Weapon Specialisation" ones
    after it); free background levels are limited to 4 + 1 per 10 Ranks. Warnings, which
    can be approved.
  - Membership: `require_race` and `require_path` on creating / joining, and when a
    later purchase sets the Path in a guild that allowed none (blocks). OutKingdom
    characters can't join guilds.
  - Warnings: the Tower / Circle school balance, and Principle alternation.
  - `character_stats(state, engine)`: Life / Mana / Standing (start + points owned +
    bonuses; a class section's changed start), Death Threshold, Willpower, Toughness,
    Dexterity, Strength, Manoeuvre, armour; conditional bonuses listed apart. Former
    guilds' `[KEEP]` / `[KEEP GAINED]` / `[KEEP RESTRICTED]` bonuses at their value on
    leaving (restricted ones conditional on following the guild's requirements).
  - Pricing: a class section's changed threshold (Barbarian Berserker Life 45).
- M4 third slice (committed `d3af834`, `1be300c`): prerequisites, Path changes,
  surcharge reductions.
  - `rules/prerequisites.py`: the prerequisites stated in casting descriptions, resolved
    for an entry (`<n + k>` templates, `<Strength>`, (S)/(T) variants paired with A/B,
    several prerequisites, "X requires Y", skills as prerequisites; site quirks:
    mastery steps for `<n>`, "Barkskin" for Bark Skin, an entry name that doesn't fit
    its title). A test resolves every entry in the data. The replay blocks on them as
    well as on the row chain.
  - `ChangePath` event: +1 on every later price per change; miracles (and ceremonies,
    consecrations, runes) for lists the new Path lacks are marked lost (kept in the
    record, no longer owned); until the new Principles are balanced, any purchase but a
    miracle from a Principle that's behind gets a warning; the guild's Path requirement
    is checked again.
  - `ReduceSurcharge` event (Circle / Druids): blocked without the guild's reduction for
    that kind of list; warnings if it's before its Guild Rank (one per 15), delayed past
    the next step, or for a list learnt only after its Guild Rank; it lowers the list's
    surcharge for later purchases while in the guild.
  - Any event can carry approvals for its warnings.
- M4 fourth slice (committed `1ccacac`, `7cb9f29`): the character sheet, and the example sheets as
  timelines.
  - `character_sheet(state, engine)`: the title (a guild's titles by Guild Rank, or the
    Defender branch + highest rank) and the abilities, innate castings, immunities,
    resistances, casting modifiers and other bonuses in force, with their numbers. Guild
    group ranks: the highest rank per track (NCO / officer) counts; their abilities are
    `[LOSE]`. Officer choices (Inspire / Self Preservation) are `MakeChoice` events for
    the group's choice.
  - Every character knows the skills its race table gives free for its classes
    (Recognise Creature Proficiency), from creation.
  - `SpendCP` event: CP spent on something the app can't price (removed skills, a
    Spirit Guide's stats). Hero abilities never cost CP (user): they're Kingdom Favour.
  - `sheets/timeline.py`: `sheet_to_character` turns a sheet into a timeline (CP spent on
    unpriceable lines first; purchases needing CP already spent last; Chosen after
    Favoured Weapon). A test replays every example sheet with no blocks.
  - Found by replaying the sheets: "Advanced Mastery" was read as an "Advanced" chain's
    Mastery (fixed); Adepts have no level chain (each is one ability at its own level);
    the Barbarian classes' "be Human" now accepts the Barbarian race; sheets now pass the
    school / Path of Read/Write Runes.
  - Not yet: an officer changing style (restarting at the Lieutenant ability); now part of
    M4b step 1.
- M4b step 1 (committed `a06cf21`): fixes from the rules review.
  - Path rules (`replay._follow`): Religious Ceremony and Consecrate Item for the
    character's own Path (or a Sect) only; p is worked out from the list when not given,
    and a wrong p blocks. Path Runes: the own Path's first, then the adjacent Paths'
    (`rules.paths.adjacent_paths`: beside it on the grid, not diagonal). Artificers'
    Consecrate Item for adjacent Paths at surcharge +1 (`training_access` gains
    `adjacent_paths`).
  - Defender ranks move to `character/ranks.py` with a `GroupRanks` record on the state:
    each track's bonuses from one title; a track started after another lags one title
    for good, and the old track's bonuses are kept; bonus CP with a title's bonuses,
    once per title; equipment gifts add up (taken back on demotion); a `Demoted` event;
    `Promoted(bought=True)` for a bought commission (a note of the minimum Groats, no
    superior equipment, later promotions must be bought: warning); officer promotions
    need a Ref request (warning); an officer's style change restarts at Lieutenant.
    Curated as `tracks` in `guild_groups/defenders.yaml`.
  - Multicast / Combined Prayer / Multitrap cost what was paid for the parts (replay).
  - Creature / Forager Lore Mastery and above: Rank 20 / 40 / 70 with the CP already
    spent (engine); the sheet timelines buy them late.
  - Bryce's first sheet: Forager Lore Advanced Mastery moved to `other:` (learnt under
    older rules; only 397 of the 400 CP were spent; user: fix the sheet).
- M4b step 2, first slice (committed `4608c07`, `520d6d4`): purchase identity, as designed in
  `docs/PURCHASE_IDENTITY_DRAFT.md` (sections 2-5, 7; "As built" in its section 9).
  - A `detail` on skill purchases (weapon type, armour layer, Enhanced Combination
    pair, Adept ability + subject, Favoured Weapon, background skill name) and an
    `instance` on castings (a second Undead Servant). `weapon_chain` is gone.
  - Duplicates and limits (Favoured / Chosen at most two each); missing details warn
    (R123), except where the price needs the weapon type.
  - Prerequisites between skills: extracted from the Skills page (in the data set),
    plus Subdue, Lethal Strike, Combination / Enhanced Combination (R120) and the
    Adept rules (`data/curated/adepts.yaml`, extracted abilities).
  - `Refocus` event (R17). Sheets: brackets give details; Matthias's two Masterwork
    Swords named.
  - Not yet: guild choices with a free value (draft section 6), the next slice.
- M4b step 2, second slice (committed `b215d31`): guild choices whose picks name a value
  (draft section 6; vocabulary in `GUILD_EFFECTS_DRAFT.md` section 3.5).
  - `MakeChoice.value` (`ChoiceValue`); `GuildMembership.values`; curated `Choice`
    gains `value`, `effects`, `level`, `count_from`, `chain_known_to`,
    `primary_school`, `same_as`; cost effects gain `only_chosen`; `Scale.step`.
  - Converted: Towers' specialised / mastered chain (R126), Temple of Freedom picks
    (applied automatically, R127), Amazon Fabled Enemy immunities and abilities,
    Artificer item expertise, Paladin vows, Illuminati Dark spell reductions.
  - `character/choices.py`: the constraints checked when a pick is made; a pick the
    engine refuses isn't kept. The sheet shows each pick's value.
- M4b step 3 (committed `2d6b607`): traps as data.
  - `extract_traps`: the Scouting Lore trap table as a `CastingList` (`DataSet.traps`,
    casting kind `trap`): 12 chains, levels 0-5, with descriptions.
    Its Rank to learn row must match `TRAP_RANK_TO_LEARN` (moved to the rules layer).
  - Prerequisite resolver: a whole name before splitting on "and" (Mass Trip and
    Entangle needs the trap Trip and Entangle, not the Water spell Trip); Single /
    Double traps ("Spike Trap 20 (Single)/30 (Double)").
  - A Create Trap purchase names its trap (`TrapDetail`), at the trap's level; owned
    once; needs the earlier traps in its row and its stated prerequisites. Multitrap:
    traps of different types only (and, as before, known, at the price paid).
  - Sheets: `Create Trap 2 (Spike Trap 15)` gives the trap. Bryce's old "Trip" trap
    became Entangle (an old sheet: user, fix the sheet).
- M4b step 4, first slice (committed `f58a0ea`): the Kingdom Favour ledger and boons
  (`docs/KINGDOM_FAVOUR_DRAFT.md` sections 1-2; `character/favour.py`).
  - `AdjustFavour` and `SpendFavour` events; KF due = Rank / 20 + adjustments;
    overspending warns; `favour_ledger()` for the sheet.
  - Boons: Threshold Increase (`PricingContext.threshold_bonus`, R128); Adept Skill
    (free, KF = level); Gift of Wealth (21 groats per KF, or equipment at Rank 20 /
    60 / 100: R135); Special Tuition
    (`PricingContext.tuition` counts as Advanced Training; restricted: Ref approval);
    Arcane / Battle / Scouting Tuition (`PricingContext.cost_as`: the class's base
    cost, no guild reductions; one purchase or the stat points, R129; the Archibald
    and Caled examples are tests); Background Apprenticeship (free, outside the
    limit; its Mastery level waits for background levels, step 5).
  - Next slices: Hero Abilities (curated, R130) and Spiritual Influences (R134); then
    lasting stat changes (R131) and refunds.
- M4b step 4, second slice (committed `3d3838d`): Hero Abilities and Spiritual Influences
  (draft sections 3-4; `character/heroes.py`).
  - Known Hero Abilities curated in `data/curated/hero_abilities.yaml` (R130): the
    example page's names and costs are extracted (`DataSet.hero_ability_examples`)
    and checked; tiers add up; parameters make variants.
  - Effects: `price_difference` (Flexible Fighter: the price difference when the
    `from` type's step is owned, refund on gaining it; Favoured / Chosen at 2 KF) and
    `extra_adept` (Air Blast Adept, allowed by the identity checks).
  - Events: the Hero Ability and Restoration of the Spirit boons (Ref approval),
    `GainHeroAbility` (GM grants), `GainInfluence` (start date, end date, uses: R134),
    `UseInfluence`, `RemoveInfluence` (removes its Hero Ability). The sheet lists
    Hero Abilities (source, tier, known) and influences (ended or not).
- M4b step 4, third slice (committed `45273a5`): lasting changes and refunds (draft
  sections 5-6; `character/changes.py`).
  - `ChangeStat` (Death Threshold or maximum Life, with a reason): a note at Death
    Threshold 0, a warning above the race's maximum; the stats include the changes.
  - Summon Undead Servant takes its <n> Life when bought, or 1 Death Threshold per
    250 Life with `Buy.sacrifice_death_threshold` (R131).
  - `RemovePurchases`: no longer owned (kept on the record), refunded or not; Rebirth
    needs Ref approval and refunds one purchase or up to 10 % of CP; purchases this
    leaves lacking a prerequisite are listed. (Flexible Fighter's refund came with
    its effect, in the second slice; a Witch Doctor changing school comes with the
    Fetch, step 5.)
- M4b step 5, first slice (committed `b5a078f`): backgrounds.
  - The Backgrounds page's skill table is data (`DataSet.backgrounds`: 8 backgrounds,
    27 skills).
  - `ChooseBackground` (or `Created.background`): once; a change is blocked.
  - Background skill levels 0-2 (Proficiency, Expertise, Mastery): each owned once,
    after the one before; names checked against the table (R124).
  - Free picks must be from the character's background (a warning, also without a
    background); bought ones from any background.
  - Background Apprenticeship gives every level up to Mastery.
- M4b step 5, second slice (committed `0c5bd43`): Fetch / Spirit Guide and the Witch
  Doctor's one school (R136-R139).
  - The Barbarians page's companion tables are data (`DataSet.companions`).
  - `ImproveCompanion(ability, level)`: priced by the table (no Path change +1, R136);
    blocked before Rank 5 or before 50 CP are spent on the character, for a class
    without a companion or an ability its table lacks, for anything but the next level,
    and for a spell slot above level 10 or the ritual level. The sheet shows the
    companion once called: abilities, spell slots (R139), borrow pool, CP.
  - Witch Doctors' Magic Ritual and Enchant Item outside the primary school are blocked
    (R137).
  - `ChangeSchool`: the Fetch's CP and the old school's rituals are lost, no refund; the
    school order restarts from the new school (R138).
  - Sheets: a `companion:` section, checked against the table (Bryntag's four Spirit
    Guide lines match) and replayed before purchases needing CP already spent.
- M4b step 5, third slice (committed `530da29`): Forms and the Paths of Life, Justice and
  Freedom.
  - Each Form's primary School / Sect is read from its description ("can only be learnt
    and cast if X is the primary School"): 11 Forms, including Were (Animal), Cloud
    (Weather) and Dire (the Death Sect). Learning one otherwise is blocked.
  - The Skills page's Path restrictions are data (Lethal Strike, Backstab and Sniping
    Specialisation: Life, Justice, Freedom). Blocked both ways: taking the skill while
    following one of the Paths, and following one (a first miracle, a Path change) with
    the skill held (not counting removed purchases).
- M4b step 5, fourth slice (committed `6e5040a`): joining and leaving guilds (R140-R143).
  - Each guild's Joining field is read (`Guild.joining_rule()`): open, Ranks with no guild,
    or a proof test; an unrecognised field is an error. `Guild.can_leave` from Leaving.
  - A non-starting character (one who has earned CP: R140) gets a warning to approve
    for Ranks with no guild (with the count since leaving the last guild, or in all:
    R141, R142) or a proof test (R143).
  - Leaving the Bladesingers (or joining another guild from them) is blocked.
  - The Wardens' casting bonus is chosen on first joining (`on_first_joining`): carried
    over on rejoining, a change blocked.
- M4b step 5, fifth slice (committed `57b672c`): titles (R144-R147).
  - `character/titles.py` gives the sheet's title: a guild's titles by Guild Rank, the
    Defender branch and highest group title (via `ranks.py`), and a chosen name.
  - Towers' titles use the primary school's mage name ("High Pyromancer"), read from
    the Magic page's Types of Mage table (`CastingList.mage_name`); no school yet, no
    title.
  - `NameTitle` event: a Druid's tree / animal / weather / season name, free text
    ("Oak Druid", R146). Blocked for a title that takes no name; a warning to approve
    before Guild Rank 11.
  - Artisans have no title until items are modelled (R147; it used to show Legendary
    Craftsman). Knights of the Kingdom, noble titles and the Council are left out (R144,
    R145).
- M4b step 5, sixth slice (committed `18ff441`): player-created castings (R148-R151).
  - `GainCreatedCasting` event: a created spell / miracle (`CreatedCasting`: list, name,
    the Ref's level, the casting it follows), researched (blocked without the list's
    Magic Ritual / Religious Ceremony at its level) or taught by its creator. School,
    Path or Sect lists only; a name the list has, or an unknown earlier casting, is
    blocked. The sheet lists them.
  - `PricingContext.created_castings`; `CostEngine.casting_list(name, context)` adds
    them to their lists (each chain a line), so an instant cast is priced, ordered and
    Rank-checked like a listed one. `target` now takes the context.
  - Buying the instant cast: a warning to approve once refined (R149); above level 10,
    blocked.
- Code review (2026-12-26 to 2026-12-27, done): a full review before M6 (rules pages covered,
  rulings the pages already settle or contradict, simplicity and organisation).
  - Done (committed `67eab0f`, `163802a`): the rules data set is loaded once per test run (a session
    fixture in `tests/conftest.py`; the suite takes ~35 s, was ~100 s). The snapshot
    tools (`fetch_rules`, `report_changes`, `find_prereq_gaps`, `draft_casting_effects`)
    moved from `rules/` into `src/tl_character_creator/extract/` (run as
    `python -m tl_character_creator.extract.<name>`), typed for strict pyright, sharing a
    typed manifest (`extract/pages.py`); markdownify is a dev dependency.
  - Done (committed `79535d0`): the bugs found, each with a test that fails without
    the fix.
    - Stat points and combined purchases can be removed (`matches()`); removing a stat
      point takes the latest one (R209).
    - Lost purchases no longer count anywhere: `CharacterState.held()` replaces the
      hand-written `lost` filters (stats, school totals, Principle alternation, free
      background skills, `when_bought`).
    - No more crashes on a refused guild membership (an unknown guild isn't joined; an
      unknown subtype or choice is dropped, the guild kept; a block either way) or on a
      rank title from another group's guild; an unknown `Created.path` is blocked, as
      `ChangePath`'s is.
    - Guild armour that stacks adds castings, Normal and Power (R208, superseding R200).
    - Multicast / Combined Prayer: spells only / miracles only, each of a different
      type, as Multitrap's traps.
    - No Power damage with an unskilled weapon (The System); Shillelagh's Power capped
      at the base with quality (`WeaponDamage.base`); rare materials (`RareMaterial`,
      now `Material`: R226) are metal, as is `WeaponKind.metal`.
    - The curation checker covers choices' own effects, `for_castings`, and dedicated
      weapons' lists and curated castings.
    - `report_changes` flags pages by base title, the extracted pages, the casting-list
      menus (proscribed ones too) and "(New)" pages replacing a flagged one.
  - Done (committed `6a3cd50`): the rulings settled with the user (2026-12-26).
    - Register: the 22 rulings that only restated a page removed (IDs listed in its
      header); the "Unclear" list settled (stated by the pages, or R214-R223); R24's
      wording fixed; R164 withdrawn; R207 reworded as the user's own.
    - Applied: no Path needed to join any guild (R210, superseding R58 / R72; the
      planner's per-Path Temple combinations go); Favoured / Chosen Weapon for one
      weapon marked in the inventory (`WeaponFocus`, at most two; R212, superseding
      R168); Elemental Protection's Dexterity Penalty (R213, superseding R201); a
      Druid's title name from Guild Rank 10 (R219); a refused guild membership isn't
      joined at all (R223); a change of Path with no Path is blocked.
    - R211 (no Path at creation) was withdrawn the same day: followers of a
      non-Principle Path with only Principle miracles (Bastian, Gaheris, Terciel)
      need the Path given at creation (R26 stands).
  - Done (committed `e086c19`): the save-format items, before M6.
    - `GrantFree.source` (`FreeSource`) is guild, background or other only; the
      replay's own grants (the race table's, Kingdom Favour's) are a `FreeOrigin` on
      the owned record, so a saved file can't claim them.
    - `SkillPurchase.principles` removed (p is always worked out from the list);
      `StatPurchase.bought_before` isn't saved.
    - Approvals are `Check | CharacterCheck` (`character/findings.py`): a misspelt
      one doesn't load.
    - Unknown skills, lists or entries (and a missing list) in a purchase, a
      surcharge reduction, a tuition or an influence are an `unknown_name` block.
    - "Created first, and once" is checked on loading (`Character.created`).
    - A removal takes the latest match (R224, superseding R209).
    - `Created.joins: GuildJoining` replaces `guild` / `guild_subtype` /
      `guild_choices`.
  - Done (committed `4350715`): logic written twice, first slice.
    - Rules facts moved into `rules/`: the skill groups (`ORDER_SKILLS`,
      `PRINCIPLE_SKILLS`, `RITUAL_SKILLS`, `ADEPT_ROWS`, `FAVOURED_ROWS`,
      `LORE_CHAINS`) to `skill_names.py`; `chain_and_step` (now giving a
      `MasteryStep`) to `names.py`; the free background allowance, the highest Fetch
      spell slot and the highest refinable level to `backgrounds.py`,
      `companions.py`, `castings.py`; the `BACKGROUND_ROW` / `TRAP_ROW` aliases gone.
    - Rank to learn is one function (`castings.rank_to_learn`, with an explicit
      `LORE_RANK_TO_LEARN`), used by the access check and the buying order.
    - One walk of a guild's curated items (`GuildCuration.items()`,
      `choices_by_id()`, `curation.all_effects`), used by the checker and the engine.
    - One row lookup: `Race.skill()` takes names with or without "(per level)",
      indexed on the race (`find_row` and its module cache gone).
    - One YAML reader (`loading.read_yaml`), with libyaml's loader: the data set loads
      in about 0.3 s (was about 2 s); the test suite takes about 25 s.
    - `CastingList.base_list`; one walk of a casting's or trap's row and stated
      prerequisites (`identity.listed_missing`).
    - One model base, `rules.frozen.FrozenModel`, for the 55 models that repeated
      the frozen / forbid-extra config.
  - Done (committed `88f50a7`): logic written twice, second slice (the copied
    helpers).
    - Combat: one `stats.best_step` (and `MasteryStep.position`) for the weapon,
      armour and shield steps; one `lines.capped_line` (and `ValueLine`, which
      was combat's `DamageLine`) for every "limited to the base" line; the what-if's
      `casts_at`, `best_cast` and `side_by_side`. A cast Claw Hand's base now comes
      from its effect's amount, as other scaled effects' do.
    - Sheets: one `paths.casting_order` (the character state adds its guild's
      reductions); `Sheet.choice_lists`; `Race.free_rows`; `rules/characters.py`
      holds `STARTING_CP` (was 20 in four places) and `mp_rate`.
    - Extractors: `pages.table_after`, `cite_value`, `definitions` (the `<dt>` /
      `<dd>` walk) and `spelling_fixed`, each once; the Skills page's two number
      readers are one.
    - `names.MULTIPLIERS` builds the multiplier and step patterns (and the Strength
      steps, no longer raw strings); `Pricer.cost_effects`; `state.overspent`;
      `casting_effects._effect_matches`; the rules-change index on `Curation`
      (no module cache left keyed on object ids).
  - Done (committed `fde9330`): the what-if's amount-and-source pairs. `Boost`'s and
    `ArmourBoost`'s twelve amount / source field pairs are each one `ValueLine`,
    `lines.NO_LINE` (adding nothing) when there's none (an ability's Power damage is
    a `PowerCall`, `combat.NO_POWER` when none); `best_cast` gives a `ValueLine`
    (None: no casting applies), which a shield's casting takes as is; `capped_line`
    caps a `ValueLine`, giving `NO_LINE` when it adds nothing.
  - Done (committed `1777991`): `find_prereq_gaps` reads the bundled data set (each
    list's lines and stated prerequisites, chain names by `names.chain_name`)
    instead of its own copy of the table and description parsers (258 lines to
    about 150). Each list's page comes from the extractor's `CASTING_SOURCES`
    through `SnapshotPages.page` (split out of `soup`). Same 43 missing / 5
    mismatch / 1 ok; the report's second column is the list, not the table
    section. `/update-rules` runs it after regenerating the data set.
  - Done (committed `dbd6be0`): strings where an enum exists, and rules facts into
    rules/.
    - Rules types: `SkillSelector.steps` / `up_to` are `MasteryStep`s (checked on
      loading; the hand checks went); an Adept need is a `SkillNeed | GroupNeed`
      (`step` a `MasteryStep`); `ExcludedTypes.types` are `WeaponType`s;
      `Equipment.quality` is a `Quality` (the Defenders' "Master" is "Masterwork");
      Hero Ability effects have a `HeroEffectType`.
    - Names: the weapon, armour and shield chains are `SkillChain` members
      (`WEAPON_CHAINS`, `ARMOUR_CHAINS`, `ARMOUR_SKILLS`, `ShieldSize.chain`), so
      `test_skill_names` checks them; selectors and the Skills page extractor use
      `chain_step`, `ADEPT_ROWS` and `SkillName`.
    - One `Stat` enum (`rules/stats.py`): `ThresholdStat` and events' `LastingStat`
      are `Literal` subsets of it (saved files unchanged). `THRESHOLD_SKILLS` is the
      one table of threshold stats (in order, with the skill buying each; a test
      checks it covers `ThresholdStat`); `RaceStatChange.stat` is a `ThresholdStat`;
      `Race.stat_block`; the threshold bonus is keyed by stat.
    - Kingdom Favour's numbers, `TuitionKind` and the tuition classes and categories
      are in `rules/favour.py`; the Witch Doctor's one school in `rules/companions.py`;
      Summon Undead Servant's chain and Life per Death Threshold in `rules/castings.py`.
      A test checks the named classes, categories and chain exist.
    - State records hold enums, not `.value` strings: `StatChange`,
      `CompanionImprovement`, `Owned.removed`; a Hero Ability's source is a
      `HeroSource` (and the influence's name). The guild's curated parts are a
      `GuildPart` (`GuildCuration.part`).
    - Left as strings: `StrengthClass` (the Strength table's rows, a different table
      from the chains), and the class and category names, which have no enum (the
      data names them).
  - Done (committed `299b2bb`): `replay.py` split (1214 lines to 354).
    - Every event handler has one shape, `(event, index, state, engine) -> findings`,
      dispatched by a `match` ending in `assert_never`; an event's cost is the change
      in CP spent it made (negative: a refund), so `EventResult.cost` is an `int`
      (`improve_companion` no longer returns its cost).
    - `Replayer(engine)`: the data set comes from the engine; its methods are module
      functions taking `engine`.
    - By topic: `purchases.py` (buying, unknown names, conditional prices, the order a
      purchase sets), `prerequisites.py` (`missing_prerequisites`, which
      `remove_purchases` calls directly instead of reading names back out of block
      messages; chain steps by `chain_and_step`), `schools.py` (school order,
      surcharge reductions, a change of school), `paths.py` (following a Path,
      adjacent-Path access, a change of Path), `guilds.py` (joining, leaving,
      choices); `spend_favour` to `favour.py`. The Runes skills are
      `skill_names.RUNE_SKILLS`.
    - Every example sheet replays identically (each event's cost and findings).
  - The rules gaps the review found are all built before M6 (user, 2026-12-26), in
    this order: Backstab / Sniping; guild "never wear" rules against the inventory
    (518, 548, 488, 250; the Paladin Vow of Poverty, 86, which also bars Gift of
    Wealth); Spellsword skill spells (550: "1H Weapon <skill>", "Shield <skill>",
    Ambidexterity) in the what-if; ability boosts in the armour what-if (Gladiator
    Points' armour boosts and Daily Power Armour, 517; Sacrifice, 87; Greater Rage's
    Toughness, 538; Defender Inspire / Self Preservation, 518; Tree Druid Bark Skin
    and Seasonal Enhancement, 488 / 68); then magic items with permanent castings
    (549: an enchantment on an inventory item, before the save format is fixed).
  - Done (committed `c6cd6b9`): Backstab and Sniping (799). Their extra Normal damage
    per step (3 ... 18) is extracted (`WeaponSkillRules.backstab` / `sniping`);
    `WeaponDamage.surprise` ("surprise" names the pair; `backstab` means Backstab
    only) is the line for a weapon the character is skilled with:
    Backstab for a one-handed melee weapon, dagger, fist or claws
    (`weapons.BACKSTAB_TYPES`), Sniping for missile and thrown weapons; every what-if
    row carries it too. Ambidexterity's second hand isn't shown (the sheet is per
    weapon).
  - Done (committed `a01203f`): guild "never wear" rules against the inventory
    (`CharacterSheet.equipment`, `character/equipment_rules.py`; the
    `forbid_equipment` effect). The user's rulings (2026-12-26):
    - Pathfinders and Archers: heavy armour and large shields are problems (R60).
    - Foresters, Druids and Dark Druids: heavy armour is a problem, a Reinforced
      Leather piece a note (it may be studded: R225). The Druids' Reinforced Leather
      skills now warn too, as the other two's do.
    - Weapons carry a material (`Material`, replacing `RareMaterial`: Bone, Wood,
      Stone, Metal, Silver, Cold Iron); `Material.DEFAULT` (not None) means the kind's.
      `WeaponKind.material` is a `Material` too, parsed from the table ("Head: Metal,
      Haft: Wood" is Metal; blank, for fists and claws, is Body), so one property,
      `Material.metal`, decides for the equipment check and Shillelagh alike (its
      Normal and Power effects share `suits`). Druids and Dark Druids get a problem for
      a metal weapon (R226, superseding R73's weapon half).
    - The Paladins' two chosen vows are the Vow of Poverty or their own words: the
      Vow of Poverty bars items above Standard quality (the dedicated weapon apart),
      and Gift of Wealth warns (the `forbid_boons` effect; `BoonKind` moved to
      `rules/favour.py`): R227. Once magic items land, an enchanted item breaks it
      too.
    - Druids are warned off Make Superior Heavy Armour, as the Dark Druids are
      ("manufacture any metal armour" on both pages; user).
  - Done (committed `2bea1d3`): Spellsword skill spells (550) in the what-if. The page
    has four, not two: "1H Weapon <skill>" (1H Sharp / Blunt and Dagger, not Fist),
    "2H Weapon <skill>" (with Staff), "Throwing <skill>" and "Shield <skill>" (an
    option per size). New casting effects `weapon_skill` / `shield_skill`: the step
    numbered n (`MasteryStep.number` / `numbered`; Specialisation 2), so down-casting
    drops a step. Like a cast Strength they're on the person (no School stacking);
    the higher of the cast and the character's own step counts (`Boost.skill`,
    `shield_breakage(skill=...)`), for the step's damage or breakage, for being
    skilled (no halving, Power damage, Backstab / Sniping: R228) and for using a
    shield at all. A `skill_candidates` test makes every casting that may give a skill be
    curated: Ambidexterity (off-hand damage only, not shown: R166) and Animal's
    Recognise Smell are reviewed with no effects.
  - Ability boosts in the armour what-if, in three parts (user, 2026-12-26: Gladiator
    Daily Power Armour a saved daily setting on the sheet, the rest of the points on
    Temporary Power Armour or Toughness in the what-if; only the highest Sacrifice;
    innate Bark Skin always on; Self Preservation's boosts together).
    - Done (committed `c7052b3`), part 1: `strength_while` became `stat_while`
      (Strength, Toughness, Dexterity; `supersedes`), gathered by
      `whatif.abilities.abilities_in_use` from the guild's bonuses and the officer's
      rank abilities. Greater Berserk Rage's +2 Toughness, the Sacrifices' Dexterity
      and Toughness (the highest held: R230), Self Preservation's (together: R229;
      Inspire doesn't help the officer). The armour what-if has a row per ability, with
      and without castings (`ArmourCase.abilities`; no duration without castings);
      `ArmourBoost.toughness_bonus` / `dexterity_bonus`. Seasonal Enhancement is
      curated (Spring: Dexterity, Winter: Toughness), and a casting on the person with
      options is tried each way, not both at once. Sacrifice's Strength (Strength,
      then Double / Triple / Quadruple for the highest Noble line tier held) is a
      `minimum`: in the weapon what-if it counts like a cast Strength, only if higher
      than the character's (R231).
    - Done (committed `6730a03`), part 2: Gladiator Points (`character/gladiator_points.py`).
      Daily Power Armour is a Gladiator guild pick (user: not a field on `Character`
      or `CharacterState`, as few characters are Gladiators): an `any_time` choice
      (the latest pick replaces the earlier) with a `level` value, whose
      `daily_power_armour` effect prices it by the thresholds of Willpower, Toughness
      and Dexterity (highest first at 1, 2, 3 GP, then 4), a problem if over the pool
      (R232). It's Power protection on the plain sheet. The Gladiator Points left are
      what the weapon what-if spends, and the armour what-if's rows: all on Temporary
      Power Armour (adding to the daily) or all on Toughness (`point_boost` kinds
      `power_armour`, `toughness`). A Gladiator's only Power armour is Gladiator
      Points' (`own_power_armour_only`: castings and other armour give none, R233).
    - Done (committed `baba677`), part 3: Tree Druid Bark Skin (R234). The innate Bark
      Skin is also an `armour` effect (`castings: {chains: [Bark Skin]}`, a selector,
      checked by the curation report like any other; `trade`): on the plain sheet,
      guild armour that doesn't stack, with its Dexterity Penalty. In the what-if
      (`ArmourBoost.innate`: worn, cast or as Power): a cast Bark Skin carries it ("Bark
      Skin 4 (+2 innate)", Silvanus's 6), matched by `casting_matches`; the innate
      alone as Power is a row of its own. Trading protection between Normal and Power
      is one model, `ArmourTrade` (`gives`, `ratio`, `apply`), on a casting modifier or
      guild armour: the Tree Druid's Barkskin bonus (Normal to Power 2:1) and the
      Bladesinger's Mystic Armour (Power to Normal 1:1, before an `option` of
      `normal_armour times: 2`). A casting with one is also shown traded as far as it
      goes, its Dexterity Penalty that of the Normal left (0 Normal and 3 Power;
      Agincourt's 8 Normal). Partial splits (Sapwood's 6 Normal and 2 Power) aren't
      shown: the best for Normal and the best for Power are. The Bladesinger's Mystic
      Blade (Power damage to Normal damage) stays an `option`: a weapon effect, capped
      at the weapon's base.
  - Magic items (549), in three parts (user, 2026-12-27: Permanent, Daily, Charged
    and Single Use castings recorded; a new worn-item kind for rings, amulets and the
    like; Permanent castings on the plain sheet and in the what-if, Daily / Charged /
    Single Use in the what-if at full strength only, as only the lead embedder can
    down-cast; every item taken as attuned: R235).
    - Done (committed `19aa514`), part 1: the inventory. `ItemCasting` (list, entry,
      `ItemUse`: Permanent, Daily, Charged, Single Use; charges left for a Charged
      one) on weapons, armour and shields, and `WornItem` (a name and its castings).
      Whether a casting acts on the item or its user will be its description's
      Target. Sheet problems (`EquipmentCheck`): a casting its list doesn't have, and
      any on a dedicated weapon ("can never be enchanted/consecrated"). The Vow of
      Poverty's `standard_quality_only` became `mundane_only`: an item holding a
      spell or miracle isn't mundane either (R227).
    - Done (committed `b36ead6`), part 2: Permanent castings. `whatif.castings.
      item_castings` makes a `Known` of each item casting with curated effects (its
      `use`, the `holder` item's label, and the `item` it acts on: a weapon, armour or
      shield whose casting's Target isn't only a person; a worn item's, or a person
      Target, acts on the user); never down-cast, no guild modifiers (R236). A
      Permanent casting is in every what-if row at full strength; a row only it makes
      isn't shown. The plain sheet runs the same combination with the Permanent
      castings alone (`plain_weapon_damage`, with the castings' Power calls;
      `plain_armour`; `plain_shield`): R237. A casting on an item counts only there:
      a sword's Flame Blade on that sword, a chain shirt's Strengthen on that piece
      (`ArmourBoost.on_pieces`, the better of it and one on every piece: R207), a
      shield's Strengthen on that shield.
    - Done (committed `255fd85`), part 3: castings to activate. The what-ifs use
      `what_if_castings`: the character's own, and every item casting (Permanent ones
      always on; Daily, Charged with a charge left, Single Use like the character's
      own, but at full strength only, so in the 15-minute rows: R236). A casting to
      activate on an item acts where its Target allows, as a Permanent one does (a
      sword's Single Use Flame Blade on that sword; an amulet's Daily Fire Skin on the
      user).
- Second code review (2026-12-27, done): duplication, test coverage and organisation,
  and every rules example against the tests. Its fixes are milestone **M5c** (below),
  in the order the user agreed. Ruff and strict pyright clean; branch coverage 92 %;
  the 648 examples on the current pages are in `docs/EXAMPLES.md` (62 tested, 38
  partly, 30 modelled but untested, 2 the app gets wrong (fixed in M5c step 1), 31 not built, 485 out of
  scope).
- M5b, slice 3b (committed `e87759a`): shield castings in the what-if, and Reinforce.
  - The Player-created Castings page's examples as data (`DataSet.created_examples`);
    a curated entry marked `created` (Reinforce) gives its effects to a created casting
    of its chain on its list (R204).
  - A breakage effect (`BreakageBonus`): Strengthen "+<n>" (R202), Reinforce "<n> x 2";
    `shield_candidates` reviewed. `CharacterSheet.shields_with_castings`
    (`character/whatif/shields.py`): each shield at each duration with the best
    shield casting: only the better of Strengthen and Reinforce (R206, changed by the
    user after the commit), at most the base with quality.
  - Reinforce on armour too (each piece / the suit, as Strengthen); with a Strengthen,
    only the better counts (R207, user 2026-12-26, changed after the commit).
  - Chains in the what-if are keyed by their first entry (a created chain's lines are
    rebuilt per lookup).
- M5b, slice 3a (committed `d785edc`): shield breakage on the sheet.
  - The base Breakage Value from The System page (`DataSet.shield_breakage`), the
    shield skill steps and sizes by area from the Skills page (`DataSet.shield_skills`).
  - `ShieldItem` in the inventory (area, quality); `CharacterSheet.shields`
    (`character/shields.py`): base, quality and the size's skill step; problems for no
    Proficiency and for a large shield needing more Strength (R203); the size from the
    area (R205).
- M5b, slice 2b-ii (committed `bd06954`): the armour what-if.
  - `CharacterSheet.armour_with_castings` (`character/whatif/armour.py`): for each way
    of casting Strengthen on the armour (each piece / the suit: R195) and each duration,
    the best castings for Normal and for Power protection, side by side.
  - Each description's Type read as `CastingType`s (R198). Defensive / DR castings
    (R196) from one School and one Principle / Sect, each group's best Normal and Power
    value (R194); others (the Forms) with any (R197); the best of physical, guild and
    cast armour at each location; Armouring castings' Dexterity Penalty only, the worse
    taken (the Animal Druid's Fur Skin: at most Dexterity, a new casting modifier
    field); Toughness,
    Dexterity and Transcend Armour castings with the skills; damage reduction by type,
    added where a casting says it stacks; notes for protection only against some
    attacks (R193).
  - `armour_sheet` takes an `ArmourBoost` (Strengthen per piece inside each layer,
    halved with it if unskilled: R191). The what-if modules are now a package,
    `character/whatif/` (`castings.py`, shared; `weapons.py`; `armour.py`), with
    `WhatIfCase` renamed `WeaponCase`; tests `test_whatif_weapons.py`,
    `test_whatif_armour.py`. Strengthen isn't tied to a Principle (R199); cast and guild
    Power armour don't add (R200, since superseded by R208); conditional armour gives no penalty (R201).
  - Checked: Grunhilda's 7 / 3 with Strengthen 2, Castlemaine's three Strengthen
    options, Dingly-del's Iron Skin penalty, Grazer's Harden penalty, Aramis's Harden,
    G'Mord's Bless, Earth Form with Metal Immunity (DR 12), Tiddles' Fur Skin,
    Agincourt's Mystic Armour.
- M5b, slice 2b-i (committed `4d5e5f2`): armour casting effects as data.
  - New casting effect types (`rules.casting_effects`): Normal armour (armouring, with
    any targets it works against), Power armour, piece protection (Strengthen on
    armour; halved on a suit), damage reduction (types, targets, what it stacks with),
    Toughness, Dexterity and Transcend Armour levels.
  - Curated: Iron / Bark / Fur Skin, Mystic Armour, Harden (two options), Eye of the
    Storm, Fire / Storm Skin, Elemental Protection and Bless on a person (notes: R193),
    Strengthen on armour (R191, R195), Displacement, Camouflage, the Immunities, Life
    Shield and Hide in Shadows (notes), the eleven Forms' damage reduction (every
    selection: R192; Light Form with Displacement, Earth Form with Metal Immunity),
    Toughness / Dexterity castings, Transcend Armour; the other candidates (Spell
    Weave, Wall of Air) reviewed with no effects. `armour_candidates` finds 40: an
    Effect that gains, gives, provides or increases armour, protection or DR (the
    tighter search, user 2026-12-26). The Bladesinger's Mystic Armour trade (Normal
    2n).
- M5b, slice 2a-ii (committed `c6a51b8`): what armour costs and gives beyond protection.
  - Each layer's armour points (base and quality's protection, less quality spent on
    that penalty; doubled without skill, none if it gives no protection); the
    Dexterity Penalty (their average over the six locations rounded up, or an
    armouring guild bonus's if worse, less Manoeuvre in Armour) and Dexterity after
    it; the Casting Penalty over metal armour (R187, R190), less Transcend Armour; the
    per-level offsets from the Skills page (`ArmourSkillRules`).
  - Damage reduction from Troll Skin / Magnetic Beast Alloy on enough locations (the
    best of each type).
  - Checked: Grazer's three Dexterity Penalty examples, Grunhilda's 5 / 9, the Master
    Chain shirt's points, Karn's Manoeuvre in Armour, Hurl's and Chuck's Casting
    Penalties.
- M5b, slice 2a-i (committed `614f5ad`): armour protection per body location.
  - The armour table from The System page (`DataSet.armours`: base, Light / Heavy,
    the skill chain as bought, Troll Skin / Magnetic Beast Alloy coverage DR; a row of
    alternatives is a kind each) and the Skills page's armour numbers
    (`DataSet.armour_skills`).
  - `ArmourItem` in the inventory: a kind, quality, the locations it covers, and the
    quality bonus spent lowering each penalty; at most 2 layers on a location.
  - `CharacterSheet.armour` (`character/armour.py`): per location, each layer's base +
    quality's protection, + the layer's skill step (capped at double the base), or
    halved without skill (R188); one armour skill twice takes both layers, the better
    way round; Combination / Enhanced Combination; guild armour (R189) and Toughness;
    problems with a quality split.
  - Checked: Grunhilda's Fur, superior Fur, Combination and Enhanced Combination
    examples, G'Mord's Studded Leather with Toughness, the Master Chain shirt splits.
- M5b, slice 1c-ii (committed `e37313d`): ability rows in the weapon what-if.
  - Each ability in rows of its own, with and without castings (a row without
    castings has no duration; `CastingCase` is now `WhatIfCase` (since renamed `WeaponCase`), with `abilities`):
    - Berserk / Greater Rage (`strength_while`, now `stat_while`): Strength levels on
      the skill (R177);
    - Gladiator Points (`point_boost`, with overuse): the best split of the pool
      between Normal damage (not capped, raising the Strength limit) and Strength
      levels (no cap: R186), and all on Mystic damage, side by side (R175, R176).
  - Favoured / Chosen Weapon's bonus converted to Mystic in the Power row (R180; the
    Strength limit keeps it: R181); the call is from the Skills page
    (`WeaponSkillRules.focus_call`); Gladiator Mystic stacks with it.
  - Power damage calls are now structured (`combat.PowerCall`).
  - Checked: the Gladiators page's overuse examples, Macey's Chosen Mace.
- M5b, slice 1c-i (committed `114e73c`): guild casting sources of weapon damage.
  - A Paladin's dedicated weapon (`WeaponItem.dedicated`; the `dedicated_weapon` effect
    on the new `paladin_dedication` choice, Strengthen or Bless): at least Superior /
    Master at level 5 / Legendary at 10, with Strengthen <level> (Normal damage, at most
    the base) or Bless <level + 1> (a Holy call, `WeaponDamage.power`), on the sheet's
    weapons and in the what-if; a cast Strengthen doesn't add (R179). Not fists or
    claws. The player picks the dedication (R182); the opposite-Principle bar isn't
    modelled (R183); only one weapon is dedicated (Paladins page).
  - Guild casting modifiers in the what-if: the highest `level_bonus` covering a casting
    (on a numbered entry's number; an unnumbered one's level, as the Towers page's
    Strength note says: R184), and `option` (another way to cast it: the Bladesinger's Mystic
    Blade as Normal damage).
  - The clawed Animal Druid: the new `druid_claws` choice gives Claw Hand <n+1> (R178).
  - Checked: Agincourt's Mystic Blade example (16), the Towers' Flame Blade example.
- M5b, slice 1b-ii (committed `ad70b1d`): weapons with the character's castings
  (`character/whatif/weapons.py`, `CharacterSheet.weapons_with_castings`).
  - The highest entry known in each chain, cast at full strength (15 minutes) or down-cast
    one, two or three steps down the chain (1, 4, 16 hours); the down-casting table is
    data (`DataSet.downcasting`, from the Castings page).
  - Stacking: the spells of one School and the miracles of one Principle / Sect, each
    pairing tried with each casting's options; the best for Normal damage and the best for
    Power damage are shown side by side when they differ (R174). Normal damage at most
    the base with quality (R163), Blade Sharp on Sharp damage, Bludgeon on Blunt, Shillelagh on non-metal weapons; Blade Sharp and
    Bludgeon raise the Strength limit (R162); a cast Strength counts if higher than the
    skill ("not cumulative"); claws from Claw Hand (R169), with no weapon castings.
  - `combat.mode_damage` takes the castings' `Boost`. Checked: Traci's Strengthen 2
    example (4).
- M5b, slice 1b-i (committed `f764ed3`): weapon casting effects as data (R170-R173).
  - Casting descriptions keep their Effect text (`CastingDescription.effect`, struck-out
    words left out): 410 of 415 descriptions have one.
  - `rules/casting_effects.py`: effect types (Normal damage up to the base, maybe raising
    the Strength limit; Power damage with its call and targets; Strength levels; claws'
    base), amounts scaling with the casting's number, options chosen when cast.
  - `weapon_candidates`: the castings that may change weapon damage (25 on 21 titles);
    `extract/draft_casting_effects.py` parses their Effect text into a draft; the reviewed
    entries are `curated/casting_effects.yaml` (14 with effects, 8 reviewed as having
    none). Tests: each quote is still on its page; every candidate is curated.
- M5b, slice 1a (committed `c10ef96`): weapon damage (R166-R169).
  - The System page's Normal Damage table is data (`rules/equipment.py`, `DataSet.weapons`):
    each weapon kind's base damage per way it's used (2H Spear 7 Sharp / 6 Blunt), material,
    the weapon types whose skills it uses (a Staff: Staff or 2H Polearm), Strength per level.
    The weapon, armour and shield quality tables are `DataSet.quality`.
  - `Character.inventory`: what the character owns now (`WeaponItem`: kind, name,
    quality, material), copied onto the replay's state.
  - `character/combat.py`: each weapon's Normal damage (base, quality, Favoured / Chosen
    by style, the best weapon skill step, Strength limited to the base with quality and
    Favoured / Chosen for 1H / 2H weapons only, halved with no skill), with its parts;
    `CharacterSheet.weapons`. Fists do Soft damage (no bruising).
  - The Skills page's numbers are data (`DataSet.weapon_skills`): each weapon step's
    damage (checked equal for melee, throwing and missile), the Strength table (with
    which rows are limited to the base), Favoured +1 and Chosen +3 / -1.
    Matches the pages' examples (Grazer, Halamar, G'Mord, Reena, Traci without her
    Strengthen, Macey); the Tyrel example disagrees with the Strength table (noted under
    Unclear).
- M5, speed, second round (committed `f9c3057`): the remaining ideas from the profiling notes.
  The 4-item list: 12.6 s -> about 10 s in one process (about 3 s in parallel, where worker
  start-up and cold caches dominate); profiled, 36 s -> 21 s.
  - The guild effects in force are cached by what they depend on (race, classes, Rank,
    guild membership), not the whole context (CP spent and schools change with every
    purchase, so a whole-context key never hit).
  - `functools.cache` on pure string helpers (`chain_title`, `chain_name`,
    `skill_base_name`, `chain_and_step`, `implied_detail`); the class-section lookup cached
    by race and class; the rules-change map indexed by (item, old name).
  - Tried and dropped: building the pricing context without validation
    (`model_construct`) made no measurable difference.
- M5, speed (committed `8157cb3`; user's choices: prune guilds that can't matter, fewer
  replays, parallel). A 4-item list with 6 prerequisites took 45 s; now about 4 s (14 s in
  one process); a 3-item list 1.2 s.
  - Engine caches, for every replay: resolved skill selectors (per selector and race),
    validated guild choices (per membership, Rank and classes), and race-table rows by
    base name (`find_row`). These were half the time.
  - Each race and class is planned with no guild first. A guild that can't change a
    purchase's price (`_could_matter`: none of its cost effects affects one, as the
    pricer sees it, with the no-guild character's schools; no exact Path; no choice worth
    trying) is replayed once at that CP and list; if its cost or prerequisites still
    differ, it's planned in full. Other guilds start from the no-guild CP and list.
    Checked: identical results to planning every combination on its own.
  - `plan(..., workers=None)`: races and classes in a process pool (one per CPU; `1`
    for in-process). The pricer's `COST_EFFECTS` and `affects` are now public.
  - Profiling: `profiling/profile_planner.py` and its README (findings and possible
    next steps); dated run folders stay local.
- M5, third slice (committed `6fc304d`): guild choices (`planner/choices.py`).
  - Choices made on joining with options (Pathfinders' / Wardens' weapon chain, Wardens'
    casting bonus and training, Archers', Artisans', Bladesingers', Marshals') are tried
    option by option, one choice at a time with the others kept (the sum of their options,
    not the product); picks naming a skill (Temple of Freedom's half-cost skill per 10
    Guild Ranks) are tried for each wish-list purchase an option covers, one pick at a
    time, as many as the Guild Rank allows. The lowest (blocks, CP, warnings) wins.
  - Only choices with an option that could change a wish-list purchase (the engine's
    `covers`) are tried; ability-only choices (Druid animals, vows, Fabled Enemy) stay
    unmade. `PlanResult.choices` lists what was assumed. Choices with only a free text or
    chain value (Towers' chains, Paladin vows, Artificer expertise) don't change prices.
  - `Replayer.engine` is now public. About 8 s for a three-item list.
  - Found by the Temple of Freedom tests: a Magic pick naming a spell chain or a school's
    level didn't halve the spell (its effect selected only Magic skills); it now also
    selects the player schools' spells (still floored at Mage cost). The planner tries a
    spell's chain and its level as pick values, each pick against the picks so far (a
    slot's second improvement used to stack on the first). `names.chain_title` keeps a
    chain's case ("Fire Dart") for picks shown to the player.
- M5, second slice (committed `c3def96`): missing prerequisites added.
  - The replay's prerequisite blocks now carry the purchase that would meet them
    (`EventFinding.wanted`, from `Missing` records in `replay` and `identity`): the lower
    chain step or level, the earlier casting or trap in the line, a stated casting or
    skill, Dagger Proficiency for Lethal Strike, a weapon's Proficiency for Subdue, the
    armours' Mastery for Enhanced Combination, a use of another Adept ability. Needs that
    no single purchase meets ("Expertise in two armour skills", "one of: ...") have none.
  - The planner replays, adds each wanted purchase just before the one needing it, and
    repeats until nothing more is wanted; `PlanResult.added` lists them. They're added
    once up front (with the first combination), then checked for each combination.
  - Skill names the code refers to are enums (`rules/skill_names.py`: `SkillName`,
    `SkillChain`, `MasteryStep`, `chain_step`), checked against every race table by a
    test; `MASTERY_STEPS` and `BACKGROUND_LEVELS` come from `MasteryStep`.
    `state.unowned(state, purchase)` gives a missing prerequisite unless it's owned.
  - The planner's speed was discussed after M5 (user, 2026-12-25): see "M5, speed".
- M5, first slice (committed `b7bfce7`): the planner's core (`planner/plan.py`).
  - `combinations`: every race and class (multi-classes where allowed) in no guild or a
    legal guild, each subtype (Druid Sects), each exact Path a guild needs (Temples);
    Amazons and Barbarians in their class sections. 1,406 in all.
  - `plan(wish, dataset, engine, rank=None)`: each combination replays Created (in the
    guild), EarnCP and the wish list in buying order; just enough CP (replayed until it
    settles) or a target Rank. Combinations whose creation is blocked are left out.
    Results (`PlanResult`: total CP, CP, Rank, Guild Rank, blocks, warnings, notes) are
    sorted buyable first, cheapest first. About 5 s for a short list.
  - The sheet timeline's buying order moved to `character/ordering.py`, shared.
- M4b step 6 (committed `7722d0d`): the rules-change map (R155-R161).
  - `curated/rules_changes.yaml` (`rules/changelog.py`): 80 skills, castings and traps
    renamed, removed or rescaled since 2019-10-8, each with the Changelog's words. A test
    checks old names are gone and exact new names exist.
  - The replay (`character/outdated.py`): a renamed purchase is replayed as the new name
    with a note; a removed or rescaled one is kept on the timeline, refunded (0 CP, not
    owned), with a note saying what replaced it.
  - Old weapon skills (user's list, R159) move to the consolidated chain and weapon type
    ("1H Axe Proficiency" -> 1H Weapon Proficiency, 1H Sharp); a merged duplicate is
    refunded (R160); Hammer-Axes are flagged. Old Subdue Specialisation and above are
    refunded (R161).
  - Not yet: old weapon names inside a purchase's detail (a Weapon Adept "for 1H
    Axe") don't load; that's M6's save migration.
- M4b step 5, seventh slice (committed `faaa134`): conditional guild prices (R152-R154).
  - Worked out from the purchase: `SkillSelector` gains `details` (a background skill or
    Adept ability named), `max_level` and `for_castings` (a ritual / Runes skill's list,
    or an Adept's chain; it doesn't cover the castings themselves). Foresters' Tanning,
    Might's Knockback, Towers' Magic Ritual 0 for the primary school and the Healers'
    masteries (and their Advanced Training) no longer have conditions.
  - `Buy.condition_met`: the cheapest conditional offer is charged, with a note;
    unconfirmed purchases get a note offering each cheaper price. Left to confirm:
    Temples of Chaos / Anarchy damage spells, Artisans' trade-relevant skills.
  - Sheets: a recorded cost matching the conditional price is taken as confirmed
    (`LinePrice` in the report; `sheet_to_character` now takes the engine). No example
    sheet has one.

**M1: Rules data model** (`src/tl_character_creator/rules/`, Pydantic)
- Done: Race (base stats, thresholds, classes, multi-class flag), skill cost rows with
  restrictions, cost formula types, versioned `DataSet`, casting lists, guild text and the
  curated guild effects (see Progress).
- Still missing (now in M4b): trap lists, background skill tables.
- Threshold pricing (Enhance Life/Mana, Improve Standing) is the engine's job: the table gives a
  flat per-point cost, and the race gives the threshold.

**M2: Data extraction** (`src/tl_character_creator/extract/` → `src/tl_character_creator/data/`)
- Done: race cost tables, casting tables, guild pages, the curated guild YAML and its check
  (`python -m tl_character_creator.rules`).
- Still to do: a validation report (every skill in Skills (New) has a cost for every
  race/class, etc.); trap tables (M4b step 3).
- `/update-rules` regenerates the data.

**M3: Cost engine** (pure, no Qt)
- `price(item, context)`: context = race, class(es), guild modifiers (with chosen options),
  school/path/sect order, threshold progress. Order of operations: multi-class average (floor, min 1)
  → guild reduction (floor, min 1) → threshold increment.
- Chains priced cumulatively, but each step is its own purchase (so rounding and discounts apply per step).
- Tests: the rules pages' worked examples, plus cases extracted from the example workbook (M3b).

**M3b: Example-character test data:** extract the workbook tabs into a readable format
(e.g. one YAML file per character: race, class, guild, purchases, expected costs). Then delete the
workbook. Mismatches become questions for the user (outdated cost, rule change, or engine bug).

**M4: Character model** (done; see Progress): timeline events (created, buy, join/leave guild, spend MP,
adjustment), replay with validation (hard blocks vs warnings), derived stats (Life, Mana,
Standing, Rank, Death Threshold, CP/MP accounting, weapon damage, shield break).

**M4b: Finish the character model** (added 2026-12-24 from the rules review below; it must
come before M6, so the first save format doesn't need migrating at once). In this order:
1. *Fix what the code gets wrong* (done, committed `a06cf21`; see Progress):
   - Read/Write Path Runes for the Paths next to the character's own (not diagonal), and
     Artificers' Consecrate Item for them: `replay._follow` blocks both today.
   - Religious Ceremony and Consecrate Item for the character's own Path or Sect only (not
     its Principles' lists); Artificers excepted for Consecrate Item.
   - Defender ranks: the first bonuses received at each Guild Rank (officer bonuses one title
     late), bonus CP once per title, an officer changing style.
   - Multicast / Combined Prayer / Multitrap cost what was actually paid for the parts.
   - Creature / Forager Lore Mastery and above need Rank 20 / 40 / 70, with the CP already
     spent.
2. *Purchase identity* (done: `docs/PURCHASE_IDENTITY_DRAFT.md`; committed `520d6d4`,
   `b215d31`): which weapon type (1H Sharp /
   Blunt …), armour layer and Enhanced Combination pair, Adept (ability + weapon or chain),
   Favoured / Chosen Weapon (refocus changes the weapon), Cause Disease effect, background
   skill name, repeated Summon Undead Servant; no casting bought twice; and the guild choices
   `MakeChoice` can't record (Towers' chain, Temple of Freedom's picks, Amazon Fabled Enemy,
   Artificer item expertise, Illuminati picks, Paladin Vows). The cross-skill prerequisites
   (Creature / Forager Lore, Subdue, Lethal Strike, the Adept chains, Armour Adepts) come with
   it.
3. *Traps as data* (done, `2d6b607`): extract the trap tables (rows, levels, trap
   prerequisites), then check trap prerequisites and Multitrap.
4. *Kingdom Favour, Hero Abilities and permanent stat changes* (`docs/KINGDOM_FAVOUR_DRAFT.md`;
   done: `f58a0ea`, `3d3838d`, `45273a5`), designed together (see
   "Kingdom Favour" below): the KF ledger and boons; Hero Abilities from KF, Spiritual
   Influences and GM grants; Death Threshold losses, Life sacrificed, Mana / Standing put into
   items; one mechanism for refunds and re-spending (Rebirth, Flexible Fighter, a Witch Doctor
   changing school).
5. *The remaining gaps* from the review: a Background event with each background's skill
   table as data (done, `b5a078f`); Fetch / Spirit Guide companions (priced, no CP before
   Rank 5; done, `0c5bd43`); joining
   checks (5 Ranks with no guild, or a proof test), Bladesingers can't leave, the Wardens'
   choice fixed at first joining (done, `6e5040a`); titles gathered in `character/titles.py`
   (guild titles by Guild Rank, Defender titles via `ranks.py`, Towers' mage names, Druid
   tree / animal names as free text; no Artisan titles, no Knights or nobles: R144-R147;
   done, `57b672c`); Form spells need
   their school / Sect as primary (done, `530da29`); Lethal Strike / Backstab /
   Sniping against Life, Justice and Freedom (both ways; done, `530da29`); Witch Doctors' rituals from one school (done, `0c5bd43`);
   player-created castings (R148-R151; done, `18ff441`);
   the replay using `Price.conditional` (R152-R154; done, `faaa134`).
6. *Rules-change map*: skills removed or renamed by rules changes (Speed Cast, Shield
   Disarm, Throatslit → Lethal Strike, traps 0-10 → 0-5, old weapon names), kept and flagged
   (ruling 8). Needed before M6 loads older saves. Done (R155-R161; `7722d0d`).

**M5: Planner:** price a wish list for every race × class/multi-class × guild, choosing the cheapest
guild option, with notes and warnings (not taught, request, unbalanced miracles). In slices:
1. the core (`planner/`): combinations, a replayed timeline per combination, just-enough CP
   or a target Rank, results sorted (done, `b7bfce7`);
2. missing prerequisites added and listed (done, `c3def96`);
3. guild choices: each enumerated option, and free values from the wish list (done,
   `6fc304d`).

**M5b: Combat values: weapon damage, armour protection, shield breakage** (user,
2026-12-25: needed before the app is called finished; before M6, because tracking equipment
changes what a character saves). To design with the user; the rules found so far:
- *Equipment*: the character's weapons, armour pieces (by location, up to 2 layers) and
  shields, each with its type, quality (Standard / Superior / Master / Legendary) and
  material (Silver, Cold Iron, Troll Skin, Magnetic Beast Alloy). Quality raises the base:
  weapons +1 / +2 / +4 damage, armour +1 / +2 / +4 protection (or the same off the Dexterity /
  Casting Penalty instead, chosen per item), shields +3 / +6 / +12 breakage (787).
- *Melee damage* (787, 799): the weapon's base (Dagger 2, 1H 4, Club 3, 2H 7, 2H Club 5,
  Staff 6 (half-staff 3), 2H Spear 7 Sharp / 6 Blunt, Fist 1, Claws 2+; missile and thrown
  too) + weapon skill (Specialisation +2 ... Legendary Mastery +10) + Strength (+1 per level
  1H, +2 2H, +1 Claws / Fist; "limited to the base weapon damage") + quality + castings.
  No skill: total halved. Off hand without Ambidexterity: half base damage.
- *Weapon castings*: Blade Sharp / Bludgeon (+n up to the weapon's base; they do raise the
  Strength that can be added: R162), Strengthen (+n, total up to double the base), and the
  castings adding Power damage, called separately: Ice / Flame / Shadow / Chaos Blade,
  Bless, Unholy Strike and more (the full list to confirm with the user). Stacking: spells
  from one School, miracles from one Principle / Sect; the best Normal and best Power damage
  are called (797).
- *Armour* (787, 799): base per layer (Fur / Padded 1, Leather 2, Reinforced Leather 3,
  Chain 4, Scale / Banded 5, Plate 6) + armour skill (Specialisation +1 ... Legendary
  Mastery +5, "cannot exceed double the base Normal protection") + quality + Strengthen (up
  to double the base). Scale counts as Banded, 5 (R165); two layers add, + 1 with Combination (Expertise in both), + 2 with
  Enhanced Combination for that pair (Mastery in both). No skill: halved, and the Dexterity
  / Casting Penalty uses doubled armour points. Dexterity Penalty: armour points / 6, rounded
  up. Troll Skin / Magnetic Beast Alloy on 4 of 6 locations: DR 1 [Power].
- *Shields* (787, 799): breaks above 12 Normal damage, + 3 per skill step past Proficiency
  (Legendary Mastery +15), + quality, + Strengthen (+1) / Reinforce (+2) (2025 Changelog).
- *Slices* (user, 2026-12-25: a current inventory, not timeline events; armour per body
  location; the what-if maximum from the character's own castings; casting effects parsed
  from the descriptions into a draft, then reviewed):
  - 1a (done, `c10ef96`): the weapon table, the inventory, damage from base,
    quality, Favoured / Chosen, skill and Strength (numbers from the Skills page), soft
    fist damage. Claws (R169): never halved; their base comes from Claw Hand in 1b.
  - 1b-i (done, `f764ed3`): casting Effect text in the data; weapon effects
    curated from a parsed draft (R170-R173). 1b-ii (done, `ad70b1d`): the what-if
    values.
  - 1b: weapon castings: effects parsed from the descriptions into a draft (Blade Sharp,
    Bludgeon, Strengthen, Shillelagh; the Power-damage castings such as Ice / Flame /
    Chaos Blade, Bless, Unholy Strike; Strength castings; Claw Hand), a short list of
    judgement calls for the user; the what-if values with the character's own castings
    at full level and downcast to last 1 / 4 / 16 hours, with the stacking rules (one
    School / Principle / Sect; best Normal and best Power damage) and caps (R162).
  - 1c: guild and class damage sources (list confirmed, user 2026-12-25), in two parts:
    - 1c-i (done, `114e73c`), casting sources:
      - a Paladin's dedicated weapon: Superior / Master / Legendary with a permanent
        Strengthen or Bless; a cast Strengthen doesn't stack with a dedicated one
        (R179);
      - Bladesinger Mystic Blade modified to Normal damage (at most the base);
      - casting level bonuses on weapon castings: Animal Druid claws (a "chosen animal
        has claws" selection gives Claw Hand <n+1>: R178), the Towers' specialised and
        mastered chain.
    - 1c-ii (done, `e37313d`), ability rows:
      - Gladiator Points: best Normal (Normal damage and Strength) and all-Mystic rows
        (R175); not capped by the base, and raising the Strength limit (R176);
      - Berserk / Greater Rage rows: +1 / +2 Strength categories on the skill (R177);
      - Favoured / Chosen bonus converted to Mystic in the Power row (R180), the
        Strength limit keeping it (R181).
    Already covered: the Bear Druid's Strength (a stat bonus), Artisan-made and Defender
    CO equipment (quality in the inventory). Left out: Creature Lore and the Humacti's
    undead lore (bonuses against particular creatures).
  - 2a: armour, in two parts:
    - 2a-i (done, `614f5ad`): the armour table (The System page), armour pieces in the
      inventory (body locations, quality split between protection and lower Dexterity /
      Casting Penalty), protection per location: base and quality, skills by layer
      (the better assignment when one armour skill covers both layers) capped at double
      the base, Combination / Enhanced Combination, an unskilled piece halved (R188),
      at most 2 layers; Toughness, and guild armour (R189).
    - 2a-ii (done, `c6a51b8`): the Dexterity and Casting Penalties (metal: R187; the same armour points:
      R190; Manoeuvre in Armour, Transcend Armour), effective Dexterity, Troll Skin /
      Magnetic Beast Alloy DR.
  - 2b: armour castings, in two parts:
    - 2b-i (done, `4d5e5f2`): their effects as curated data (Strengthen on armour: R191; Iron / Bark / Fur
      Skin, Mystic Armour, Harden, Eye of the Storm; Fire / Storm Skin; Displacement,
      Camouflage, the Immunities; the Forms' options: R192; Toughness and Dexterity
      castings; Transcend Armour; conditional ones as notes: R193), and the review of
      every candidate.
    - 2b-ii (done, `bd06954`): the armour what-if with the character's own castings at full strength and
      down-cast: one School / Principle each, each group's best value (R194), the best
      of physical, spells and miracles; armouring castings' Dexterity Penalty (the
      worse taken); Toughness / Dexterity castings with the skill (the best cast);
      Strengthen on the suit; the Animal Druid's Fur Skin penalty; the Bladesinger's
      Mystic Armour trade.
  - 3: shields, in two parts:
    - 3a (done, `d785edc`): shield breakage on the sheet: the base 12 (The System page),
      quality, the shield skill steps (Skills page); shields in the inventory by area
      (size from it: R205), with a warning when a large shield needs more Strength
      (R203); no Proficiency, no use.
    - 3b (done, `e87759a`): shield castings in the what-if: Strengthen's own +<n> (R202), Reinforce
      curated from the Player Created Castings page for a created casting of that chain
      (R204; armour too), only the better one counting (R206, R207).
  - Later, for the planner: choosing which armour to wear (a helmet left off) to
    minimise the Dexterity Penalty.
- *Settled* (user, 2026-12-25): quality counts in the base, so it raises every cap measured
  from it (R163); the old Changelog cap on Strengthening shields is gone (R164).
- *Active castings: a what-if panel* (user, 2026-12-25, to try): the sheet shows the values
  with the castings the player picks. It should answer both "the most possible" (the
  highest castings the character could have on) and "what it would be if the castings are
  downcast to last an hour / four hours / sixteen hours". Not timeline events. Down-casting
  (797): a 15-minute casting dropped 1 / 2 / 3 / 4 steps down its chain lasts 1 / 4 / 16 /
  64 hours; steps count the chain's entries, not levels (Triple Strength -> Double Strength
  for 1 hour, Strength for 4); touch castings only drop to touch ones, ranged to ranged.

**M5c: Fixes from the second code review** (2026-12-27; before M6; done). In this order:
1. *Bugs*, each with a test that fails without the fix (done, committed `5263f10`;
   2026-12-27). Notes on how each was fixed:
   - The what-ifs score "cast nothing" in every row and show a row only if it adds
     castings (or, at full strength, an ability), so a casting worse than none (one
     displacing a stronger Permanent casting) isn't shown; armour ties go to the row
     with more notes (a Bless on a person). `stackable` keeps every Permanent casting
     and tries each casting of the same chain cast and not.
   - `inventory.where_it_acts` decides where an item's casting acts (R237 reworded);
     the sheet's equipment check reports a Permanent one an item can't hold.
   - Unknown inventory kinds are left out of the state (`CharacterState.unknown_items`)
     and reported by the equipment check. `SkillPurchase.level` is at least 0; a Create
     Trap level with no traps is an `unknown_name` block (`CostEngine.target`).
   - Surcharge reductions are the one due at the Guild Rank taken
     (`Membership.reductions_due`; R102 corrected).
   - `CostEngine._list_matches` is the one rule for a skill bought for a list (the
     selectors' lists and `own_primary_school`), used by `covers` and
     `_for_castings`.
   - Not done: missing on-joining guild choices aren't flagged for anyone (a Warden
     without the Wardens' training choice simply gets neither list); the planner
     doesn't offer an Archer the Wardens' choice.
   The bugs:
   - Weapon and armour what-ifs: a Permanent casting stays on in every row, so a
     casting from another School / Principle bounces (797, "Stacking Weapon
     Spells/Miracles"); a cast casting of the same chain displaces the item's (797,
     Cedric's example, which fails today).
   - An item-target casting (e.g. Flame Blade, Target: Weapon) can't be embedded
     permanently in an item it can't target (72, "Permanent": "a permanent Ice Blade
     cannot be embedded in an item that is not a weapon"): a sheet problem, and it
     acts on nothing; today a ring's acts on every weapon. R237's "a worn item's ...
     acts on the user" to be reworded to the page's rule.
   - Crashes: Create Trap level 6 or more (`rules/prerequisites.py`), and a negative
     `SkillPurchase.level` is priced; Battle / Scouting Tuition naming an unknown skill;
     an inventory weapon or armour name the rules don't have (the sheet crashes; it
     should be a problem).
   - Circle / Druid surcharge reductions are numbered by how many were taken, so a
     lapsed one (nothing eligible at that Guild Rank) makes later ones warn (488,
     Sy's example, which fails today).
   - A promotion to a lower or equal title is accepted; a change to the character's own
     Path counts as a change.
   - "Primary school only" training (Towers, the Wardens' magic option) isn't enforced
     for Magic Ritual: `CostEngine.covers` ignores `own_primary_school` for a skill
     bought for a list.
   - Armour what-if rows are labelled "best for ... damage" (`BestFor`).
   - Rebirth / True Rebirth removing a free skill is blocked: it cost nothing (R238;
     a removed free skill still uses up its choice, as today).
   - An Archer whose other branch is the Wardens must make the Wardens' on-joining
     choice of magic or miracle access, like a Warden (R239); today they get neither.
2. *Save-format models* (done, committed `8b014f3`). Saved events keep their
   fields; what changed is how the code holds them:
   - `JoinGuild` takes `GuildJoining`'s fields (guild, subtype, choices); a current
     `Membership` is built by `Membership.joining` (creation, joining, a class
     section's choice) and gives the engine's view with `priced(guild_rank)`;
     `FormerGuild` is that `GuildMembership` on leaving plus the Rank. The planner
     builds its memberships in one place (`_context`).
   - One `Influence` model: `GainInfluence` and the sheet's `InfluenceEntry` take
     its fields, `InfluenceHeld` holds it. `HeroAbilityHeld` holds the
     `HeroAbility` (its tier and parameters all told); `HeroAbilityEntry` takes
     its fields.
   - Weapons, armour and shields share `_Equipment` (name, quality, castings, the
     label's quality).
   - `CharacterStats.armour_normal` / `armour_power` are gone: guild armour in force
     is on the armour sheet; conditional guild armour stays a conditional bonus.
   The original plan for this step: one guild-membership shape
   (`GuildJoining`, `JoinGuild`, `Membership`, `FormerGuild`, `GuildMembership`); one
   model each for an Influence and a Hero Ability (now event, held record and sheet
   entry); a base model for inventory items; `CharacterStats.armour_normal` /
   `armour_power` dropped (a second guild-armour rule, read only by a test).
3. *Tests* (done, committed `763ccb8`; done before step 2, user: faster, better
   tests help every later step). `tests/` is a package: session fixtures (`data`,
   `curation`, `engine`, `replayer`) in `conftest.py`, the builders in `helpers.py`
   (about 900 lines of copies gone); folders mirror the source packages
   (`rules/`, `extract/`, `engine/`, `character/`, `combat/`, `sheets/`, `planner/`);
   `test_character.py` / `test_character_rules.py` split by topic (`character/
   test_replay`, `test_guilds`, `test_ranks`, `test_stats`, `test_prerequisites`,
   `test_schools_and_paths`); every test function has a docstring (189 added); new
   tests for the data set round trip (`rules/test_loading.py`: the bundled files are
   exactly what the writer writes), the snapshot tools (`extract/test_tools.py`: the
   converter, the change report, `PREREQUISITE_GAPS.md` up to date, the empty
   effects draft), an agreed cost, an adjustment counting for Rank, a change of Path
   to Nature and a demotion with a pending title. 669 tests in about 24 s (was 658 in
   about 30 s); branch coverage 94 % (was 92 %). Left for the fuzz tests (Later): the
   error branches a saved file can reach. The original plan for this step:
   shared session fixtures in `tests/conftest.py` (`engine`, `replayer`,
   `curation`; copied into 25-29 files today) and a helpers module for the builders
   (`play`, `buy`, `spell`, `castings`, `checks`, `sheet`, `what_if`); then folders
   that mirror the packages (rules, engine, character, combat, sheets, planner),
   splitting the catch-alls (`test_character.py`, `test_character_rules.py`) and
   gathering combat tests spread by build slice; docstrings on the 174 test functions
   without one. Coverage gaps: `Buy.cost_override`, `Adjustment.counts_for_rank`, a
   change of Path to Nature, a pending rank title dropped, the data writer
   (`rules/loading.py`, a round trip), the extract tools, and the error branches a
   saved file can reach.
4. *The what-if skeleton* (done, committed `07f4e3b`). In `whatif/castings.py`:
   `WhatIfCase` (duration, best for, castings, abilities), the base of `WeaponCase`,
   `ArmourCase` and `ShieldCase`; a generic `Variant` for an ability's ways; `ranked`
   (side by side, then only the rows that add to the plain sheet) and `row_duration`;
   `best_line` / `best_cast` (one "best cast", a skill step or Strength by its number)
   and `cast_step` (a cast skill step, if higher than the character's own: weapons
   and shields). Where an item's casting acts is `Known.applies_to` / `on_person`
   everywhere (step 1's `where_it_acts` made the special cases unneeded). Not done:
   the Paladin's dedicated weapon stays its own line in `combat` (not a Permanent
   item casting): as one, the one-Principle rule would make another Principle's
   miracles bounce off it, which R179 and the page's example don't have, and its
   casting's number (the ability's level plus a bonus) needn't be a list entry.
   The original plan for this step: one routine for the weapon, armour and shield what-ifs
   (variants, ranking rows, the plain sheet), one "where does an item's casting act"
   check, one "best cast" (written five times); the Paladin's dedicated weapon as a
   Permanent item casting.
5. *The other merges* (done, committed `8cd5dc0`):
   - Lookups: `DataSet`'s nine name lookups share one helper (`_named`); `Curation`
     has `group`, `adept`, `hero_ability` and `effects_of` (the hand-written searches
     use them). Not indexes: tests copy the data set and curation with `model_copy`,
     which wouldn't rebuild one.
   - `CastingList.entries`, `has`, `has_chain` and `locate` (twelve hand-written walks
     of lines and entries); `CharacterState.skills` and `highest_level` (the held
     skills filter, and the two `highest_level` / `ritual_level`); a casting
     purchase's `order` (three copies of `order_list or base_list`).
   - Rules facts named once: `CP_PER_RANK` / `rank_of` (`rules/characters.py`),
     `ARMOUR_LAYERS` (`rules/equipment.py`), `MOST_FAVOURED`, `LONGEST_STEPS_FIRST`,
     `RITUAL_SKILL` (`rules/castings.py`); the Healers' healing chains each written
     once (YAML anchors); a test that `skill_groups.yaml`'s whole-family groups agree
     with the enums.
   - Leftovers and dead code gone: `ordering.HIGH_LEVEL`, `created.RITUAL_SKILLS`, the
     sheet reader's copy of `ORDER_SKILLS` and raw "Read/Write", `combat.
     weapon_damage`, `_SkillStep.step`. The Kingdom Favour ledger is on the
     character sheet (`CharacterSheet.favour`), as it was meant to be. Kept:
     `with_surprise` (a total the GUI will show), `miracle_lists`.
   - `check_casting_effects` (stale quotes, uncurated candidates) is part of
     `check_curation`, so `python -m tl_character_creator.rules` and `/update-rules`
     report it; the tests use it.
   The original plan for this step: indexed lookups on `DataSet` (nine copies of one loop) and
   `Curation` (none today: about ten hand-written searches); `CastingList` entry / chain
   helpers (12 sites); one "held skills named X" filter and one `highest_level`; one
   order-list function (three today); rules facts written more than once (10 CP per
   Rank in six places, two armour layers, two Favoured Weapons, the Healers' chains four
   times in YAML, `skill_groups.yaml` repeating enums); leftovers of the first review
   (`ordering.HIGH_LEVEL`, `created.RITUAL_SKILLS`, `ORDER_SKILLS` in `sheets/sheet.py`, a
   raw "Read/Write"); dead or test-only code (`combat.weapon_damage`, `with_surprise`,
   `_SkillStep.step`, `favour_ledger`, `miracle_lists`); casting-effects curation in
   `check_curation`, so `/update-rules` reports it.
6. *The examples register as data* (done, committed `ea3fc1e`).
   - `rules/examples.yaml` is the register: one entry per example (page, opening
     words, a fingerprint of the text, status, tests, note, doubt); `docs/EXAMPLES.md`
     is generated from it. `extract/examples.py` reads the examples off the current
     pages (one repeated word for word, 799's Extend Range, is one entry); `python -m
     tl_character_creator.extract.examples` lists the new, changed and gone ones and
     rewrites the document (`/update-rules` runs it). `tests/extract/test_examples.py`
     fails on an example with no entry, a reworded one, a gone one, a named test
     that doesn't exist, or a stale document.
   - Tests for the 30 untested and 38 partly tested examples (three agents, by
     folder): 116 tested, 15 partly (the rest of each isn't modelled: e.g. modifying
     rituals, Groats, splitting a Life Shield, off-hand damage), none untested or
     failing; 741 tests in about 27 s.
   - A bug they found, fixed: a weapon what-if row with a spell's and a miracle's
     Power calls (Caffrey's Bless 3 and Ice Blade 2, 797; Grazer's Flame Blade 2 and
     Bless 4, 787) tied with the miracle's row and lost; ties now go to the row with
     more Power calls.
   - A Magic / Miracle Adept needs a casting of its chain ("you just need to know
     Entangle(R)", 799): without one, the chain's first entry is a missing
     prerequisite (user, 2026-12-27).
   - `CLAUDE.md`: every change to tests is reflected in `rules/examples.yaml` (user).
   The original plan for this step: `docs/EXAMPLES.md` becomes a checked file, with a
   test that every example on the current pages has an entry (so `/update-rules`
   flags new or changed ones), as curated casting effects check their quotes; then
   tests for the untested and partly tested examples.

**M6: Persistence:** YAML save files (Pydantic models) with `schema_version` and `rules_snapshot`,
re-priced on load, with migrations for older save versions (started 2026-12-27). A probe
found the timeline (`Character`) already round-trips through YAML: only
`StatPurchase.bought_before` changes, and the replay works it out. Decisions (user,
2026-12-27):
- The file records the totals at save time (CP earned, bonus CP, CP spent, Rank with its
  decimal place, e.g. 43.6; rules broken, warnings not yet approved), for information only: never used for pricing. Loading
  says which rules snapshot the file was saved under and what changed since.
- Turning a hand-written sheet (`tests/characters/`) into a save file is for the tests
  only (the golden saves), not a user command yet.

In this order:
1. *The save file* (`saves` package): a header (format version, the app version that
   saved it, the rules snapshot, the saved totals) and the character. Compact YAML: fields
   at their default left out, but every union's tag (`type`, `kind`) kept
   (`loading._dump` extended to nested models, not a second dumper); multi-line notes as
   YAML blocks. Loading gives readable errors (bad YAML, a field that doesn't fit, a file
   from a newer app) rather than exceptions, migrates older formats step by step (none
   yet: the framework is tested with a stand-in), replays, and reports the changes since
   saving. Done (2026-12-27, committed):
   - `saves/files.py`: `SaveFile` (`format_version`, `saved_by`, `rules_snapshot`,
     `saved_totals: Totals`, `character`); `save_file` / `save_text` /
     `save_character`, `read_save` / `load_character` / `loaded` (a `Loaded`: the save,
     its replay and `changes`, e.g. "CP spent: 407 when saved, now 411"). Errors are a
     `SaveError` listing problems such as `character.events[5] (buy).purchase
     (skill).skill: Input should be a valid string`; an unknown event type lists the
     known ones.
   - `saves/migrations.py`: `SAVE_FORMAT_VERSION = 1`, `MIGRATIONS` (empty), `migrate`.
   - `rules/loading.py`: one YAML writer (`yaml_text`, `write_yaml`, used by the data
     set, the examples register and the casting-effects drafts), multi-line text as
     `|` blocks (the generated data set's descriptions now read as paragraphs: layout
     only), `parse_yaml`, and `compact` (was `_dump`) working at every depth.
   - Bug found by the round-trip test: a `MakeChoice` naming a choice the guild
     doesn't have was blocked but left an empty entry, which crashed every later
     purchase; it's now forgotten (`guilds._restore`).
   - The 13 transcribed characters save and load with no changes (a probe; the golden
     test is step 2).
2. *Golden saves*: each transcribed character in `tests/characters/` saved (by a test
   tool, from `sheets/timeline.py`) to `tests/saves/golden/`; a test loads each and
   checks its totals still match. `/update-rules` regenerates them after a new snapshot
   and reports the changed totals.
   Done (2026-12-27, committed): `tests/saves/golden.py` (`python -m
   tests.saves.golden` rewrites only the saves whose totals or character changed,
   says how, and removes those with no sheet; so a file's `rules_snapshot` is the one
   its totals last changed under); `tests/saves/test_golden.py` (a save per sheet, its
   totals, its timeline the sheet's, the tool's report). Timelines are compared by
   their saved form, since `StatPurchase.bought_before` isn't saved. `SHEETS` /
   `sheet_files()` moved to `tests/helpers.py`. `/update-rules` and `CLAUDE.md` say to
   report changed totals to the user before regenerating. When the save format
   changes, an old golden file is kept as a migration test.
3. *Fuzzing the loader* (the "fuzz-test free-text fields" item below): a saved file with
   any strings in its free-text fields loads to findings or problems, never a crash.
   Done (2026-12-27, committed), with Hypothesis (a dev dependency; chosen over
   coverage-guided byte fuzzers such as Atheris because it can change one field of an
   otherwise valid file, so examples reach the replay, and it shrinks a failure to
   its smallest form):
   - `tests/saves/free_text.py` finds every free-text place in a file's data by
     walking it with the models (a `str` field, or a `dict[str, ...]` key; named by
     the class declaring it, e.g. `_Event.note`): 61 fields in all.
   - `tests/saves/samples.py` (moved from `test_files.py`): the sample with every
     event type and item kind now reaches all 61; a test keeps it so.
   - `tests/saves/test_fuzzing.py`: each golden save and the sample, with one to
     three places given any text, odd text, a real name in the wrong place, or a
     near miss of the original; the file loads or is refused (`SaveError`), and a
     loaded one saves again unchanged, replays, and gives its stats and character
     sheet. Profiles (`tests/conftest.py`): 5 examples per file normally, `search`
     300, `fuzz` 2000.
   - Crashes found and fixed, each with a test: an unknown race or classes at
     creation is now a `SaveError` on loading (it was a `ValueError` or `KeyError`
     from the replay); `unknown_name` now also checks a combined purchase's own skill
     and the list a purchase counts towards (`order_list`: a casting's `order_list`,
     a Runes or ritual skill's list), which replaces its hand-written Runes check;
     Multicast / Combined Prayer / Multitrap bought as a plain skill is refused by
     `engine.target` (it raised `ValueError` in pricing).

**Later: export** (user, 2026-12-27): write a character's stats out in a condensed,
easily read format, separate from the save file. The user will provide template
examples.

**M7: GUI (PySide6):** character editor (skill browser by category, live totals, warnings panel,
character sheet), then the planner view. Qt models wrap the engine; no rules logic in widgets.

GUI design so far (user, 2026-12-27), from the user's paper sketch (not committed) and a
clickable HTML mockup, `docs/mockup.html` (open it in a browser; a made-up example
character, with the spell lists embedded from the rules data):
- **Window:** File menu; a summary strip (Name · Race · Class · Guild on the left; Rank, CP
  spent / earned and unspent on the right; under them Life, Mana, Standing, Death
  Threshold, Willpower, Toughness, Dexterity). The summary is read-only and edited in a
  *Basics* tab (name, race, class / second class, guild and Guild Rank, background, CP
  earned). Left: tabs. Right: a tabbed character sheet. A splitter between them can be
  dragged (with a "widen sheet" button). Proposed, not yet agreed: a *History* tab
  (the timeline) and a status bar naming the rules data set.
- **Left tabs:** Basics, then one per skill-page category (Weapons & Shields, Armour,
  Physical & Mental, Medical, Magic, Miracles, Knowledge, Subterfuge, Manufacture).
  *Magic* holds the school order, each school's Magic Ritual ladder and its spells, then
  the Magic skills; *Miracles* the Path, its Religious Ceremony ladder and its miracles,
  then the Religious skills. Chains show as ladders of levels: click a later level to buy
  every level up to it, click an owned level to remove it and those above. Restricted,
  Ref-request and Rank-locked levels are marked.
- **Armour tab:** a grid of worn pieces and castings by body location (which layer gives
  what where), plus the armour skills.
- **Sheet tabs:**
  - *Defence*: the body diagram as drawn (Left Arm on the screen's left), each location
    expandable to its layers; Life, Death Threshold, Willpower, Toughness, Dexterity; the
    casting penalty only when the character has castings or ritual levels; the Dexterity
    Penalty only with Dexterity or Manoeuvre in Armour; switches for protective castings.
  - *Weapons*: a card per weapon skill with damage and switches for known weapon castings.
  - *Spells* / *Miracles*: an *Instant* view (one row per known line at its highest
    level, grouped by school / Principle, type or level; type filters using the rules'
    own type definitions; search; compact mode; flows into columns when wide) and a
    *Ritual* / *Ceremony* view: per school or Path with a ritual level, every line as a
    row of levels coloured by casting damage at that ritual level (none, 20 Life, more
    Life and Death Threshold, beyond twice the level: can't be scripted), R240. No casting
    penalty in rituals (R241). Researched (player-created) castings show in both views.
- **Findings:** a bar at the bottom of the sheet with counts and the most serious finding;
  it opens into the list, and opens by itself when a block-level finding appears.
- **Left out:** unskilled rituals and ceremonies (user, 2026-12-27). **Later, maybe:**
  recording ritual scripts above level 10.
- Open: where the Planner lives.

M7 steps (proposed 2026-12-27; each ends with passing checks and is left for review):
1. **The window and the plain skill tabs** (done, 2026-12-28, after the user's review
   and a code review). `gui/` package: PySide6
   Essentials as a dependency; `python -m tl_character_creator.gui [FILE]` (and the
   `tl-character-creator-gui` script). Qt-free modules, tested without a display:
   `session` (the character being edited: every edit adds events at the end of the
   timeline or removes events, then replays; undo / redo; open / save via `saves`),
   `catalogue` (each category of the race's table as ladders: a weapon chain per
   weapon type, an armour chain per layer, levelled skills by level, Strength's steps,
   single skills; threshold stats as point counts; prices from the engine for the
   timeline's end; engine blocks lock a step, warnings mark it), `view` (summary strip,
   findings sorted block / warning / note). Qt: the main window (File and Edit menus,
   summary strip, Basics tab with the name and CP earned, a skill page per category,
   splitter, sheet tabs as placeholders, findings bar that opens on a new block,
   status bar with the rules snapshot). Rows needing more than a ladder are listed as
   "not in this tab yet". The window tests run offscreen; they need Qt's system
   libraries (libGL, libEGL, fontconfig, xkbcommon ...).
   CP earned (user, 2026-12-28): set directly in Basics, not added as "earned" events.
   It sets the creation's CP (CP earned later in a file still count), so every
   purchase is checked against the total and an overspend clears when CP are raised;
   `EarnCP` at the end of the timeline would leave earlier purchases overspent. Window
   and dialogs have a border, and the splitter a visible line (user's review notes).
   Dialogs and messages are cards drawn over the dimmed window (`gui.dialogs`), not
   windows of their own: under WSLg a dialog window neither took focus nor flashed.
   A card takes focus, flashes and beeps when clicked outside, Enter / Escape; menus
   are off meanwhile; flows that need an answer (unsaved changes before New, Open or
   closing) continue from its signals. Only the file pickers are separate windows.
   The window border is drawn inside the window (the frame is the window manager's),
   so it has no top edge, which showed as a line under the title bar.
   Code review fixes: a failed save is reported on a card; an edit still being typed
   in Basics is taken in before Save, New, Open and closing; Tab stays inside a card;
   a card focuses its first field (or button); the Name field follows Undo; a skill
   page keeps its scroll position and focused step across a refresh (Basics isn't
   rebuilt); Save as adds ".yaml"; ladder steps also show the replay's own checks
   that don't change the state (prerequisites outside the ladder, Path
   restrictions, identity / limits), e.g. Creature Lore locked until Recognise
   Creature Specialisation. `MasteryStep.short` gives the steps' short labels.
2. **Approving warnings and jumping from findings** (done, 2026-12-28): each
   warning in the findings list has Approve (the check is added to its event's
   `approved`, so it's saved and Undo takes it back); approved warnings are listed
   after the rest, greyed, with Withdraw. Show on any finding goes to its event's
   step on its tab (scrolled to, focused, flashed); a stat point shows the stat's
   row, an event that buys nothing shows Basics, and a purchase no tab offers yet
   (e.g. a spell) is said so in the status bar. The findings list is its own module
   (`gui.findings_panel`). Code review fixes: an approval is saved per event and check, so
   findings of one check on one event are one row; an approval no warning needs now
   (e.g. an overspend approved, then CP raised) is listed as "not needed" with
   Withdraw; the list keeps its scroll position and focus across Approve /
   Withdraw; Show on a stat focuses its points (its +1 may be disabled); flashing
   is one helper (`gui.flashing`) whose timers stop with a deleted widget (a
   refresh during a flash raised "already deleted" errors). The character sheet and the
   findings are a vertical splitter (user): closed, the findings are their bar;
   open, they can be dragged to any height, and reopen at the height last dragged
   to (240 px at first).
3. **Basics and History** (done, 2026-12-28; user's choices):
   background and Path (set on the creation); the guild on a card (player guilds,
   alphabetical, the Defender branches as "Defender - Guards" and so on;
   a Druid's subtype; the choices made on joining, their options filtered by class;
   later choices are step 5), asked each time **from creation** (the creation's
   guild: every purchase re-priced; later joinings and leavings go) or **from now
   on** (left and joined at the end of the timeline); **Guild Rank** settable: the
   session moves CP from before the joining to an "earned since joining" event just
   after it (a creation's guild becomes one joined just after creation), so
   purchases at the end still see all the CP; an OutKingdom character's class
   section stands in for a guild. No MP field (CP earned covers it). The
   **History** tab, editable: every event with its title (the creation's naming its
   guild, a leaving the guild left), its cost, the CP spent so far (no Rank column:
   with CP earned at creation every event is at full Rank; user) and its findings;
   Show, Move up / down, Remove (not the creation). Points of one stat bought one
   after another share a row (e.g. "Bought 12 mana points"; user), which moves and
   is removed as one; rows are numbered, not shown by event index. Findings merge
   the same way: one row per check for a run of stat points (e.g. one overspend,
   with the last point's total), approved or withdrawn on all its events at once. Skill pages are worked out and built when first shown (tab
   labels use a quick owned count, `catalogue.owned_counts`), so a refresh builds
   only the tab in view (the GUI tests went from about 21 s to 6 s). `EventResult.rank` (the Rank
   before an event) is new, for setting Guild Rank. Kingdom Favour later.
4. **Magic and Miracles tabs** (done, 2026-12-28): the race
   table's Magic and Religious tabs show castings one list at a time: a row of
   lists to choose (schools in the order learnt, with their surcharge, ritual level
   and purchases, then the other schools open to the character, a closed one
   marked; for miracles the Path's own list and its Principles, or for Nature the
   Sects), then the chosen list's Magic Ritual and Enchant Item levels and its
   Runes (for miracles the Path's Religious Ceremony, Consecrate Item and Runes,
   with the Runes of the Paths beside it), then its castings line by line, each
   line a ladder (labelled by power, e.g. Fire Dart 2, 4, 6, with each casting's
   level), with a guild list's lines under the list it extends while in the guild.
   A purchase from a list not in the order yet is priced as the replay prices it:
   on a copy of the state with the list added (so the first school's price, a
   closed school's block). The Religious tab has the Path picker (the creation's
   Path, as in Basics); Show on a casting chooses its list first. The window
   remembers each tab's chosen list. The Defender branches show as "Defender -
   Guards" in the summary and Basics too (user). Review notes (user): the
   Religious tab is titled Miracles (`catalogue.TAB_TITLES`); a list's button
   says "blocked" and its tooltip why (the replay's order findings on its first
   casting, e.g. a school closed by its opposite, a miracle list outside the
   Path), or where it stands in the order; Show scrolls to the step once the
   page is laid out, after the place a refresh puts back (Show on a spell while
   its tab was showing put the old scroll position back over it). Not here yet: Circle / Druid
   surcharge reductions and a Witch Doctor's change of school (events of their
   own), Multicast / Combined Prayer, the Adepts (step 5).
5. **Rows needing a choice** (done, 2026-12-29): Adepts, Favoured / Chosen Weapon, Subdue, background
   skills, traps, Enhanced Combination, Multicast / Combined Prayer / Multitrap, and
   guild choices made after joining. User's choices (2026-12-29): each such row
   lists what's owned as removable buttons and has an "Add..." card (as the guild
   card) with the row's form and the price; guild choices after joining are listed
   under the guild in Basics (each choice the guild offers now, made or not, with
   Choose... / Change; they're events, so in History too); one step, one review.
   Reviewed (2026-12-29). `gui.choice_rows` (Qt-free) lists what's
   owned of each row and what its card offers: Adept abilities by level (a Weapon
   Adept's weapon types less those its rules exclude, e.g. Disarm not for Fist or
   Claw; a Magic / Miracle Adept's chains among those known), Favoured / Chosen
   Weapon styles with a chain (the weapon's name optional, a warning without it),
   Subdue's melee types, background skills from the data with their levels, the
   trap table lowest level first, any two armours, and for Multicast / Combined
   Prayer / Multitrap the spells / miracles / traps owned (two or more ticked).
   `gui.choice_form` is the card: the purchase priced as the replay prices it
   (`catalogue.offer`), Buy only when it can be bought (`ModalSheet.set_enabled`;
   Enter doesn't press a disabled button). `gui.guild_choices` lists the guild's
   choices after joining with the picks made since joining, on offer or not yet
   (from Guild Rank / Rank, for the class); `gui.guild_choice_form` asks for the
   option and the value (free text, a number, a chain known, or a skill of the race
   table or a chain known); Change... replaces the pick's event in place
   (`Session.replace`). Not here: a value naming a level of a list's spells (a
   Temple of Freedom pick may), group choices made on promotion (a Defender
   officer's style), and how many picks are due (the replay's findings say).
   Fixes: a step's label was cut short when the label, not the cost, set the
   button's width ("Pr..."): room for the measured width's rounding; Qt hands back
   list values as its own types (a weapon type as a plain string), so the card
   keeps them itself. Adepts and Lethal Strike are bought again and again (each
   purchase one use per hour, `REPEATABLE_ROWS`; user, 2026-12-29): the card prices
   another use rather than "owned already" (`catalogue.repeatable`), says how many
   are owned, and the replay's counted prerequisites apply (a second Through needs
   a second Piercing; True Strike a use each of Undodgeable and Through). Lethal
   Strike is a choice row too (no form: one more use), not a ladder of one. Uses
   of one thing are one entry, not a button per use (user: rows of many Adepts
   grew too long): "Disarm, 1H Sharp" with its count and cost, - (removes the last
   use bought) and + (one more at its price, off with the reason when blocked,
   e.g. a Through with no Piercing to match; `choice_rows.Uses`, priced by
   `catalogue._priced_uses`); "Add..." for something not bought yet. Uses are the
   same thing by row base name, level and detail, whichever name the row was
   saved under. The - and + are centred on the entry's frame. A second Favoured /
   Chosen Weapon of the same style may be bought unnamed (R242: it may be another
   weapon, e.g. two swords used ambidextrously; `identity.buyable_again`, which the
   card uses too); the same named weapon twice is still a repeat, and the card says
   a second weapon needs its own name. Once Lethal Strike has a use, its row has no "Add..."
   (nothing else to choose; its - / + remain). Lag fixed (user): a click rebuilt
   the window by taking the old skill pages out, and with the wrapping tabs each
   removal of the page on show showed (and built) the one before it, so a click on
   a late tab built nearly every page (about 950 ms); Basics is shown while they
   go, so only the page on show is built (about 200 ms with a replay); tab titles
   are measured without working out their place in the row. Review (user,
   2026-12-29): Subdue offers only melee types the character has the Weapon
   Proficiency of (Skills: "must have the appropriate Weapon Proficiency"); a row
   whose card would offer nothing (Subdue with no such Proficiency, a Magic /
   Miracle Adept with no chain known, Multicast etc. with fewer than two things to
   combine) has its Add... off, saying why (`ChoiceRow.closed`). Create Trap is the
   trap table as a level grid ("Traps" section on Subterfuge), not a list on a
   card; a level grid has only as many columns as its highest level (traps 0-5);
   mastery steps in a line are labelled short (Disable Trap: Prof, Spec ...). The
   Magic page no longer scrolls far past its end: a level grid's least height is
   its shortest layout, not one cell wide. Combination follows the page (user):
   one purchase, its armours not named; it and Enhanced Combination wait for two
   armour skills at Expertise / Mastery (already the replay's, R120), so
   Enhanced's Add... is off until then and its card offers only armours at
   Mastery (`identity.armours_at`). The Magic / Miracle Adept card offers only
   chains an ability can apply to (`choice_rows.adept_chains`, from the castings'
   ranges and types; Ritual Only castings never): Self To Touch a self only
   casting; Touch to Range a touch one, or a self only one with Self To Touch
   bought for the chain; Extend Range one at 20', or reaching it by those; Swift
   and Undodgeable offensive at 20' (user: a proxy, the data doesn't mark
   dodgeable or area of effect; to revisit); the rest any. The card's check only:
   the replay doesn't check an Adept's chain against its ranges (see LATER). Free
   background levels (user: they always cost 5 CP): the Background Skills card
   lists the background's skills first and offers a level free (ticked) while one
   can be ("Free background skills ... must be ones their background has access
   to", 4 up to Rank 10, one more every 10 Ranks: Backgrounds), or says why not (no
   background chosen, another background's skill, all used); taken free, it's a
   `GrantFree` from the background (the replay's checks were already there), and
   it can be removed like a bought level (other grants can't). Code review
   fixes: Enhanced Combination's Add... counted armour names, so one armour at
   Mastery on both layers kept it off; a guild list's chain (Illuminati's Sun Dart)
   was offered for an Adept under the list it extends, where it isn't, so it was
   always blocked: it keeps its own list now; the Background card's summary didn't
   follow the Free box when the skill changed; Disable Trap "is not a trap"
   (Scouting Lore): Multitrap doesn't combine it, and the replay blocks one that
   does (`rules.castings.DISABLE_TRAP`, `identity.is_trap`); the guild choice card's
   Choose is off until the pick is complete; a pick's typed text is shown as plain
   text; `identity.trap_purchase` and `chain_step` are reused, not copied. Guild
   choices for one part of a guild (user): a choice may name `subtypes` (empty:
   any member); the Druids' animal and claws are Animal Druids', the season
   Seasonal Druids'. Basics lists only the member's subtype's, and the replay
   blocks a pick of another's (and doesn't record it). A Gladiator's Daily
   Power Armour (user): a number in Basics, not a list of picks; setting it takes
   out the old settings and puts the new one at the end of the timeline (priced with
   the stats as they are; one change: `Session.remake`; 0 is none), with its cost
   beside it ("costs 5 of 8 Gladiator Points"); setting more than the Gladiator
   Points pay for (from Willpower, Toughness and Dexterity: 517) is a warning
   (`gladiator_points`, R232's problem made a finding). Joining a guild from creation
   drops what belonged to another guild (user: a Gladiator's Daily Power Armour
   stayed in History after changing guild): guild choices, promotions and
   demotions, surcharge reductions, a title's name and the guild's free skills
   (`session.GUILD_EVENTS`), each belonging to the guild the character was in when
   it happened; the same guild keeps them, and joining from now on keeps the old
   guild's (they applied then). A group's promotions, demotions and choices carry
   over between its guilds (user: a Guard's Corporal stays a Warden's).
6. **The sheet's Defence and Weapons tabs** (done, 2026-12-29): body diagram with layers, armour grid and
   inventory, weapon cards, the what-ifs. User's choices (2026-12-29): the inventory
   is edited on the sheet tabs (Defence: armour pieces, shields and worn items;
   Weapons: weapons), each list with an "Add..." card and Edit / Remove, so the
   numbers change beside what's edited; the what-ifs are the engine's ranked rows
   (the plain value first, then each duration's best castings and abilities in use),
   a row clicked shown on the body diagram or the weapon card, not a switch per
   casting (that would repeat M5b's stacking rules); one step, one review.
   Reviewed (2026-12-29). `gui.sheet_view` (Qt-free) works out both
   tabs: each location's Normal and Power protection with its make-up (each layer,
   marked when worn without its skill, then Combination, guild armour, Toughness),
   the penalties that matter (the Casting Penalty with castings or ritual levels,
   the Dexterity Penalty with Dexterity, Manoeuvre in Armour or Transcend Armour,
   each with how it's worked out), each weapon used each way and each shield, the
   items with the equipment rules' problems about each, and the what-if rows (as
   worn / carried first). A weapon's and a shield's what-ifs now carry their place in
   the inventory (`WeaponWhatIf.index`, `ShieldWhatIf.index`; claws from Claw Hand:
   None), so two swords of one label are told apart. Items the rules data doesn't
   know are listed to be removed, and the items after them keep their saved places.
   `gui.item_form` is the card: a weapon's kind (not claws: Claw Hand's), name,
   quality, material, Favoured / Chosen, dedicated (off, saying why, with another
   weapon dedicated); armour's kind, the locations it covers (laid out as the body)
   and its quality spent lowering its penalties (up to the quality's bonus); a
   shield's area; a worn item's name; and the castings each holds (list, entry,
   use, charges for a Charged one). `Session.add_item` / `replace_item` /
   `remove_item` are undone as any change; the inventory is checked as on loading
   (one dedicated weapon). The pages (`gui.defence_page`, `gui.weapons_page`, with
   `gui.sheet_page`) are built when shown, keep their scroll position, and keep the
   locations opened and rows picked across a rebuild. Review (user, 2026-12-29): a
   location's make-up names each piece without the locations it covers
   (`ArmourItem.piece_label`); the Dexterity Penalty is always shown, under the
   Casting Penalty, with Manoeuvre in Armour named when it takes some off (Transcend
   Armour likewise for the Casting Penalty); warnings about items are findings, to
   approve like the rest (`character.item_checks`: a quality split spending too
   much, `armour_quality`; a guild's or vow's equipment rule or a casting an item
   can't hold, `equipment`, with "barred if it's studded" a note; a shield the
   character can't use, `shield`), approved on the item (`approved`, saved with it;
   kept when the item is edited; one no warning needs is listed as not needed). Show
   on such a finding shows the item's row on its tab. Not yet: the save file's totals
   ("Warnings not yet approved") count only the timeline's. Fix (user): a third
   piece of armour on a location crashed the window (the inventory is checked as on
   loading, at most two layers a location); the card now checks the inventory with
   the item in it as it's filled in, keeps Add / Save off and says why
   (`Session.item_problem`). Effective Dexterity (user): Dexterity as bought, then
   the penalties, then effective Dexterity (Dexterity less the Dexterity Penalty,
   which Manoeuvre in Armour lowers first: a penalty of 4, Manoeuvre in Armour 1 and
   Dexterity 4 leave 1), each with how it's worked out; each location on the
   diagram (and its make-up's title) shows effective Dexterity after its Normal
   protection, then Power, a line each in the box ("2", "+2 Dex", "+6 Power"; one
   line made the arms' boxes, and the diagram, too wide).
7. **The sheet's Spells and Miracles tabs** (done, 2026-12-29): Instant and Ritual views (R240, R241).
   User's rulings (2026-12-29): levels above the ritual skill show their damage only
   for castings known as instants, up to twice the skill (R243); a ceremony level
   covers the Path's list, its Principles' (Nature: Sects) and a guild list extending
   them while in the guild (R244). One step, one review.
   Reviewed (2026-12-29). `gui.casting_sheet` (Qt-free) works out both
   views. Instant: each line known at its highest casting, with the lower ones known,
   its range, types and effect (the top casting's description), in the order the
   lists were learnt, then grouped by list, type (a line of several types under each)
   or level, filtered by type and searched (names and effect); player-created
   castings known are listed, a ritual only until bought as an instant cast; the
   summary counts lines, levels known and the Mana / Standing. Ritual: each list a
   ritual level covers (R244: a Principle shares the Path's level; a Path that is
   itself a Principle isn't listed twice), its lines' castings as rituals by band
   (`casting_damage`: 20 Life at the skill's level, 20 more and 1 Death Threshold a
   level above; R243's out of reach and can't be scripted), each line's highest
   casting with no damage; lists with castings known but no ritual level are named
   (not a School only next in the order). `gui.casting_page`: Instant / Ritual,
   search (only the results are rebuilt as it's typed, so it keeps the focus),
   grouping, Compact, the type chips with counts, "Only lines known as instants";
   a line's name is a link showing its casting on its skill tab (`MainWindow.
   show_purchase`, which a finding's Show now uses too); a ritual line's tooltip
   gives each casting's time, cost and damage. `catalogue.line_labels` is shared
   with the casting tabs. A rebuild for a filter or a picked row reuses the view
   worked out (`SheetPage.rebuild`). Fix: a widget taken off a page and unparented
   showed as a window of its own (and took the focus) unless hidden first. Review
   (user, 2026-12-29): Magic / Miracle Adepts show on the Instant view, on the line
   of their chain with their uses ("Adept: Swift x2", compact too; one for a chain
   no line shows is listed apart), and Multicasts / Combined Prayers in a section of
   their own, with the castings each combines. Code review fixes (2026-12-29):
   Schools taken together share a place in the Ritual view's headings (Magic: "Fire
   Primary, Air & Earth Secondary"; they were numbered one by one); a line keeps its
   casting as bought, so a guild list's casting (extending several lists) is shown
   on its skill tab under the list it was bought under ("isn't on a tab yet"); a
   held casting of a list the rules don't have is left out (the replay blocks one,
   so only a state made by hand holds it); a Ritual search matching nothing says so
   (it said there was no ritual level); "Nothing matches." isn't shown above the
   Multicasts a search finds; an Adept for a chain not shown keeps the chain as
   written (it was lower-cased); a line's Adepts are in the order bought (they
   followed a set's order, which changes from run to run); the Instant view lists
   the lists in the order learnt, not as a guild's reductions leave their
   surcharges; `plain_label` reused.
8. **Polish** (done, 2026-12-29): keyboard, accessibility, About / licences. (The Planner view moved to
   Later, user 2026-12-29: the MVP doesn't need it.) First round written, awaiting
   review (2026-12-29). An audit found every control named for screen readers (only
   Qt's own parts, e.g. table headers, unnamed), but the keyboard focus invisible on
   step buttons, push buttons and tab titles: a border set by the style sheet
   replaces the style's focus mark. Now every control the style sheet draws has a
   focus border in the system's highlight colour (push buttons are drawn by the
   style sheet for it; the diagram's focus was the open location's green), and a
   tab title draws its own. Keys: F6 / Shift+F6 move between the panels (skill
   tabs, sheet, findings); Ctrl+F goes to the Spells (or Miracles) search; Quit has
   Ctrl+Q where the platform gives no key; a tab row is one Tab stop (the title
   shown; Left / Right move along); Tab leaves a what-if table. A Help menu:
   Keyboard shortcuts (F1), Licences (each part of the app with its licence text,
   from the packages' metadata; the LGPL v3 and GPL v3 texts are bundled in
   `gui/licences/`, as the PySide6 and shiboken6 packages don't carry them) and
   About (version, rules snapshot, Apache-2.0, the source, and the Qt / PySide6
   LGPL notice with links to their source; `gui.about`, `gui.licences`). The
   project's GitHub link was misspelt (dashes). Committed (`1461887`). Then: in a
   dark theme the accent green as a line or text (the next step's border, "Next",
   a chosen list, an open location, the default button) was too faint (about
   2:1): `style.qss` has it as `@accent-line`, which `style.style_sheet` fills in
   for the theme (the owned green in a light one, `#6cc195` in a dark one, about
   6.5:1); fills keep the owned green (white text on it about 6.4:1). Not wanted
   (user, 2026-12-29): following a theme change while running, Alt mnemonics on
   the forms, a high-DPI check. M7 is done.

**Design review** (2026-12-28, after step 4; the built window, rendered on Elvin and
Bryntag, against `docs/mockup.html`). The first four are done (2026-12-28,
reviewed 2026-12-29): list buttons say "Primary" / "Secondary" / "The Path" /
"Principle +1" / "Blocked" (`CastingChoice.place`) and keep their font when
chosen; step buttons (`step_button.StepButton`) paint a bold label over a muted cost
with a corner tag (`Step.tag`: `R40` from the engine's Rank to learn block, which
now carries the Rank as `Finding.rank`; `LOCK`; `REF`; `!`), with no orange
borders (child labels in each button doubled a page's build time, so the button
paints them); a dashed rule between rows, section headings small, upper case and
muted, the legend one line of text; muted text is the text colour 62% of the way
from the window's (`style.muted`, about 5.9:1, was about 3.9:1), applied as the
palette's placeholder colour; History is the second tab (eliding the tab titles to
fit instead cut them to "Ma…", so the bar still scrolls). Then (user's two
ideas, checked against the design guidance; done, 2026-12-29):
- *Tabs wrap* (`gui.wrapping_tabs.WrappingTabs`, replacing the left `QTabWidget`,
  whose bar has one row): the titles flow onto more rows as the panel narrows
  (two at 1440 px, one above about 1800), none hidden; the order never changes
  (multi-row tabs that move the chosen row lose the user's place), the chosen tab
  marked by its fill; Ctrl+Tab / Ctrl+PgUp / PgDn and Left / Right switch tabs.
- *Level columns for castings* (`gui.level_grid.LevelGrid`): a castings section is
  a table, one column per level 0-10 (no line has two castings of one level),
  equal cells so columns line up and gaps show skipped levels. Forcing every
  ladder onto one row didn't fit (an 11-level line needs about 750 px, a row had
  about 560); the grid fits its width instead: names beside the columns (about
  1650 px and up), names above them (1440), or wrapped at the same column in
  every line with the level back in each cell (narrower). Tags now sit across the
  button's top edge (as in the mockup), so they take no width; casting labels drop
  the line's own name and give multipliers as factors (Grip: (T), (R), ×2 (T)
  ...; Strength: ×1 to ×5), longer ones cut short with the full name in the
  tooltip. Other tabs keep their wrapping ladders (they fit).
- Section headings are sentence case, and list buttons and the legend use commas
  and sentences, not "·" (the guidance names all-capital labels and dot-joined
  facts as template tells).
- *Window size* (user, 2026-12-29): the app opens at the size its panels need at
  their widest (`MainWindow.fit_to` the screen's room, from `run_window`): the left
  panel wide enough for the tab titles on one row and any castings table with its
  names beside its columns (about 1150-1250 px, the titles deciding), the sheet
  580 px, 980 px tall; on a 1920 x 1040 screen no tab wraps and no ladder wraps,
  for every golden save. On a smaller screen it takes the screen, the left panel
  giving way first (the sheet keeps 420 px). The closed findings bar no longer
  sets the sheet's least width (a long finding made it 672 px): its text is cut
  to fit, in full in its tooltip, the caret first.
- *Tabs drawn as tabs* (user, 2026-12-29: the left titles as buttons beside the
  sheet's real tabs were jarring): each title is drawn by the style as a tab
  (`wrapping_tabs.TabButton`, the style's `CE_TabBarTab`, sized as
  `QTabBar.tabSizeHint`), touching its neighbours, its ends by where it sits in its
  row, on a base line per row (`PE_FrameTabBarBase`), so the left and right tabs
  look the same in any style or theme. Wrapped, the rows stack as tab rows. The
  character sheet's tabs are `WrappingTabs` too (user), so both panels' tabs are
  drawn the same way and line up.
- *Code review* (user, 2026-12-29): a School's or Sect's place by its surcharge is
  the rules' (`rules.paths.order_place`, beside `casting_order`), named past
  Tertiary as the pages do ("his fourth School", Circle and Temples): Fourth,
  Fifth ... The window's characters outside ASCII (a times sign, a minus sign, a
  dash, an ellipsis, a middle dot, the findings bar's marks, the legend's samples)
  are named in `gui.glyphs`, written as escapes, so the GUI's source is ASCII and
  says which character it means (several look like ASCII ones); ruff's RUF001-003
  now flag look-alikes written literally (the few strings quoting the site's own
  characters are marked `noqa` with why). The style sheet is its own file,
  `gui/style.qss` (read by `gui.style`), so editors show it as CSS.
The rest are not scheduled yet:
1. *List buttons* (schools / Paths / Sects): the checked one is bold but sized for
   regular text, so it elides ("order +…3 owned"): a bug. Mark checked by border and
   background only, and say "Primary / Secondary" on the button, as the mockup did and
   as the section note already does.
2. *Step buttons*: follow the mockup's pill: label bold, cost muted on its own line,
   and a corner tag (`REF`, `!` approval, `R40` Rank, `LOCK` other blocks) instead of
   "REF" in the label and orange borders. Today the orange is the loudest thing on
   Weapons (every Legendary step), widths vary, and why a step is locked is only in
   its tooltip.
3. *Scanning long tabs*: a faint separator under each row (two-line wrapped ladders
   blur together); section headings small, uppercase and muted (now nearly as heavy
   as the page title); the legend one line of plain labels (now three lines, with
   sample buttons that look clickable). Darken the muted text to pass WCAG AA (now
   about 3:1) and enlarge the cost formula notes under ladder names.
4. *History hidden*: at 1440 px the 11 left tabs push Subterfuge, Manufacture and
   History behind scroll arrows. Move History beside Basics, or stop the bar
   hiding tabs.
Smaller points:
- "Next" marks the first step of every ladder not started (all of Weapons), so it
  doesn't guide: mark it only on ladders already started.
- Path Runes take a row each with one button: put them on one row as separate
  buttons (the adjacent Paths' Runes don't depend on each other).
- A spell line whose first casting is the line's name (e.g. Strength) labels it
  "Owned" / "Buy" while the rest show names: label it by the casting.
- Stat rows (−3 −1 30 +1 +3) have none of the step styling and small targets (about
  22 px): style them as steps and show the CP they cost (the mockup's "… · N CP").
- History's Show / Move / Remove are greyed with no hint: tooltip "Select an event
  first".
- Keyboard (step 8): a casting tab has hundreds of focusable buttons; arrow keys
  within a ladder and Tab between ladders.
- For steps 6-7: the mockup's "widen sheet" button, rules-page links (↗) on row
  names, and range / type notes under spell names.
Works well (keep): the summary strip; levels on spell buttons; real prices; blocked
lists explained on hover; Show; the guild card; History's merged rows and running
total; findings rows with Show / Approve.

**M8: Packaging and CI:** PyInstaller single executable per OS via a GitHub Actions matrix;
bundled data plus an override location for newer data files. Bundle `gui/style.qss` with the code too (read from
beside `gui/style.py`, as `data/` is from beside `rules/`).
User's choices (2026-12-29): Windows, macOS and Linux builds; each a zipped folder
(PyInstaller `--onedir`: Qt as separate files, which the LGPL wants replaceable); built
when a release tag is pushed (attached to the GitHub Release) or by hand from the
Actions tab. The rules data ships as plain files in a `data` folder beside the program
in the unzipped folder, which the app reads: newer rules data is used by replacing
those files (no separate override location). CI (tests on every push) was fixed first:
the runner lacked Qt's system libraries (`290453b`).
Written, awaiting review (2026-12-29): `packaging/` (`build.py` gives PyInstaller
every option: a windowed folder build named "TonyLARP Character Creator" with the style
sheet, licence texts and the packages' metadata, for versions and the Licences card;
the spec file it writes goes in the ignored `build/`, as the template's `.gitignore`
expects (user: no committed spec; the `*.spec` rule is GitHub's standard Python
`.gitignore`, which the template copies); it then puts the rules data, README and
licence beside the program, or beside the macOS app bundle, and zips the folder;
`launcher.py`;
`README.txt` for users: running it, replacing the rules data, the licences and
replacing Qt). `rules.loading.data_dir` finds the data folder beside the program in
the built app. `--check-data` reads the rules data and exits (the build's smoke test);
data that can't be read is a message when the app starts, naming the folder (a GUI
app has no console to show an error). PyInstaller is the `package` dependency group.
`.github/workflows/_package.yml` builds and smoke-tests on Windows, macOS and Linux
and uploads each zip; `ci.yml` runs it for a tag (the Release gets the zips) or by
hand (`workflow_dispatch`). Built and tried on Linux here: 163 MB unzipped (a 96 MB
zip), the window opens, `--check-data` passes, broken data fails it (a development
environment's test tools were bundled until excluded). First run on GitHub (2026-12-29):
the Windows and Linux builds and every test passed; the macOS job twice waited 15
minutes and was cancelled, never picked up by a runner (GitHub: macOS arm64 capacity),
so the Release job didn't run. User: ignore macOS for now, it was a nice to have;
it's out of the build matrix (`_package.yml`), and `build.py` still builds it by hand.

**Initial testing feedback** (user, 2026-12-29). Written, awaiting review:
- Guild free skills (a Warden's Armour Proficiency, the Guards' two, Archers,
  Pathfinders, Temple of Might, Healers, a Bounty Hunter's Subdue, Freedom's Runes, an
  Artisan's background Mastery, ...): the replay already checked them, but the GUI
  never offered them, so they were always bought. User's choice: a step one covers
  says "free" (with whose, and any condition the app can't check) and a click takes
  it as a `GrantFree` from the guild, removable like a bought step
  (`checks.guild_free_skill`, shared with the replay's check; `Step.free`,
  `Step.event`); the choice cards do the same. History's "Take free" makes a skill
  bought with CP the guild's free skill in its place, if the guild of its time had
  one left (`Session.take_free`, checked by a replay; otherwise nothing changes and
  the status bar says why), for characters made before (e.g. a Warden's Furs/Leather
  Proficiency bought with CP). Known limit: a condition the app can't check isn't
  checked (e.g. an Amazon's free background skill is any skill, not only
  Hunter-gatherer; the condition is shown).
- The Magic and Religious tabs show the Path picker, then the tab's other skills,
  then the list buttons just above the chosen list's castings (they don't depend on
  the list chosen).
- A non-Principle Temple teaches its adjacent Principles' miracles above level 4 too
  (R245): the Temple of Justice warned that Heal Wounds 32 wasn't taught.
- The Background Skills card adds the levels below the one picked (Mastery: also
  Proficiency and Expertise), as a ladder's later step does: the guild's free skill
  first (an Artisan's three levels), then with Free ticked the background's free
  levels while they last (user's choice), the rest bought; the summary says how each
  level is had.
- Code review fixes: the Temples' Religious Ceremony and Consecrate Item had become
  taught for the Principles too (one effect held both): the miracles are their own
  effect now. Take free refuses when a later event already uses the guild's free
  skill. A step a free skill covers isn't priced (the replay doesn't price a
  `GrantFree`); a free background level on the card is checked as the replay checks
  it (`catalogue.Taking`); a level with no price shows a dash, not "None CP" or
  "Free"; a ladder click takes no more free skills than are left (`Ladder.events`);
  one text for whose free skill it is (`GuildFree.text`).

**Third code review** (2026-12-29 to 2026-12-30, feature complete; the user asked for
GUI bugs and duplicate code). Six reviewers (the window and session; the skill tabs
and Basics; the choice cards and sheet tabs; duplicates between the GUI and the core;
duplicates in the core and tests; commit `82d6c81`), plus two checks: every tab of
every golden save and a user's test character, wide and narrow (no errors), and
every buyable step clicked and replayed (prices and stat rows all agreed). The
user chose to fix the first ten; written, awaiting review:
1. Joining a guild from creation dropped the CP earned since a joining (from Guild
   Rank) without giving them back to the creation: CP earned fell (e.g. 200 to 150).
2. A step ran its own copy of the replay's checks before pricing, which had fallen
   behind: a Form of a School not primary, a Witch Doctor's second School's Magic
   Ritual, and the Principles' alternation and balance warnings weren't shown on
   steps. One list now (`purchases.purchase_findings`), which the replay and the
   step (on a copy of the state, `catalogue._trial`) both use.
3. Enter on a card's button that isn't the first (e.g. Cancel on "Unsaved changes")
   chose the first (Save): it chooses the button with the focus.
4. The steps of every weapon type (and both armour layers) had one name, and the
   focus came back by name after a refresh: Space on 1H Blunt Proficiency moved the
   focus to 1H Sharp's, and a second Space bought it. Steps are named with their type
   or layer (`purchase_name`); the focus comes back to the step by its purchase (a
   spell and a skill both "Transcend Armour 1" share the Magic tab), other buttons by
   name.
5. Chaos (New) strikes out Remove Slow / Paralysis / Petrification / Grip but not
   the "(T)" / "(R)" after them: the extractor kept entries named "(T)" and "(R)". A
   cell with struck words and no new words is an entry being removed.
6. Background Skills at a level past Mastery (e.g. a typo in a file): the replay
   raised two past it (looking for the level below), so the file couldn't be opened,
   and the Knowledge tab crashed the app one past it. Blocked as a level the table
   doesn't have, and listed by its name.
7. A number typed in Basics but not entered was taken in before Save, closing, New
   and Open for CP earned and Guild Rank, not a guild choice's (Daily Power Armour);
   each number sent refreshes the page, so all those typed are noted first.
8. An OutKingdom class section's choices (an Amazon's Fabled Enemy, immunities,
   abilities) weren't offered: Basics lists them, those made on joining too (there's
   no guild card for a class section; the replay takes them as picks). Guild Rank
   stays off for a class section (a pick makes it the membership; setting Guild Rank
   then hit an assertion).
9. A saved value the lists don't offer (an item's casting or list the rules data
   doesn't have, a weapon "Claws", a creation's unknown background or Path) wasn't
   shown, and the item card saved the list's first instead (Fire Dart 99 became Fire
   Dart 2): it's shown and kept (`gui.combos.show_text`).
10. Save as added ".yaml" after the picker had asked about replacing a file, so
    "wren" replaced wren.yaml unasked: the picker adds it (`window.save_dialog`), and
    if a picker doesn't, an existing file isn't replaced (a card says so). A save is
    written beside the file, then takes its place (a failed write had emptied it).

Then the rest of the review (user, 2026-12-30: "build everything"); written, awaiting
review, each fix with a test that fails without it:
- The answers below: Take free converts an "other" grant too, and a sheet line may say
  `free: guild` (the five golden grants relabelled: adamas-prints, elvin, gaheris'
  two, kelvor; totals unchanged; bryntag's three "other" Background Skills grants,
  which Take free would also accept, are left: they look like background levels);
  the guild card's "Where it was joined" for the current guild (`JoinWhen.IN_PLACE`,
  `Session.change_joining`); Hunter-Gatherer as data (`FreeSkill.background`, a new
  `in_background` effect; one free-background check for the replay and the card,
  `checks.free_background_problems`); a Subdue per weapon type (R246); Defender
  branches' free skills counted together (R247, `checks._taken_in_group`); a
  multi-class's cost note (`SkillCost.cost_text`).
- Keyboard: a card gives the focus back to what had it, answers nothing once closed,
  and a message focuses its first button; a sheet page keeps the focused control
  (by accessible name) across a rebuild (`SheetPage._build`), so what-if tables and
  the casting page's check boxes (now named) keep it.
- The sheet pages forget their picks and filters on New / Open (`SheetPage.reset`),
  picks move with the items when one is removed (`item_removed`), and a type filter
  with no lines left shows every type.
- Both Path pickers show and set the creation's Path (`combos.path_box`; "None at
  creation (set by the first miracle)"; the tab's labelled "Path at creation");
  picking the Path set changes nothing.
- The Defence tab names a cast or ability's Dexterity (`ArmourSheet.dexterity_parts`)
  and the armouring that sets a penalty (`Penalty.armouring`).
- Show on an item scrolls once the page is laid out; the findings get their height
  once the window is shown; History selects a moved row where it lands and nothing
  after Remove; the bar shows a finding of several lines on one; the Background card
  names levels (Proficiency ...) and a guild's condition once ("Free, from the ...");
  Take free's refusal names the later skill; a step a free skill covers says "free"
  only when it can be taken, an owned free one "free"; the Temple of Freedom's free
  Runes are Freedom's (`FreeSkill.casting_list`); `view.approvals` works the titles
  out once (72 ms to about 2 ms a click); cards stack (`MainWindow._dialogs`); Save as
  falls back to Ctrl+Shift+S (`window.standard_key`); a step's tooltip escapes its
  messages (a "<" was taken as markup).
- Latent ones: a step a free skill covers carries its bought price (`Step.bought_cost`,
  `Step.paid`), "+" on a use is priced as bought, a free skill's `left` counts
  uniformly; the Adept card matches a chain's own list only (`known_chains` keeps a
  guild list's); `describe_value` gives a lone level as its number; the curation's
  selector check matches lists as the engine does (`CastingList.lists`); a guild's
  `CastingListAccess` opens a list on the tabs too (no data reaches it yet).
- Duplicates merged: `purchases.purchase_findings`; `checks.free_background_problems`;
  `abilities.describe_value` (the GUI's two copies gone; History titles a choice as
  Basics lists it); `CastingList.taught_by` and `catalogue.extending`; the rules
  tables (`castings.ADEPT_KINDS`, `COMBINED_KINDS`, `RITUAL_SKILL`; `CHOICE_ROWS` from
  `ADEPT_ROWS` / `FAVOURED_ROWS`); `ChoiceTiming.joining`, `ChoiceOption.open_to`,
  `DataSet.player_guilds`, `ChoiceRequirement.met_by`; `session.guilds_after`;
  approvals (`session._approvals`); `view.counts_text`, `_not_needed`;
  `gui.page_parts` (page body, heading, labels, `discard`), `sheet_page.showing`,
  `SheetPage.add_button`, `catalogue.cost_text` / `finding_lines`, `line_labels` for
  traps, `stats.THRESHOLD_STATS`, `guild_choices.MOST_AMOUNT`; the replay records
  kept items' places (`CharacterState.inventory_places`). Core: `rules.lookup.named`,
  `DataSet.adept_ability`, `CharacterState.skills()` / `castings()` used throughout,
  `lines.higher_step`, `armour.best_of_each_type`, `inventory.held_casting`,
  `whatif.permanent_labels` and `row_duration` for shields, `effects_of`,
  `equipment_check` built from `item_equipment` (problems now item by item),
  `CastingEffects.description`, `whatif.ability_label` (a weapon's Strength row now
  says "+1 Strength"), `rules.names.entry_number`, one `slug`, `CostEngine.
  guild_in_force`, `SkillRequirement.names`, `Curation.guild`, `sheet.purchase_lines`,
  the extractors' `marker_restrictions`, `required_table_after`, `cite_label`. Tests:
  `helpers.replay_of` / `state_of` (and `sheet_of` on them), shared guild joinings
  and `ELF_MAGE`, `widgets.skill_page`, the builders used instead of local copies,
  `MasteryStep` / `chain_step` instead of step names as strings.
- Left, judged not worth merging: the primary school read as the first school learnt
  (school balance) and as the one at surcharge 0 (they mean different things); the
  inventory filtered by type (one-line comprehensions wanting different things); the
  planner's two target loops (affects vs covers); the extractors' three "text without
  some children" (different tags and separators); "is this a casting list" checks
  (each blocks differently); the many `Session.new(...)` set-ups and window fixtures
  in `tests/gui` (names and CP differ per test); local one-line wrappers over the
  shared builders.
- Review (user, 2026-12-30): Approve took oddly long (about 400 ms on elvin's 238
  events): it replayed the timeline and rebuilt the whole window. An approval changes
  no price or state, so the session marks its replay's findings again
  (`replay.with_approvals`, sharing the replay's own marking) and the window shows
  only the summary, History and the findings (`MainWindow._approval_shown`): about
  80 ms. An item's approval still rebuilds the sheet tabs (they show it).
- Open (rules): Death Threshold is worked out twice (`changes.death_threshold`
  leaves out a guild's bonus to it, which `character_stats` counts; none is curated):
  whether a guild's bonus counts toward the "above the race's maximum" warning.
- Known limit: a click of several miracles of one Principle doesn't predict the
  alternation warning the click itself causes (each step is checked as bought alone);
  the warning shows in the findings after.

Qt licensing (2026-12-27): PySide6 is LGPL v3, so the app can stay Apache-2.0 (PyQt6's
GPL v3 would make the distributed program GPL, or need a paid licence). Shipping it means:
- an About / licences notice saying the app uses Qt and PySide6 under the LGPL v3, with
  the LGPL text bundled (and the licences of the other bundled dependencies);
- a way to get the Qt / PySide6 source (a link to Qt's source is the usual offer);
- users must be able to replace the Qt libraries with their own build. A PyInstaller
  `--onedir` build (Qt as separate files beside the executable) clearly allows that; a
  `--onefile` build only unpacks them at run time, a grey area, so prefer `--onedir`
  (e.g. zipped, or behind an installer) unless that is checked.
- no static linking of Qt and no changes to Qt itself (a changed Qt would have to be
  published).

**Later:** monsters, GM/Ref override mode, printable/exported character sheet, licensing check.

**Later: Magic / Miracle Adepts and what they apply to** (user, 2026-12-29). Swift and
Undodgeable are offered for offensive castings at 20' as a stand-in: the pages say "only
useful for offensive, dodgeable spells (not including area of effect spells)", but
neither dodgeable nor area of effect is marked in the data; revisit when they can be told
apart. The ranges rule (Self To Touch, Touch to Range, Extend Range) is only the card's
filter; the replay could check it too (a finding when an Adept's chain doesn't fit, also
after a removal or reordering), and could count uses (a Touch to Range used on a self only
casting needs a Self To Touch use in the same casting), if wanted.

**Later: the Planner view** (user, 2026-12-29: not in the MVP). M5's planner (a wish list
priced across every race, class / multi-class and guild, the cheapest chosen) has no
window yet; open: where it lives, and how the wish list is entered and the results
compared.

**Possible future development: an optimising planner** (user, 2026-12-25). M5 answers "I want
these skills: what's the cheapest way to get them?". The reverse question: given a fixed
number of CP (and maybe a race / class / guild), what maximises a chosen measure, such as
weapon damage, the number of spells learnt, or the highest single damage spell? That's a
search over purchases, not a replay of a fixed list. It would need each measure defined as a
function of the character's state (damage from weapon skill and Strength, a spell's damage
from its description), and a search strategy (greedy by measure per CP, or exhaustive over a
small candidate set). Not scheduled.

**Later: documentation pass** (user, 2026-12-24). Review every docstring, comment and doc for
references that will go stale, e.g. "Skills (New)" or "Castings (New)": the "(New)" pages may
vanish when their changes are merged back into the original pages. Cite rules pages in a way
that survives that (page name without "(New)", or the manifest's base title).

**Later: Mana / Standing tied up in items** (R132). Track what each item holds, so the
sheet shows maximum and available Mana / Standing and what is returned when an item is
discharged or destroyed (72). Left to the player for now.

**Later: review all rulings** (user, 2026-12-24) with the user, and offer the list to the
Character Refs: `docs/RULINGS.md`.

**Tests from every rules example** (user, 2026-12-25): the list is drafted
(`docs/EXAMPLES.md`, second code review); making it checked data that `/update-rules`
reports on is M5c step 6.

**Design critique** (2026-12-30, `/design:design-critique` on the main window; the user
asked for every recommendation): "Next" marks only a ladder already started (every
ladder's first step was marked, about 60 on a tab); the legend is one line of samples,
with how a click works in its tooltip (and each step's); a locked ladder says why under
its name ("Locked: needs ...") and its steps drop their LOCK tags, keeping Rank ones;
tags at 0.8 of the font (0.7 was about 6 pt), the tag rise 7 px so they clear the
label; free background levels say "free" (not "0 CP"); the summary and casting headers
join facts with commas, not dots; the findings bar is a left-aligned push button whose
left edge takes its worst finding's colour; the sheet panel's titles are smaller
(`panelTitle`) so the left panel leads; stat - / + buttons at least 24 px tall; the
Defence penalties and effective Dexterity have no explanation when nothing contributes;
the window starts with the focus on Basics' Name (it fell on the sheet's Defence tab,
whose ring made it look chosen).

**Fuzz-test free-text fields** (user, 2026-12-27): done as M6 step 3.

**Not built, from the examples register** (2026-12-27; to discuss before scheduling):
castings' calls boosted by half the caster's Willpower ("Willpower Spells/Miracles",
797; any casting with the Willpower type, not a guild ability) and by a Talisman / Holy
Symbol ("Using Talismans/Holy Symbols with Spells/Miracles", 797; e.g. Turn Undead);
Spell Weave in the what-if (524); weapon length against the Strength to wield it (799);
an item's quality against what it holds (72, "Acquire the Base Item"); Gift of Wealth
trade-ins (650); Aura of Courage's level (86); damage reduction of a general type adding
to a specific one (787).

## Rules review: gaps found (2026-12-24)

After Kingdom Favour (650) turned out to be missing, every System page was read in full
against this plan and the code. The NOW items were scheduled as **M4b** above, and are all done (2026-12-25). Findings are checked against the pages and the code.
Kingdom Favour itself is not repeated here. **NOW** = should shape the character model
before building further. **LATER** = a named later milestone.

**Contradictions with what is built (done: M4b step 1)**
- *Guild Path requirement:* 77 says a first miracle / ceremony / consecration / Runes for
  another Path means "you will be expelled from the Guild". The replay *blocks* it instead
  (M4 second slice). The page implies the purchase stands and an automatic LeaveGuild follows.
- *Path Runes:* 799 says that after their own Path's Runes, a character "can then learn the
  Temple Runes of the Paths closest to their own (but not diagonally related)". The replay's
  `_follow` blocks anything outside the Path and its Principles. The same check wrongly blocks
  Artificers' Consecrate Item for adjacent Paths (516).
- *Ceremony / Consecrate Item:* 799 says "only learn Religious Ceremony for their own Path or
  Sect" (Consecrate Item likewise, unless an Artificer). The code allows them for the Path's
  Principle lists, at p = 1.
- *Defender ranks:* 518 says "A character can only get NCO or CO bonuses per Guild Rank,
  which is the first they receive" (Kelvor: Sergeant → Lieutenant gains nothing until
  Captain, then gets the Lieutenant bonuses). This contradicts "highest rank on each track".
  Also not modelled:
  - bonus CP are given once per title (demotion, then re-promotion, gives none);
  - a CO rank can be bought with Groats (no minimum Guild Rank, no superior equipment, all
    later promotions bought);
  - CO promotions need a Ref request.
- *Path change +1:* 45 says "all the CP costs *for their class*". The code adds +1 to every
  non-free price, including flat background skills and threshold points.
- *Multicast price:* 799 says "total CPs for the relevant Learn Spell skills" ("has spent 8
  CPs"), i.e. what was paid. The engine re-prices the parts in the current context. The two
  differ after a Path or guild change.
- *514 The Kingdom* says no high spells or miracles without a guild's Advanced Training. Castings
  (New) has a non-guild route. Already decided for Castings (New); just confirm the precedence.

**Purchase identity (done: M4b step 2)**
- One race-table row covers several distinct things, which `SkillPurchase` and
  `CharacterState.owns()` can't tell apart:
  - "1H Weapon" stands for 1H Sharp and 1H Blunt (also 2H, Polearm, Fist/Claw);
  - a second armour layer of the same type, and Enhanced Combination (two armour types);
  - Weapon / Magic / Miracle Adepts (ability + weapon type or spell chain);
  - Favoured / Chosen Weapon (a weapon + style; at most two; a refocus changes the weapon, at no CP);
  - Cause Disease / Poison Touch (one chain per effect);
  - Summon Undead Servant (can be learnt several times);
  - background skills (skill name + level).
- Nothing stops a casting being bought twice.
- Cross-skill prerequisites are not checked (799):
  - Creature Lore X needs Recognise Creature X (Proficiency needs Specialisation);
  - Forager Lore X needs Recognise Smell X;
  - Subdue needs the weapon's Proficiency;
  - Lethal Strike needs Dagger Proficiency;
  - Weapon Adepts: Undodgeable needs Swift, Through needs Piercing, True Strike needs both;
  - Armour Adepts' armour prerequisites.
- *Traps are not in the data* (done in M4b step 3). The Decisions describe trap rows
  (Spike Trap 5 → 10 …) and trap prerequisites, but no trap list was extracted. Only
  Recognise Tracks is checked. Multi-Trap's rules aren't checked.

**Permanent stat changes: a new event family (done: M4b step 4)**
- *Death Threshold losses:* −1 per resurrection or raise (787, 240, 493), and at 0 the
  character can't be revived. −1 per Talisman / Holy Symbol after the second (799). Soul Rip /
  Soul Steal (221; capped at the race maximum). Summon Undead Servant can be paid in Death
  Threshold. The 2023 Elf / Half-Elf +2 / +1 was applied to existing characters on top of their
  losses, so Death Threshold = race + bonuses − recorded losses.
- *Life sacrificed for good:* Summon Undead Servant sacrifices Life, even when the grant is
  refused.
- *Mana / Standing invested in items* (72): unavailable until the item is destroyed, but "does
  count towards your threshold". Kingdom Favour's Gift of Wealth example uses this.
- LATER: lasting conditions (Permanent Enervate halves max Life), and Excommunication
  suspending miracles.

**Hero Abilities and Spiritual Influences (done: M4b step 4)**
- Hero Abilities come from Favour, from Spiritual Influences (530: name, school or Path,
  level, optional Hero Ability; removing the influence removes the ability), and as GM grants
  (107, 496). So a Hero Ability is its own sheet item with a source.
- Some change CP prices (742):
  - Flexible Fighter: buy 2H at the price difference, with "Points spent … refunded";
  - Air Blast Adept: buy adepts as a level-1 spell adept.
- Many have eligibility rules (guild, class, a miracle to level 8) and scaling costs.

**Refunds and re-spending (done: M4b step 4)**
- Rebirth / True Rebirth (68): re-spend "10 % of a characters points or 1 skill, whichever is
  the greater" (Ref).
- The Flexible Fighter refund.
- Witch Doctors can change school (538): they lose the Fetch, the CP spent on it, and the old
  school's rituals.
- LATER: Temple of Chaos temporary skills (CP back after a month); Character Recycling (35: CP
  become MP for a new character).
- *Rules-change policy:* the Changelog refunds generously when things are removed (Defender NCO
  points, the Elf Death Threshold grant), but says nothing about cost increases. Saved
  timelines may hold removed or renamed items (Speed Cast, Shield Disarm, Throatslit → Lethal
  Strike, traps 0-10 → 0-5, old weapon names): the map in `curated/rules_changes.yaml`
  (R155-R161).

**Missing access checks (done: M4b steps 1 and 5; LATER items below)**
- *Form spells:* Fire / Water / Air / Earth / Light / Dark, Tree / Animal / Seasonal / Weather
  / Dire Form "can only be learnt and cast if X is the primary School / Sect".
- Lethal Strike, Backstab Specialisation and Sniping Specialisation can't be taken by
  followers of Life, Justice or Freedom, and a character who has them can't later follow
  those Paths.
- Creature Lore Mastery / Advanced / Legendary need Rank 20 / 40 / 70 (794; probably Forager
  Lore too).
- Witch Doctors use Magic Rituals from one school only.
- Player-created castings (797): a Ref-given level, ritual-only until refined (built:
  R148-R151). Refining a *listed* casting known as a ritual (797: "you can always use the
  refine process to learn it as an instant-cast") is an access route besides Advanced
  Training (LATER).
- LATER:
  - Amazon magic needs approval and a named teacher; Wildshapers get no Principle miracles;
  - Temple of Freedom's library (double CP for skills beyond the normal limits);
  - 791's player-created castings list as data.

**Guild membership (done: M4b steps 2 and 5; LATER items below)**
- Joining: a non-starting character needs at least 5 Ranks with no guild (Temples, Paladins,
  Bladesingers, Artisans, Druids, Foresters, Illuminati, Healers), or a proof test.
- Bladesingers can only leave "by permanent death".
- The Wardens' choice is fixed at first joining.
- Knights of the Kingdom, noble titles and the Council's votes are left out (R144, R145:
  they never come up in play).
- LATER: proscribed-guild members may also join a legal guild, without its CP-related
  bonuses (dual membership).
- *Free-parameter choices* `MakeChoice` can't record:
  - Towers' specialised / mastered chain;
  - Temple of Freedom's half-cost pick per 10 Guild Ranks (one skill, chain or level);
  - Amazon Fabled Enemy (level fixed by the Rank chosen at);
  - Artificer item expertise;
  - Illuminati picks;
  - Paladin Vows (permanent).

  Conditional guild prices: confirmed on the purchase, or worked out from it (R152-R154).

**Other model gaps (done: M4b step 5)**
- *Background:* chosen at any time, never changed (582), so it needs its own event. Free
  skills must come from the background's table (27 skills × 8 backgrounds; not in the data).
- *Fetch / Spirit Guide* (538): priced tables (Life 2, Dex 8 x level …). No CP before Rank 5
  ("first 50 CPs must be on your character"). The CP still count for Rank. SpendCP isn't needed
  for them.

**LATER**
- *Sheet / equipment:*
  - Body points per location (⌈Life/3⌉, chest ⌈2·Life/3⌉);
  - weapon damage, quality, materials; armour values (545 says Scale is 4, 651 and 787
    say 5); Dex penalty ⌈armour/6⌉; Casting Penalty and Transcend Armour (44); damage
    reduction: now **M5b**;
  - casting while running from Rank 15 / 30;
  - deity name;
  - Paladin dedicated weapon and Vows.
- *Items and money:* creation requirements (72), the cap on ubiquitous scrolls, Artisan item
  titles (R147: none until items are modelled), guild tax.
- *Monsters:*
  - Separate a race's stats from its skill table (Drow use the Elf table with their own
    stats).
  - Stats with no threshold, or derived from Rank; fractional Rank.
  - Monster formulas: negative costs, per use, repeatable.
  - Castings bought "as" another list; innate / natural castings.
  - The monster default access limits (496), and guild "equivalents".
  - Were-creature PCs (a second form at the same Rank); undead conversion; PC Demonologists'
    demons.
- *Snapshot:*
  - Monster Manual pages 502-506 / 539-541 replace 121-137 without "(New)" titles, so the
    manifest's precedence misses them.
  - Pages 32 (GM Rules), 109 (Proscribed Guilds) and 120 (Creatures) were saved as the site's
    home page; they may be login-only.

**Rulings on the review's questions (user, 2026-12-24)**; also under Decisions.
1. Guild Path requirement: the purchase **stays blocked**. The block explains that the page
   says the character would be expelled from the guild.
2. Defender ranks: **follow the page**, "the first bonuses received", so officer bonuses lag
   one title. This replaces the "highest rank on each track" ruling. Clarified later the
   same day: the lag is for good (Kelvor at Overcaptain has the Captain bonuses), the NCO
   bonuses are kept alongside, and equipment gifts add up (R95, R118).
3. A Path change adds +1 to **class-based costs only**. Every race-table row is class-based
   (Background Skills too: 5 for every class), so today's behaviour is already right. It
   matters only for costs from outside the class columns: the Fetch / Spirit Guide
   tables don't get it (R136).
4. Multicast / Combined Prayer / Multitrap cost **what was actually paid** for the named
   parts, as in the page's example. The parts are not re-priced.
5. Creature / Forager Lore Rank to learn needs **CP already spent**, as for traps and castings.
6. Favoured Weapon refocus: **no CP** are paid again. The only cost is 3 games without the
   ability, which the app doesn't track. The purchase's weapon just changes.
7. Summon Undead Servant: a refused grant still spends the CP and Life, but it is settled with
   the Character Refs. The app doesn't model refused purchases.
8. Skills removed or renamed by a rules change are **kept and flagged**, and the user can edit
   them.
9. **Agreed:** the Kingdom Favour design also covers Hero Abilities from Spiritual Influences
   and GM grants, and a general permanent-stat event.

## Kingdom Favour (design input; to be designed in M4b step 4)

From the user (2026-12-24): Hero Abilities never cost CP. The app should keep a list of how
much Kingdom Favour (KF) a character has and what each point was spent on. A character may
not receive KF (poor reputation or other reasons), so the amount actually held must be
editable.

From the page (650):
- KF due by default = Rank / 20, whatever the guild. The rate can change with behaviour
  (delayed by 10 Ranks; granted on the spot as a Hero Ability). So: a default due amount,
  plus timeline events for KF granted, delayed or withheld, and spent.
- Spent only in downtime; every boon costs 1 KF unless noted.
- Boons that change prices or the sheet, so the replay must know them:
  - Threshold Increase: Life Threshold +9, or Mana / Standing Threshold +20.
  - Adept Skill: a Weapon / Spell / Miracle Adept of level = KF spent, no CP; prerequisites
    met, and a legal Kingdom guild must offer the adept.
  - Special Tuition: access to one skill not normally available (no Ref approval needed).
    Restricted version (Ref approval): Lethal Strike, Legendary Mastery, castings / rituals
    level 5+, one of: a ritual level, one level of a school / Path, one chain to level 10,
    or three castings; a Kingdom guild must teach it.
  - Arcane / Battle / Scouting Tuition: one casting / weapon-armour-shield skill /
    knowledge-subterfuge skill at the race's Priest-or-Mage / Warrior / Scout base cost
    (10 Mana or Standing points, or 6 Life points, at that rate); prerequisites and access
    still needed; not combined with guild reductions.
  - Background Apprenticeship: a background skill at Mastery, free, outside the background
    limit and the background's table.
- Boons recorded as free text with their KF: Gift of Wealth (items; minimum Rank 20 / 60 /
  100 for 1 / 2 / 3 KF), Restoration of the Spirit (removes a Spiritual Influence), Hero
  Ability (new or more potent).
- Hero Abilities also come from Spiritual Influences and GM grants (ruling 9), so a Hero
  Ability is its own sheet item with a source; some change CP prices (742).

## Open design questions

Decided questions are struck through; their answers are under **Decisions**.

**Specific to this app**
1. ~~Planner vs record~~
2. ~~Locked vs recomputed prices~~
3. ~~Rules data source at runtime~~
4. ~~Rules data creation~~ (parse where possible, hand-curate the rest)
5. ~~Enforcement~~
6. *Parameterised skills and choices.* School, Path, `p` and enumerated guild choices are
   done (`SkillPurchase`, `MakeChoice`). What's left is purchase identity: M4b step 2.
7. ~~Guild Rank vs character Rank~~ (Guild Rank = Rank - Rank at joining; no class changes)
8. ~~Time and games~~
9. *Output.* What should the stats view show? What should the printable/exportable character
   sheet for Character Refs contain, and in what format (PDF/HTML)?
10. ~~Who uses it?~~
11. *Monsters.* Same engine, or a separate simpler mode? Keep it in mind now so the data model
    doesn't block it. (GM/Ref override mode is decided alongside this.)
12. *Rules content licensing* (parked, to revisit before any distribution). Check with the club
    (committee / Character Refs) what rules text/data the app may distribute.
19. ~~"Already spent your CPs" for casting Rank~~

**General development**
13. *Testing strategy.* In use: unit tests from the rules' worked examples, a staleness test
    for the bundled data, and the example sheets (M3b) checked and replayed. Still to add:
    "golden" saved characters whose totals must never change (M6).
14. ~~Save format~~ (YAML + Pydantic). Migration code for old saves comes with M6.
15. *Release and updates.* Versioning (the template uses setuptools-scm tags), a changelog, and
    whether the app checks for new versions.
16. *Quality gates.* pytest, ruff and strict pyright are run before handing code over for review.
    The template's pre-commit hooks (file checks, ruff lint + format, uv sync, gitleaks) are
    installed in the user's venv and pass on the whole repo. Still open: pyright and pytest
    aren't hooks (run them by hand or via tox), and CI isn't set up for this repo yet.
17. *MVP scope.* Smallest useful first release: probably one character, all races/classes,
    Kingdom guilds, with no history UI yet (but the history model underneath).
18. *Usability.* Undo/redo (falls out of an event timeline), keyboard use, high-DPI, dark mode.

## Decisions

**Process and technology**
- Save format (code review, 2026-12-26): events have no ids, and refer to purchases by
  what they are (R224); the creation event names its guild as `joins` (guild,
  subtype, choices), the shape `JoinGuild` uses; values the replay works out
  (`StatPurchase.bought_before`, p for ceremonies) aren't saved; approvals name a
  known check; a name the rules don't have is a block when replayed, not an error
  (an unknown race or class at creation is still an error: nothing can be replayed).
- Code, tests and test data are reviewed by the user before they're committed; docs may be
  committed directly.
- Rules data files and save files use **YAML**. Rules and character models use **Pydantic**
  (validation on load, JSON schema, versioned formats).
- Desktop GUI with **PySide6**, packaged with **PyInstaller** as a single executable per OS
  (Windows first; Linux and macOS if easy). PySide6, not PyQt6, for its LGPL licence (see
  M8's Qt licensing notes); this may mean a folder build rather than one file.
- Rules data creation: parse the snapshot automatically where possible (race tables, casting
  tables); hand-curated YAML for irregular rules (guild bonuses, special cases).

**Rules snapshot**
- The snapshot lives in `rules/` (HTML + Markdown + manifest), scripted by `extract/fetch_rules.py`
  (`python -m tl_character_creator.extract.fetch_rules`).
- Snapshot scope: the whole System menu, GM Rules included (monsters come later).
- "(New)" pages supersede their counterparts.
- The Kingdom race cost tables (532-536) are still current, even though they sit under the old
  "Skills" page. Amazons (537) and Barbarians (538) have their tables on their own pages.
- Rules-refresh Skill: re-download, **show a change report**, regenerate derived files and data,
  and **commit the snapshot** (after asking).

**Product scope**
- **Users:** the user, club members, Character Refs and GMs (monsters). So the app must be
  polished for non-developers, Refs need a clear exportable/printable sheet, and monsters
  are a real (later) goal. Licensing (question 12) matters because it will be distributed.
- **Comparison (2a) is a Planner.** The user enters a list of wanted skills. The app prices it
  for every race × class/multi-class × guild combination as if bought from scratch, and shows a
  sorted table with notes (e.g. "not taught by this guild"). Pricing is still per purchase
  (rounding, thresholds, prerequisites, free guild skills), not a simple sum. Replaying or
  rewriting a character's history (what-if on past events) and "what next" comparisons for
  existing characters are **out of scope**. The character timeline (1a) is still needed for
  real characters' records.
- **Planner + guild choices:** when a guild bonus involves a choice (Pathfinders' weapon chain,
  Wardens' healing/defensive, Archers' bow/crossbow), the Planner tries each option, uses the
  cheapest for the wish-list, and shows which choice it assumed. Free values (a weapon
  chain, the Towers' specialised chain) are tried only for chains / skills on the wish list
  (user, 2026-12-25).
- **Planner design (user, 2026-12-25):** each combination is a replayed timeline, so the
  same rules apply as for a real character (engine-only pricing may turn out to be enough
  later). The character has just enough CP for the list by default, or a target Rank. The
  combinations are every race and class (multi-classes too) in no guild or a legal guild
  (Amazons and Barbarians: their class sections; no proscribed guilds). Missing
  prerequisites are added, priced and listed. Python API only until the GUI (M7).
- **Rule changes mean a full re-price.** A saved character stores *what* was bought and
  *when* (timeline events), not the CP paid. On load, every purchase is re-priced under the
  current rules data. If that leaves the character over budget, it's a "not enough CP" warning,
  not an error.
- **Rules data is updatable without a new app release.** The app ships with a bundled data
  set, and can also load newer data sets supplied separately (delivery method TBD: e.g. a
  user data folder or an imported data pack). Each data set carries a `schema_version` (checked
  for compatibility on load) and its `rules_snapshot` date. The app should show which data set
  is in use. The schema version stays 1 until the first release (only the bundled data set,
  regenerated with the code, exists until then); after that it's bumped for incompatible
  changes (user, 2026-12-25). The character save format (M6) gets its own version.
- **No game tracking.** The app won't record individual games, because that needs integration
  with the website's game records, which is out of scope. So the "max 30 CP from MP between
  games" cap is not enforced (at most an informational note). MP spends are still timeline events
  recorded at a character Rank, because the MP→CP conversion rate depends on Rank.

**Enforcement**
- **Hard blocks:** prerequisites (row chain, explicit, Recognise Tracks for trap level), minimum
  Rank ("Rank to learn"), and invalid class combinations (same base class twice; Amazons and
  Barbarians multi-classing).
- **Warnings, can be marked approved (approval saved):** `[RESTRICTED]` skills the guild
  doesn't teach, `[REQUEST]` skills (Ref approval), not having enough CP, and the Principle
  alternation rule.
- **`[REQUEST]` always means asking the Character Ref,** even when the character's guild
  offers that skill/level in its Advanced Training. Guild training does not replace the request.
- **GM/Ref override mode** (hard blocks become warnings): decide later, when working on monsters.

**Rules interpretation**
- Multi-class + guild: **average the class costs first** (floor, min 1), **then** apply the guild
  reduction (round down, min 1).
- **Only the current guild's bonuses apply to prices** (one guild at a time; swapping is
  allowed). If several of its reductions (or level shifts) cover one purchase, only the best
  one applies (overlaps barely occur in the curated data).
- **Threshold bands count bought points:** with Life Threshold 57, the first 57 points bought
  cost the base, the next 57 base + 1, ... (Characters page). Guild-granted points don't count.
- **Read/Write Runes has no order surcharge** (a flat cost; buying it only sets the order).
- **Multicast / Combined Prayer / Multitrap** cost the total CP actually paid for the named
  entries, not for their chains (the page's example; 2026-12-24). The entries are not
  re-priced in the current context, so a later Path or guild change doesn't alter the cost.
- A "-" cost means the class can't buy the skill. Only the Barbarian table has "-" cells
  (Learn Spell, Multicast, Magic Adept), and Barbarians can't multi-class, so a multi-class
  never meets one; the engine refuses such a purchase rather than guessing.
- **Access rules (cost engine):**
  - `[RESTRICTED]` always needs Advanced Training, guild or not (approvable warning).
  - `[REQUEST]` castings, rituals and ceremonies: a guild member also needs the guild's
    Advanced Training; a character with no guild needs only the Ref request (Castings (New):
    "Non guild aligned characters can learn any high-level spells/miracles that their
    school/path allows"). Other `[REQUEST]` rows (Legendary Mastery, Create Trap 4+) need
    training as well as the request.
  - Guild-only casting lists for non-members, and lists not for PCs: approvable warnings.
  - Advanced Training with a condition the engine can't check counts as taught, with a note.
  - Rank to learn (hard block): castings use the instant-cast column, Magic Ritual and
    Religious Ceremony the ritual column (not Enchant Item / Consecrate Item); levels 0-4
    compare the character's Rank, level 5+ needs Rank x 10 CP already spent. Traps follow
    the castings' rule (user ruling): levels 3 / 4 / 5 need Rank 20 / 40 / 70, with that
    Rank's CP already spent before the purchase.
- **Level-gated restrictions:** a coloured "Level N+" note on a skill row (red `[REQUEST]` or
  brown `[RESTRICTED]`) means levels N and above are restricted. Levels below N are not.
  The cost formula is the same at every level. So restrictions are stored per level, not per skill.
- **Create Trap gate:** Level 4+ for every race. Until the 2026-12-30 snapshot the site
  gave Level 5+ for Amazons and Barbarians, a site mistake the rules developers then fixed
  (R45).
- **OutKingdom rune skills** "Read/Write Runes" / "Read/Write Temple Runes" are the same skills as
  "Read/Write School Runes" / "Read/Write Path Runes". **Amazon spells** all need a Ref request
  (whole Learn Spell row marked; intended). The site's "Beserker" is spelt **Berserker** in the app.
- **Character timeline (M4):**
  - Guild Rank = Rank - the Rank at joining (minimum 1), as in the Guilds page's Yriana
    example; a guild joined at creation counts from Rank 0 (Guild Rank = Rank).
  - Replaying an event that breaks a hard rule applies it and flags it (the record is
    never silently changed); new purchases in the editor are refused.
  - After leaving a guild, none of its cost reductions apply to new purchases, whatever the
    tag (`[KEEP]` included); `[KEEP]` matters for other bonuses.
  - Defender (group) ranks are timeline events, not automatic; the app notes when one
    comes before the Guild Rank it's usually gained at.
  - Kept bonuses (`[KEEP]`, `[KEEP GAINED]`, `[KEEP RESTRICTED]`) stay at their value on
    leaving the guild; they don't go on improving.
  - Path change: +1 CP on the *final* price of every later class-based purchase, per
    change (a free skill stays free). Every race-table row is class-based. Lost miracles
    are marked lost. Until the new Principles are balanced, other purchases get an
    approvable warning.
  - Defender ranks (2026-12-24, replacing "highest rank on each track"): at each Guild
    Rank, a character gets the NCO or the officer bonuses, whichever they received first
    (518). An NCO who transfers to officer keeps the NCO bonuses **alongside** and gains
    each officer title's bonuses one title late, for good: as he "spent one rank as an
    NCO", Kelvor at Overcaptain has the Captain bonuses. Each officer title's equipment
    gift adds to the earlier ones (taken back on demotion, given back on re-promotion).
    Bonus CP are given once per title, not again after a demotion and re-promotion. A
    demotion is its own `Demoted` event.
  - Defender officers: promotion needs a Ref request (approvable warning). A bought
    commission has no minimum Guild Rank and no superior equipment, and every later
    officer promotion must be bought (warning). A style change (Inspire / Self
    Preservation) restarts at the Lieutenant ability and improves with every promotion;
    a second **or later** change improves with every other promotion.
  - Religious Ceremony / Consecrate Item for the character's own Path or Sect only.
    Artificers' Consecrate Item for an adjacent Path costs order surcharge **+1**.
    Path Runes: own Path first, then the adjacent Paths (not diagonal).
  - Guild Path requirement: a first miracle / ceremony / consecration / Runes for a Path
    the guild doesn't allow stays **blocked**. The block explains that the page (77) says
    the character would be expelled.
  - Favoured Weapon refocus: no CP. The purchase's weapon changes; the 3 games without the
    ability aren't tracked.
  - Rank to learn for Creature / Forager Lore Mastery and above (Rank 20 / 40 / 70) needs
    that many CP already spent, as for traps and castings.
  - Skills removed or renamed by a rules change stay on the timeline, flagged, and the user
    can edit them.
  - Refused grants (e.g. Summon Undead Servant) aren't modelled; they're settled with the
    Character Refs.
  - Every character has Recognise Creature Proficiency (free in every race table).
  - Circle / Druid surcharge reductions are timeline events, checked for their Guild Rank
    (one per 15), for delay, and for the list having been learnt before then.
  - No class changes (removed in the Changelog; the Defenders page's example is old). Path
    changes are modelled (`ChangePath`, see the Path change entry above).
- **Background skills** cost a flat 5 CP per level bought (Proficiency, Expertise, Mastery:
  one purchase each). Bought levels don't count towards the background skill limit (the
  free background skills): the character model (M4) must keep them apart.
- **Trap levels = mastery chain** (Scouting Lore (New), unchanged from the old page):

  | Trap level | 0 | 1 | 2 | 3 | 4 | 5 |
  | --- | --- | --- | --- | --- | --- | --- |
  | Equivalent / Recognise Tracks needed | Proficiency | Specialisation | Expertise | Mastery | Advanced Mastery | Legendary Mastery |
  | Minimum character Rank | none | none | none | 20 | 40 | 70 |
  | Phys-rep colour / number | Red 1 | Orange 2 | Yellow 3 | Green 4 | Blue 5 | Purple 6 |

  Each named trap (e.g. Spike Trap 15 = level 2) is bought separately at the race's
  Create Trap cost, `n x (l + 1)`. Some traps have trap prerequisites (Fracture Trap needs
  Spike Trap 20; Double Fracture needs Spike Trap 30; Shrivel needs 15; Double Shrivel needs 25).
  Disable Trap sits in the same table, Proficiency-Legendary Mastery = levels 0-5. It is
  bought at the same Create Trap cost (an "anti-trap").
- **Table rows are prerequisite chains.** Within a row of a trap, spell or miracle table, every
  earlier entry must be bought first (Spike Trap 5 → 10 → 15 …). The table layout is data, so
  the parser must keep each row's order and its level columns.
- **Low/High tables link by name.** Casting pages split each school/path into Low (0-4) and
  High (5-10) sections in a different row order. Fire Dart 10 continues Fire Dart 8 because
  the names match. A row that starts in the High section (e.g. Fire Ball 2) has no prerequisite.
- **Range variants** (S)/(T)/(R) are separate purchases at their own level, chained in row order
  (Destroy (T) before Destroy (R)).
- **Rows that change name** (Ignite → Combust 2, Destroy → Disintegrate) should carry an explicit
  "Prerequisite" on the site, but many don't. `docs/PREREQUISITE_GAPS.md` lists them
  (regenerated from the data set by `extract/find_prereq_gaps.py`, which also runs as part of
  `/update-rules`).
  Prerequisites are stated either as `Prerequisite:` lines or as prose ("must first learn …").
- **Casting lists in scope:** everything, flagged. All PC schools, Paths and Sects, plus Spellsword;
  guild lists (Illuminati, Healers, Druids, Demon Hunters, Dark Druids) as guild-only extensions of
  an existing list; proscribed lists (Darkness, Necromancy, Demonology (New), Anarchy) marked
  "not for PCs", for monsters later.
- **Casting descriptions:** store the header fields only (Range, Duration, Type, Target, Resisted by,
  Power, Prerequisite), not the Effect text.
- **The Death Sect** of the Path of Nature uses the Death Path list.
- **Struck-through entries on casting tables are removed; green entries are in.** E.g. Chaos (New)
  drops Remove Slow / Paralysis / Petrification / Grip in favour of Release Body (T)/(R).
- **Spellsword skill entries are spells.** The Spellsword list's weapon/shield proficiencies,
  Strength, Ambidexterity and Mystic X entries are bought as spells (Learn Spell cost at their
  table level). The spell grants that skill's effect for its duration.
- **Casting Rank means CP already spent** (Castings page: "You have to have already spent your
  CPs to take you up to these ranks as well"). To buy a spell/miracle of a given level, the CP the
  character has *spent before this purchase* must reach that level's minimum Rank x 10. E.g. a
  level 5 spell (Rank 15) needs 150 CP already spent on other things; if it costs 12 CP, the
  character is at least Rank 16.2 afterwards. Unspent CP don't count here (unlike normal Rank).
- **Guild data = extracted text + curated effects.** Each guild's sections (joining, requirements,
  tax, advanced training, bonus items with their tags) are extracted from the site as text. A
  hand-written YAML overlay gives machine-readable effects for each bonus, and a check flags any
  bonus whose site text has changed since it was curated.
- **Guild scope:** all guilds, flagged like the casting lists: player guilds, proscribed guilds
  (not for PCs), and the Amazon/Barbarian class sections (guild-style bonuses).
- **Guild effects: model everything** (cost reductions, level shifts, free skills, bonus CP,
  Advanced Training access, and also protections, innate abilities, immunities, titles, ...).
- **Bonus tags:** `[KEEP]` kept after leaving; `[KEEP BOUGHT]` skills already bought at the guild
  price are kept, but no new purchases at that price (user-confirmed); `[KEEP RESTRICTED]` kept only while the
  character still follows the guild's restrictions; `[KEEP GAINED]` keep what has been gained so
  far, but it stops improving; `[LOSE]` lost on leaving.
- **Guild subtypes:** some guild castings and bonuses belong to part of a guild, not all of it
  (e.g. Tree Charm is for Tree Druids only). Guild membership needs a subtype, and casting lists
  carry `guild_subtype`.
- **Triage** (Healers, "from any miraculous list") is priced with the order surcharge of whichever
  list the character buys it from.
- **Page lookup uses base titles:** extractors name pages without "(New)" and get the "(New)" page
  while it exists, else the plain page, so accepting a rules change on the site needs no code
  change. Pages that share a title (e.g. "Animal" in Religion and in the Monster Manual) are
  picked by menu heading.
- **Explicit prerequisites add to the row chain, they don't replace it.** Permanent Enervate
  needs both Enervate (R) (the earlier entry in its row) *and* Drain Life 68 (stated). Same for
  Permanent Shrivel, Mass Slow and Mass Disintegrate.
