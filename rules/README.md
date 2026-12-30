# TonyLARP rules snapshot

Local copy of the BathLARP / TonyLARP rules, taken from the **System** menu of
<https://www.bathlarp.co.uk>. This is the source material for the character creator.
The website is the authority; this folder is a snapshot (see `fetched_at` in
`manifest.json`).

## Contents

| Path | What |
| --- | --- |
| `examples.yaml` | Every "Example:" passage on the current pages and the test that checks it (or why none does); a test keeps it in step with the snapshot. As a document: `docs/EXAMPLES.md` |
| `manifest.json` | Every page: id, title, menu path(s), files, and `(New)` precedence links |
| `html/` | Raw `#content-space` HTML of each page (lossless; keep for re-parsing) |
| `md/` | Markdown conversion, readable by humans and Claude |

Files are named `<page id>-<slug>`, e.g. `md/799-skills-new.md`.

The tools that maintain this folder are in `src/tl_character_creator/extract/`. Run
them from the repo root:

| Command | What |
| --- | --- |
| `uv run python -m tl_character_creator.extract.fetch_rules` | Downloader / converter (`--offline` re-converts saved HTML only) |
| `uv run python -m tl_character_creator.extract.report_changes` | Compares the snapshot with the last committed one (used by `/update-rules`) |
| `uv run python -m tl_character_creator.extract.find_prereq_gaps` | Writes `docs/PREREQUISITE_GAPS.md`: table rows that change name without a stated prerequisite |
| `uv run python -m tl_character_creator.extract` | Regenerates the app's bundled data set (`src/tl_character_creator/data/`) |
| `uv run python -m tl_character_creator.extract.examples` | Lists worked examples new, changed or gone since `examples.yaml` was written; regenerates `docs/EXAMPLES.md` |
| `uv run python -m tl_character_creator.extract.draft_casting_effects` | Drafts casting effects for `data/curated/casting_effects.yaml` from the descriptions, for review (prints nothing once every candidate is curated) |

## Precedence: "(New)" pages

A page titled **"X (New)"** supersedes the page titled **"X"**. In `manifest.json`,
superseded pages carry `superseded_by`, and new pages carry `supersedes`.
Titles are matched ignoring case, spaces and hyphens (so "Player Created Castings (New)"
matches "Player-created Castings").

Current pairs: The System, Skills, Castings, Player-created Castings, Scouting Lore,
Order, Chaos, Death, Healers, Demonology.

**Note:** the per-race skill **cost tables** (Human 532, Elf 533, Half-Elf 534,
Half-Orc 535, Half-Ogre 536) sit under the old "Skills" page and have no "(New)"
versions. "Skills (New)" links to them directly.

## Markers in the Markdown

The site uses CSS colours to carry meaning. The converter turns them into text:

| Marker | Site style | Meaning |
| --- | --- | --- |
| `[RESTRICTED]` | brown | Restricted skill: the character's Guild must teach it |
| `[REQUEST]` | red bold italic | Restricted skill: must be requested from the Character Ref |
| `{--text--}` | strikethrough | Wording being removed (rules change in progress) |
| `{++text++}` | green | Wording being added (rules change in progress) |

## Scope

Both **Player Rules** (`/pages/31`) and **GM Rules** (`/pages/32`, including the
Monster Manual) are included, because the app also targets monsters. Site-admin
pages (constitution, safety, etc.) are not.
