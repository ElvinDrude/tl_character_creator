# TonyLARP rules snapshot

Local copy of the BathLARP / TonyLARP rules, taken from the **System** menu of
<https://www.bathlarp.co.uk>. This is the source material for the character creator.
The website is the authority; this folder is a snapshot (see `fetched_at` in
`manifest.json`).

## Contents

| Path | What |
| --- | --- |
| `fetch_rules.py` | Downloader / converter (`uv run rules/fetch_rules.py`; `--offline` re-converts saved HTML only) |
| `report_changes.py` | Compares the snapshot with the last committed one (used by `/update-rules`) |
| `find_prereq_gaps.py` | Writes `PREREQUISITE_GAPS.md`: table rows that change name without a stated prerequisite |
| `draft_casting_effects.py` | Drafts casting effects for `data/curated/casting_effects.yaml` from the descriptions, for review (`python rules/draft_casting_effects.py`; prints nothing once every candidate is curated) |
| `PREREQUISITE_GAPS.md` | Generated list of those gaps (a likely site inconsistency, reported to the rules team) |
| `manifest.json` | Every page: id, title, menu path(s), files, and `(New)` precedence links |
| `html/` | Raw `#content-space` HTML of each page (lossless; keep for re-parsing) |
| `md/` | Markdown conversion, readable by humans and Claude |

Files are named `<page id>-<slug>`, e.g. `md/799-skills-new.md`.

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
