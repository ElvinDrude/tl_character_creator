# User rulings

A **ruling** is a decision by the project owner on how to read a rules page that is
unclear, contradicts another page, or doesn't say enough for the app to work it out. The
app follows the ruling, not a guess.

This file is the register of every ruling, so they can all be reviewed in one place: by
the project owner, and later by the club's Character Refs. Each ruling has a stable ID
(R1, R2, ...) to cite in code and docs. IDs are never reused or renumbered: a ruling that
is replaced stays here, marked **Superseded by R*n***.

**New rulings must be added here** (with the next free ID), as well as wherever they are
applied.

Page numbers are the site's page ids (e.g. 35 = Characters, as in `rules/md/35-characters.md`).
"Review ruling *n*" refers to the numbered list "Rulings on the review's questions" in
`rules/PLAN.md`; "draft" is `rules/GUILD_EFFECTS_DRAFT.md`.

## Under discussion

None at present.

## Characters and CP

- **R1** — One-off rewards and agreed changes outside the rules (e.g. "+7 Destiny" from a
  game, "half cost double Strength from Baron's", playtest costs) are recorded as an
  adjustment: extra CP, or an agreed cost on a purchase, each with a note.
  - Pages: none (outside the rules). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/events.py`, `tests/characters/gaheris.yaml`.
- **R2** — Life / Mana / Standing threshold bands count only points bought: with a Life
  Threshold of 57, the first 57 points bought cost the base, the next 57 base + 1, and so
  on. Guild-granted points don't count. A guild reduction is applied before the threshold
  increase.
  - Pages: Characters (35). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/engine/pricing.py`.
- **R3** — The app doesn't track games, so the "at most 30 CP from MP between games" cap is
  not enforced (at most a note). MP spends are still recorded at a Rank, because the MP to
  CP rate depends on Rank.
  - Pages: Characters (35). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/replay.py`.
- **R4** — When the rules change, a saved character is priced again under the new rules: it
  stores what was bought and when, not the CP paid. If that leaves it over budget, it's a
  "not enough CP" warning, not an error.
  - Applied in: `rules/PLAN.md` (save files, M6).
- **R5** — Skills removed or renamed by a rules change (Speed Cast, Shield Disarm,
  Throatslit, old trap levels, old weapon names) stay on the timeline, flagged, and the
  user can edit them.
  - Pages: Changelog (213). Date: 2026-12-24 (review ruling 8). Applied in:
    `rules/PLAN.md`, `src/tl_character_creator/data/curated/rules_changes.yaml` (R155-R158).
- **R155** — The rename / removal map covers changes since the 2019-10-8 update.
  - Pages: Changelog (213). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/data/curated/rules_changes.yaml`.
- **R156** — A purchase of something since removed is kept on the timeline but refunded:
  no longer owned, 0 CP, with a note saying when it was removed.
  - Pages: Changelog (213). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/replay.py`, `src/tl_character_creator/character/outdated.py`.
- **R157** — A purchase of something since renamed is replayed as the new name, priced
  under the current rules, with a note naming the old one. Throatslit counts as renamed to
  Lethal Strike.
  - Pages: Changelog (213). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/outdated.py`,
    `src/tl_character_creator/data/curated/rules_changes.yaml`.
- **R158** — Rescales are mapped where the change is one-to-one (Medium Shield -> Small
  Shield); anything needing judgement (Tree Merge lowered in level as Tree Withdraw,
  Aura of Trap Immunity, Freedom 3 and 4) is flagged and refunded like a removal, with
  what replaced it, for the player to edit.
  - Pages: Changelog (213). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/data/curated/rules_changes.yaml`.
- **R159** — Weapon skills from before the 2026 consolidation ("1H Axe Proficiency",
  "2H Sword Mastery") move to the consolidated chain and weapon type: Sword / Axe to
  Sharp; Mace / Hammer / Club to Blunt; Spear / Polearm to 2H Polearm; throwing knives,
  daggers, axes and stars to Throwing Sharp, rocks, hammers and maces to Throwing Blunt;
  bows to Longbow; light / hand crossbows to 1H Crossbow, heavy crossbows to 2H Crossbow.
  A Hammer-Axe could be either, so it's refunded and flagged for the player to choose.
  - Pages: Changelog (213), Skills (529). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/data/curated/rules_changes.yaml`,
    `src/tl_character_creator/character/outdated.py`.
- **R160** — When two old chains merge into one (1H Axe and 1H Sword are both 1H Sharp),
  the later duplicate is refunded with a note.
  - Pages: Changelog (213). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/replay.py`.
- **R161** — The old Subdue chain (Proficiency to Legendary Mastery) became one skill in
  2023: old Subdue Proficiency replays as today's Subdue Proficiency; Specialisation and
  above are refunded and flagged.
  - Pages: Changelog (213). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/data/curated/rules_changes.yaml`.
- **R6** — Refused grants (e.g. a refused Summon Undead Servant, which still spends the CP
  and Life) aren't modelled; they're settled with the Character Refs.
  - Date: 2026-12-24 (review ruling 7). Applied in: `rules/PLAN.md`.
- **R7** — Hero Abilities never cost CP: they come from Kingdom Favour (KF). The app should
  keep a list of how much KF a character has and what each point was spent on, and the
  amount held must be editable (a character may not receive KF). The KF design also covers
  Hero Abilities from Spiritual Influences and GM grants, and permanent stat changes.
  - Pages: Kingdom Favour (650), Example Hero Abilities (742), Spiritual Influences (530).
    Date: 2026-12-24 (review ruling 9). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/events.py`.
- **R8** — Every character has Recognise Creature Proficiency from creation (it's free in
  every race table).
  - Pages: race tables (532-538). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/events.py`, `tests/test_character.py`.

## Classes and multi-classing

- **R9** — "Mage (Fire)" means a Mage whose primary school is Fire. A multi-class must
  combine two different base classes: Mage (Fire) + Mage (Earth) is not allowed, and
  neither is Priest + Priest (a Priest has a single primary Path).
  - Pages: Characters (35), Magic (44), Religion (45). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/engine/base.py`.
- **R10** — A multi-class pays the average of the two class costs, rounded down, minimum 1.
  For "n x level" skills each level's cost is averaged (Kagan's example: 10, 21, 31, 42),
  not the per-level rate. Any guild reduction comes after the averaging (rounded down,
  minimum 1).
  - Pages: Characters (35), Guilds (77). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/engine/pricing.py`, `tests/characters/gaheris.yaml`.
- **R11** — Characters can't change class (the Changelog removed class changes; the
  Defenders page's example is old).
  - Pages: Changelog (213), Defenders (518). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/events.py`.

## Skill costs and pricing

- **R12** — A chain is priced step by step: each step is its own purchase, so rounding and
  discounts apply to each step.
  - Applied in: `rules/PLAN.md`, `src/tl_character_creator/engine/pricing.py`.
- **R13** — A coloured "Level N+" note on a skill row means levels N and above are
  restricted (`[REQUEST]` or `[RESTRICTED]`); lower levels are not. The cost formula is the
  same at every level.
  - Pages: race tables (532-538). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/rules/models.py`.
- **R14** — A "-" cost means the class can't buy the skill. Only the Barbarian table has
  them, and Barbarians can't multi-class; the app refuses such a purchase rather than
  guessing.
  - Pages: Barbarians (538). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/engine/pricing.py`.
- **R15** — Background skills cost a flat 5 CP per level bought (Proficiency, Expertise,
  Mastery: one purchase each). Levels bought with CP don't count towards the limit on free
  background skills.
  - Pages: Backgrounds (582), race tables. Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/events.py`,
    `src/tl_character_creator/data/curated/guilds/artisans.yaml`.
- **R16** — Spell Weave is a General-school spell. "Self to Touch" is a Magic Adept ability:
  bought per spell chain at the Magic Adept cost, one use per hour per purchase, and it can
  be bought again.
  - Pages: Skills (529 / 799), Magic (44). Applied in: `rules/PLAN.md`.
- **R17** — Refocusing a Favoured Weapon costs no CP: the purchase's weapon just changes.
  The 3 games without the ability aren't tracked.
  - Date: 2026-12-24 (review ruling 6). Applied in: `rules/PLAN.md` (M4b step 2, not built
    yet).
- **R152** — A guild cost reduction with a condition the app can't check (Temples of
  Chaos / Anarchy: damage spells; Artisans: background skills relevant to their trade)
  is taken by confirming it on the purchase: the replay then charges the cheaper price
  and notes the condition. Unconfirmed, it charges the full price with a note offering
  the cheaper one.
  - Pages: Temples (547), Artisans (347). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/events.py` (`Buy.condition_met`),
    `src/tl_character_creator/character/replay.py`.
- **R153** — When an example sheet's recorded cost matches a conditional price (and not
  the full one), the condition is taken as confirmed, in the report and the timeline.
  - Pages: none (the example sheets). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/sheets/report.py`, `src/tl_character_creator/sheets/timeline.py`.
