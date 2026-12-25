"""Barbarian companions and the Witch Doctor's one school (Barbarians page; R136-R139).

- **Fetch / Spirit Guide**: called at Rank 5 by a Witch Doctor / Shaman, with the base
  abilities of its table, improved with the character's own CP (`ImproveCompanion`).
  "your first 50 CPs spent must be on your character, not your Fetch"; the CP still
  count for Rank. A level-priced ability is bought one level at a time, at "the next
  level" ("Dexterity 3 costs 24 CPs"). A Fetch's spell slots go no higher than level 10
  or the Witch Doctor's ritual level; which spell is in a slot is left to the player
  (R139). A Path change's +1 doesn't apply to them (R136).
- **One school**: "Witch Doctors use Magic Rituals from ONE School only": Magic Ritual
  and Enchant Item in a school other than the primary school are blocked (R137).
- **Changing school** (`ChangeSchool`): the Fetch's CP are lost (a basic Fetch for the
  new school), and so are the old school's Magic Ritual and Enchant Item levels, with no
  refund (R138).
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from ..engine import CostEngine, Purchase, SkillPurchase
from ..rules.castings import CastingListKind
from ..rules.companions import (
    CHARACTER_CP_FIRST,
    COMPANION_RANK,
    POINT_ABILITIES,
    Companion,
    CompanionAbility,
    CompanionRow,
)
from ..rules.names import skill_base_name
from .events import ImproveCompanion, RemovalReason
from .state import (
    CharacterCheck,
    CharacterState,
    CompanionImprovement,
    EventFinding,
    block,
    purchase_name,
    warning,
)

ONE_SCHOOL_CLASS = "Witch Doctor"
"""The class whose rituals come from one school."""

ONE_SCHOOL_SKILLS = ("Magic Ritual", "Enchant Item")
"""The skills limited to the Witch Doctor's school (R137)."""

MAX_SPELL_SLOT = 10
""""You cannot buy a spell slot greater than level 10 for your Fetch"."""


class CompanionEntry(BaseModel):
    """The character's Fetch / Spirit Guide on the sheet."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    abilities: dict[str, int]
    """Ability -> its value now: base plus improvements."""
    spell_slots: list[int]
    """The spell store's slots by level (base and bought)."""
    borrow: int
    """How many abilities the character can borrow: one at Rank 5, one more every 5
    Ranks."""
    cp: int
    """CP transferred to it."""
    lost_cp: int
    """CP lost with a former Fetch (a Witch Doctor's school change)."""


def companion_of(state: CharacterState, engine: CostEngine) -> Companion | None:
    """The companion the character's class calls, if any."""
    for class_name in state.classes:
        companion = engine.dataset.companion(class_name)
        if companion is not None:
            return companion

    return None


def improve_companion(
    event: ImproveCompanion, index: int, state: CharacterState, engine: CostEngine
) -> tuple[int | None, list[EventFinding]]:
    """Price, check and record a companion improvement; return its cost."""
    companion = companion_of(state, engine)
    if companion is None:
        classes = " / ".join(state.classes)
        message = f"a {classes} has no Fetch or Spirit Guide"
        return None, [block(CharacterCheck.COMPANION, message)]

    row = companion.row(event.ability)
    if row is None:
        message = f"a {companion.name} has no {event.ability}"
        return None, [block(CharacterCheck.COMPANION, message)]

    findings = _called(companion, state)
    findings += _fits(event, companion, row, state, engine)
    cost = row.price(event.level)  # R136: no Path change surcharge
    state.companion.append(
        CompanionImprovement(
            index=index, ability=event.ability.value, level=event.level, cost=cost
        )
    )
    state.cp_spent += cost
    if state.cp_available < 0:
        findings.append(
            warning(CharacterCheck.NOT_ENOUGH_CP, f"{-state.cp_available} CP overspent")
        )

    return cost, findings


def _called(companion: Companion, state: CharacterState) -> list[EventFinding]:
    """Blocks if the companion hasn't been called: before Rank 5, or before the first
    50 CP have been spent on the character."""
    findings: list[EventFinding] = []
    if state.rank < COMPANION_RANK:
        findings.append(
            block(
                CharacterCheck.COMPANION,
                f"the {companion.name} is called at Rank {COMPANION_RANK}: "
                f"Rank {state.rank}",
            )
        )

    on_character = state.cp_spent - sum(c.cost for c in state.companion)
    if on_character < CHARACTER_CP_FIRST:
        findings.append(
            block(
                CharacterCheck.COMPANION,
                f"the first {CHARACTER_CP_FIRST} CP spent must be on the character, "
                f"not the {companion.name} ({on_character} so far)",
            )
        )

    return findings


