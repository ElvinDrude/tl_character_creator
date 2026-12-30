# Kingdom Favour, Hero Abilities and lasting changes: draft for review

> Status: **built** (M4b step 4, 2026-12-25). The user's answers are in section 7
> and `docs/RULINGS.md` (R128-R135). Built in three slices: the Kingdom Favour ledger
> and boons (`f58a0ea`); Hero Abilities and Spiritual Influences (`3d3838d`); lasting
> changes and refunds (`45273a5`). A Witch Doctor changing school came with the
> Fetch (M4b step 5, `ChangeSchool`; R138).

These were agreed to be designed together (`docs/PLAN_HISTORY.md`, "Kingdom Favour" and the
rules review; ruling 9 of the review). All of them are things that happen to a
character between purchases and must be on the record: Favour received and spent, Hero
Abilities gained, Spiritual Influences, Death Threshold and Life lost for good, Mana or
Standing tied up in items, and CP given back to be spent again.

## 1. Kingdom Favour (KF): a ledger

From the user: "a list of some kind to mark how many Kingdom Favour (KF) a character
has, and what each one has been spent on ... it is possible to not receive KF due to
poor reputation or other reasons, so it should also be modifiable".

- **KF due** = Rank / 20, rounded down (650: "By default, a character gains Kingdom
  Favour points equal to their Rank/20"), worked out from the timeline.
- **`AdjustFavour(amount, note)`**: KF given or withheld beyond the default, with a
  reason. "Granted a point of Kingdom Favour" for defending the West Gate is +1; "her
  next point of Kingdom Favour was delayed by 10 ranks" is -1 until the Rank catches up
  (then +1), or the user records it however suits.
- **`SpendFavour(boon, favour, ...)`**: KF spent on a boon (section 2), with what the
  boon needs.
- **Balance** = due + adjustments - spent. Spending more than the balance is a warning
  that can be approved (KF is "only exchanged during downtime", which the app doesn't
  track).
- The sheet shows KF due, adjustments, spent (on what) and the balance.

## 2. Boons

Every boon costs 1 KF unless noted (650). Restricted boons "must be requested from and
approved by the Character Refs": a warning that can be approved, like `[REQUEST]`.

| Boon | Recorded as | What the app does |
| --- | --- | --- |
| Threshold Increase | the stat | Life Threshold +9, or Mana / Standing Threshold +20, for points bought after it; any number of times (R128) |
| Adept Skill | an Adept purchase, KF = its level | owned for no CP; prerequisites checked; "a legal kingdom guild must give access" is a note |
| Gift of Wealth | text (the item), KF, equipment or value | value: up to 21 groats per KF, no Rank limit; requisitioned equipment: minimum Rank 20 / 60 / 100 for 1 / 2 / 3 KF (R135); trade-ins are text |
| Special Tuition | what it opens (a skill, chain, level, like a guild pick's value) | counts as Advanced Training for that one skill: access, not price |
| Arcane / Battle / Scouting Tuition | the purchase(s) | bought at the Mage (spells) or Priest (miracles) / Warrior / Scout base cost for the race, no guild reduction; one purchase, or 10 Mana / Standing points (Arcane), or 6 Life points (Battle) (R129) |
| Background Apprenticeship | a background skill | owned at Mastery for no CP, outside the background limit and table (needs background levels, M4b step 5) |
| Special Tuition (Restricted) | what it opens: a ritual level, one level of a school / Path, one chain to 10, or three castings | as Special Tuition, for skills needing approval; a Kingdom guild must teach it (note) |
| Restoration of the Spirit | the Spiritual Influence removed | removes it (and its Hero Ability) |
| Hero Ability | a Hero Ability (section 3), new or more potent | added to the sheet |

The tuitions reuse the guild-choice values (`ChoiceValue`): what the pick names is what
the boon applies to.

## 3. Hero Abilities

A Hero Ability is its own sheet item: a name, text, and where it came from.

- **Kingdom Favour**: the Hero Ability boon, with the KF spent ("more potent" adds KF to
  an existing one).
- **A Spiritual Influence** (530): "Spiritual influences may ... be associated with a
  Hero Ability"; removing the influence removes the ability.
- **A GM grant** (`GainHeroAbility(name, text, note)`): the Baron's on-the-spot grant,
  monster or event rewards.

Hero Abilities never cost CP (user). Most are text the app only shows.

**Known Hero Abilities are curated** (R130): the Character Refs can invent new ones at
any time, often following the examples for other skills, so no fixed list on the site
covers them. `data/curated/hero_abilities.yaml` lists the known ones (the example page's,
and any the Refs create later), each with its KF tiers and, where it changes prices, its
effects, written like guild effects. A Hero Ability can take parameters where the
examples have variants: Flexible Fighter's two weapon types (the example's 1H / 2H
sword, or axes), an adept ability's chain (Air Blast, or another spell). A Hero Ability
not on the list is text only. Two on the example list change CP prices (742):

- **Flexible Fighter** (1-2 KF): 2H sword skills at "the price difference between 2H
  and 1H sword skill as long as he has bought 1H sword skill of that level" (base
  skills and Subdue; at 2 KF also Favoured / Chosen Weapon), and "Points spent on these
  skills before buying this ability are refunded". With weapon types this is 2H Sharp
  priced as (2H Sharp - 1H Sharp) at the same step; the parameters are the two weapon
  types.