- **R154** — Conditions that the purchase itself settles are worked out, not confirmed:
  the Foresters' Tanning (the background skill named), the Temple of Might's Knockback
  (the Weapon Adept ability), the Towers' Magic Ritual level 0 for the primary school,
  and the Healers' masteries in the listed healing castings (the adept's chain).
  - Pages: Foresters (548), Temples (547), Towers (80), Healers (805). Date: 2026-12-25.
    Applied in: `src/tl_character_creator/rules/effects.py` (`SkillSelector`),
    `src/tl_character_creator/engine/base.py`, the guilds' curated files.

## Weapon and armour skills

- **R18** — Melee weapons are 1H Weapon, 2H Weapon, Fist, Dagger and Staff (plus Claw for
  monsters). Throwing is a missile weapon, with Longbow, 1H Crossbow and 2H Crossbow.
  - Applied in: `src/tl_character_creator/data/curated/skill_groups.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`, `tests/test_selectors.py`.
- **R19** — All melee attacks can Subdue; missile weapons (Throwing included) cannot. So a
  half-cost missile chain (Pathfinders' Throwing, Wardens' missile options) leaves Subdue
  out.
  - Applied in: `src/tl_character_creator/data/curated/skill_groups.yaml`,
    `src/tl_character_creator/data/curated/guilds/pathfinders.yaml`,
    `src/tl_character_creator/data/curated/guilds/wardens.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`.
- **R20** — "Armour skills" never include Manoeuvre in Armour.
  - Applied in: `src/tl_character_creator/data/curated/skill_groups.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`, `tests/test_selectors.py`.
- **R21** — Furs and Leather are different armours in play but one skill for buying
  ("Furs/Leather", as in the race tables). A free proficiency "from Fur, Leather or
  Reinforced Leather" is a choice of Furs/Leather or Reinforced Leather.
  - Applied in: `src/tl_character_creator/data/curated/skill_groups.yaml`,
    `src/tl_character_creator/data/curated/guilds/amazons.yaml`,
    `src/tl_character_creator/data/curated/guilds/guards.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`.
- **R22** — To wear two layers of the same armour, the armour skill is bought twice, at full
  cost each time (a free choice may also pick the same armour twice). A character may own
  any number of armour skills, as different body locations can wear different layers.
  - Applied in: `src/tl_character_creator/data/curated/guilds/guards.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`.

## Castings, schools, Paths and Sects

- **R23** — A spell costs the race/class base x (level + school order + 1): primary school
  +0, secondary +1, tertiary +2, and so on. The first elemental school makes both its
  neighbours the next schools together.
  - Pages: Magic (44). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/engine/pricing.py`,
    `src/tl_character_creator/character/replay.py`,
    `src/tl_character_creator/rules/paths.py`.
- **R24** — A non-Principle Path (Justice, Freedom, Balance, Might) also draws on its two
  adjacent Principles, which act like automatic secondary Paths: their miracles are learnt
  at level + 1; the Path's own miracles at their base level. The Path of Nature uses a Sect
  order, like schools.
  - Pages: Religion (45). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/engine/context.py`,
    `src/tl_character_creator/character/replay.py`,
    `src/tl_character_creator/rules/paths.py`.
- **R25** — Principle alternation (after a miracle from one Principle, one from every other
  Principle of the Path before another from it) applies to any class buying miracles. On a
  character it's a warning, not a block. The Planner allows it, with a warning that the
  choices are unbalanced.
  - Pages: Religion (45). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/checks.py`.
- **R26** — A character's Path is set at creation, or by the first miracle, Religious
  Ceremony, Consecrate Item or Read/Write Path Runes bought: Runes lock in the Path too.
  Later miracles must come from the Path or its Principles.
  - Pages: Religion (45). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/replay.py`.
- **R27** — Religious Ceremony and Consecrate Item can be learnt only for the character's own
  Path or Sect, not for its Principles' lists (Artificers excepted for Consecrate Item:
  R61).
  - Pages: Skills (New) (799). Date: 2026-12-24. Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/replay.py`, `tests/test_character.py`.
- **R28** — Read/Write Path Runes: the character's own Path first, then the Paths beside it
  on the Religion page's grid (not diagonal).
  - Pages: Skills (New) (799), Religion (45). Date: 2026-12-24. Applied in:
    `rules/PLAN.md`, `src/tl_character_creator/character/replay.py`,
    `src/tl_character_creator/rules/paths.py`.
- **R29** — Each change of Path adds +1 CP to the final price of every later class-based
  purchase (a free skill stays free). Every race-table row is class-based, Background
  Skills included. Miracles the new Path lacks are marked lost. Until the new Principles
  are balanced, other purchases get a warning that can be approved.
  - Pages: Religion (45). Date: 2026-12-24 ("class-based only": review ruling 3). Applied
    in: `rules/PLAN.md`, `src/tl_character_creator/engine/pricing.py`,
    `src/tl_character_creator/engine/context.py`,
    `src/tl_character_creator/character/replay.py`.
- **R30** — Read/Write Runes has no order surcharge (a flat cost); buying it only sets the
  school or Path order.
  - Applied in: `rules/PLAN.md`, `src/tl_character_creator/engine/base.py`.
- **R31** — Multicast, Combined Prayer and Multitrap cost the CP actually paid for the named
  entries (not their whole chains), as in the page's example. The entries are not priced
  again, so a later Path or guild change doesn't alter the cost.
  - Pages: Skills (New) (799). Date: 2026-12-24 (review ruling 4). Applied in:
    `rules/PLAN.md`, `src/tl_character_creator/character/replay.py`,
    `tests/test_character.py`.
- **R32** — Rank to learn for castings means CP already spent: for a level 5+ spell or
  miracle, the CP spent before this purchase must reach that level's Rank x 10. Unspent CP
  don't count. Levels 0-4 compare the character's Rank.
  - Pages: Castings (New) (797). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/engine/access.py`,
    `src/tl_character_creator/engine/context.py`.
- **R33** — Rank to learn: castings use the instant-cast column; Magic Ritual and Religious
  Ceremony use the ritual column. Enchant Item and Consecrate Item don't use it.
  - Pages: Castings (New) (797). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/engine/access.py`.
- **R34** — `[REQUEST]` castings, rituals and ceremonies: a guild member also needs the
  guild's Advanced Training; a character with no guild needs only the Ref request.
  - Pages: Castings (New) (797) over The Kingdom (514). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/engine/access.py`.
- **R35** — Table rows are prerequisite chains: within a row of a spell, miracle or trap
  table, every earlier entry must be bought first.
  - Pages: Castings (New) (797). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/replay.py`.
- **R36** — Low (0-4) and High (5-10) casting tables link by name: Fire Dart 10 continues
  Fire Dart 8. A row that starts in the High table (e.g. Fire Ball 2) has no prerequisite.
  - Applied in: `rules/PLAN.md`, `src/tl_character_creator/extract/casting_tables.py`.
- **R37** — Range variants (S)/(T)/(R) are separate purchases at their own level, chained in
  row order (Destroy (T) before Destroy (R)).
  - Applied in: `rules/PLAN.md`.
- **R38** — A prerequisite stated in a casting's description adds to the row chain; it
  doesn't replace it (Permanent Enervate needs Enervate (R) and Drain Life 68).
  - Applied in: `rules/PLAN.md`, `src/tl_character_creator/rules/prerequisites.py`.
- **R39** — Every casting list is kept, flagged: guild lists as guild-only extensions,
  proscribed lists as not for player characters. Buying from a guild-only list without
  the guild, or from a list not for PCs, is a warning that can be approved.
  - Applied in: `rules/PLAN.md`, `src/tl_character_creator/engine/access.py`.
- **R40** — The Death Sect of the Path of Nature uses the Death Path list.
  - Applied in: `rules/PLAN.md`.
- **R41** — The Spellsword list's skill entries (weapon/shield proficiencies, Strength,
  Ambidexterity, Mystic X) are spells, bought at the Learn Spell cost for their level; the
  spell gives the skill's effect while it lasts.
  - Pages: Spellsword (550). Applied in: `rules/PLAN.md`.

### Player-created castings

From the questions on player-created spells and miracles (M4b step 5).

- **R148** — Researching a new spell / miracle is its own event (list, name, the Ref's
  level, the agreed effect). It is blocked unless the character has Magic Ritual /
  Religious Ceremony for that list at the casting's level or higher.
  - Pages: Castings (New) (797). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/created.py`.
- **R149** — Refining isn't recorded and its weeks aren't worked out: buying the instant
  cast of a created casting is a warning to approve once it has been refined.
  - Pages: Castings (New) (797). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/created.py`.
- **R150** — A created casting may name the created casting before it in its chain
  ("Sear Flesh 4" before "Sear Flesh 9"); the earlier one must be learnt first, as in a
  listed chain.
  - Pages: Castings (New) (797). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/created.py`,
    `src/tl_character_creator/engine/base.py`.
- **R151** — A casting taught by its creator is recorded the same way, as free text,
  with no ritual-level check; learning its instant cast needs the same approval (the
  creator refined it).
  - Pages: Castings (New) (797), Player-created Castings (New) (791). Date: 2026-12-25.
    Applied in: `src/tl_character_creator/character/created.py`.

## Traps and Scouting Lore