def _fits(
    event: ImproveCompanion,
    companion: Companion,
    row: CompanionRow,
    state: CharacterState,
    engine: CostEngine,
) -> list[EventFinding]:
    """Blocks if the improvement doesn't fit its row: not the next level, no points,
    or a spell slot above level 10 or the ritual level."""
    findings: list[EventFinding] = []
    if event.ability in POINT_ABILITIES:
        if event.level < 1:
            message = f"{event.ability}: buy at least one point"
            findings.append(block(CharacterCheck.COMPANION, message))
    elif event.ability is CompanionAbility.SPELLS:
        ritual = ritual_level(state, engine)
        if event.level > MAX_SPELL_SLOT:
            findings.append(
                block(
                    CharacterCheck.COMPANION,
                    f"no spell slot above level {MAX_SPELL_SLOT}",
                )
            )
        elif ritual is None or event.level > ritual:
            known = "no Magic Ritual" if ritual is None else f"Magic Ritual {ritual}"
            findings.append(
                block(
                    CharacterCheck.COMPANION,
                    f"a level {event.level} spell slot is above the ritual level "
                    f"({known})",
                )
            )
    else:
        following = companion_value(companion, row, state) + 1
        if event.level != following:
            findings.append(
                block(
                    CharacterCheck.COMPANION,
                    f"{event.ability} {event.level}: the next level is {following}",
                )
            )

    return findings


def companion_value(
    companion: Companion, row: CompanionRow, state: CharacterState
) -> int:
    """An ability's value now: base plus points bought, the highest level bought, or
    the number of spell slots."""
    bought = [
        c for c in state.companion if c.ability == row.ability.value and not c.lost
    ]
    if row.ability in POINT_ABILITIES:
        return row.base + sum(c.level for c in bought)

    if row.ability is CompanionAbility.SPELLS:
        return len(companion.spell_slots) + len(bought)

    return max([row.base, *(c.level for c in bought)])


def ritual_level(state: CharacterState, engine: CostEngine) -> int | None:
    """The highest Magic Ritual level owned in the primary school, if any."""
    primary = engine.primary_school(state.context())
    levels = [
        o.purchase.level
        for o in state.owned
        if isinstance(o.purchase, SkillPurchase)
        and skill_base_name(o.purchase.skill) == "Magic Ritual"
        and o.purchase.casting_list == primary
        and not o.lost
    ]
    return max(levels, default=None)


def one_school_findings(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """A block for a Witch Doctor's Magic Ritual or Enchant Item outside their
    primary school (R137). The first one bought sets the school."""
    if (
        ONE_SCHOOL_CLASS not in state.classes
        or not isinstance(purchase, SkillPurchase)
        or skill_base_name(purchase.skill) not in ONE_SCHOOL_SKILLS
        or purchase.casting_list is None
    ):
        return []

    primary = engine.primary_school(state.context())
    if primary is None or purchase.casting_list == primary:
        return []

    return [
        block(
            CharacterCheck.SCHOOL,
            f"Witch Doctors use Magic Rituals from ONE School only: {primary}, "
            f"not {purchase.casting_list}",
        )
    ]


def school_change_findings(
    school: str, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Blocks if a school change doesn't fit: not a Witch Doctor, no school yet, the
    same school, or not a school."""
    if ONE_SCHOOL_CLASS not in state.classes:
        return [block(CharacterCheck.SCHOOL, "only Witch Doctors change school")]

    primary = engine.primary_school(state.context())
    if primary is None:
        message = "no school to change from: the first Magic Ritual sets it"
        return [block(CharacterCheck.SCHOOL, message)]

    if school == primary:
        return [block(CharacterCheck.SCHOOL, f"{school} is already the school")]

    kinds = {c.name: c.list_kind for c in engine.dataset.castings}
    if kinds.get(school) is not CastingListKind.SCHOOL:
        return [block(CharacterCheck.SCHOOL, f"{school} isn't a school")]

    return []


def lose_old_school(state: CharacterState, engine: CostEngine) -> list[str]:
    """Remove the old school's Magic Ritual and Enchant Item levels (no refund) and
    the Fetch's improvements (their CP stay spent); return what was lost."""
    primary = engine.primary_school(state.context())
    lost: list[str] = []
    for owned in state.owned:
        purchase = owned.purchase
        if (
            not owned.lost
            and isinstance(purchase, SkillPurchase)
            and skill_base_name(purchase.skill) in ONE_SCHOOL_SKILLS
            and purchase.casting_list == primary
        ):
            owned.lost = True
            owned.removed = RemovalReason.SCHOOL_CHANGE.value
            lost.append(purchase_name(purchase))

    fetch_cp = 0
    for improvement in state.companion:
        if not improvement.lost:
            improvement.lost = True
            fetch_cp += improvement.cost

    if fetch_cp:
        lost.append(f"the Fetch's {fetch_cp} CP")

    return lost


def companion_entry(state: CharacterState, engine: CostEngine) -> CompanionEntry | None:
    """The character's companion, once called (Rank 5)."""
    companion = companion_of(state, engine)
    if companion is None or state.rank < COMPANION_RANK:
        return None

    abilities = {
        row.ability.value: companion_value(companion, row, state)
        for row in companion.rows
        if row.ability is not CompanionAbility.SPELLS
    }
    slots = list(companion.spell_slots)
    slots += [
        c.level
        for c in state.companion
        if c.ability == CompanionAbility.SPELLS.value and not c.lost
    ]
    return CompanionEntry(
        name=companion.name.value,
        abilities=abilities,
        spell_slots=sorted(slots),
        borrow=state.rank // COMPANION_RANK,
        cp=sum(c.cost for c in state.companion if not c.lost),
        lost_cp=sum(c.cost for c in state.companion if c.lost),
    )
