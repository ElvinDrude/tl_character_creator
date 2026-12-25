"""Player-created spells and miracles (Castings page, "Player Created Spells/Miracles").

- **Research**: "The player must describe the spell/miracle he wants to the Character
  Ref, and he will decide whether it's suitable, what level it is". "To create a
  spell/miracle of a given level, the character must have the appropriate Ritual
  Magic/Religious Ceremony skill at that level (or higher)": blocked without it (R148).
  A casting taught by its creator needs no ritual level to be taught (R151).
- **Chains**: a created casting may follow an earlier one ("Sear Flesh 4", then
  "Sear Flesh 9"), which must be learnt first (R150). The engine adds the character's
  created castings to their lists, each chain a line (`CostEngine.casting_list`).
- **Instant cast**: "After the character has gained a sufficient understanding of the
  spell/miracle, he can refine it to an instant-cast spending the appropriate CPs as
  usual." Refining takes weeks the app doesn't track: buying it is a warning to
  approve once refined (R149). "You cannot refine a spell/miracle that is greater than
  level 10": blocked.
"""

from __future__ import annotations

from ..engine import (
    CastingPurchase,
    CostEngine,
    CreatedCasting,
    Purchase,
    SkillPurchase,
)
from ..rules.castings import CastingKind, CastingListKind
from ..rules.names import skill_base_name
from ..rules.skill_names import SkillName
from .events import GainCreatedCasting
from .state import CharacterCheck, CharacterState, EventFinding, block, warning

MOST_REFINED = 10
""""You cannot refine a spell/miracle that is greater than level 10"."""

RITUAL_SKILLS = {
    CastingKind.SPELL: SkillName.MAGIC_RITUAL,
    CastingKind.MIRACLE: SkillName.RELIGIOUS_CEREMONY,
}
"""The ritual skill that casts (and creates) a kind of casting."""

_OWN_LISTS = (CastingListKind.SCHOOL, CastingListKind.PATH, CastingListKind.SECT)


def ritual_level(state: CharacterState, casting_list: str, skill: str) -> int | None:
    """The highest level of a ritual skill (Magic Ritual / Religious Ceremony) owned
    for a list, if any."""
    levels = [
        o.purchase.level
        for o in state.owned
        if isinstance(o.purchase, SkillPurchase)
        and skill_base_name(o.purchase.skill) == skill
        and o.purchase.casting_list == casting_list
        and not o.lost
    ]
    return max(levels, default=None)


def gain_created_casting(
    event: GainCreatedCasting, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Add a created casting to the character's lists: blocked for a list that isn't a
    School, Path or Sect, a name already known, an earlier casting that isn't known,
    or (when researched) a ritual skill below its level."""
    casting = event.casting
    findings = _list_findings(casting, state, engine)
    if findings:
        return findings

    if event.taught_by is None:
        findings += _research_findings(casting, state, engine)

    state.created_castings.append(casting)
    return findings


def created_purchase_findings(
    purchase: Purchase, state: CharacterState
) -> list[EventFinding]:
    """For an instant cast of a created casting: a block above level 10, and a warning
    to approve once it has been refined."""
    if not isinstance(purchase, CastingPurchase):
        return []

    casting = next(
        (
            c
            for c in state.created_castings
            if c.casting_list == purchase.casting_list and c.name == purchase.entry
        ),
        None,
    )
    if casting is None:
        return []

    if casting.level > MOST_REFINED:
        message = (
            f"{casting.name} is level {casting.level}: castings above level "
            f"{MOST_REFINED} can't be refined to an instant cast"
        )
        return [block(CharacterCheck.CREATED_CASTING, message)]

    message = f"{casting.name} is player-created: an instant cast once refined"
    return [warning(CharacterCheck.REFINED, message)]


def _list_findings(
    casting: CreatedCasting, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Blocks for a created casting that doesn't fit its list."""
    try:
        listed = engine.casting_list(casting.casting_list, state.context())
    except KeyError:
        message = f"no casting list {casting.casting_list!r}"
        return [block(CharacterCheck.CREATED_CASTING, message)]

    if listed.list_kind not in _OWN_LISTS:
        message = f"{listed.name} isn't a School, Path or Sect"
        return [block(CharacterCheck.CREATED_CASTING, message)]

    known = {e.name for line in listed.lines for e in line.entries}
    if casting.name in known:
        message = f"{listed.name} already has a casting {casting.name!r}"
        return [block(CharacterCheck.CREATED_CASTING, message)]

    created = {c.name for c in state.created_castings}
    if casting.follows is not None and casting.follows not in created:
        message = f"{casting.follows!r} isn't a created casting the character knows"
        return [block(CharacterCheck.CREATED_CASTING, message)]

    return []


def _research_findings(
    casting: CreatedCasting, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """A block if the character's ritual skill for the list is below the casting's
    level."""
    kind = engine.dataset.casting_list(casting.casting_list).casting_kind
    skill = RITUAL_SKILLS[kind]
    level = ritual_level(state, casting.casting_list, skill)
    if level is not None and level >= casting.level:
        return []

    has = "none" if level is None else str(level)
    message = (
        f"researching a level {casting.level} casting needs {skill} "
        f"({casting.casting_list}) {casting.level} or higher (has {has})"
    )
    return [block(CharacterCheck.CREATED_CASTING, message)]