- **R42** — Trap levels follow the mastery chain: level 0-5 = Proficiency to Legendary
  Mastery, which is also the Recognise Tracks level needed. Each named trap is bought
  separately at the race's Create Trap cost, n x (l + 1); some traps need other traps
  first (Fracture Trap needs Spike Trap 20). Disable Trap is in the same table and bought
  at the same cost.
  - Pages: Scouting Lore (New) (794). Applied in: `rules/PLAN.md` (trap lists not yet in
    the data: M4b step 3).
- **R43** — Traps follow the castings' rule: levels 3 / 4 / 5 need Rank 20 / 40 / 70, with
  that Rank's CP already spent before the purchase.
  - Pages: Scouting Lore (New) (794). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/engine/access.py`, `tests/test_access.py`.
- **R44** — Creature Lore and Forager Lore Mastery, Advanced and Legendary Mastery need Rank
  20 / 40 / 70, with that Rank's CP already spent, as for traps.
  - Pages: Scouting Lore (New) (794). Date: 2026-12-24 (review ruling 5). Applied in:
    `rules/PLAN.md`, `src/tl_character_creator/engine/access.py`, `tests/test_access.py`,
    `src/tl_character_creator/sheets/timeline.py`.
- **R45** — The Create Trap request gate is Level 4+ for the five Kingdom races but Level 5+
  for Amazons and Barbarians. Probably a site mistake (asked of the rules developers);
  the app follows it as written until the site changes.
  - Pages: race tables (532-538). Applied in: `rules/PLAN.md`.

## Guilds in general

- **R46** — Only the current guild's bonuses apply to prices (one guild at a time; changing
  guild is allowed). If several of its reductions cover one purchase, only the best one
  applies.
  - Pages: Guilds (77). Applied in: `rules/PLAN.md`, `src/tl_character_creator/engine/base.py`,
    `src/tl_character_creator/engine/pricing.py`.
- **R47** — After leaving a guild, none of its cost reductions apply to new purchases,
  whatever the tag (`[KEEP]` included); the tags matter for other bonuses.
  - Pages: Guilds (77). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/events.py`.
- **R48** — Bonus tags: `[KEEP]` kept after leaving; `[KEEP BOUGHT]` skills already bought at
  the guild price are kept, but no new purchases at that price; `[KEEP RESTRICTED]` kept
  only while the character follows the guild's restrictions; `[KEEP GAINED]` what has been
  gained so far is kept, but stops improving; `[LOSE]` lost on leaving.
  - Pages: Guilds (77). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/stats.py`.
- **R49** — Kept bonuses stay at their value on leaving the guild; they don't go on
  improving.
  - Applied in: `rules/PLAN.md`, `src/tl_character_creator/character/stats.py`,
    `src/tl_character_creator/character/state.py`.
- **R50** — Guild Rank = Rank minus the Rank at joining (minimum 1), as in the Yriana
  example; a guild joined at creation counts from Rank 0 (Guild Rank = Rank).
  - Pages: Guilds (77). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/replay.py`.
- **R51** — `[REQUEST]` always means asking the Character Ref, even when the guild's Advanced
  Training offers the skill. Guild training doesn't replace the request. `[REQUEST]` rows
  other than castings (Legendary Mastery, Create Trap 4+) need the training as well.
  - Applied in: `rules/PLAN.md`, `src/tl_character_creator/engine/access.py`.
- **R52** — `[RESTRICTED]` always needs Advanced Training, guild or not (a warning that can be
  approved). Advanced Training with a condition the app can't check counts as taught,
  with a note.
  - Applied in: `rules/PLAN.md`, `src/tl_character_creator/engine/access.py`.
- **R53** — A bonus's cheaper cost applies only to the skills it names. Other skills in the
  chain can still be bought at full cost (e.g. Pathfinders' and Wardens' half-cost
  "Proficiency...Advanced Mastery": Legendary Mastery is available at full cost through
  Advanced Training).
  - Applied in: `rules/GUILD_EFFECTS_DRAFT.md`,
    `src/tl_character_creator/data/curated/guilds/pathfinders.yaml`,
    `src/tl_character_creator/data/curated/guilds/wardens.yaml`.
- **R54** — Guild bonuses are read literally: each covers exactly what it says. Where a bonus
  doesn't mention Subdue or Favoured/Chosen Weapon, they're not included. Some of these
  readings may be corrected later, so each is kept easy to find (the per-guild rulings
  below).
  - Applied in: `rules/GUILD_EFFECTS_DRAFT.md`, the curated guild files.
- **R55** — Advanced Training "Melee Weapon skills to Legendary Mastery" covers the chains
  plus Subdue and Favoured/Chosen Weapon; Weapon Adepts need their own item. Likewise
  "Armour skills" covers the chains plus Combination / Enhanced Combination; Armour Adepts
  need their own item.
  - Applied in: `rules/GUILD_EFFECTS_DRAFT.md`,
    `src/tl_character_creator/data/curated/guilds/guards.yaml`,
    `src/tl_character_creator/data/curated/guilds/gladiators.yaml`.
- **R56** — A guild's "never learn ..." rule gives a warning on the character (like a
  `[RESTRICTED]` skill); other requirements ("never refuse a challenge") are shown, not
  enforced.
  - Applied in: `rules/GUILD_EFFECTS_DRAFT.md`, the curated guild files.
- **R57** — Buying a first miracle, ceremony, consecration or Runes for a Path the guild
  doesn't allow stays blocked. The block explains that the page says the character would
  be expelled from the guild.
  - Pages: Guilds (77). Date: 2026-12-24 (review ruling 1). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/checks.py`.
- **R58** — A Temple needs an exact Path match to join: having no Path is not enough. Other
  guilds may accept a character with no Path, as the Guilds page says.
  - Pages: Guilds (77), Temples (547). Applied in: `src/tl_character_creator/rules/effects.py`,
    `rules/GUILD_EFFECTS_DRAFT.md`, `src/tl_character_creator/data/curated/guilds/temple-of-*.yaml`
    (all nine Temples).

### Archers

- **R59** — "Longbow, 1H Crossbow or 2H Crossbow skills ... including Weapon Adepts" at half
  cost covers the chosen chain and its Adepts, not Favoured/Chosen Weapon.
  - Pages: Defenders (518). Applied in: `src/tl_character_creator/data/curated/guilds/archers.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`.
- **R60** — "Never wear heavy armour" and "never use any shield other than a small shield"
  are shown, and buying heavy armour or Large Shield skills gives a warning (Archers and
  Pathfinders).
  - Pages: Defenders (518). Applied in: `src/tl_character_creator/data/curated/guilds/archers.yaml`,
    `src/tl_character_creator/data/curated/guilds/pathfinders.yaml`.

### Artificers

- **R61** — Artificers can learn Consecrate Item for the Paths beside their own on the
  Religion page's grid, at an order surcharge of +1.
  - Pages: Artificers (516), Religion (45). Date: 2026-12-24. Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/data/curated/guilds/artificers.yaml`,
    `src/tl_character_creator/rules/effects.py`,
    `src/tl_character_creator/character/replay.py`, `tests/test_character.py`,
    `rules/GUILD_EFFECTS_DRAFT.md`.

### Artisans

- **R62** — "Skills in using their specific trade's products at 3/4 cost" covers the chains
  only: no Weapon Adepts, Favoured/Chosen Weapon, Subdue or Combination.
  - Pages: Artisans (347). Applied in: `src/tl_character_creator/data/curated/guilds/artisans.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`.
- **R63** — Which background skills are "relevant to their trade" (the free Mastery, and the
  3/4 cost bonus) is the player's choice, approved by the Ref. The free Mastery is three
  free Background Skills purchases in one skill.
  - Pages: Artisans (347). Applied in: `src/tl_character_creator/data/curated/guilds/artisans.yaml`.
- **R64** — Advanced Training "Basic skills in using the product of their trade to Legendary
  Mastery" is the chains only, without Subdue, Favoured/Chosen Weapon, Adepts or
  Combination.
  - Pages: Artisans (347). Applied in: `src/tl_character_creator/data/curated/guilds/artisans.yaml`.
- **R65** — "Never learn any skills which degrade or destroy an item" is shown only; no list of
  such skills is kept.
  - Pages: Artisans (347). Applied in: `src/tl_character_creator/data/curated/guilds/artisans.yaml`.

### Bladesingers

- **R66** — "This cannot take the cost below Warrior cost" means the Warrior cost for the
  character's own race (Bladesingers are Elves: the Elf Warrior cost).
  - Pages: Bladesingers (87). Applied in: `src/tl_character_creator/data/curated/guilds/bladesingers.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`.

### Bounty Hunters

- **R67** — "Weapon skills for weapons capable of performing Subdue attacks" at 3/4 cost is
  the melee weapon chains only. Subdue Proficiency comes free with the next bonus;
  Favoured/Chosen Weapon aren't included.
  - Pages: Bounty Hunters (486). Applied in: `src/tl_character_creator/data/curated/guilds/bounty-hunters.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`.
- **R68** — "Make Trap" is Create Trap. The "one level less" bonus also covers Disable Trap,
  which is bought at the Create Trap cost.
  - Pages: Bounty Hunters (486). Applied in: `src/tl_character_creator/data/curated/guilds/bounty-hunters.yaml`.

### Dark Blades

- **R69** — "All one handed weapon skills" at half cost is the 1H Weapon chain only.
  - Pages: Dark Blades (118). Applied in: `src/tl_character_creator/data/curated/guilds/dark-blades.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`.
