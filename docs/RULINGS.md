# User rulings

A **ruling** is a decision by the project owner on how to read a rules page that is
unclear, contradicts another page, or doesn't say enough for the app to work it out. The
app follows the ruling, not a guess.

This file is the register of every ruling, so they can all be reviewed in one place: by
the project owner, and later by the club's Character Refs. Each ruling has a stable ID
(R1, R2, ...) to cite in code and docs. IDs are never reused or renumbered: a ruling that
is replaced stays here, marked **Superseded by R*n***.

**New rulings must be added here** (with the next free ID), as well as wherever they are
applied. Only readings the pages don't settle are rulings: what a page says plainly is
the rule, not a ruling. So on 2026-12-26 (code review) the rulings that only restated a
page were removed: R2, R8, R12, R16, R19, R23, R27, R28, R32, R38, R41, R71, R76, R80,
R83, R92, R98, R108, R110, R116, R171 and R185. Their IDs aren't reused; the pages they
cited say what they said.

Page numbers are the site's page ids (e.g. 35 = Characters, as in `rules/md/35-characters.md`).
"Review ruling *n*" refers to the numbered list "Rulings on the review's questions" in
`docs/PLAN_HISTORY.md`; "draft" is `docs/GUILD_EFFECTS_DRAFT.md`. "Applied in:
`docs/PLAN.md` (M5b ...)" and other milestone or step names point to the sections of
that name in `docs/PLAN_HISTORY.md`, the plan up to the first release.

## Under discussion

None at present.

## Characters and CP

- **R1** — One-off rewards and agreed changes outside the rules (e.g. "+7 Destiny" from a
  game, "half cost double Strength from Baron's", playtest costs) are recorded as an
  adjustment: extra CP, or an agreed cost on a purchase, each with a note.
  - Pages: none (outside the rules). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/events.py`, `tests/saves/golden/gaheris.yaml`.
- **R214** — CP from an adjustment (a one-off reward, R1) count towards Rank only if the
  adjustment says so: the Refs' rewards differ, and some CP don't count ("These CPs do not
  count against their overall Rank", Defenders 518).
  - Pages: Characters (35), Defenders (518). Date: 2026-12-26 (code review). Applied in:
    `src/tl_character_creator/character/events.py` (`Adjustment`).
- **R253** — A negative adjustment towards Rank that would take CP earned below 0 at its
  place on the timeline is blocked and not applied (a negative Rank can't be priced).
  The Adjust CP card won't add one, setting CP earned can't make one blocked, and
  Basics marks one "not applied" (e.g. after an earlier adjustment is removed; a block
  finding, as a purchase missing a removed prerequisite is).
  - Pages: none (outside the rules, as R1). Date: 2027-01-01 (user, code review).
    Applied in: `src/tl_character_creator/character/replay.py` (`adjust`),
    `src/tl_character_creator/gui/session.py` (`Session.set_cp_earned`),
    `src/tl_character_creator/gui/view.py` (`AdjustmentLine.applied`).
- **R3** — The app doesn't track games, so the "at most 30 CP from MP between games" cap is
  not enforced (at most a note). MP spends are still recorded at a Rank, because the MP to
  CP rate depends on Rank.
  - Pages: Characters (35). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/replay.py`.
- **R4** — When the rules change, a saved character is priced again under the new rules: it
  stores what was bought and when, not the CP paid. If that leaves it over budget, it's a
  "not enough CP" warning, not an error.
  - Applied in: `docs/PLAN.md` (save files, M6).
- **R5** — Skills removed or renamed by a rules change (Speed Cast, Shield Disarm,
  Throatslit, old trap levels, old weapon names) stay on the timeline, flagged, and the
  user can edit them.
  - Pages: Changelog (213). Date: 2026-12-24 (review ruling 8). Applied in:
    `docs/PLAN.md`, `src/tl_character_creator/data/curated/rules_changes.yaml` (R155-R158).
- **R155** — The rename / removal map covers changes since the 2019-10-8 update.
  - Pages: Changelog (213). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/data/curated/rules_changes.yaml`.
- **R156** — A purchase of something since removed is kept on the timeline but refunded:
  no longer owned, 0 CP, with a note saying when it was removed.
  - Pages: Changelog (213). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/purchases.py`, `src/tl_character_creator/character/outdated.py`.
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
    `src/tl_character_creator/character/purchases.py`.
- **R161** — The old Subdue chain (Proficiency to Legendary Mastery) became one skill in
  2023: old Subdue Proficiency replays as today's Subdue Proficiency; Specialisation and
  above are refunded and flagged.
  - Pages: Changelog (213). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/data/curated/rules_changes.yaml`.
- **R6** — Refused grants (e.g. a refused Summon Undead Servant, which still spends the CP
  and Life) aren't modelled; they're settled with the Character Refs.
  - Date: 2026-12-24 (review ruling 7). Applied in: `docs/PLAN.md`.
- **R7** — Hero Abilities never cost CP: they come from Kingdom Favour (KF). The app should
  keep a list of how much KF a character has and what each point was spent on, and the
  amount held must be editable (a character may not receive KF). The KF design also covers
  Hero Abilities from Spiritual Influences and GM grants, and permanent stat changes.
  - Pages: Kingdom Favour (650), Example Hero Abilities (742), Spiritual Influences (530).
    Date: 2026-12-24 (review ruling 9). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/events.py`.

## Classes and multi-classing

- **R9** — "Mage (Fire)" means a Mage whose primary school is Fire. A multi-class must
  combine two different base classes: Mage (Fire) + Mage (Earth) is not allowed, and
  neither is Priest + Priest (a Priest has a single primary Path).
  - Pages: Characters (35), Magic (44), Religion (45). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/engine/base.py`.
- **R10** — A multi-class pays the average of the two class costs, rounded down, minimum 1.
  For "n x level" skills each level's cost is averaged (Kagan's example: 10, 21, 31, 42),
  not the per-level rate. Any guild reduction comes after the averaging (rounded down,
  minimum 1).
  - Pages: Characters (35), Guilds (77). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/engine/pricing.py`, `tests/saves/golden/gaheris.yaml`.
- **R11** — Characters can't change class (the Changelog removed class changes; the
  Defenders page's example is old).
  - Pages: Changelog (213), Defenders (518). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/events.py`.

## Skill costs and pricing

- **R13** — A coloured "Level N+" note on a skill row means levels N and above are
  restricted (`[REQUEST]` or `[RESTRICTED]`); lower levels are not. The cost formula is the
  same at every level.
  - Pages: race tables (532-538). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/rules/models.py`.
- **R14** — A "-" cost means the class can't buy the skill. Only the Barbarian table has
  them, and Barbarians can't multi-class; the app refuses such a purchase rather than
  guessing.
  - Pages: Barbarians (538). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/engine/pricing.py`.
- **R15** — Background skills cost a flat 5 CP per level bought (Proficiency, Expertise,
  Mastery: one purchase each). Levels bought with CP don't count towards the limit on free
  background skills.
  - Pages: Backgrounds (582), race tables. Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/events.py`,
    `src/tl_character_creator/data/curated/guilds/artisans.yaml`.
- **R17** — Refocusing a Favoured Weapon costs no CP: the purchase's weapon just changes.
  The 3 games without the ability aren't tracked.
  - Date: 2026-12-24 (review ruling 6). Applied in: `docs/PLAN.md` (M4b step 2; the
    `Refocus` event).
- **R152** — A guild cost reduction with a condition the app can't check (Temples of
  Chaos / Anarchy: damage spells; Artisans: background skills relevant to their trade)
  is taken by confirming it on the purchase: the replay then charges the cheaper price
  and notes the condition. Unconfirmed, it charges the full price with a note offering
  the cheaper one.
  - Pages: Temples (547), Artisans (347). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/events.py` (`Buy.condition_met`),
    `src/tl_character_creator/character/purchases.py`.
- **R153** — When an example sheet's recorded cost matches a conditional price (and not
  the full one), the condition is taken as confirmed, in the report and the timeline.
  **Retired** (2026-12-31, user): the hand-written sheets and their reader are gone;
  the golden saves record each confirmation on the purchase (R152).
  - Pages: none (the example sheets). Date: 2026-12-25. Applied in (formerly):
    `src/tl_character_creator/sheets/report.py`, `src/tl_character_creator/sheets/timeline.py`.
- **R154** — Conditions that the purchase itself settles are worked out, not confirmed:
  the Foresters' Tanning (the background skill named), the Temple of Might's Knockback
  (the Weapon Adept ability), the Towers' Magic Ritual level 0 for the primary school,
  and the Healers' masteries in the listed healing castings (the adept's chain).
  - Pages: Foresters (548), Temples (82), Towers (80), Healers (805). Date: 2026-12-25.
    Applied in: `src/tl_character_creator/rules/effects.py` (`SkillSelector`),
    `src/tl_character_creator/engine/base.py`, the guilds' curated files.

## Weapon and armour skills

- **R18** — Melee weapons are 1H Weapon, 2H Weapon, Fist, Dagger and Staff (plus Claw for
  monsters). Throwing is a missile weapon, with Longbow, 1H Crossbow and 2H Crossbow.
  - Applied in: `src/tl_character_creator/data/curated/skill_groups.yaml`,
    `docs/GUILD_EFFECTS_DRAFT.md`, `tests/rules/test_selectors.py`.
- **R20** — "Armour skills" never include Manoeuvre in Armour.
  - Applied in: `src/tl_character_creator/data/curated/skill_groups.yaml`,
    `docs/GUILD_EFFECTS_DRAFT.md`, `tests/rules/test_selectors.py`.
- **R21** — Furs and Leather are different armours in play but one skill for buying
  ("Furs/Leather", as in the race tables). A free proficiency "from Fur, Leather or
  Reinforced Leather" is a choice of Furs/Leather or Reinforced Leather.
  - Applied in: `src/tl_character_creator/data/curated/skill_groups.yaml`,
    `src/tl_character_creator/data/curated/guilds/amazons.yaml`,
    `src/tl_character_creator/data/curated/guilds/guards.yaml`,
    `docs/GUILD_EFFECTS_DRAFT.md`.
- **R22** — To wear two layers of the same armour, the armour skill is bought twice, at full
  cost each time (a free choice may also pick the same armour twice). A character may own
  any number of armour skills, as different body locations can wear different layers.
  - Applied in: `src/tl_character_creator/data/curated/guilds/guards.yaml`,
    `docs/GUILD_EFFECTS_DRAFT.md`.

## Castings, schools, Paths and Sects

- **R24** — A non-Principle Path (Justice, Freedom, Balance, Might) also draws on its
  adjacent Principles (two; all four for Balance), which act like automatic secondary
  Paths: their miracles are learnt
  at level + 1; the Path's own miracles at their base level. The Path of Nature uses a Sect
  order, like schools.
  - Pages: Religion (45). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/engine/context.py`,
    `src/tl_character_creator/character/paths.py`,
    `src/tl_character_creator/rules/paths.py`.
