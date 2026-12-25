# Kingdom Favour, Hero Abilities and lasting changes: draft for review

> Status: **draft for review** (M4b step 4, 2026-12-25). Nothing here is built yet.
> Questions for the user are in section 7.

These were agreed to be designed together (`rules/PLAN.md`, "Kingdom Favour" and the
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
| Threshold Increase | the stat | Life Threshold +9, or Mana / Standing Threshold +20, for later threshold prices (Q1) |
| Adept Skill | an Adept purchase, KF = its level | owned for no CP; prerequisites checked; "a legal kingdom guild must give access" is a note |
| Gift of Wealth | text (the item), KF 1-3 | minimum Rank 20 / 60 / 100 for 1 / 2 / 3 KF checked; trade-ins are text |
| Special Tuition | what it opens (a skill, chain, level, like a guild pick's value) | counts as Advanced Training for that one skill: access, not price |
| Arcane / Battle / Scouting Tuition | the purchase(s) | bought at the Priest-or-Mage / Warrior / Scout base cost for the race, no guild reduction; one purchase, or 10 Mana / Standing points (Arcane), or 6 Life points (Battle) (Q2) |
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

Hero Abilities never cost CP (user). Most are text the app only shows. Two on the
example list change CP prices (742):

- **Flexible Fighter** (1-2 KF): 2H sword skills at "the price difference between 2H
  and 1H sword skill as long as he has bought 1H sword skill of that level" (base
  skills and Subdue; at 2 KF also Favoured / Chosen Weapon), and "Points spent on these
  skills before buying this ability are refunded". With weapon types this is 2H Sharp
  priced as (2H Sharp - 1H Sharp) at the same step (Q3).
- **Air Blast Adept** (1-3 KF): Piercing / Through / True Strike for Air Blast bought as
  Magic Adept abilities of level 1 / 3 / 3 (Q3).

## 4. Spiritual Influences

`GainInfluence(name, casting_list, level, hero_ability?, note)` and
`RemoveInfluence(name, note)` (530: "A spiritual influence comprises of three things: A
name, a path/school and a level"). The sheet lists them. The year-and-a-day before one
can be removed isn't tracked (no game tracking). Removing one removes its Hero Ability.
Some Hero Abilities on the list are written as influences ("DSI: Divine Charity (Path,
Level N)"), so a KF Hero Ability may come with an influence too.

## 5. Lasting stat changes

One event, **`ChangeStat(stat, amount, reason, note)`**, for changes that last:

| Stat | Examples | Effect |
| --- | --- | --- |
| Death Threshold | -1 per resurrection or raise (787, 240, 493); -1 per Talisman / Holy Symbol made after the second (Skills page); Soul Rip / Soul Steal (221; Steal can't raise it above the race's maximum) | Death Threshold = race + bonuses + changes. At 0: a note that the character "can no longer be brought back from the dead" |
| Life (maximum) | Summon Undead Servant: 1 Life for level 1, then <n> per new level, "permanently lost, thus reducing the character's maximum Life Points" (793) (Q4) | maximum Life lowered; threshold prices unchanged (the points were bought) |
| Mana / Standing available | put into items: "will not be regained until the magic item is either discharged or destroyed", but it "does count towards your threshold" (72) | the sheet shows maximum and available; prices unchanged (Q5) |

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
    price difference (`refund: <CP>`), so the purchases stay owned (Q3).
- `refund: none`:
  - **A Witch Doctor changing school** (538): "loses their Fetch ... (and any CPs spent
    on it) and gains a basic Fetch for the new School", and "loses their ability to cast
    rituals from the previous School". Built with the Fetch and the one-school ritual
    rule (M4b step 5), as a `ChangeSchool` event that removes them.

A removed purchase's prerequisites aren't re-checked for later purchases that needed it
(a warning lists what depended on it), as for Path changes.

## 7. Questions for the user

1. **Threshold Increase**: can it be taken more than once (each +9 Life or +20 Mana /
   Standing)? And it only changes the price of points bought after it?
2. **Arcane Tuition**: "at Priest or Mage base cost": Mage cost for a spell, Priest cost
   for a miracle (Archibald, a Mage, learns a Death miracle "at 10 Character Points
   instead of 30")? Each tuition covers one purchase (one casting, one weapon step), as
   in the Archibald and Caled examples?
3. **Price-changing Hero Abilities**: model Flexible Fighter's price difference and
   refund, and Air Blast Adept's adepts, now (recommended for Flexible Fighter, which
   weapon types make simple), or keep all Hero Abilities as text and use the existing
   agreed cost on a purchase for these?
4. **Summon Undead Servant**: take the Life automatically when a level is bought (1 for
   the first, then <n>)? It "can sacrifice 1 Death Threshold instead of Life Points,
   with each Death Threshold being equivalent to 250 Life Points": record that as a
   choice on the purchase?
5. **Mana / Standing in items**: worth tracking (sheet shows maximum and available), or
   leave to the player?
6. **KF delayed** ("delayed by 10 ranks"): is an adjustment with a note enough, or
   should the app hold back the next KF until a given Rank?
