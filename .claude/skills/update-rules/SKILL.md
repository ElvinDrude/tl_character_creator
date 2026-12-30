---
name: update-rules
description: Re-download the TonyLARP rules from bathlarp.co.uk (System menu) into rules/, report what changed since the last committed snapshot, and (after asking) commit the new snapshot. Use when the user asks to update, refresh, re-fetch or check the rules, or asks whether the rules have changed.
---

# Update the TonyLARP rules snapshot

The rules live on <https://www.bathlarp.co.uk> under the sidebar **System** menu and change
over time. `rules/` holds a snapshot (see `rules/README.md`). This skill refreshes it.

## Steps

1. **Check the working tree.** Run `git status --short rules/`. If `rules/` has
   uncommitted changes, tell the user, because the report compares against `HEAD`.
   Ask how to proceed.

2. **Download.** From the repo root:

   ```bash
   uv run python -m tl_character_creator.extract.fetch_rules
   ```

   Takes about 2-3 minutes (one request per second, to be polite to the club's server).
   If uv can't write its cache or Python install directory (read-only sandbox), set
   `UV_CACHE_DIR` and `UV_PYTHON_INSTALL_DIR` to a writable temp directory.
   If the script fails because the menu layout changed (e.g. "menu 'System' not found"),
   stop and tell the user. Don't guess at a new structure.

3. **Report.** Run `uv run python -m tl_character_creator.extract.report_changes`. It lists pages added, removed and
   renamed, precedence changes, and changed pages (cost-critical ones first).
   Then regenerate the app's bundled data set with `uv run python -m tl_character_creator.extract`
   and run `uv run pytest`. `git diff HEAD -- src/tl_character_creator/data` shows the
   cost changes as data. If extraction fails (the page layout changed), stop and tell the user.
   Then run `uv run python -m tl_character_creator.extract.find_prereq_gaps` (it reads the
   regenerated data set) to regenerate `docs/PREREQUISITE_GAPS.md`
   and check `git diff HEAD -- docs/PREREQUISITE_GAPS.md`: tell the user which gaps were
   fixed on the site and which new ones appeared.
   Then run `uv run python -m tests.saves.golden`: it re-saves the golden characters
   (`tests/saves/golden/`) whose totals changed and lists each change (e.g. "bryce: CP
   spent: 411 when saved, now 415"). Each is a real character's cost changing under the
   new rules: tell the user which, and why, from the pages' diff.
   Then run `uv run python -m tl_character_creator.rules` for the curation report. Any
   **stale** entry means a guild text the user's curated effects depend on has changed on the
   site: show the old and new wording and ask how the curation should change (don't guess).
   New **uncurated** texts on already-curated guilds should be mentioned too.
   Then run `uv run python -m tl_character_creator.extract.examples`: it lists the
   worked examples that are **new** or **changed** since `rules/examples.yaml` was
   written, and entries whose example is **gone**, and regenerates
   `docs/EXAMPLES.md`. For each new or changed one, propose its status (tested,
   untested, not built, out of scope...), the test that checks it or a sketch of
   one, and any doubt (with the page link and section); update `examples.yaml`
   (its `digest` too) once the user agrees, and rerun the tool.

4. **Summarise for the user.** For each **COST** page that changed, read
   `git diff HEAD -- rules/md/<file>` and explain the change in rules terms
   (e.g. "Elf Chain Proficiency for Scouts went from 12 to 10 CP"; "Guards now get
   Shield skills at half cost instead of two-thirds"). Call out:
   - any new "X (New)" page, because it now supersedes "X"
   - `{++added++}` / `{--removed--}` wording, which marks rule changes in progress
   - new or removed `[RESTRICTED]` / `[REQUEST]` markers
   Keep non-cost pages to a one-line mention each. If nothing changed, say so.
   Ask the user about anything ambiguous: the rules have many gotchas.

5. **Commit: only if the user says yes.** Show the summary, then ask. If they agree:

   ```bash
   git add rules/ docs/ src/tl_character_creator/data/
   git commit -m "Update TonyLARP rules snapshot (<fetched_at date>)" -m "<one-line summary of rule changes>"
   ```

   Follow the repo's attribution rules for commit messages. Never push unless asked.

6. **Follow-ups.** Once the app has structured rules data and tests, list which data
   files and tests the changes affect, and offer to update them.

## Notes

- A page titled "X (New)" supersedes "X". `manifest.json` records this as
  `superseded_by` / `supersedes`.
- The per-race cost tables (pages 532-536) sit under the old "Skills" page, but the user
  has confirmed they are current.
- Both Player Rules and GM Rules are in scope.
- `uv run python -m tl_character_creator.extract.fetch_rules --offline` re-converts saved HTML to Markdown without
  downloading. Use it after changing the converter.