- **R25** — Principle alternation (after a miracle from one Principle, one from every other
  Principle of the Path before another from it) applies to any class buying miracles. On a
  character it's a warning, not a block. The Planner allows it, with a warning that the
  choices are unbalanced.
  - Pages: Religion (45). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/checks.py`.
- **R26** — A character's Path is set at creation, or by the first miracle, Religious
  Ceremony, Consecrate Item or Read/Write Path Runes bought: Runes lock in the Path too.
  Later miracles must come from the Path or its Principles. Confirmed 2026-12-26 (R211
  withdrawn): a Path named at creation is how a follower of a non-Principle Path who
  buys only its Principles' miracles is told apart.
  - Pages: Religion (45). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/replay.py`,
    `src/tl_character_creator/character/paths.py`.
- **R211** — A character has no Path until the first miracle, Religious Ceremony,
  Consecrate Item or Read/Write Path Runes bought, which sets it ("A character does not
  have a Path until he has learnt his first Miracle, Ceremony level, Consecrate Item
  level or Read/Write <Path> Runes"): a Path can't be given at creation. Runes lock in
  the Path too; later miracles must come from the Path or its Principles.
  **Withdrawn** (2026-12-26, the same day): Bastian (Justice), Gaheris (Might) and
  Terciel (Balance) own only their Principles' miracles, so no purchase shows their
  Path; R26 stands. A change of Path with no Path yet is blocked, though (there's
  none to change: `ChangePath`).
  - Pages: Religion (45, "Determining your Path"). Date: 2026-12-26 (code review).
- **R29** — Each change of Path adds +1 CP to the final price of every later class-based
  purchase (a free skill stays free). Every race-table row is class-based, Background
  Skills included. Miracles the new Path lacks are marked lost. Until the new Principles
  are balanced, other purchases get a warning that can be approved.
  - Pages: Religion (45). Date: 2026-12-24 ("class-based only": review ruling 3). Applied
    in: `docs/PLAN.md`, `src/tl_character_creator/engine/pricing.py`,
    `src/tl_character_creator/engine/context.py`,
    `src/tl_character_creator/character/paths.py`.
- **R30** — Read/Write Runes has no order surcharge (a flat cost); buying it only sets the
  school or Path order.
  - Applied in: `docs/PLAN.md`, `src/tl_character_creator/engine/base.py`.
- **R31** — Multicast, Combined Prayer and Multitrap cost the CP actually paid for the named
  entries (not their whole chains), as in the page's example. The entries are not priced
  again, so a later Path or guild change doesn't alter the cost.
  - Pages: Skills (New) (799). Date: 2026-12-24 (review ruling 4). Applied in:
    `docs/PLAN.md`, `src/tl_character_creator/character/purchases.py`,
    `tests/character/test_replay.py`.
- **R33** — Rank to learn: castings use the instant-cast column; Magic Ritual and Religious
  Ceremony use the ritual column. Enchant Item and Consecrate Item don't use it.
  - Pages: Castings (New) (797). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/engine/access.py`.
- **R34** — `[REQUEST]` castings, rituals and ceremonies: a guild member also needs the
  guild's Advanced Training; a character with no guild needs only the Ref request
  (Castings (New), 797, over The Kingdom, 514; confirmed by the user 2026-12-26).
  - Pages: Castings (New) (797) over The Kingdom (514). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/engine/access.py`.
- **R35** — Table rows are prerequisite chains: within a row of a spell, miracle or trap
  table, every earlier entry must be bought first.
  - Pages: Castings (New) (797). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/prerequisites.py`.
- **R36** — Low (0-4) and High (5-10) casting tables link by name: Fire Dart 10 continues
  Fire Dart 8. A row that starts in the High table (e.g. Fire Ball 2) has no prerequisite.
  - Applied in: `docs/PLAN.md`, `src/tl_character_creator/extract/casting_tables.py`.
- **R37** — Range variants (S)/(T)/(R) are separate purchases at their own level, chained in
  row order (Destroy (T) before Destroy (R)).
  - Applied in: `docs/PLAN.md`.
- **R39** — Every casting list is kept, flagged: guild lists as guild-only extensions,
  proscribed lists as not for player characters. Buying from a guild-only list without
  the guild, or from a list not for PCs, is a warning that can be approved.
  - Applied in: `docs/PLAN.md`, `src/tl_character_creator/engine/access.py`.
- **R40** — The Death Sect of the Path of Nature uses the Death Path list.
  - Applied in: `docs/PLAN.md`.

### Rituals and ceremonies

- **R240** — Magic Ritual (School) / Religious Ceremony (Path) at level L gives access,
  as rituals, to every casting of level L or lower on that School's or Path's lists, known
  as an instant or not. Player-created castings are not included (only their creator and
  those they teach have them, R148, R151). It gives no instant casts.
  - Pages: Rituals (73) "Modifying Rituals" ("a character with access to an instant
    spell/miracle also has access to the equivalent ritual"). Date: 2026-12-27. Applied
    in: `docs/PLAN.md` (M7, the sheet's Ritual view).
- **R241** — The casting penalty's extra ritual levels (Magic and Mages, the Hurl / Chuck /
  Lob example: "increases the time taken, casting damage etc.") raise the Mana cost too.
  The app leaves the casting penalty out of rituals: ritualists take their armour off.
  - Pages: Magic (44). Date: 2026-12-27. Applied in: `docs/PLAN.md` (M7).
- **R243** — Above the ritual skill R, a casting's ritual is within reach only if the
  character knows that casting as an instant ("a character with access to an instant
  spell/miracle also has access to the equivalent ritual"), and only up to 2R (a ritual
  "can modify an existing ritual that is up to twice his ritual skill level"): those
  levels show their casting damage (40 Life and 1 Death Threshold at R+1, and so on).
  Other levels above R are out of reach; above 2R, a ritual can't be scripted.
  - Pages: Rituals (73) "Modifying Rituals", "Casting Damage". Date: 2026-12-29.
    Applied in: `docs/PLAN.md` (M7 step 7).
- **R244** — Religious Ceremony (Path) covers the Path's own list and its Principles'
  lists (for Nature, its Sects); Magic Ritual (School) covers the School's list. A guild
  list extending a School or Path is covered while the character is in the guild (as the
  Magic and Miracles tabs show it).
  - Pages: Rituals (73). Date: 2026-12-29. Applied in: `docs/PLAN.md` (M7 step 7).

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
- **R218** — A created casting goes on a School, Path or Sect list only (guild lists are
  fixed extensions of their guilds), and can't take a name the list already has (two
  castings couldn't be told apart).
  - Pages: Castings (New) (797). Date: 2026-12-26 (code review). Applied in:
    `src/tl_character_creator/character/created.py`.

## Traps and Scouting Lore

- **R42** — Trap levels follow the mastery chain: level 0-5 = Proficiency to Legendary
  Mastery, which is also the Recognise Tracks level needed. Each named trap is bought
  separately at the race's Create Trap cost, n x (l + 1); some traps need other traps
  first (Fracture Trap needs Spike Trap 20). Disable Trap is in the same table and bought
  at the same cost.
  - Pages: Scouting Lore (New) (794). Applied in: `docs/PLAN.md` (M4b step 3: the trap
    list in the data set).
- **R43** — Traps follow the castings' rule: levels 3 / 4 / 5 need Rank 20 / 40 / 70, with
  that Rank's CP already spent before the purchase.
  - Pages: Scouting Lore (New) (794). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/engine/access.py`, `tests/engine/test_access.py`.
- **R44** — Creature Lore and Forager Lore Mastery, Advanced and Legendary Mastery need Rank
  20 / 40 / 70, with that Rank's CP already spent, as for traps.
  - Pages: Scouting Lore (New) (794). Date: 2026-12-24 (review ruling 5). Applied in:
    `docs/PLAN.md`, `src/tl_character_creator/engine/access.py`, `tests/engine/test_access.py`.
- **R45** — The Create Trap request gate is Level 4+ for the five Kingdom races but Level 5+
  for Amazons and Barbarians. Probably a site mistake (asked of the rules developers);
  the app follows it as written until the site changes. **Resolved on the site**
  (snapshot 2026-12-30): Amazons and Barbarians are now Level 4+ too.
  - Pages: race tables (532-538). Applied in: `docs/PLAN.md`.

## Guilds in general

- **R46** — Only the current guild's bonuses apply to prices (one guild at a time; changing
  guild is allowed). If several of its reductions cover one purchase, only the best one
  applies.
  - Pages: Guilds (77). Applied in: `docs/PLAN.md`, `src/tl_character_creator/engine/base.py`,
    `src/tl_character_creator/engine/pricing.py`.