- **R70** — "Not be a follower of Order, Justice, Life or Freedom" is shown, not enforced.
  - Pages: Dark Blades (118). Applied in: `src/tl_character_creator/data/curated/guilds/dark-blades.yaml`.

### Dark Druids

- **R71** — Dark Druids follow the Path of Nature, with Death as their primary Sect.
  - Pages: Dark Druids (250). Applied in: `src/tl_character_creator/data/curated/guilds/dark-druids.yaml`.

### Druids

- **R72** — Druids must follow one of the Nature Sects; having no Path is not allowed.
  - Pages: Druids (488). Applied in: `src/tl_character_creator/data/curated/guilds/druids.yaml`.
- **R73** — "Not use any metal weapon or wear any metal armour": metal armour is the heavy
  armour chains (buying them warns, as for Pathfinders). Weapons are ignored: the
  character is assumed to use non-metal versions.
  - Pages: Druids (488). Applied in: `src/tl_character_creator/data/curated/guilds/druids.yaml`.

### Foresters

- **R74** — "Fur/Leather Armour skills" at two-thirds cost is the Furs/Leather chain only,
  not Reinforced Leather.
  - Pages: Foresters (548). Applied in: `src/tl_character_creator/data/curated/guilds/foresters.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`.

### Gladiators

- **R75** — "Never learn any magic, religious or subterfuge skills" means the whole Magic,
  Religious and Subterfuge blocks of the skill tables (a warning on the character).
  - Pages: Gladiators (517). Applied in: `src/tl_character_creator/data/curated/guilds/gladiators.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`.
- **R76** — Gladiator Points come from the page's separate "Gladiator Points" section: one
  point per 3 Guild Ranks.
  - Pages: Gladiators (517). Applied in: `src/tl_character_creator/data/curated/guilds/gladiators.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`.
- **R77** — The Gladiator titles go by Guild Rank (the site's "Rank" is a slip): Champion
  from Guild Rank 16.
  - Pages: Gladiators (517). Applied in: `src/tl_character_creator/data/curated/guilds/gladiators.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`.

### Guards

- **R78** — "Armour skills (including Combination/Enhanced Combination)" at half cost covers
  the armour chains, Combination and Enhanced Combination, not Armour Adepts.
  - Pages: Defenders (518). Applied in: `src/tl_character_creator/data/curated/guilds/guards.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`.

### Healers

- **R79** — Triage ("from any miraculous list") is priced with the order surcharge of
  whichever list the character buys it from.
  - Pages: Healers (New) (805). Applied in: `rules/PLAN.md`.

### Humacti

- **R80** — Destroy Undead is Turn Undead cast as "Destroy Undead at <n-2>", so the Turn
  Undead chains cover it and it gets the Willpower bonus too.
  - Pages: Humacti (487). Applied in: `src/tl_character_creator/data/curated/guilds/humacti.yaml`.
- **R81** — The Willpower and Toughness bonuses "equal to his Rank divided by 10" mean Guild
  Rank.
  - Pages: Humacti (487). Applied in: `src/tl_character_creator/data/curated/guilds/humacti.yaml`.

### Paladins

- **R82** — Cure Disease: level 0 at Guild Rank 5, +1 per 5 Guild Ranks, up to 9, so level 9
  at Guild Rank 50. The site's "at Rank 55" is taken as a typo.
  - Pages: Paladins (86). Applied in: `src/tl_character_creator/data/curated/guilds/paladins.yaml`.
- **R83** — Paladins don't need a Path; if they have one, it must be Order, Justice, Life or
  Freedom.
  - Pages: Paladins (86). Applied in: `src/tl_character_creator/data/curated/guilds/paladins.yaml`.

### Shadow Masters

- **R84** — "Be a Drow" is shown, not checked, until monster-only races (Drow, Demons, Golems,
  Fae) exist with the monster work.
  - Pages: Shadow Masters (246). Applied in: `src/tl_character_creator/data/curated/guilds/shadow-masters.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`.

### Temples of Chaos and Anarchy

- **R85** — Their "spells that destroy or cause damage directly" aren't listed on the site,
  so they're the schools' spells with a condition the player confirms on each purchase.
  - Pages: Proscribed Guilds (109). Applied in: `src/tl_character_creator/data/curated/guilds/temple-of-chaos.yaml`,
    `src/tl_character_creator/data/curated/guilds/temple-of-anarchy.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`.

### Temple of Freedom

- **R86** — The libraries bonus (skills beyond the normal limits at double CP, with Guild
  Master permission and a Character Ref request) is kept as narrative.
  - Pages: Temples (547). Applied in: `src/tl_character_creator/data/curated/guilds/temple-of-freedom.yaml`.

### Temple of Order

- **R87** — "Spells which repair or mend" at half cost are the Earth Mend chains (Mend (T),
  Mend (R), Gather and Mend, Mass Mend): spells only, not the Order or Seasonal miracles.
  - Pages: Temples (547). Applied in: `src/tl_character_creator/data/curated/guilds/temple-of-order.yaml`,
    `rules/GUILD_EFFECTS_DRAFT.md`.

### Towers and Circle

- **R88** — Towers' "spells from his own School as if one level less" covers spells only;
  rituals get the separate level 0 half-cost bonus.
  - Pages: Towers (80). Applied in: `src/tl_character_creator/data/curated/guilds/towers.yaml`.
- **R89** — A Tower Mage buying a spell from another school gets a warning, like a Ref
  request.
  - Pages: Towers (80). Applied in: `src/tl_character_creator/data/curated/guilds/towers.yaml`.
- **R90** — Breaking the Towers' or Circle's rule on spreading spell levels over the schools
  gives a warning, not a block.
  - Pages: Towers (80), Circle (81). Applied in: `src/tl_character_creator/data/curated/guilds/towers.yaml`,
    `src/tl_character_creator/rules/effects.py`, `src/tl_character_creator/character/checks.py`.

### Wardens

- **R91** — The Priest / Mage casting bonus is one choice made on joining: Priests take a
  Priest option, Mages a Mage option, Scouts and Warriors any. A Priest/Mage multi-class
  still makes only one choice.
  - Pages: Defenders (518). Applied in: `src/tl_character_creator/data/curated/guilds/wardens.yaml`.
- **R92** — "One weapon skill chain at half cost" may be any weapon chain (missile options
  leave Subdue out: R19).
  - Pages: Defenders (518). Applied in: `src/tl_character_creator/data/curated/guilds/wardens.yaml`.

### Joining and leaving

From the questions on guild joining (M4b step 5).

- **R140** — A "starting character" (who "can join the guild immediately") is one who
  joins at creation or before earning any CP (an `EarnCP` event); any later join is a
  non-starting character's.
  - Pages: the guild pages' Joining fields. Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/replay.py`.
- **R141** — "A minimum of 5 ranks where they must have no guild affiliation. The
  Character Ref will decide if/when they are ready" is always a warning to approve, saying
  how many such Ranks the character has: the Ref may waive the minimum.
  - Pages: Temples (82), Paladins (86), Bladesingers (87), Illuminati (245), Artisans
    (347), Druids (488), Foresters (548), Healers (805). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/replay.py`, `src/tl_character_creator/rules/guilds.py`.
- **R142** — Those Ranks are counted just before joining: since the character last left a
  guild, or since creation if they never had one (from Rank 0, as a guild joined at
  creation counts).
  - Pages: as R141. Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/replay.py`.
- **R143** — A non-starting character's proof test ("must prove their worth", or the
  Artificers' "construct a magical/miraculous item") is a warning to approve once passed.
  - Pages: Humacti (487), Bounty Hunters (486), Demon Hunters (685), Artificers (516).
    Date: 2026-12-25. Applied in: `src/tl_character_creator/character/replay.py`,
    `src/tl_character_creator/rules/guilds.py`.

### Titles

From the questions on titles (M4b step 5).

- **R144** — Knights of the Kingdom and noble titles (Baron to Prince) are left out of the
  app: no character has achieved them in decades of game time.
  - Pages: Guilds (77), The Kingdom (514). Date: 2026-12-25. Applied in: `rules/PLAN.md`.
- **R145** — The Council and its votes are left out too: they have never come up.
  - Pages: The Kingdom (514). Date: 2026-12-25. Applied in: `rules/PLAN.md`.
- **R146** — The name a Druid takes in their title ("Oak Druid", "Bear Druid") is free
  text, not checked against the Druid's Sects.
  - Pages: Druids (488). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/titles.py`,
    `src/tl_character_creator/data/curated/guilds/druids.yaml`.
- **R147** — Artisans get no title until item creation is modelled (the titles go by the
  best item made).
  - Pages: Artisans (347). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/data/curated/guilds/artisans.yaml`.

## Defender ranks

- **R93** — Defender ranks (Corporal, Sergeant, ... Lieutenant, ...) are timeline events, not
  automatic, since they're "usually" gained at a Guild Rank or by appointment. The app
  notes when one comes before the Guild Rank it's usually gained at.
  - Pages: Defenders (518). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/events.py`,
    `src/tl_character_creator/character/ranks.py`.
- **R94** — On each track (NCO / officer) only the highest rank held counts, since each rank's
  abilities replace the previous one's; rank abilities are `[LOSE]`. **Superseded by R95**
  (2026-12-24).
  - Pages: Defenders (518). Applied in (formerly): `src/tl_character_creator/character/abilities.py`.
- **R95** — At each Guild Rank a character gets the NCO or the officer bonuses, whichever
  they received first ("the first they receive"). An NCO who becomes an officer keeps the
  NCO bonuses, alongside the officer ones once they start, and gets each officer title's
  bonuses one title late, for good, having "spent one rank as an NCO" (Kelvor: Lieutenant
  gains nothing, Captain gains the Lieutenant's bonuses, Overcaptain the Captain's).
  - Pages: Defenders (518). Date: 2026-12-24 (review ruling 2). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/ranks.py`,
    `src/tl_character_creator/character/state.py`,
    `src/tl_character_creator/data/curated/guild_groups/defenders.yaml`,
    `tests/test_character_rules.py`.
- **R96** — A title's bonus CP are given once per title, not again after a demotion and
  re-promotion. A demotion is its own event. The bonus CP come with the title's bonuses
  (so one title late on a lagging track, R95).
  - Pages: Defenders (518), Changelog (213). Date: 2026-12-24. Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/ranks.py`,
    `src/tl_character_creator/character/events.py`.
- **R97** — Officer promotions must be requested from the Character Ref (a warning that can
  be approved).
  - Pages: Defenders (518). Date: 2026-12-24. Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/ranks.py`,
    `src/tl_character_creator/data/curated/guild_groups/defenders.yaml`.
- **R98** — An officer's commission bought with Groats has no minimum Guild Rank and no
  superior equipment, and every later officer promotion must then be bought too (a
  warning).
  - Pages: Defenders (518). Date: 2026-12-24. Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/ranks.py`,
    `src/tl_character_creator/character/events.py`,
    `src/tl_character_creator/data/curated/guild_groups/defenders.yaml`.
- **R99** — An officer who changes style (Inspire / Self Preservation) restarts at the
  Lieutenant ability, which then improves with every promotion; after a second or later
  change, with every other promotion.
  - Pages: Defenders (518). Date: 2026-12-24. Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/ranks.py`,
    `src/tl_character_creator/data/curated/guild_groups/defenders.yaml`,
    `tests/test_character_rules.py`.
- **R118** — Each officer title's equipment gift (Superior / Master weapon, shield or
  armour) adds to the earlier ones. On demotion the gifts of the titles above are taken
  back ("usually confiscated"), and given back on re-promotion.
  - Pages: Defenders (518). Date: 2026-12-24. Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/ranks.py`, `tests/test_character_rules.py`.

## Character timeline

- **R100** — Replaying an event that breaks a hard rule still applies it and flags it with a
  block: a saved record is never silently changed. New purchases in the editor are
  refused.
  - Applied in: `rules/PLAN.md`, `src/tl_character_creator/character/replay.py`.
- **R101** — Hard blocks: prerequisites, Rank to learn, and invalid class combinations.
  Warnings, which can be approved (the approval is saved): `[RESTRICTED]` skills not taught,
  `[REQUEST]` skills, not enough CP, Principle alternation. A GM/Ref override mode is
  decided later, with monsters.
  - Applied in: `rules/PLAN.md`, `src/tl_character_creator/engine/access.py`,
    `src/tl_character_creator/character/state.py`.
- **R102** — Circle and Druid surcharge reductions are timeline events, checked for their
  Guild Rank (one per 15), for being delayed, and for the list having been learnt before
  then.
  - Pages: Circle (81), Druids (488). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/character/replay.py`.

