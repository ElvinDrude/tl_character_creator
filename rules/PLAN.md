# TonyLARP Character Creator: plan

> Living document. Updated as decisions are made. **Open questions** are at the bottom.
> Working rule: ask the user often, because the rules have many gotchas.

## Goal

A character (and later monster) creator for the TonyLARP rules used by BathLARP. It
calculates CP costs for skills from Race, Class (or multi-class), and Guild, and checks
restrictions. The rules change over time, so they must be easy to re-fetch and re-check.

## Stages

1. **Rules snapshot** (done): `rules/` holds HTML + Markdown of all 122 System-menu
   pages, a manifest, and "(New)" precedence. See `rules/README.md`.
2. **Rules-refresh Skill** (done, uncommitted): `/update-rules`
   (`.claude/skills/update-rules/SKILL.md`):
   - runs `rules/fetch_rules.py` (also removes pages that left the menu)
   - `rules/report_changes.py` compares with the last *committed* snapshot: pages
     added, removed or renamed, "(New)" precedence changes, changed pages with cost-critical first
   - Claude summarises cost-relevant changes in rules terms, then asks before committing
   - Needs a first commit of `rules/` as the baseline (waiting on the user's go-ahead)
3. **Structured rules data**: turn the Markdown/HTML into machine-readable data
   (races, classes, skills with cost formulas, guilds with reductions/access). How:
   parse or hand-curate (see questions).
4. **Examine old app** (`BathLARP-Character-Creator`, C#) for cost-calculation logic
   and edge cases. Compare against the current rules.
5. **Cost engine** (Python, `src/tl_character_creator/`), heavily unit-tested with the
   worked examples from the rules pages.
6. **Desktop GUI**: PySide6 (Qt). Packaged with PyInstaller as a single portable executable
   per OS: Windows `.exe` first, then Linux and macOS if easy. Each OS must be built on its own
   OS, so builds run in a GitHub Actions matrix (windows/ubuntu/macos runners). Keep the cost
   engine independent of the GUI, so it can be tested without Qt.
7. **Monsters**: Monster Manual support.

## My understanding of the rules (to be confirmed)

**Character basics** (`35-characters`)
- Start with 20 CP. New players get 80 MP; MP can raise a new character to 100 CP.
- MP→CP conversion worsens with rank (1:1 up to Rank 10, 2:1 up to 20, …). At most
  30 CP gained from MP between games.
- Rank = floor(total CP ÷ 10). Unspent CP still count. Guild bonus CP do not.

**Races**: Human, Elf, Half-Elf, Half-Orc, Half-Ogre. Each has starting Death
Threshold / Life / Mana / Standing and a *threshold* for Life, Mana and Standing.
- Enhance Life / Enhance Mana / Improve Standing: the cost per point goes up by +1 for
  each full threshold block bought. Guild-granted points don't count. Any guild
  reduction is applied *before* adding the threshold increment.
- **OutKingdom**: Amazons and Barbarians have their own classes (e.g. Amazon
  Battlestrider / Wildshaper / Outrider), their own cost tables, and cannot multi-class.

**Classes**: Warrior, Priest, Scout, Mage. Mage (Fire) and Mage (Earth) count as the
same class for multi-classing.
- Multi-class cost = floor(mean of the two class costs), minimum 1. For "n × level"
  skills, average per level.

**Skill costs** (race pages 532–536, one column per class). Formula forms found:
- flat number; `free`
- `n x level` (Dexterity, Toughness, Willpower, Adepts, …)
- `n x (l + 1)` (Learn Spell / Miracle, Create Trap; l = level)
- `n + l` (Create Talisman, Transcend Armour, Enchant Item, Magic Ritual, …)
- `p x (n + l)` (Consecrate Item, Religious Ceremony; p = number of principles)
- references: "As Weapon Specialisation", "As Weapon Expertise", "As Advanced Weapon Mastery"
- `Variable` (Multicast = total of the relevant Learn Spell CPs; Combined Prayer, Multitrap)
- Weapon/armour chains: Proficiency → Specialisation → Expertise → Mastery →
  Advanced Mastery → Legendary Mastery
- Rows are marked `[RESTRICTED]` (Guild must teach) or `[REQUEST]` (Character Ref approval).

**Guilds** (`77-guilds` + per-guild pages)
- Normally one guild. Cost reductions (½, ⅔, ¾ …) round down, minimum 1.
- "Advanced Training" lists which restricted skills/levels the guild gives access to.
- Bonuses are tagged `[KEEP]`, `[KEEP BOUGHT]` or `[LOSE]` (what survives leaving the guild).
- Some give free skills (e.g. Guards: two Armour Proficiencies) or bonus CP by guild rank.
- Some reductions involve a choice (e.g. Pathfinders: one weapon chain at half cost;
  Wardens: healing *or* defensive miracles).

## Open questions

See the conversation. Answers get recorded here as **Decisions**.

## Decisions

- Rules snapshot lives in `rules/` (HTML + Markdown + manifest), scripted by `rules/fetch_rules.py`.
- "(New)" pages supersede their counterparts.
- The race cost tables (532–536) are still current, even though they sit under the old "Skills" page.
- Multi-class + guild: **average the class costs first** (floor, min 1), **then** apply the guild
  reduction (round down, min 1).
- Snapshot scope: the whole System menu, GM Rules included (monsters come later).
- Rules-refresh Skill: re-download, **show a change report**, and **commit the snapshot**
  (after asking).
- **Level-gated restrictions:** a coloured "Level N+" note on a skill row (red `[REQUEST]` or
  brown `[RESTRICTED]`) means levels N and above are restricted. Levels below N are not.
  The cost formula is the same at every level. So restrictions are stored per level, not per skill.
- **Create Trap gate differs by race:** Level 4+ for the five Kingdom races, Level 5+ for
  Amazons and Barbarians. Probably a site mistake (the user has asked the rules developers).
  Implement it as written; a future rules update will fix it.
- **Trap levels = mastery chain** (Scouting Lore (New), unchanged from the old page):

  | Trap level | 0 | 1 | 2 | 3 | 4 | 5 |
  | --- | --- | --- | --- | --- | --- | --- |
  | Equivalent / Recognise Tracks needed | Proficiency | Specialisation | Expertise | Mastery | Advanced Mastery | Legendary Mastery |
  | Minimum character Rank | none | none | none | 20 | 40 | 70 |
  | Phys-rep colour / number | Red 1 | Orange 2 | Yellow 3 | Green 4 | Blue 5 | Purple 6 |

  Each named trap (e.g. Spike Trap 15 = level 2) is bought separately at the race's
  Create Trap cost, `n x (l + 1)`. Some traps have trap prerequisites (Fracture Trap needs
  Spike Trap 20; Double Fracture needs Spike Trap 30; Shrivel needs 15; Double Shrivel needs 25).
  Disable Trap sits in the same table, Proficiency–Legendary Mastery = levels 0–5. It is
  bought at the same Create Trap cost (an "anti-trap").
- **Table rows are prerequisite chains.** Within a row of a trap, spell or miracle table, every
  earlier entry must be bought first (Spike Trap 5 → 10 → 15 …). The table layout is data, so
  the parser must keep each row's order and its level columns.
- **Low/High tables link by name.** Casting pages split each school/path into Low (0–4) and
  High (5–10) sections in a different row order. Fire Dart 10 continues Fire Dart 8 because
  the names match. A row that starts in the High section (e.g. Fire Ball 2) has no prerequisite.
- **Range variants** (S)/(T)/(R) are separate purchases at their own level, chained in row order
  (Destroy (T) before Destroy (R)).
- **Rows that change name** (Ignite → Combust 2, Destroy → Disintegrate) should carry an explicit
  "Prerequisite" on the site, but many don't. `rules/PREREQUISITE_GAPS.md` lists them
  (regenerated by `rules/find_prereq_gaps.py`, which also runs as part of `/update-rules`).
  Prerequisites are stated either as `Prerequisite:` lines or as prose ("must first learn …").
- **Explicit prerequisites add to the row chain, they don't replace it.** Permanent Enervate
  needs both Enervate (R) (the earlier entry in its row) *and* Drain Life 68 (stated). Same for
  Permanent Shrivel, Mass Slow and Mass Disintegrate.
- **`[REQUEST]` always means asking the Character Ref,** even when the character's guild
  offers that skill/level in its Advanced Training. Guild training does not replace the request.