- **R47** — After leaving a guild, none of its cost reductions apply to new purchases,
  whatever the tag (`[KEEP]` included); the tags matter for other bonuses.
  - Pages: Guilds (77). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/events.py`.
- **R48** — Bonus tags: `[KEEP]` kept after leaving; `[KEEP BOUGHT]` skills already bought at
  the guild price are kept, but no new purchases at that price; `[KEEP RESTRICTED]` kept
  only while the character follows the guild's restrictions; `[KEEP GAINED]` what has been
  gained so far is kept, but stops improving; `[LOSE]` lost on leaving.
  - Pages: Guilds (77). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/stats.py`.
- **R49** — Kept bonuses stay at their value on leaving the guild; they don't go on
  improving.
  - Applied in: `docs/PLAN.md`, `src/tl_character_creator/character/stats.py`,
    `src/tl_character_creator/character/state.py`.
- **R50** — Guild Rank = Rank minus the Rank at joining (minimum 1), as in the Yriana
  example; a guild joined at creation counts from Rank 0 (Guild Rank = Rank).
  - Pages: Guilds (77). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/guilds.py`.
- **R51** — `[REQUEST]` always means asking the Character Ref, even when the guild's Advanced
  Training offers the skill. Guild training doesn't replace the request. `[REQUEST]` rows
  other than castings (Legendary Mastery, Create Trap 4+) need the training as well.
  - Applied in: `docs/PLAN.md`, `src/tl_character_creator/engine/access.py`.
- **R52** — `[RESTRICTED]` always needs Advanced Training, guild or not (a warning that can be
  approved). Advanced Training with a condition the app can't check counts as taught,
  with a note.
  - Applied in: `docs/PLAN.md`, `src/tl_character_creator/engine/access.py`.
- **R53** — A bonus's cheaper cost applies only to the skills it names. Other skills in the
  chain can still be bought at full cost (e.g. Pathfinders' and Wardens' half-cost
  "Proficiency...Advanced Mastery": Legendary Mastery is available at full cost through
  Advanced Training).
  - Applied in: `docs/GUILD_EFFECTS_DRAFT.md`,
    `src/tl_character_creator/data/curated/guilds/pathfinders.yaml`,
    `src/tl_character_creator/data/curated/guilds/wardens.yaml`.
- **R54** — Guild bonuses are read literally: each covers exactly what it says. Where a bonus
  doesn't mention Subdue or Favoured/Chosen Weapon, they're not included. Some of these
  readings may be corrected later, so each is kept easy to find (the per-guild rulings
  below).
  - Applied in: `docs/GUILD_EFFECTS_DRAFT.md`, the curated guild files.
- **R55** — Advanced Training "Melee Weapon skills to Legendary Mastery" covers the chains
  plus Subdue and Favoured/Chosen Weapon; Weapon Adepts need their own item. Likewise
  "Armour skills" covers the chains plus Combination / Enhanced Combination; Armour Adepts
  need their own item.
  - Applied in: `docs/GUILD_EFFECTS_DRAFT.md`,
    `src/tl_character_creator/data/curated/guilds/guards.yaml`,
    `src/tl_character_creator/data/curated/guilds/gladiators.yaml`.
- **R56** — A guild's "never learn ..." rule gives a warning on the character (like a
  `[RESTRICTED]` skill); other requirements ("never refuse a challenge") are shown, not
  enforced.
  - Applied in: `docs/GUILD_EFFECTS_DRAFT.md`, the curated guild files.
- **R57** — Buying a first miracle, ceremony, consecration or Runes for a Path the guild
  doesn't allow stays blocked. The block explains that the page says the character would
  be expelled from the guild.
  - Pages: Guilds (77). Date: 2026-12-24 (review ruling 1). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/checks.py`.
- **R58** — A Temple needs an exact Path match to join: having no Path is not enough. Other
  guilds may accept a character with no Path, as the Guilds page says. **Superseded by
  R210** (2026-12-26).
  - Pages: Guilds (77), Temples (82, 547). Applied in: `src/tl_character_creator/rules/effects.py`,
    `docs/GUILD_EFFECTS_DRAFT.md`, `src/tl_character_creator/data/curated/guilds/temple-of-*.yaml`
    (all nine Temples).