## Example sheets

Facts about the example characters in `tests/characters/`, not rules rulings.

- **R103** — Bryce (`tests/characters/bryce.yaml`): Recognise Miracle at 4 is a mistake on the
  sheet; Forager Lore Advanced Mastery was learnt under older rules (it now needs 400 CP
  already spent, and only 397 were), so the sheet is fixed by moving it to `other:`.
  The sheet is old and worked under other rules, so fix it rather than the app (user,
  2026-12-24): its old "Trip" trap became Entangle, the current level-0 trap that Trip
  and Entangle needs. Bryce's old Rank 100 plan was discarded.
- **R104** — Bryce Summer 2025 (`tests/characters/bryce-summer-2025.yaml`): Recognise Miracle
  at 4 and Create Talisman 1 at 5 (it costs 6) are mistakes on the sheet.
- **R105** — Bryntag (`tests/characters/bryntag.yaml`): Religious Ceremony (Order) 7, 8 and 9
  are mistakes on the sheet.
- **R106** — Elvin (`tests/characters/elvin.yaml`): the Wardens' half-cost weapon chain is 2H
  Weapon (for the Spear).
- **R107** — Kelvor (`tests/characters/kelvor.yaml`): Double Strength and Make Superior Light
  Armour are old costs (the sheet hasn't been updated in years); Enhance Life 1 to 33 is a
  mistake on the sheet.

## OutKingdom races and classes

- **R108** — Amazons and Barbarians have their own classes and cost tables, and can't
  multi-class.
  - Pages: Amazons (537), Barbarians (538). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/engine/base.py`.
- **R109** — OutKingdom characters can't join guilds, so each class section is curated like a
  guild and is always in force. What the race "does not have access to" needs Advanced
  Training (like `[RESTRICTED]`); what the class "has access to" is its Advanced Training.
  - Pages: Amazons (537), Barbarians (538). Applied in: `rules/PLAN.md`,
    `rules/GUILD_EFFECTS_DRAFT.md`, `src/tl_character_creator/engine/base.py`,
    `src/tl_character_creator/data/curated/guilds/amazons.yaml`,
    `src/tl_character_creator/data/curated/guilds/barbarians.yaml`.
- **R110** — The Amazon page marks the whole Learn Spell row `[REQUEST]`, so every Amazon spell
  needs Ref approval. This is intended.
  - Pages: Amazons (537). Applied in: `rules/PLAN.md`.
- **R111** — The OutKingdom "Read/Write Runes" and "Read/Write Temple Runes" are the same
  skills as "Read/Write School Runes" and "Read/Write Path Runes" (stored under the Kingdom
  name).
  - Pages: Amazons (537), Barbarians (538). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/extract/race_tables.py`.
- **R112** — The site's conditions "Witch Doctors with a Fetch" and "Shaman with a Spirit
  Guide" are ignored: every Witch Doctor gains a Fetch, and every Shaman a Spirit Guide, at
  the required Rank, so their Advanced Training is the class's.
  - Pages: Barbarians (538). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/data/curated/guilds/barbarians.yaml`.

## Site quirks and spelling

- **R113** — "(New)" pages supersede their counterparts. The Kingdom race cost tables
  (532-536) are still current, though they sit under the old "Skills" page.
  - Applied in: `rules/PLAN.md`, `rules/README.md`, `src/tl_character_creator/extract/pages.py`.
- **R114** — Struck-through entries on casting tables are removed; green entries are in.
  - Applied in: `rules/PLAN.md`, `src/tl_character_creator/extract/casting_tables.py`.
- **R115** — The site's "Beserker" is spelt **Berserker** in the app.
  - Pages: Barbarians (538). Applied in: `rules/PLAN.md`,
    `src/tl_character_creator/extract/guild_pages.py`,
    `src/tl_character_creator/extract/race_tables.py`.
- **R116** — "Studded Leather" is the old name for Reinforced Leather.
  - Pages: Defenders (518). Applied in: `src/tl_character_creator/data/curated/guilds/pathfinders.yaml`.
- **R117** — Older pages' "Miracle Masteries" / "Armour Masteries" are the skill tables'
  Miracle Adept / Armour Adept.
  - Pages: Changelog (213), proscribed guilds. Applied in: `rules/GUILD_EFFECTS_DRAFT.md`,
    `src/tl_character_creator/data/curated/guilds/temple-of-chaos.yaml`,
    `src/tl_character_creator/data/curated/guilds/temple-of-anarchy.yaml`.

## Purchase identity

From the review of `rules/PURCHASE_IDENTITY_DRAFT.md` (M4b step 2).

- **R119** — An armour skill's two copies (two layers) aren't tied to body locations:
  "upper body" / "lower body" on a sheet is only the player's own label, and layers can
  mix across locations.
  - Pages: Skills (799). Date: 2026-12-24. Applied in: `rules/PURCHASE_IDENTITY_DRAFT.md`,
    `src/tl_character_creator/engine/details.py`,
    `src/tl_character_creator/sheets/timeline.py`.
- **R120** — Combination needs Expertise in two armour skills, and Enhanced Combination
  needs Mastery in both armours of its pair, as hard prerequisites (blocks). The two must
  be separately purchased skills: two different armours, or both layers of one armour.
  - Pages: Skills (799). Date: 2026-12-24. Applied in: `rules/PURCHASE_IDENTITY_DRAFT.md`,
    `src/tl_character_creator/character/identity.py`.
- **R121** — Cause Disease and Poison Touch choose the disease or poison when casting
  (the new text), so each is an ordinary casting bought once per level.
  - Pages: Death (793), Chaos (798). Date: 2026-12-24. Applied in:
    `rules/PURCHASE_IDENTITY_DRAFT.md`.
- **R122** — A guild bonus naming a race-table row covers every weapon type in it: the
  Pathfinders' half-cost "One Handed Weapon" chain covers both 1H Sharp and 1H Blunt.
  - Pages: Defenders (518). Date: 2026-12-24. Applied in: `rules/PURCHASE_IDENTITY_DRAFT.md`.
- **R123** — A purchase that doesn't say which weapon type, armour copy, ability, weapon
  or name it's for gets a warning, not a block, so old sheets still load.
  - Date: 2026-12-24. Applied in: `rules/PURCHASE_IDENTITY_DRAFT.md`,
    `src/tl_character_creator/character/identity.py`.
- **R124** — Background skill names are free text until the background skill tables
  are data (M4b step 5); then they're checked against them.
  - Pages: Backgrounds (582). Date: 2026-12-24. Applied in:
    `rules/PURCHASE_IDENTITY_DRAFT.md`, `src/tl_character_creator/engine/details.py`,
    `src/tl_character_creator/character/identity.py` (checked since M4b step 5).
- **R125** — Claw is a weapon type of its own, usually for monsters only; player
  characters use it through the Claw Hand miracle, for Weapon Adepts (not Disarm).
  - Pages: Skills (799). Date: 2026-12-24. Applied in: `rules/PURCHASE_IDENTITY_DRAFT.md`,
    `src/tl_character_creator/rules/weapons.py`,
    `src/tl_character_creator/data/curated/adepts.yaml`.

## Guild choices with a value

- **R126** — The Towers' specialisation (and mastery) needs the spell chain itself known
  up to level 4 (8), not its mass versions; the +1 (+2) still applies to the mass
  versions when cast.
  - Pages: Towers (80). Date: 2026-12-24. Applied in:
    `src/tl_character_creator/data/curated/guilds/towers.yaml`,
    `src/tl_character_creator/character/choices.py`.
- **R127** — A Temple of Freedom half-cost pick of a spell chain covers that chain only,
  not its mass versions (they're separate rows needing their own pick).
  - Pages: Temple of Freedom. Date: 2026-12-24. Applied in:
    `src/tl_character_creator/engine/base.py`.

## Kingdom Favour, Hero Abilities and lasting changes

From the review of `rules/KINGDOM_FAVOUR_DRAFT.md` (M4b step 4).

- **R128** — Threshold Increase can be taken any number of times (some characters spend
  all their Kingdom Favour on it, e.g. a Human Mage). Each one only changes the price of
  points bought after it.
  - Pages: Kingdom Favour (650). Date: 2026-12-25. Applied in:
    `rules/KINGDOM_FAVOUR_DRAFT.md`, `src/tl_character_creator/character/favour.py`,
    `src/tl_character_creator/engine/pricing.py`.
- **R129** — Arcane Tuition prices a spell at Mage cost and a miracle at Priest cost for
  the race. Every tuition (Arcane, Battle, Scouting) covers a single purchase (the
  Mana / Standing / Life points excepted, as the page says).
  - Pages: Kingdom Favour (650). Date: 2026-12-25. Applied in:
    `rules/KINGDOM_FAVOUR_DRAFT.md`, `src/tl_character_creator/character/favour.py`.
- **R130** — Hero Abilities can be invented by the Character Refs at any time, often
  following the example list but for other skills (a Flexible Fighter for axes, an adept
  for another spell). The app keeps a curated list of known Hero Abilities, each with its
  effect on prices where it has one, modelled as well as possible; a new one is added
  when the Refs create it. An unknown Hero Ability is text only.
  - Pages: Example Hero Abilities (742). Date: 2026-12-25. Applied in:
    `rules/KINGDOM_FAVOUR_DRAFT.md`, `src/tl_character_creator/rules/hero_abilities.py`,
    `src/tl_character_creator/data/curated/hero_abilities.yaml`,
    `src/tl_character_creator/character/heroes.py`.
- **R131** — Summon Undead Servant takes its Life automatically when a level is bought
  (1 for the first level, then <n>); paying in Death Threshold instead (1 per 250 Life)
  is a choice recorded on the purchase.
  - Pages: Death (793). Date: 2026-12-25. Applied in: `rules/KINGDOM_FAVOUR_DRAFT.md`,
    `src/tl_character_creator/character/changes.py`,
    `src/tl_character_creator/character/events.py`.
- **R132** — Mana / Standing tied up in items is left to the player for now (a possible
  future enhancement).
  - Pages: Creating Items (72). Date: 2026-12-25. Applied in: `rules/PLAN.md`.
- **R133** — Delayed or withheld Kingdom Favour is an adjustment with a note; the app
  doesn't hold back KF until a Rank.
  - Pages: Kingdom Favour (650). Date: 2026-12-25. Applied in:
    `rules/KINGDOM_FAVOUR_DRAFT.md`, `src/tl_character_creator/character/events.py`.
- **R134** — A Spiritual Influence may last a fixed time, a fixed number of uses, or
  both. Its start date is recorded, chosen separately from when it's entered.
  - Pages: Spiritual Influences (530). Date: 2026-12-25. Applied in:
    `rules/KINGDOM_FAVOUR_DRAFT.md`, `src/tl_character_creator/character/events.py`,
    `src/tl_character_creator/character/heroes.py`.

- **R135** — Gift of Wealth's minimum Ranks (20 / 60 / 100 for 1 / 2 / 3 Favour) apply
  only to requisitioning the table's equipment (superior / masterwork / legendary
  weapons, armour, foci, base items). Taken as value instead, each Favour gives up to 21
  groats with no Rank limit: a Rank 60 character can spend 3 Favour on 63 groats.
  - Pages: Kingdom Favour (650). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/events.py`,
    `src/tl_character_creator/character/replay.py`.
- **R209** — Removing a stat point (Life, Mana or Standing) removes the latest one
  bought, refunding what it cost: points are priced in the order bought, so the latest
  is the one to undo (past a threshold, it cost the most).
  - Pages: none (`RemovePurchases`). Date: 2026-12-26 (code review). Applied in:
    `src/tl_character_creator/character/changes.py`, `tests/test_changes.py`.

## Fetch and Spirit Guide

From the questions on the Barbarian companions (M4b step 5).

- **R136** — A Path change's +1 CP doesn't apply to a Fetch's or Spirit Guide's
  improvements: their table isn't a class column, so it is always priced as written.
  - Pages: Barbarians (538), Religion (45). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/companions.py`.
- **R137** — A Witch Doctor's one school covers Magic Ritual and Enchant Item: either in
  a school other than their primary school is blocked.
  - Pages: Barbarians (538). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/companions.py`.
- **R138** — A Witch Doctor who changes school loses the Magic Ritual and Enchant Item
  levels of the old school: removed with no refund (kept on the record), like the CP spent
  on the Fetch. The new school becomes the primary school, and the school order restarts
  from it as if it were learnt first.
  - Pages: Barbarians (538). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/companions.py`,
    `src/tl_character_creator/character/replay.py`.
- **R139** — The Fetch's spell store is recorded as slots by level only; which spell is in
  each slot changes in play and is left to the player.
  - Pages: Barbarians (538). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/companions.py`.

## Combat values

From the questions on weapon damage, armour and shields (M5b, not built yet).

- **R162** — Blade Sharp and Bludgeon are special cases: their bonus does raise how much
  Strength can be added ("The enhancement from this spell increases the amount of
  Strength that can be added to the damage"), despite the Castings page's general rule
  that boosting a weapon's Normal damage "does not allow more Strength to be used".
  - Pages: Earth (523), Castings (New) (797). Date: 2026-12-25. Applied in: `rules/PLAN.md`
    (M5b).
- **R163** — An item's quality counts in its base value, so it also raises every cap
  measured from the base (Strength "limited to the base weapon damage", armour skills and
  Strengthen up to double the base, Blade Sharp / Bludgeon up to the base).
  - Pages: The System (New) (787), Skills (New) (799). Date: 2026-12-25. Applied in:
    `rules/PLAN.md` (M5b).
- **R164** — The old Changelog cap ("The maximum amount that a shield can be Strengthened
  to is twice the shield's base Breakage Value") no longer applies.
  - Pages: Changelog (213). Date: 2026-12-25. Applied in: `rules/PLAN.md` (M5b).
- **R165** — Scale armour counts as Banded: 5 Normal protection (The System (New) and Armour
  Standards; the Equipment Costs page's 4 is out of date).
  - Pages: The System (New) (787), Armour Standards (651), Equipment Costs (545). Date:
    2026-12-25. Applied in: `rules/PLAN.md` (M5b).
- **R166** — No off-hand damage is shown for a character without Ambidexterity (they
  probably don't use an off-hand weapon), and the case of a skilled off-hand weapon
  without Ambidexterity isn't modelled.
  - Pages: Skills (New) (799). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/combat.py`.
- **R167** — Strength adds damage to thrown weapons (as 1H weapons) and missile weapons
  (by their size: a Longbow and a 2H Crossbow as 2H, a 1H Crossbow as 1H), still limited
  to the base.
  - Pages: Skills (New) (799). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/extract/system_page.py`,
    `src/tl_character_creator/character/combat.py`.
- **R168** — Favoured and Chosen Weapon apply by style: to every weapon in the inventory
  of the purchase's weapon type, not to one named weapon.
  - Pages: Skills (New) (799). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/combat.py`.
- **R169** — A player character's claws come from the Claw Hand miracle: their base
  damage is its level ("claws which do `<n>` points of Normal damage per hit"), not The
  System table's "Claws 2+" (a monster's). They're never halved for lack of skill (no
  race table has a Claw skill: R125), and Strength adds +1 per level, not limited to the
  base. To revisit for monsters.
  - Pages: Animal (492), The System (New) (787), Skills (New) (799). Date: 2026-12-25.
    Applied in: `src/tl_character_creator/character/combat.py` (the Claw Hand base comes
    with the weapon castings, M5b slice 1b).
- **R170** — Conditional Power damage on a weapon is shown by its usual value: Shadow
  Blade and Sun Blade at dusk ("adds `<n>` Power damage"), Bless and Unholy Strike at
  `<n>` with a note of who it's effective against.
  - Pages: Dark (242), Illuminati (245), Life (493), Death (526). Date: 2026-12-25.
    Applied in: `src/tl_character_creator/data/curated/casting_effects.yaml`.
- **R171** — A cast Strength ("not cumulative with any other strength increasing
  spell/miracle or with any Strength increasing skill") doesn't add to the Strength
  skill: the higher of the two counts.
  - Pages: Earth (523), Spellsword (550), Order (790), Animal (492). Date: 2026-12-25.
    Applied in: `src/tl_character_creator/data/curated/casting_effects.yaml`.
- **R172** — Hand-attack effects (Storm Hand; the Forms' hand attacks, with their
  selections) are left out of the weapon slice for now; Claw Hand gives the claws' base
  (R169).
  - Pages: Air (520), Weather (219), the Forms. Date: 2026-12-25. Applied in:
    `src/tl_character_creator/data/curated/casting_effects.yaml`.
- **R173** — Shillelagh's limit ("the total damage provided from the weapon and this
  miracle cannot exceed double the base") applies to both its options: Normal or Power
  damage, at most the weapon's base.
  - Pages: Tree (528). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/data/curated/casting_effects.yaml`.
- **R174** — When castings that can't stack force a choice on a weapon, the what-if shows
  both options side by side: the best for Normal damage and the best for Power damage
  (one row when the same castings are best for both).
  - Pages: Castings (797, "Stacking Weapon Spells/Miracles"). Date: 2026-12-25. Applied
    in: `src/tl_character_creator/character/whatif/weapons.py`.
- **R175** — Gladiator Points in the weapon what-if: two rows side by side (as R174), every
  point split the best way between Normal damage and Strength for the most Normal damage,
  and every point on Mystic Power damage. Normal damage from Gladiator Points isn't
  capped by the weapon's base (the page doesn't say; the user's ruling).
  - Pages: Gladiators (517, "Gladiator Points"). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/whatif/weapons.py`,
    `src/tl_character_creator/data/curated/guilds/gladiators.yaml`.
- **R176** — Gladiator Points' Normal damage boosts the base, so it raises the Strength
  limit too ("limited to the base weapon damage").
  - Pages: Gladiators (517), Skills (799, Strength table). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/combat.py`.
- **R177** — Berserk Rage's Strength categories raise the Strength skill only: the
  Strength that counts is the higher of skill + Rage and a cast Strength (R171).
  - Pages: Barbarians (538, "Berserk Rage"). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/combat.py`,
    `src/tl_character_creator/data/curated/guilds/barbarians.yaml`.
- **R178** — Animal Druids: rather than listing which animals have claws (any animal may
  be chosen), the Druid selects whether their chosen animal has claws; if so Claw Hand
  cast on them does <n+1>.
  - Pages: Druids (488, "Animal"). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/data/curated/guilds/druids.yaml` (`druid_claws`),
    `src/tl_character_creator/character/whatif/weapons.py`.
- **R179** — A Strengthen cast on a Paladin's weapon dedicated with Strengthen doesn't
  stack with it: the higher counts. A different miracle (a Strengthen on a Bless weapon)
  stacks, as the page's example says.
  - Pages: Paladins (86, "Dedicated Weapon"). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/combat.py`.
- **R180** — Favoured / Chosen Weapon's conversion of its bonus Normal damage to Mystic
  damage is used in the "best for Power damage" row when it gives more Power damage; the
  Normal row never converts.
  - Pages: Skills (799, "Favoured Weapon", "Chosen Weapon"). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/whatif/weapons.py`.
- **R181** — When Favoured / Chosen Weapon's bonus is converted to Mystic damage (R180),
  the Strength limit keeps the bonus: only the bonus damage itself turns Mystic.
  - Pages: Skills (799, "Chosen Weapon"). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/combat.py`.
- **R182** — A Paladin's dedication (Strengthen or Bless) is the player's pick, whatever
  the Path (Paladins needn't have one); the page's Path guidance is a note, not enforced.
  For now.
  - Pages: Paladins (86, "Dedicated Weapon"). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/data/curated/guilds/paladins.yaml` (`paladin_dedication`).
- **R183** — The bar on a dedicated weapon taking "an enhancing miracle of the opposite
  Principle" isn't modelled.
  - Pages: Paladins (86, "Dedicated Weapon"). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/data/curated/guilds/paladins.yaml` (note).
- **R184** — A casting level bonus adds to a numbered entry's number ("<n+1>"); on an
  unnumbered chain (Strength) it raises the level, casting the highest entry at most that
  many levels higher (Towers: specialised Strength has no effect, mastered reaches the
  next entry).
  - Pages: Towers (80), Druids (488). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/character/whatif/weapons.py`.
- **R185** — A character has only one dedicated weapon.
  - Pages: Paladins (86, "Dedicated Weapon"). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/character/events.py` (`Character`).
- **R186** — Boosted Strength (Gladiator Points, Greater Rage) isn't capped at Quintuple
  Strength: every level adds per the Strength table (still limited to the base for 1H
  and 2H weapons).
  - Pages: Gladiators (517), Barbarians (538). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/character/whatif/weapons.py`.
- **R187** — Metal armour (for the Casting Penalty) is Heavy armour: Chain, Scale, Banded,
  Plate and their Magnetic Beast Alloy versions.
  - Pages: Magic (44, "Casting Penalty"), The System (New) (787, "Armour"). Date:
    2026-12-26. Applied in: `src/tl_character_creator/rules/equipment.py`
    (`ArmourKind.metal`), `src/tl_character_creator/character/armour.py`.
- **R188** — Armour worn without skill: only that piece's protection is halved (rounded
  down), at each location it covers; a skilled layer and Toughness aren't.
  - Pages: The System (New) (787, "Armour"). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/character/armour.py`.
- **R189** — Guild armour that doesn't stack (a Paladin's: "physical armour which provide
  armour DO NOT have their effects added") counts as the higher of it and the worn
  armour at each location; Toughness adds to either; guild armour that stacks adds.
  - Pages: Paladins (86). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/character/armour.py`.
- **R190** — The Casting Penalty counts the same armour points as the Dexterity Penalty
  (base + quality's protection bonus, less quality spent lowering that penalty, doubled
  without skill; no armour skills), metal armour only.
  - Pages: Magic (44), The System (New) (787, "Dexterity Penalty"). Date: 2026-12-26.
    Applied in: `src/tl_character_creator/character/armour.py`.
- **R191** — Strengthen on armour and armour skills have separate caps: each adds at most
  the piece's base (with quality), so armour can reach triple its base (as weapons:
  R163).
  - Pages: Order (790, "Strengthen"), Skills (799, "Armour"). Date: 2026-12-26. Applied
    in: `src/tl_character_creator/rules/casting_effects.py` (`PieceProtection`),
    `src/tl_character_creator/character/armour.py`.
- **R192** — The Forms (Fire / Earth / Water / Air / Light / Dark Form, Tree / Were /
  Cloud / Seasonal / Dire Form) are in the armour what-if: their armour and damage
  reduction options are curated, the best mix picked.
  - Pages: the Forms' lists. Date: 2026-12-26. Applied in:
    `src/tl_character_creator/data/curated/casting_effects.yaml`.
- **R193** — Protection that works only against some attacks (Bless on a person against
  Undead, Elemental Protection, Life Shield) is shown as notes with what it works
  against, not in the locations' totals.
  - Pages: Life (493), Seasonal (68). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/data/curated/casting_effects.yaml`,
    `src/tl_character_creator/character/whatif/armour.py`.
- **R194** — Within one School / Principle / Sect, the defensive castings' Normal and
  Power protective values are each the highest of its castings'; then the best of
  physical armour, spells and miracles counts.
  - Pages: Castings (797, "Stacking Defensive Spells/Miracles"). Date: 2026-12-26.
    Applied in: `src/tl_character_creator/character/whatif/armour.py`.
- **R195** — Strengthen on armour is shown both ways in the armour what-if: one casting
  on each piece (<n> each, at most its base) and one on the whole suit ("only <n/2>").
  - Pages: Order (790, "Strengthen"). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/data/curated/casting_effects.yaml`,
    `src/tl_character_creator/character/whatif/armour.py`.
- **R196** — Castings typed DR ("DR <n>[Normal]", "DR10 [Metal]") are defensive for
  stacking, as Defensive ones are: one School / Principle, others bounce ("DR<n>: The
  provides Damage Reduction defensive bonus").
  - Pages: Castings (797, "Types"). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/rules/castings.py` (`CastingType`),
    `src/tl_character_creator/character/whatif/armour.py`.
- **R197** — The Forms (typed "Non-stackable", not Defensive) go by their Type: their
  damage reduction and armour combine with defensive castings of any School /
  Principle.
  - Pages: Castings (797, "Types"), the Forms' lists. Date: 2026-12-26. Applied in:
    `src/tl_character_creator/character/whatif/armour.py`.
- **R198** — A casting's Types come from its description's Type field (Castings page,
  "Types"): only Armouring castings give a Dexterity Penalty (Iron / Bark / Fur Skin,
  Harden, Elemental Protection; not Mystic Armour or Eye of the Storm), and Defensive
  (or DR: R196) ones stack by School / Principle. "see Effect" (Bless) takes the
  Effect's bracketed types.
  - Pages: Castings (797, "Types"). Date: 2026-12-26 (the user pointed out the Type
    field). Applied in: `src/tl_character_creator/extract/casting_tables.py`,
    `src/tl_character_creator/character/whatif/armour.py`.
- **R199** — Strengthen on armour is Protective, not Defensive, so it isn't tied to the
  defensive castings' Principle: it combines with defensive miracles of any Principle.
  - Pages: Order (790, "Strengthen"), Castings (797, "Types"). Date: 2026-12-26. Applied
    in: `src/tl_character_creator/character/whatif/armour.py`.
- **R200** — Cast Power armour and guild Power armour don't add: the higher counts (as
  Paladin protection). **Superseded by R208** (2026-12-26): only for guild armour that
  doesn't stack.
  - Pages: Castings (797, "Stacking Defensive Spells/Miracles"), Paladins (86). Date:
    2026-12-26. Applied in (formerly): `src/tl_character_creator/character/armour.py`.
- **R201** — Armour that works only against some attacks (Bless on a person) gives no
  Dexterity Penalty in the what-if.
  - Pages: Life (493). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/character/whatif/armour.py`.
- **R202** — Strengthen on a shield adds its own "+<n>" to the Breakage Value (at most
  the base); the Castings page's Protective type ("increases the damage required to break
  the item by 3 per level") is out of date and not applied.
  - Pages: Order (790, "Strengthen"), Castings (797, "Types"). Date: 2026-12-26. Applied
    in: `src/tl_character_creator/data/curated/casting_effects.yaml`.
- **R203** — A shield's area is recorded, and the sheet warns when the character lacks
  the Strength a large shield needs ("Each additional 2 square feet, or part thereof,
  above 6 square feet requires the character to have a level of strength").
  - Pages: Skills (799, "<Shield> Proficiency"). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/character/shields.py`.
- **R204** — Reinforce, an example on the Player Created Castings page, is curated: a
  created casting of that chain on the Earth list gets its effects (shield Breakage
  +<n> x 2; armour +<n>, or <n/2> on a suit).
  - Pages: Player Created Castings (791). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/data/curated/casting_effects.yaml` (`created`),
    `src/tl_character_creator/character/whatif/castings.py`.
- **R205** — A shield's size comes from its area: under 4 square feet Small, 4 or more
  Large.
  - Pages: Skills (799, "<Shield> Proficiency"). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/character/shields.py`.
- **R206** — Strengthen and Reinforce on one shield don't add: only the better one counts
  (at most the base, with quality). Changed by the user the same day: it first said each
  added at most the base.
  - Pages: Order (790), Player Created Castings (791). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/character/whatif/shields.py`.
- **R207** — On armour, Strengthen and Reinforce don't add: "there can only be one source
  of improvement to normal armour at a time", so the better one counts (as on a shield:
  R206).
  - Pages: Order (790, "Strengthen"), Player Created Castings (791). Date: 2026-12-26.
    Applied in: `src/tl_character_creator/character/whatif/armour.py`,
    `src/tl_character_creator/character/armour.py`.
- **R208** — Guild armour that stacks ("Spells, Miracles or physical armour which
  provide armour have their effects added to this value": Temples of Order and Life,
  Demon Hunters, Humacti) is added to the best of the worn armour and the castings,
  Normal and Power alike: Temple of Order armour 4 and a Harden 4 make 8 of each.
  Guild armour that doesn't stack (a Paladin's: "DO NOT have their effects added")
  counts as the higher of it and the rest, Normal and Power alike (R189, R200).
  - Pages: Temples (82), Demon Hunters (685), Humacti (487), Paladins (86). Date:
    2026-12-26 (code review, bug 4). Applied in:
    `src/tl_character_creator/character/armour.py`, `tests/test_whatif_armour.py`.

## Unclear: check with the user

These look like rulings but aren't marked as the user's, or the sources disagree.

- **Character basics** (start with 20 CP, 80 MP for new players, MP rates by Rank, Rank =
  total CP / 10 with unspent CP counting and guild bonus CP not): `rules/PLAN.md` says
  "read from the page, not yet checked with the user".
- **Off-rules CP don't count for Rank unless the adjustment says so**:
  `src/tl_character_creator/character/events.py` (`Adjustment`); not marked as a ruling.
- **Free background skill limit**: 4 free levels below Rank 10, then one more every 10
  Ranks (5 at Rank 10, 6 at Rank 20, ...): `free_background_allowance` in
  `src/tl_character_creator/character/checks.py`. Read from the Backgrounds page; not
  marked as a ruling.
- **Castings (New) over The Kingdom (514)** for `[REQUEST]` castings without a guild (R34):
  the rules review asked to "just confirm the precedence"; no answer is recorded.
- **Opposite elemental schools (and Light / Dark) are closed unless the guild teaches them**:
  `src/tl_character_creator/character/replay.py`; not marked as a ruling.
- **Adepts have no level chain** (each Adept is one ability at its own level): found by
  replaying the sheets (`rules/PLAN.md`, M4 fourth slice; `character/replay.py`); not
  marked as a ruling.
- **The Barbarian classes' "be Human" accepts the Barbarian race**: commit b5f8797 and
  `rules/PLAN.md` (M4 fourth slice); not marked as a ruling.
- **An officer's style abilities never pass the title whose bonuses are in force**:
  `src/tl_character_creator/character/ranks.py`; not in `rules/PLAN.md`.
- **Purchases priced by their weapon type need it** (my reading while building R123):
  Subdue, Favoured and Chosen Weapon without a weapon type are blocked, not warned,
  because their price is "as" that weapon's skill. `character/identity.py`.
- **No weapon or spell needed for an Adept**: Weapon Adepts don't need the weapon's
  Proficiency, nor Magic / Miracle Adepts the chain's castings; the Skills page doesn't
  say so. `character/identity.py`.
- **A companion needs 50 CP spent on the character as well as Rank 5** (my reading of
  "are at least a Rank 5 Witchdoctor and so your first 50 CPs spent must be on your
  character"): both are checked. `src/tl_character_creator/character/companions.py`.
- **CP spent on a companion count as CP already spent** for castings and rituals of
  level 5+ (they are CP spent, and still count for Rank): `character/companions.py`.
- **Artisans Bowyer's "Missile Weapon Skills" includes Throwing**:
  `src/tl_character_creator/data/curated/guilds/artisans.yaml`; follows from R18, but not
  marked.
- **Strength follows the table (+1 per level with 1H weapons), not the Tyrel example**:
  the Skills page's Favoured Weapon example (https://www.bathlarp.co.uk/pages/799,
  "Favoured Weapon") has Triple Strength adding 5 with a 1H sword ("instead of the
  usual 4"), where the table gives 3. The Macey and G'Mord examples
  follow the table, and the 2019 Changelog made Strength "+1 damage to 1H weapons, 2
  damage to 2H weapons", so the Tyrel example looks older. `character/combat.py`.
- **Castings above level 10 can't be learnt as an instant cast once created** (797:
  "You cannot refine a spell/miracle that is greater than level 10"): blocked, as the
  page says; my reading alongside R149. `src/tl_character_creator/character/created.py`.
- **Created castings go on a School, Path or Sect list only**, not a guild list, and
  can't take a name the list already has. `src/tl_character_creator/character/created.py`.
- **A Druid's title name chosen at Guild Rank 10 or below is a warning to approve**
  (my reading while building R146): the Sects say "Above Guild Rank 10", but Weather
  says "At Guild Rank 10". `src/tl_character_creator/character/titles.py`.
- **A Multicast's or Combined Prayer's "type" is the casting's name chain** (my reading
  while fixing the review's bug 5): "Different types (i.e. if one spell is Fire Dart 6
  you can't have any other Fire Dart spell" (https://www.bathlarp.co.uk/pages/799,
  "Multicast"), as a Multitrap's trap already was. So two entries of one table row
  with different names (Ignite and Combust 2) may be combined.
  `src/tl_character_creator/character/identity.py`.
- **A guild membership the cost engine refuses** (my reading while fixing the review's
  bug 3): joining an unknown guild is a block and the character isn't in it; an
  unknown subtype or choice is a block and the guild is kept without them, to pick
  again (nothing can be priced with a refused membership, as with a refused pick).
  `src/tl_character_creator/character/replay.py`.