- **Air Blast Adept** (1-3 KF): Piercing / Through / True Strike for Air Blast bought as
  Magic Adept abilities of level 1 / 3 / 3; the parameter is the chain.

Both are modelled as well as the rules allow (user).

## 4. Spiritual Influences

`GainInfluence(name, casting_list, level, started, ends?, uses?, hero_ability?, note)`,
`UseInfluence(name, times, note)` and `RemoveInfluence(name, note)` (530: "A spiritual
influence comprises of three things: A name, a path/school and a level"). Some last a
fixed time, a fixed number of uses, or both (R134): `started` is the date it began,
chosen separately from when it's entered; `ends` a date; `uses` how many it gives, used
up by `UseInfluence`. The sheet lists them, marking those that have ended (past `ends`,
or no uses left). The year-and-a-day before one can be removed isn't tracked (no game
tracking). Removing one removes its Hero Ability.
Some Hero Abilities on the list are written as influences ("DSI: Divine Charity (Path,
Level N)"), so a KF Hero Ability may come with an influence too.

## 5. Lasting stat changes

One event, **`ChangeStat(stat, amount, reason, note)`**, for changes that last:

| Stat | Examples | Effect |
| --- | --- | --- |
| Death Threshold | -1 per resurrection or raise (787, 240, 493); -1 per Talisman / Holy Symbol made after the second (Skills page); Soul Rip / Soul Steal (221; Steal can't raise it above the race's maximum) | Death Threshold = race + bonuses + changes. At 0: a note that the character "can no longer be brought back from the dead" |
| Life (maximum) | Summon Undead Servant: 1 Life for level 1, then <n> per new level, "permanently lost, thus reducing the character's maximum Life Points" (793): taken automatically when the level is bought, or 1 Death Threshold per 250 Life if the purchase says so (R131) | maximum Life lowered; threshold prices unchanged (the points were bought) |

Mana / Standing tied up in items is left to the player for now (R132).

`reason` is a short list (resurrection, talisman, soul rip, undead servant, item, other)
so the sheet can group them; `note` says which item, which game.

## 6. Refunds and re-spending

One event, **`RemovePurchases(purchases, refund, reason, note)`**: the purchases (named
by their identity, section 2 of the purchase identity draft) stop being owned and stay
on the record, marked removed (like miracles lost to a Path change).

- `refund: paid` gives back what was paid for them, to spend again:
  - **Rebirth / True Rebirth** (68): "10 % of a characters points or 1 skill, whichever
    is the greater, subject to Character Ref's approval": a warning that can be
    approved, plus a block if the refund is more than the larger of 10 % of total CP
    and the dearest single purchase removed.
  - **Flexible Fighter**: the 2H sword skills bought before it, refunded down to the
    price difference. As built, this happens when the Hero Ability is gained
    (`character/heroes.py`), so it needs no removal event.
- `refund: none`:
  - **A Witch Doctor changing school** (538): "loses their Fetch ... (and any CPs spent
    on it) and gains a basic Fetch for the new School", and "loses their ability to cast
    rituals from the previous School". Built with the Fetch and the one-school ritual
    rule (M4b step 5), as a `ChangeSchool` event that removes them.

A removed purchase's prerequisites aren't re-checked for later purchases that needed it
(a warning lists what depended on it), as for Path changes.

## 7. Answers (user, 2026-12-25)

1. **Threshold Increase**: any number of times; only points bought after it (R128).
2. **Tuitions**: Mage cost for spells, Priest cost for miracles; one purchase each (R129).
3. **Price-changing Hero Abilities**: model them as well as possible. Hero Abilities may
   be invented by the Refs for other skills, so known ones are curated (R130).
4. **Summon Undead Servant**: Life taken automatically; paying in Death Threshold is a
   choice on the purchase (R131).
5. **Mana / Standing in items**: left to the player for now; a possible enhancement
   (R132).
6. **Delayed KF**: an adjustment with a note (R133).

Also: Spiritual Influences can last a fixed time and / or number of uses, with a start
date chosen separately (R134).