- **R210** — Every guild that requires a Path accepts a character with no Path, as the
  Guilds page says ("You may only join that guild if you follow that Path(s) OR you have
  no Path"): Temples and Druids too, whose pages word it as the Paladins' do ("be a
  follower of the Path of ..."). The first miracle, ceremony, consecration or Runes must
  then be for the guild's Path (R57).
  - Pages: Guilds (77, "Path"), Temples (82), Druids (488), Paladins (86). Date: 2026-12-26 (code review).
    Applied in: `src/tl_character_creator/rules/effects.py` (`RequirePath`),
    `src/tl_character_creator/character/checks.py`, `src/tl_character_creator/planner/plan.py`,
    the curated guild files, `tests/character/test_guilds.py`.
- **R245** — A non-Principle Temple's "Miracles ... in the Path of X above level 4"
  covers the miracles its adjacent Principles grant (R24) as well as the Path's own
  list: Justice teaches Life and Order miracles, Freedom Life and Chaos, Might Order
  and Death, Balance all four, Anarchy Chaos and Death. Religious Ceremony and
  Consecrate Item stay own-Path only.
  - Pages: Temples (82, Advanced Training), Religion (45, "Gods who follow one of the
    5 non-Principle Paths ... are granted powers from all Principles which are
    adjacent"). Date: 2026-12-29 (user, from testing: a Temple of Justice priest was
    warned that Heal Wounds 32 isn't taught). Applied in:
    `src/tl_character_creator/data/curated/guilds/temple-of-{justice,freedom,might,balance,anarchy}.yaml`.

### Archers

- **R59** — "Longbow, 1H Crossbow or 2H Crossbow skills ... including Weapon Adepts" at half
  cost covers the chosen chain and its Adepts, not Favoured/Chosen Weapon.
  - Pages: Defenders (518). Applied in: `src/tl_character_creator/data/curated/guilds/archers.yaml`,
    `docs/GUILD_EFFECTS_DRAFT.md`.
- **R60** — "Never wear heavy armour" and "never use any shield other than a small shield"
  are shown, and buying heavy armour or Large Shield skills gives a warning (Archers and
  Pathfinders). Heavy armour or a large shield in the inventory is a problem on the
  character sheet (added 2026-12-26).
  - Pages: Defenders (518). Applied in: `src/tl_character_creator/data/curated/guilds/archers.yaml`,
    `src/tl_character_creator/data/curated/guilds/pathfinders.yaml`,
    `src/tl_character_creator/character/equipment_rules.py`, `tests/combat/test_equipment_rules.py`.
- **R239** — The Archers' "Advanced Training from one other Branch" is all of that
  branch's Advanced Training, choices included: an Archer who picks the Wardens must
  also make the Wardens' on-joining choice of magic or miracle access (user,
  2026-12-27). The branch's Bonuses aren't included (e.g. not the Wardens' healing /
  defensive castings at one level lower).
  - Pages: Defenders (518, "The Archers", "The Wardens"). Date: 2026-12-27 (second code
    review). Applied in: `src/tl_character_creator/engine/base.py`
    (`borrowed_membership`, `_borrowed_choices`), `src/tl_character_creator/engine/access.py`,
    `src/tl_character_creator/rules/curation.py` (`training_choices`), `tests/engine/test_access.py`.

### Artificers

- **R61** — Artificers can learn Consecrate Item for the Paths beside their own on the
  Religion page's grid, at an order surcharge of +1.
  - Pages: Artificers (516), Religion (45). Date: 2026-12-24. Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/data/curated/guilds/artificers.yaml`,
    `src/tl_character_creator/rules/effects.py`,
    `src/tl_character_creator/character/paths.py`,
    `src/tl_character_creator/character/purchases.py`, `tests/character/test_schools_and_paths.py`,
    `docs/GUILD_EFFECTS_DRAFT.md`.

### Artisans

- **R62** — "Skills in using their specific trade's products at 3/4 cost" covers the chains
  only: no Weapon Adepts, Favoured/Chosen Weapon, Subdue or Combination.
  - Pages: Artisans (347). Applied in: `src/tl_character_creator/data/curated/guilds/artisans.yaml`,
    `docs/GUILD_EFFECTS_DRAFT.md`.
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
- **R216** — The Bowyer's "Missile Weapon Skills" include Throwing, as every missile
  weapon bonus does (R18).
  - Pages: Artisans (347), Skills (New) (799). Date: 2026-12-26 (code review). Applied in:
    `src/tl_character_creator/data/curated/guilds/artisans.yaml`.

### Bladesingers

- **R66** — "This cannot take the cost below Warrior cost" means the Warrior cost for the
  character's own race (Bladesingers are Elves: the Elf Warrior cost).
  - Pages: Bladesingers (87). Applied in: `src/tl_character_creator/data/curated/guilds/bladesingers.yaml`,
    `docs/GUILD_EFFECTS_DRAFT.md`.

### Bounty Hunters

- **R67** — "Weapon skills for weapons capable of performing Subdue attacks" at 3/4 cost is
  the melee weapon chains only. Subdue Proficiency comes free with the next bonus;
  Favoured/Chosen Weapon aren't included.
  - Pages: Bounty Hunters (486). Applied in: `src/tl_character_creator/data/curated/guilds/bounty-hunters.yaml`,
    `docs/GUILD_EFFECTS_DRAFT.md`.
- **R68** — "Make Trap" is Create Trap. The "one level less" bonus also covers Disable Trap,
  which is bought at the Create Trap cost.
  - Pages: Bounty Hunters (486). Applied in: `src/tl_character_creator/data/curated/guilds/bounty-hunters.yaml`.
- **R246** — The free Subdue Proficiency is one per weapon type: once a Subdue-capable
  weapon type's Specialisation is bought, that type's Subdue Proficiency is free (Subdue
  is bought per weapon type; the replay gave one in all).
  - Pages: Bounty Hunters (486, "[KEEP BOUGHT] They gain the Subdue Proficiency skill
    for free when they purchase Weapon Specialisation in any weapon capable of
    performing Subdue attacks"). Date: 2026-12-30 (user, third code review). Applied
    in: `src/tl_character_creator/character/checks.py` (`guild_free_skill`),
    `tests/character/test_guilds.py`.

### Dark Blades

- **R69** — "All one handed weapon skills" at half cost is the 1H Weapon chain only.
  - Pages: Dark Blades (118). Applied in: `src/tl_character_creator/data/curated/guilds/dark-blades.yaml`,
    `docs/GUILD_EFFECTS_DRAFT.md`.
- **R70** — "Not be a follower of Order, Justice, Life or Freedom" is shown, not enforced.
  - Pages: Dark Blades (118). Applied in: `src/tl_character_creator/data/curated/guilds/dark-blades.yaml`.

### Druids

- **R72** — Druids must follow one of the Nature Sects; having no Path is not allowed.
  **Superseded by R210** (2026-12-26): no Path is allowed, as for every guild.
  - Pages: Druids (488). Applied in: `src/tl_character_creator/data/curated/guilds/druids.yaml`.
- **R73** — "Not use any metal weapon or wear any metal armour": metal armour is the heavy
  armour chains (buying them warns, as for Pathfinders). Weapons are ignored: the
  character is assumed to use non-metal versions. **Superseded by R225 and R226**
  (2026-12-26): metal armour as for the Foresters, and weapons checked by material.
  - Pages: Druids (488). Applied in: `src/tl_character_creator/data/curated/guilds/druids.yaml`.

### Foresters

- **R74** — "Fur/Leather Armour skills" at two-thirds cost is the Furs/Leather chain only,
  not Reinforced Leather.
  - Pages: Foresters (548). Applied in: `src/tl_character_creator/data/curated/guilds/foresters.yaml`,
    `docs/GUILD_EFFECTS_DRAFT.md`.

### Gladiators

- **R75** — "Never learn any magic, religious or subterfuge skills" means the whole Magic,
  Religious and Subterfuge blocks of the skill tables (a warning on the character).
  - Pages: Gladiators (517). Applied in: `src/tl_character_creator/data/curated/guilds/gladiators.yaml`,
    `docs/GUILD_EFFECTS_DRAFT.md`.
- **R77** — The Gladiator titles go by Guild Rank (the site's "Rank" is a slip): Champion
  from Guild Rank 16.
  - Pages: Gladiators (517). Applied in: `src/tl_character_creator/data/curated/guilds/gladiators.yaml`,
    `docs/GUILD_EFFECTS_DRAFT.md`.

### Guards

- **R78** — "Armour skills (including Combination/Enhanced Combination)" at half cost covers
  the armour chains, Combination and Enhanced Combination, not Armour Adepts.
  - Pages: Defenders (518). Applied in: `src/tl_character_creator/data/curated/guilds/guards.yaml`,
    `docs/GUILD_EFFECTS_DRAFT.md`.

### Healers

- **R79** — Triage ("from any miraculous list") is priced with the order surcharge of
  whichever list the character buys it from.
  - Pages: Healers (New) (805). Applied in: `docs/PLAN.md`.

### Humacti

- **R81** — The Willpower and Toughness bonuses "equal to his Rank divided by 10" mean Guild
  Rank.
  - Pages: Humacti (487). Applied in: `src/tl_character_creator/data/curated/guilds/humacti.yaml`.

### Paladins

- **R82** — Cure Disease: level 0 at Guild Rank 5, +1 per 5 Guild Ranks, up to 9, so level 9
  at Guild Rank 50. The site's "at Rank 55" is taken as a typo.
  - Pages: Paladins (86). Applied in: `src/tl_character_creator/data/curated/guilds/paladins.yaml`.

### Shadow Masters

- **R84** — "Be a Drow" is shown, not checked, until monster-only races (Drow, Demons, Golems,
  Fae) exist with the monster work.
  - Pages: Shadow Masters (246). Applied in: `src/tl_character_creator/data/curated/guilds/shadow-masters.yaml`,
    `docs/GUILD_EFFECTS_DRAFT.md`.

### Temples of Chaos and Anarchy

- **R85** — Their "spells that destroy or cause damage directly" aren't listed on the site,
  so they're the schools' spells with a condition the player confirms on each purchase.
  - Pages: Proscribed Guilds (109). Applied in: `src/tl_character_creator/data/curated/guilds/temple-of-chaos.yaml`,
    `src/tl_character_creator/data/curated/guilds/temple-of-anarchy.yaml`,
    `docs/GUILD_EFFECTS_DRAFT.md`.

### Temple of Freedom

- **R86** — The libraries bonus (skills beyond the normal limits at double CP, with Guild
  Master permission and a Character Ref request) is kept as narrative.
  - Pages: Temples (82). Applied in: `src/tl_character_creator/data/curated/guilds/temple-of-freedom.yaml`.

### Temple of Order

- **R87** — "Spells which repair or mend" at half cost are the Earth Mend chains (Mend (T),
  Mend (R), Gather and Mend, Mass Mend): spells only, not the Order or Seasonal miracles.
  - Pages: Temples (82). Applied in: `src/tl_character_creator/data/curated/guilds/temple-of-order.yaml`,
    `docs/GUILD_EFFECTS_DRAFT.md`.

### Towers and Circle

- **R88** — Towers' "spells from his own School as if one level less" covers spells only;
  rituals get the separate level 0 half-cost bonus.
  - Pages: Towers (80). Applied in: `src/tl_character_creator/data/curated/guilds/towers.yaml`.
- **R89** — A Tower Mage buying a spell from another school gets a warning, like a Ref
  request.
  **Superseded by R256** (2027-01-02): it is a Ref request.
  - Pages: Towers (80). Applied in: `src/tl_character_creator/data/curated/guilds/towers.yaml`.
- **R256** — The Towers' petition to learn from "a different School" (Restrictions) is
  a Character Ref request (shown REF, as a `[REQUEST]` row, needing no Advanced
  Training), for spells, Magic Ritual and Enchant Item in any school but the primary one.
  The ritual balance example's "could have up to 2 ritual levels in other school(s)"
  means that many may be requested, not that they're freely taught.
  - Pages: Towers (80). Date: 2027-01-02 (user, from a player's feedback). Applied in:
    `src/tl_character_creator/data/curated/guilds/towers.yaml`,
    `src/tl_character_creator/rules/effects.py` (`RequestSkills`),
    `src/tl_character_creator/engine/access.py`, `src/tl_character_creator/engine/base.py`
    (`_list_matches`).
- **R90** — Breaking the Towers' or Circle's rule on spreading spell levels over the schools
  gives a warning, not a block.
  - Pages: Towers (80), Circle (81). Applied in: `src/tl_character_creator/data/curated/guilds/towers.yaml`,
    `src/tl_character_creator/rules/effects.py`, `src/tl_character_creator/character/checks.py`.

### Wardens

- **R91** — The Priest / Mage casting bonus is one choice made on joining: Priests take a
  Priest option, Mages a Mage option, Scouts and Warriors any. A Priest/Mage multi-class
  still makes only one choice.
  - Pages: Defenders (518). Applied in: `src/tl_character_creator/data/curated/guilds/wardens.yaml`.
- **R249** — The Priest healing bonus also covers Mass Heal Wounds and Mass Heal Life,
  though the page's list of healing miracles leaves them out (an exception to R54's
  literal reading): they're healing miracles, each built on the Heal it's listed beside.
  - Pages: Defenders (518, "The Wardens", Bonuses); Order (239), Life (493). Date:
    2027-01-01 (user, from a tester's bug report). Applied in:
    `src/tl_character_creator/data/curated/guilds/wardens.yaml`,
    `tests/engine/test_pricing.py` (`test_warden_healing_bonus_covers_mass_heals`).

### Joining and leaving

From the questions on guild joining (M4b step 5).

- **R140** — A "starting character" (who "can join the guild immediately") is one who
  joins at creation or before earning any CP (an `EarnCP` event); any later join is a
  non-starting character's.
  - Pages: the guild pages' Joining fields. Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/guilds.py`.
- **R141** — "A minimum of 5 ranks where they must have no guild affiliation. The
  Character Ref will decide if/when they are ready" is always a warning to approve, saying
  how many such Ranks the character has: the Ref may waive the minimum.
  - Pages: Temples (82), Paladins (86), Bladesingers (87), Illuminati (245), Artisans
    (347), Druids (488), Foresters (548), Healers (805). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/guilds.py`, `src/tl_character_creator/rules/guilds.py`.
- **R142** — Those Ranks are counted just before joining: since the character last left a
  guild, or since creation if they never had one (from Rank 0, as a guild joined at
  creation counts).
  - Pages: as R141. Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/guilds.py`.
- **R143** — A non-starting character's proof test ("must prove their worth", or the
  Artificers' "construct a magical/miraculous item") is a warning to approve once passed.
  - Pages: Humacti (487), Bounty Hunters (486), Demon Hunters (685), Artificers (516).
    Date: 2026-12-25. Applied in: `src/tl_character_creator/character/guilds.py`,
    `src/tl_character_creator/rules/guilds.py`.
- **R223** — A guild membership the cost engine refuses (an unknown guild, subtype or
  choice) isn't joined: a block, and the character is in no guild until the event is
  fixed (nothing can be priced with it).
  - Pages: none (the app's handling of saved data). Date: 2026-12-26 (code review). Applied in:
    `src/tl_character_creator/character/guilds.py`.
- **R247** — The Defender branches' free Armour Proficiencies count together: those
  taken free in an earlier branch use up the new branch's (e.g. a Guard who took the
  Guards' two gets none as a Warden; an Archer who took the Archers' one has one of
  the Guards' two left). Leaving and rejoining one branch already gave none again.
  - Pages: Defenders (518: each branch's "[KEEP] They gain one Armour Proficiency ...";
    "Changing Defender branches ... gaining other Guild Rank based abilities follows
    the rules outlined above in 'Joining a Guild'"). Date: 2026-12-30 (user, third code
    review). Applied in: `src/tl_character_creator/character/checks.py`
    (`_taken_in_group`), `tests/character/test_guilds.py`.

### Titles

From the questions on titles (M4b step 5).

- **R144** — Knights of the Kingdom and noble titles (Baron to Prince) are left out of the
  app: no character has achieved them in decades of game time.
  - Pages: Guilds (77), The Kingdom (514). Date: 2026-12-25. Applied in: `docs/PLAN.md`.
- **R145** — The Council and its votes are left out too: they have never come up.
  - Pages: The Kingdom (514). Date: 2026-12-25. Applied in: `docs/PLAN.md`.
- **R146** — The name a Druid takes in their title ("Oak Druid", "Bear Druid") is free
  text, not checked against the Druid's Sects.
  - Pages: Druids (488). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/titles.py`,
    `src/tl_character_creator/data/curated/guilds/druids.yaml`.
- **R250** — A Druid chooses the name in their title once ("they can choose a
  particular tree"): it can't be changed later in the same membership (a second name
  is blocked). Basics' Change... corrects the name recorded, in its place on the
  timeline.
  - Pages: Druids (488, "Tree"). Date: 2027-01-01 (user). Applied in:
    `src/tl_character_creator/character/titles.py`,
    `src/tl_character_creator/gui/session.py` (`Session.set_title_name`).
- **R147** — Artisans get no title until item creation is modelled (the titles go by the
  best item made).
  - Pages: Artisans (347). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/data/curated/guilds/artisans.yaml`.
- **R219** — A Druid may take the name in their title from Guild Rank 10, for every Sect
  (Weather: "At Guild Rank 10"; Tree, Animal and Seasonal: "Above Guild Rank 10").
  - Pages: Druids (488). Date: 2026-12-26 (code review). Applied in:
    `src/tl_character_creator/data/curated/guilds/druids.yaml`, `tests/character/test_titles.py`.

## Defender ranks

- **R93** — Defender ranks (Corporal, Sergeant, ... Lieutenant, ...) are timeline events, not
  automatic, since they're "usually" gained at a Guild Rank or by appointment. The app
  notes when one comes before the Guild Rank it's usually gained at.
  - Pages: Defenders (518). Applied in: `docs/PLAN.md`,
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
  - Pages: Defenders (518). Date: 2026-12-24 (review ruling 2). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/ranks.py`,
    `src/tl_character_creator/character/state.py`,
    `src/tl_character_creator/data/curated/guild_groups/defenders.yaml`,
    `tests/character/test_ranks.py`.
- **R96** — A title's bonus CP are given once per title, not again after a demotion and
  re-promotion. A demotion is its own event. The bonus CP come with the title's bonuses
  (so one title late on a lagging track, R95).
  - Pages: Defenders (518), Changelog (213). Date: 2026-12-24. Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/ranks.py`,
    `src/tl_character_creator/character/events.py`.
- **R97** — Officer promotions must be requested from the Character Ref (a warning that can
  be approved).
  - Pages: Defenders (518). Date: 2026-12-24. Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/ranks.py`,
    `src/tl_character_creator/data/curated/guild_groups/defenders.yaml`.
- **R99** — An officer who changes style (Inspire / Self Preservation) restarts at the
  Lieutenant ability, which then improves with every promotion; after a second or later
  change, with every other promotion.
  - Pages: Defenders (518). Date: 2026-12-24. Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/ranks.py`,
    `src/tl_character_creator/data/curated/guild_groups/defenders.yaml`,
    `tests/character/test_ranks.py`.
- **R220** — An officer's style ability never passes the title whose bonuses are in force:
  after a change of style it catches up with it, but doesn't run ahead of a lagging
  track (R95, R99).
  - Pages: Defenders (518). Date: 2026-12-26 (code review). Applied in:
    `src/tl_character_creator/character/ranks.py`.
- **R118** — Each officer title's equipment gift (Superior / Master weapon, shield or
  armour) adds to the earlier ones. On demotion the gifts of the titles above are taken
  back ("usually confiscated"), and given back on re-promotion.
  - Pages: Defenders (518). Date: 2026-12-24. Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/ranks.py`, `tests/character/test_ranks.py`.
- **R248** — A Defender holds one title at a time. Becoming an officer is a transfer
  (Kelvor "requests transfer to become a CO"): the NCO title goes, its bonuses stay
  alongside (R95). An officer stays one: a transfer back to the NCO ranks is possible
  in theory but not modelled (not offered; a future plan). A Defender with no title is a
  Private, and a demotion can go down to it from the lowest title (the track's bonuses
  and equipment go; bonus CP stay, R96). Basics shows the title held and its changes:
  promotion one title up (bought commissions too, one title up only), transfer to
  Lieutenant, demotion one title down; each adds an event at the end of the timeline,
  and one that reverses the timeline's last event takes it off instead.
  - Pages: Defenders (518, "Defender Ranks"). Date: 2026-12-31 (user). Applied in:
    `docs/PLAN.md`, `src/tl_character_creator/character/ranks.py`,
    `src/tl_character_creator/data/curated/guild_groups/defenders.yaml`,
    `src/tl_character_creator/gui/group_ranks.py`, `src/tl_character_creator/gui/basics.py`,
    `tests/character/test_ranks.py`, `tests/gui/test_group_ranks.py`.

## Character timeline

- **R100** — Replaying an event that breaks a hard rule still applies it and flags it with a
  block: a saved record is never silently changed. New purchases in the editor are
  refused.
  - Applied in: `docs/PLAN.md`, `src/tl_character_creator/character/replay.py`.
- **R101** — Hard blocks: prerequisites, Rank to learn, and invalid class combinations.
  Warnings, which can be approved (the approval is saved): `[RESTRICTED]` skills not taught,
  `[REQUEST]` skills, not enough CP, Principle alternation. A GM/Ref override mode is
  decided later, with monsters.
  - Applied in: `docs/PLAN.md`, `src/tl_character_creator/engine/access.py`,
    `src/tl_character_creator/character/state.py`.
- **R102** — Circle and Druid surcharge reductions are timeline events, checked for their
  Guild Rank (one per 15) and for the list having been learnt before then. A reduction
  is the one due at the Guild Rank it's taken: one not taken when due lapses ("this
  bonus cannot be delayed"; Sy takes none at Guild Rank 30, Druids). Corrected
  2026-12-27 (second code review): reductions were numbered by how many were taken, so
  a lapsed one made later ones warn.
  - Pages: Circle (81), Druids (488). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/character/schools.py`,
    `tests/character/test_schools_and_paths.py`.
- **R251** — A surcharge reduction may name the Guild Rank it's for (15, 30, ...): the
  app has no game tracking, so every event after joining happens at the full Guild
  Rank, and the Guild Rank can't come from the timeline (R102 still holds for one that
  names none, e.g. save format 1). A named reduction is blocked if that Guild Rank
  isn't one a reduction comes at or it was taken already, and a warning if not reached
  yet. Whether the list was learnt before that Guild Rank is the player's word: only
  a list never learnt is a warning. Basics lists one row per 15 Guild Ranks reached,
  each with the School / Sect it went to, or none (lapsed). Changing any reduction in
  Basics first names the older ones (naming none) for the Guild Rank the replay
  counts them as, so the two kinds aren't mixed.
  - Pages: Circle (81), Druids (488). Date: 2027-01-01 (user, from a tester's bug
    report). Applied in: `src/tl_character_creator/character/events.py`
    (`ReduceSurcharge.guild_rank`, save format 2),
    `src/tl_character_creator/character/schools.py`,
    `src/tl_character_creator/gui/reductions.py`,
    `tests/character/test_schools_and_paths.py`
    (`test_sy_reductions_named_at_her_full_guild_rank`).
- **R238** — A guild's free skill choice is used once: removing a free skill doesn't give
  the choice back (e.g. a Guard's two free Armour Proficiencies). Rebirth / True Rebirth
  can't re-spend a free skill, as it cost nothing.
  - Pages: Defenders (518, "The Guards"), Seasonal (68, "Rebirth"). Date: 2026-12-27
    (second code review). Applied in: `src/tl_character_creator/character/checks.py`
    (the allowance counts removed free skills),
    `src/tl_character_creator/character/changes.py` (a Rebirth removing a free skill is
    blocked), `tests/character/test_changes.py`.

## Golden saves

Facts about the characters in the golden saves (`tests/saves/golden/`), not rules
rulings. "The sheet" is the player's own character sheet they were entered from.

- **R103** — Bryce (`tests/saves/golden/bryce.yaml`): Recognise Miracle at 4 is a mistake on
  the sheet; Forager Lore Advanced Mastery was learnt under older rules (it now needs 400
  CP already spent, and only 397 were), so it's recorded as a plain CP spend.
  The sheet is old and worked under other rules, so fix it rather than the app (user,
  2026-12-24): its old "Trip" trap became Entangle, the current level-0 trap that Trip
  and Entangle needs. Bryce's old Rank 100 plan was discarded.
- **R104** — Bryce Summer 2025 (`tests/saves/golden/bryce-summer-2025.yaml`): Recognise Miracle
  at 4 and Create Talisman 1 at 5 (it costs 6) are mistakes on the sheet.
- **R105** — Bryntag (`tests/saves/golden/bryntag.yaml`): Religious Ceremony (Order) 7, 8 and 9
  are mistakes on the sheet.
- **R106** — Elvin (`tests/saves/golden/elvin.yaml`): the Wardens' half-cost weapon chain is 2H
  Weapon (for the Spear).
- **R107** — Kelvor (`tests/saves/golden/kelvor.yaml`): Double Strength and Make Superior Light
  Armour are old costs (the sheet hasn't been updated in years); Enhance Life 1 to 33 is a
  mistake on the sheet.

## OutKingdom races and classes

- **R109** — OutKingdom characters can't join guilds, so each class section is curated like a
  guild and is always in force. What the race "does not have access to" needs Advanced
  Training (like `[RESTRICTED]`); what the class "has access to" is its Advanced Training.
  - Pages: Amazons (537), Barbarians (538). Applied in: `docs/PLAN.md`,
    `docs/GUILD_EFFECTS_DRAFT.md`, `src/tl_character_creator/engine/base.py`,
    `src/tl_character_creator/data/curated/guilds/amazons.yaml`,
    `src/tl_character_creator/data/curated/guilds/barbarians.yaml`.
- **R111** — The OutKingdom "Read/Write Runes" and "Read/Write Temple Runes" are the same
  skills as "Read/Write School Runes" and "Read/Write Path Runes" (stored under the Kingdom
  name).
  - Pages: Amazons (537), Barbarians (538). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/extract/race_tables.py`.
- **R112** — The site's conditions "Witch Doctors with a Fetch" and "Shaman with a Spirit
  Guide" are ignored: every Witch Doctor gains a Fetch, and every Shaman a Spirit Guide, at
  the required Rank, so their Advanced Training is the class's.
  - Pages: Barbarians (538). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/data/curated/guilds/barbarians.yaml`.

## Site quirks and spelling

- **R113** — "(New)" pages supersede their counterparts. The Kingdom race cost tables
  (532-536) are still current, though they sit under the old "Skills" page.
  - Applied in: `docs/PLAN.md`, `rules/README.md`, `src/tl_character_creator/extract/pages.py`.
- **R114** — Struck-through entries on casting tables are removed; green entries are in.
  - Applied in: `docs/PLAN.md`, `src/tl_character_creator/extract/casting_tables.py`.
- **R115** — The site's "Beserker" is spelt **Berserker** in the app.
  - Pages: Barbarians (538). Applied in: `docs/PLAN.md`,
    `src/tl_character_creator/extract/guild_pages.py`,
    `src/tl_character_creator/extract/race_tables.py`.
- **R117** — Older pages' "Miracle Masteries" / "Armour Masteries" are the skill tables'
  Miracle Adept / Armour Adept.
  - Pages: Changelog (213), proscribed guilds. Applied in: `docs/GUILD_EFFECTS_DRAFT.md`,
    `src/tl_character_creator/data/curated/guilds/temple-of-chaos.yaml`,
    `src/tl_character_creator/data/curated/guilds/temple-of-anarchy.yaml`.

## Purchase identity

From the review of `docs/PURCHASE_IDENTITY_DRAFT.md` (M4b step 2).

- **R119** — An armour skill's two copies (two layers) aren't tied to body locations:
  "upper body" / "lower body" on a sheet is only the player's own label, and layers can
  mix across locations.
  - Pages: Skills (799). Date: 2026-12-24. Applied in: `docs/PURCHASE_IDENTITY_DRAFT.md`,
    `src/tl_character_creator/engine/details.py`.
- **R120** — Combination needs Expertise in two armour skills, and Enhanced Combination
  needs Mastery in both armours of its pair, as hard prerequisites (blocks). The two must
  be separately purchased skills: two different armours, or both layers of one armour.
  - Pages: Skills (799). Date: 2026-12-24. Applied in: `docs/PURCHASE_IDENTITY_DRAFT.md`,
    `src/tl_character_creator/character/identity.py`.
- **R121** — Cause Disease and Poison Touch choose the disease or poison when casting
  (the new text), so each is an ordinary casting bought once per level.
  - Pages: Death (793), Chaos (798). Date: 2026-12-24. Applied in:
    `docs/PURCHASE_IDENTITY_DRAFT.md`.
- **R122** — A guild bonus naming a race-table row covers every weapon type in it: the
  Pathfinders' half-cost "One Handed Weapon" chain covers both 1H Sharp and 1H Blunt.
  - Pages: Defenders (518). Date: 2026-12-24. Applied in: `docs/PURCHASE_IDENTITY_DRAFT.md`.
- **R123** — A purchase that doesn't say which weapon type, armour copy, ability, weapon
  or name it's for gets a warning, not a block, so old sheets still load.
  - Date: 2026-12-24. Applied in: `docs/PURCHASE_IDENTITY_DRAFT.md`,
    `src/tl_character_creator/character/identity.py`.
- **R222** — Subdue, Favoured and Chosen Weapon without a weapon type are blocked, not
  warned (an exception to R123): their price is "As Weapon ..." for that type, so it
  can't be worked out without it.
  - Pages: Skills (New) (799). Date: 2026-12-26 (code review). Applied in:
    `src/tl_character_creator/character/identity.py`.
- **R242** — A Favoured or Chosen Weapon whose weapon isn't named is never a repeat of
  another: it may be a second weapon of the same style (two 1H Sharp swords used with
  Ambidexterity, each a Favoured Weapon: user, 2026-12-29). The row's limit of two
  still applies, and the unnamed weapon is still warned (R123). The same named weapon
  in the same style twice is a repeat, as before.
  - Pages: Skills (529) "Favoured Weapon may be purchased twice ... for two different
    weapons (Using two daggers ambidex)". Date: 2026-12-29. Applied in:
    `src/tl_character_creator/character/identity.py` (`buyable_again`).
- **R221** — A Multicast's or Combined Prayer's parts are of different "types" by the
  casting's name ("if one spell is Fire Dart 6 you can't have any other Fire Dart
  spell"), as a Multitrap's traps: Fire Dart 2 with Fire Dart 4 is refused; Ignite with
  Combust 2, from one table row, is allowed.
  - Pages: Skills (New) (799, "Multicast", "Combined Prayer"). Date: 2026-12-26 (code review). Applied in:
    `src/tl_character_creator/character/identity.py`.
- **R124** — Background skill names are free text until the background skill tables
  are data (M4b step 5); then they're checked against them.
  - Pages: Backgrounds (582). Date: 2026-12-24. Applied in:
    `docs/PURCHASE_IDENTITY_DRAFT.md`, `src/tl_character_creator/engine/details.py`,
    `src/tl_character_creator/character/identity.py` (checked since M4b step 5).
- **R125** — Claw is a weapon type of its own, usually for monsters only; player
  characters use it through the Claw Hand miracle, for Weapon Adepts (not Disarm).
  - Pages: Skills (799). Date: 2026-12-24. Applied in: `docs/PURCHASE_IDENTITY_DRAFT.md`,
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

From the review of `docs/KINGDOM_FAVOUR_DRAFT.md` (M4b step 4).

- **R128** — Threshold Increase can be taken any number of times (some characters spend
  all their Kingdom Favour on it, e.g. a Human Mage). Each one only changes the price of
  points bought after it.
  - Pages: Kingdom Favour (650). Date: 2026-12-25. Applied in:
    `docs/KINGDOM_FAVOUR_DRAFT.md`, `src/tl_character_creator/rules/favour.py`,
    `src/tl_character_creator/character/favour.py`,
    `src/tl_character_creator/engine/pricing.py`.
- **R129** — Arcane Tuition prices a spell at Mage cost and a miracle at Priest cost for
  the race. Every tuition (Arcane, Battle, Scouting) covers a single purchase (the
  Mana / Standing / Life points excepted, as the page says).
  - Pages: Kingdom Favour (650). Date: 2026-12-25. Applied in:
    `docs/KINGDOM_FAVOUR_DRAFT.md`, `src/tl_character_creator/rules/favour.py`,
    `src/tl_character_creator/character/favour.py`.
- **R252** — A tuition may buy any row of its race-table categories, not only the plain
  skill steps: Weapon / Armour Adept abilities, Favoured / Chosen Weapon, Subdue and
  Enhanced Combination (Battle); Lethal Strike, traps, Multitrap and background skills
  (Scouting); Magic / Miracle Adept abilities, Multicast, Combined Prayer and the Magic
  and Religious skills such as ritual levels (Arcane, besides spells and miracles).
  Arcane prices a Religious row at Priest cost, a Magic row at Mage cost (as R129).
  - Pages: Kingdom Favour (650). Date: 2027-01-01 (user). Applied in:
    `src/tl_character_creator/rules/favour.py` (`TUITION_CATEGORIES`),
    `src/tl_character_creator/character/favour.py` (`tuition_problems`,
    `tuition_class`), `src/tl_character_creator/gui/favour.py` (`tuition_offers`).
- **R130** — Hero Abilities can be invented by the Character Refs at any time, often
  following the example list but for other skills (a Flexible Fighter for axes, an adept
  for another spell). The app keeps a curated list of known Hero Abilities, each with its
  effect on prices where it has one, modelled as well as possible; a new one is added
  when the Refs create it. An unknown Hero Ability is text only.
  - Pages: Example Hero Abilities (742). Date: 2026-12-25. Applied in:
    `docs/KINGDOM_FAVOUR_DRAFT.md`, `src/tl_character_creator/rules/hero_abilities.py`,
    `src/tl_character_creator/data/curated/hero_abilities.yaml`,
    `src/tl_character_creator/character/heroes.py`.
- **R131** — Summon Undead Servant takes its Life automatically when a level is bought
  (1 for the first level, then <n>); paying in Death Threshold instead (1 per 250 Life)
  is a choice recorded on the purchase.
  - Pages: Death (793). Date: 2026-12-25. Applied in: `docs/KINGDOM_FAVOUR_DRAFT.md`,
    `src/tl_character_creator/character/changes.py`,
    `src/tl_character_creator/character/events.py`.
- **R254** — Summon Undead Servant levels paid in Death Threshold and bought at once
  share it: their Life is added up and paid as 1 Death Threshold per 250 Life, rounded
  up (e.g. miracle levels 0 to 4, Summon Undead Servant 1 to 16, for a new character: 31
  Life, 1 Death Threshold). What's left over is lost, not kept for a later purchase.
  With no game dates, levels that follow one another on the timeline (nothing else in
  between) count as bought at once. Replaces R131's "1 per 250 Life" for each level
  alone.
- **R255** — Among Summon Undead Servant levels bought at once (R254), some may be paid
  in Life and some in Death Threshold: the ones paid in Death Threshold still share it
  (e.g. 1 and 4 in Death Threshold, 2 in Life: 5 Life, 1 Death Threshold). Basics'
  "Pay in Life" on a lot's Death Threshold line pays the whole lot in Life; History
  switches one level.
  - Pages: Death (793). Date: 2027-01-01 (user, code review). Applied in:
    `src/tl_character_creator/character/changes.py` (`servant_sacrifice`),
    `src/tl_character_creator/gui/view.py` (`ChangeLine.servants`).
  - Pages: Death (793). Date: 2027-01-01 (user). Applied in:
    `src/tl_character_creator/character/changes.py` (`servant_sacrifice`),
    `src/tl_character_creator/character/state.py` (`ServantLot`).
- **R132** — Mana / Standing tied up in items is left to the player for now (a possible
  future enhancement).
  - Pages: Creating Items (72). Date: 2026-12-25. Applied in: `docs/PLAN.md`.
- **R133** — Delayed or withheld Kingdom Favour is an adjustment with a note; the app
  doesn't hold back KF until a Rank.
  - Pages: Kingdom Favour (650). Date: 2026-12-25. Applied in:
    `docs/KINGDOM_FAVOUR_DRAFT.md`, `src/tl_character_creator/character/events.py`.
- **R134** — A Spiritual Influence may last a fixed time, a fixed number of uses, or
  both. Its start date is recorded, chosen separately from when it's entered.
  - Pages: Spiritual Influences (530). Date: 2026-12-25. Applied in:
    `docs/KINGDOM_FAVOUR_DRAFT.md`, `src/tl_character_creator/character/events.py`,
    `src/tl_character_creator/character/heroes.py`.

- **R135** — Gift of Wealth's minimum Ranks (20 / 60 / 100 for 1 / 2 / 3 Favour) apply
  only to requisitioning the table's equipment (superior / masterwork / legendary
  weapons, armour, foci, base items). Taken as value instead, each Favour gives up to 21
  groats with no Rank limit: a Rank 60 character can spend 3 Favour on 63 groats.
  - Pages: Kingdom Favour (650). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/rules/favour.py`,
    `src/tl_character_creator/character/events.py`,
    `src/tl_character_creator/character/favour.py`.
- **R209** — Removing a stat point (Life, Mana or Standing) removes the latest one
  bought, refunding what it cost: points are priced in the order bought, so the latest
  is the one to undo (past a threshold, it cost the most). **Superseded by R224**
  (2026-12-26): the latest, for every kind of purchase.
  - Pages: none (`RemovePurchases`). Date: 2026-12-26 (code review). Applied in:
    `src/tl_character_creator/character/changes.py`, `tests/character/test_changes.py`.
- **R224** — Saved events have no ids: a removal names the purchase by what it is, and
  takes the latest matching one (the last bought is the one to undo, and its price is
  what's refunded), for every kind of purchase.
  - Pages: none (`RemovePurchases`; the save format). Date: 2026-12-26 (code review).
    Applied in: `src/tl_character_creator/character/changes.py`,
    `tests/character/test_changes.py`.

## Fetch and Spirit Guide

From the questions on the Barbarian companions (M4b step 5).

- **R136** — A Path change's +1 CP doesn't apply to a Fetch's or Spirit Guide's
  improvements: their table isn't a class column, so it is always priced as written.
  - Pages: Barbarians (538), Religion (45). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/companions.py`.
- **R137** — A Witch Doctor's one school covers Magic Ritual and Enchant Item: either in
  a school other than their primary school is blocked.
  - Pages: Barbarians (538). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/rules/companions.py`,
    `src/tl_character_creator/character/companions.py`.
- **R138** — A Witch Doctor who changes school loses the Magic Ritual and Enchant Item
  levels of the old school: removed with no refund (kept on the record), like the CP spent
  on the Fetch. The new school becomes the primary school, and the school order restarts
  from it as if it were learnt first.
  - Pages: Barbarians (538). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/companions.py`,
    `src/tl_character_creator/character/schools.py`.
- **R139** — The Fetch's spell store is recorded as slots by level only; which spell is in
  each slot changes in play and is left to the player.
  - Pages: Barbarians (538). Date: 2026-12-25. Applied in:
    `src/tl_character_creator/character/companions.py`.
- **R215** — CP spent on a Fetch or Spirit Guide count as CP already spent for learning
  castings and rituals of level 5+ (and traps and Lore steps): they're spent, and they
  count for Rank ("still includes any that have been transferred to their Fetch").
  - Pages: Barbarians (538), Castings (New) (797). Date: 2026-12-26 (code review). Applied in:
    `src/tl_character_creator/character/companions.py`.

## Combat values

From the questions on weapon damage, armour and shields (M5b).

- **R162** — Blade Sharp and Bludgeon are special cases: their bonus does raise how much
  Strength can be added ("The enhancement from this spell increases the amount of
  Strength that can be added to the damage"), despite the Castings page's general rule
  that boosting a weapon's Normal damage "does not allow more Strength to be used".
  - Pages: Earth (523), Castings (New) (797). Date: 2026-12-25. Applied in: `docs/PLAN.md`
    (M5b).
- **R163** — An item's quality counts in its base value, so it also raises every cap
  measured from the base (Strength "limited to the base weapon damage", armour skills and
  Strengthen up to double the base, Blade Sharp / Bludgeon up to the base).
  - Pages: The System (New) (787), Skills (New) (799). Date: 2026-12-25. Applied in:
    `docs/PLAN.md` (M5b).
- **R164** — The old Changelog cap ("The maximum amount that a shield can be Strengthened
  to is twice the shield's base Breakage Value") no longer applies. **Withdrawn**
  (2026-12-26): Order (New) (790, "Strengthen") still has the cap ("cannot exceed double
  the base Breakage Value"), and it applies, with quality in the base (R163, R202).
  - Pages: Changelog (213). Date: 2026-12-25. Applied in: `docs/PLAN.md` (M5b).
- **R165** — Scale armour counts as Banded: 5 Normal protection (The System (New) and Armour
  Standards; the Equipment Costs page's 4 is out of date).
  - Pages: The System (New) (787), Armour Standards (651), Equipment Costs (545). Date:
    2026-12-25. Applied in: `docs/PLAN.md` (M5b).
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
  of the purchase's weapon type, not to one named weapon. **Superseded by R212**
  (2026-12-26).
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
- **R217** — Strength follows the Strength table (+1 per level with a 1H weapon), not the
  Tyrel example's +5 for Triple Strength with a sword ("instead of the usual 4"): the
  table, the Macey and G'Mord examples and the 2019-10-8 Changelog ("Strength adds 1
  damage to 1H weapons") agree; the example looks older.
  - Pages: Skills (New) (799, "Strength", "Favoured Weapon"), Changelog (213). Date:
    2026-12-26 (code review). Applied in: `src/tl_character_creator/character/combat.py`.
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
  Strength that counts is the higher of skill + Rage and a cast Strength (a cast
  Strength is "not cumulative with ... any Strength increasing skill": Earth, 523).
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
  Dexterity Penalty in the what-if. **Superseded by R213** (2026-12-26): Bless on a person
  is typed Defensive only, so it gives none anyway.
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
- **R207** — On armour, Strengthen and Reinforce don't add: there can only be one source
  of improvement to normal armour at a time, so the better one counts (as on a shield:
  R206). The user's own ruling, not a rules quote (reworded 2026-12-26: no rules page
  says it).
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
    `src/tl_character_creator/character/armour.py`, `tests/combat/test_whatif_armour.py`.
- **R212** — Favoured and Chosen Weapon are for one weapon ("select a particular weapon
  (not weapon type)"; Tyrel's old sword "no longer gains the increase"): the player
  marks the inventory weapon each purchase is for, and only it gets the bonus.
  - Pages: Skills (New) (799, "Favoured Weapon", "Chosen Weapon"). Date: 2026-12-26 (code review). Applied
    in: `src/tl_character_creator/character/inventory.py` (`WeaponFocus`),
    `src/tl_character_creator/character/combat.py`, `src/tl_character_creator/character/events.py`,
    `tests/combat/test_weapons.py`.
- **R213** — Armouring castings give their Dexterity Penalty even when their protection
  works only against some attacks and is shown as a note (R193): Elemental Protection
  ("Type: Defensive, Armouring, Optional") cast as Normal armour gives a penalty of its
  value. Castings not typed Armouring (Bless on a person: Defensive) give none (R198).
  - Pages: Seasonal (68, "Elemental Protection"), The System (New) (787, "Dexterity
    Penalty"). Date: 2026-12-26 (code review). Applied in:
    `src/tl_character_creator/character/whatif/armour.py`, `tests/combat/test_whatif_armour.py`.
- **R225** — "Metal armour" for Foresters ("this includes studded leather"), Druids and
  Dark Druids alike: heavy armour is metal; the armour table has no studded leather,
  and Reinforced Leather is "included but not limited to studded leather", so a
  Reinforced Leather or Reinforced Troll Skin piece in the inventory gets a note
  (barred if it's studded), not a problem. Buying heavy armour or Reinforced Leather
  skills warns for all three, and Make Superior Heavy Armour for Druids and Dark Druids
  ("manufacture any metal armour").
  - Pages: Foresters (548), Druids (488), Dark Druids (250), Changelog (213,
    "reinforced leather"). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/character/equipment_rules.py`, the three guilds' curated
    files, `tests/combat/test_equipment_rules.py`.
- **R226** — A weapon's material is marked on the item when it isn't the Normal Damage
  table's default (e.g. a sword made entirely of bone; Silver, Cold Iron). Unmarked,
  it's the kind's: the table's Material, where a metal head on a wooden haft makes a
  metal weapon, and fists and claws are the body. Shillelagh's "non-metal weapons"
  uses the same material. Druids and Dark
  Druids ("not use ... any metal weapon") get a problem on the sheet for a metal one.
  - Pages: Druids (488), Dark Druids (250), The System (New) (787, "Normal Damage",
    "Weapon Material"). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/rules/equipment.py` (`Material`, `WeaponKind.material`),
    `src/tl_character_creator/extract/system_page.py`,
    `src/tl_character_creator/character/inventory.py` (`WeaponItem.made_of`),
    `src/tl_character_creator/character/whatif/weapons.py`,
    `src/tl_character_creator/character/equipment_rules.py`,
    `tests/combat/test_equipment_rules.py`.
- **R227** — The Paladin's two chosen vows (Paladin Weapon, Paladin Protection) are
  each the Vow of Poverty or the Paladin's own words. The Vow of Poverty's "mundane
  quality equipment (except their Paladin Weapon)" is Standard quality and holding no
  spell or miracle (added 2026-12-27), the dedicated weapon apart: other items are
  problems on the sheet. Spending Kingdom Favour on Gift of Wealth gives a warning.
  - Pages: Paladins (86, "Example Vows"). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/data/curated/guilds/paladins.yaml`,
    `src/tl_character_creator/character/equipment_rules.py`,
    `src/tl_character_creator/character/favour.py`, `tests/combat/test_equipment_rules.py`.
- **R228** — A cast skill step ("as if they had a skill level of <skill>": the
  Spellsword's 1H Weapon, 2H Weapon, Throwing and Shield spells) counts as having the
  skill for everything that needs it: e.g. Backstab and Sniping's "at least
  Proficient in the weapon you are wielding", Power damage, and not being halved.
  - Pages: Spellsword (550), Skills (New) (799, "Backstab", "Sniping"). Date:
    2026-12-26. Applied in: `src/tl_character_creator/character/combat.py`,
    `src/tl_character_creator/character/whatif/weapons.py`,
    `tests/combat/test_skill_spells.py`.
- **R229** — All of a Defender officer's Self Preservation boosts are used together in
  the armour what-if (e.g. a Lieutenant-Major's Dexterity 2 and Toughness 1 in one
  row).
  - Pages: Defenders (518, "Self Preservation"). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/data/curated/guild_groups/defenders.yaml`,
    `src/tl_character_creator/character/whatif/abilities.py`,
    `tests/combat/test_ability_armour.py`.
- **R230** — Only the highest Sacrifice a Bladesinger has (Noble, Heroic from Guild
  Rank 20, Supreme from 50) is shown in the armour what-if, at its 15 minutes; the
  longer lesser forms aren't.
  - Pages: Bladesingers (87, "Sacrifice"). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/data/curated/guilds/bladesingers.yaml`
    (`supersedes`), `src/tl_character_creator/character/whatif/abilities.py`,
    `tests/combat/test_ability_armour.py`.
- **R231** — Sacrifice's Strength ("Strength"; Noble "Double Strength", Heroic
  "Triple", Supreme "Quadruple") applies only if it's higher than the Strength the
  Bladesinger has otherwise (skill or a cast Strength), as a cast Strength does.
  - Pages: Bladesingers (87, "Sacrifice"). Date: 2026-12-26. Applied in:
    `src/tl_character_creator/rules/effects.py` (`StatWhile.minimum`),
    `src/tl_character_creator/character/whatif/weapons.py`,
    `tests/combat/test_ability_armour.py`.
- **R232** — A Gladiator's Daily Power Armour is a guild pick (a `MakeChoice` naming the
  amount), made again whenever it changes ("The amount may be changed at dawn or
  during trancing"): the latest counts. It's shown on the plain armour sheet, with its
  Gladiator Points set aside (a problem if they're more than the pool). The what-ifs
  spend only the points left: on Temporary Power Armour or Toughness for armour, and
  on weapon boosts.
  - Pages: Gladiators (517, "Daily Power Armour"). Date: 2026-12-26; the problem is
    a warning on the pick too (user, 2026-12-29). Applied in:
    `src/tl_character_creator/data/curated/guilds/gladiators.yaml`,
    `src/tl_character_creator/character/gladiator_points.py`,
    `src/tl_character_creator/character/guilds.py`,
    `src/tl_character_creator/character/guilds.py` (`any_time` picks),
    `src/tl_character_creator/character/armour.py`,
    `src/tl_character_creator/character/whatif/armour.py`,
    `src/tl_character_creator/character/whatif/weapons.py`,
    `tests/combat/test_gladiator_armour.py`.
- **R233** — A Gladiator's only Power armour is Gladiator Points' (Daily Power Armour,
  with Temporary Power Armour, which stack with each other): it doesn't add to other
  Power armour, and castings or other armour give a Gladiator none.
  - Pages: Gladiators (517, "Daily Power Armour"; "Never allow spells or miracles which
    enhance their natural fighting abilities to be cast on them"). Date: 2026-12-26.
    Applied in: `src/tl_character_creator/rules/effects.py` (`OwnPowerArmourOnly`),
    `src/tl_character_creator/character/armour.py`,
    `src/tl_character_creator/character/whatif/armour.py`,
    `tests/combat/test_gladiator_armour.py`.
- **R234** — A Tree Druid's innate Bark Skin (Guild Rank / 20) is always on: on the
  plain armour sheet it's Normal armour with Bark Skin's Dexterity Penalty, the best
  of it and other defensive castings counting. A cast Bark Skin adds it ("effectively
  in Bark Skin 6"). The what-if also shows Bark Skin, cast with the innate or the
  innate alone, given as Power at 2:1.
  - Pages: Druids (488, Tree: "Innate Bark Skin", "Barkskin bonus"). Date:
    2026-12-26. Applied in:
    `src/tl_character_creator/data/curated/guilds/druids.yaml`,
    `src/tl_character_creator/character/armour.py` (`InnateUse`),
    `src/tl_character_creator/character/whatif/armour.py`,
    `tests/combat/test_tree_druid_armour.py`.
- **R235** — The character is taken to be attuned to every item in their inventory:
  castings on the wearer count without recording attunement ("it must first be attuned
  to by the user", 24 hours).
  - Pages: Items (549, "Attunement"). Date: 2026-12-27. Applied in:
    `src/tl_character_creator/character/inventory.py` (`ItemCasting`).
- **R236** — An item's castings are used as they are: never down-cast (only "the lead
  embedder" could, and the app doesn't record who that was), and no guild casting
  modifier changes them (e.g. the Bladesinger's "The modification cannot be done on
  permanent items").
  - Pages: Items (549, "Using Items"), Bladesingers (87). Date: 2026-12-27. Applied
    in: `src/tl_character_creator/character/whatif/castings.py` (`item_castings`).
- **R237** — An item's Permanent castings are always on: on the plain sheet (the best
  of them, combined as the what-if combines castings: one School / Principle, the best
  defensive casting), and in every what-if row, so a casting of another School /
  Principle bounces and one of the same chain displaces it while it lasts (797,
  "Stacking Weapon Spells/Miracles", Cedric). Where it acts follows Creating Items (72,
  "Permanent"): one whose Target is a person acts on the wearer / holder; one whose
  Target is an item acts on the item holding it, and only there (e.g. a sword's Flame
  Blade, a chain shirt's Strengthen, a ring's Strengthen on the ring); one whose Target
  is a weapon can't be held by anything else (a problem on the sheet). Reworded
  2026-12-27 (second code review): it said a worn item's castings act on the user,
  which put a ring's Flame Blade on every weapon.
  - Pages: Items (549, "Permanent"). Date: 2026-12-27. Applied in:
    `src/tl_character_creator/character/whatif/castings.py`,
    `src/tl_character_creator/character/whatif/weapons.py`,
    `src/tl_character_creator/character/whatif/armour.py`,
    `src/tl_character_creator/character/whatif/shields.py`,
    `src/tl_character_creator/character/armour.py` (`ArmourBoost.on_pieces`),
    `src/tl_character_creator/character/inventory.py` (`where_it_acts`),
    `src/tl_character_creator/character/equipment_rules.py`,
    `tests/combat/test_magic_items.py`.

## Unclear: check with the user

These look like rulings but aren't marked as the user's, or the sources disagree.

None at present (the code review's list was settled on 2026-12-26: items the pages
state were dropped as rules, the rest became R214-R223).
