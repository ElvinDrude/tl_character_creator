"""Turn a character sheet into a timeline, for replaying (and later importing).

A sheet lists what a character has, not when it was bought. The timeline creates the
character with all the sheet's CP, records the CP spent on things the app can't price
(the sheet's costed `other:` lines) first, and buys everything in an order that is
valid where possible: purchases that need CP already spent (castings and rituals of
level 5+, traps of level 3+, Creature / Forager Lore Mastery and above) come last,
least demanding first, and Chosen Weapon after Favoured Weapon. A Barbarian's
companion is improved just before them (its first 50 CP must go on the character, and
its CP count as spent for them). Otherwise the sheet's
order is kept (so chains stay in order), except that a skill comes after the skills it
needs (Creature Lore after Recognise Creature). A repeated armour step is its second
layer; a skill known from creation (Recognise Creature Proficiency) isn't bought again.
A line whose recorded cost matches a conditional guild price is bought with the
condition confirmed (R153).
"""

from __future__ import annotations

from ..character import (
    Adjustment,
    Buy,
    Character,
    Created,
    Event,
    FreeSource,
    GrantFree,
    ImproveCompanion,
    SpendCP,
)
from ..engine import (
    CastingPurchase,
    CostEngine,
    NotPurchasableError,
    Purchase,
    SkillPurchase,
)
from ..engine.access import LORE_CHAINS
from ..engine.details import ArmourDetail, chain_and_step
from ..rules.castings import TRAP_RANK_TO_LEARN
from ..rules.dataset import DataSet
from ..rules.formulas import Free
from ..rules.models import Race
from ..rules.names import MASTERY_STEPS, skill_base_name
from .report import line_price
from .sheet import (
    Line,
    Sheet,
    SheetError,
    casting_purchase,
    companion_improvement,
    skill_purchases,
)

_HIGH_LEVEL = 5
"""Castings and rituals from this level need CP already spent (Castings page)."""


def sheet_to_character(sheet: Sheet, dataset: DataSet, engine: CostEngine) -> Character:
    """A timeline that buys everything on the sheet."""
    race = dataset.race(sheet.race)
    confirmed: list[Purchase] = []

    def bought(line: Line, purchases: list[Purchase]) -> list[tuple[Purchase, bool]]:
        """A line's purchases (with whether they're free), noting those bought at a
        conditional price."""
        if _at_conditional_price(line, purchases, sheet, engine):
            confirmed.extend(purchases)

        return [(p, line.free) for p in purchases]

    created = Created(
        race=sheet.race,
        classes=sheet.classes,
        cp=sheet.cp or 20,
        path=sheet.path,
        guild=sheet.guild,
        guild_subtype=sheet.guild_subtype,
        guild_choices={
            k: [v] if isinstance(v, str) else v for k, v in sheet.guild_choices.items()
        },
    )
    gains: list[tuple[Purchase, bool]] = []
    for line in sheet.skills:
        gains += bought(line, skill_purchases(line.text, sheet, race))

    for lists in (sheet.spells, sheet.miracles):
        for list_name, lines in lists.items():
            for line in lines:
                gains += bought(line, [casting_purchase(list_name, line.text, dataset)])

    gains = [g for g in _layers(gains) if not _free_from_creation(g[0], sheet, race)]
    ordered = sorted(
        _prerequisites_first(gains, dataset), key=lambda gain: _needs(gain[0], dataset)
    )
    events: list[Event] = [created]
    if sheet.bonus_cp:
        events.append(Adjustment(cp=sheet.bonus_cp, note="bonus CP on the sheet"))

    events += [
        SpendCP(cp=line.cost, note=line.text)
        for line in sheet.other
        if line.cost and not line.free
    ]
    companion: list[Event] = []
    for line in sheet.companion:
        ability, level = companion_improvement(line.text)
        companion.append(ImproveCompanion(ability=ability, level=level, note=line.note))

    for purchase, free in ordered:
        if companion and _needs(purchase, dataset)[0] > 0:
            events += companion
            companion = []

        if free:
            events.append(GrantFree(purchase=purchase, source=FreeSource.OTHER))
        else:
            events.append(Buy(purchase=purchase, condition_met=purchase in confirmed))

    events += companion
    return Character(name=sheet.name, notes=sheet.notes, events=events)


def _at_conditional_price(
    line: Line, purchases: list[Purchase], sheet: Sheet, engine: CostEngine
) -> bool:
    """Whether a line's recorded cost is its conditional price, not its full one."""
    if line.cost is None or line.free:
        return False

    try:
        price = line_price(purchases, engine, sheet.context())
    except (SheetError, NotPurchasableError, KeyError, ValueError):
        return False

    return price.matching(line.cost)[1] is not None


def _layers(gains: list[tuple[Purchase, bool]]) -> list[tuple[Purchase, bool]]:
    """The gains with a repeated armour step made its second layer: a sheet lists
    the two layers of one armour as two lines for the same step."""
    seen: set[str] = set()
    found: list[tuple[Purchase, bool]] = []
    for purchase, free in gains:
        if (
            isinstance(purchase, SkillPurchase)
            and isinstance(purchase.detail, ArmourDetail)
            and purchase.detail.layer == 1
        ):
            if purchase.skill in seen:
                layer = purchase.detail.model_copy(update={"layer": 2})
                purchase = purchase.model_copy(update={"detail": layer})

            seen.add(purchase.skill)

        found.append((purchase, free))

    return found


def _free_from_creation(purchase: Purchase, sheet: Sheet, race: Race) -> bool:
    """Whether a sheet line is a skill every character of its race and classes knows
    from creation (Recognise Creature Proficiency), so isn't bought again."""
    if not isinstance(purchase, SkillPurchase):
        return False

    row = race.skill(purchase.skill)
    return all(isinstance(row.costs[c], Free) for c in sheet.classes)


def _prerequisites_first(
    gains: list[tuple[Purchase, bool]], dataset: DataSet
) -> list[tuple[Purchase, bool]]:
    """The gains in sheet order, except that a skill comes after the skills the
    Skills page says it needs (a sheet may list Creature Lore before Recognise
    Creature). Steps of one chain keep their order."""
    needs: dict[str, set[str]] = {}
    for prerequisite in dataset.skill_prerequisites:
        needs.setdefault(prerequisite.skill, set()).add(prerequisite.needs)

    names = [
        skill_base_name(p.skill) if isinstance(p, SkillPurchase) else None
        for p, _ in gains
    ]
    chains = [_chain(n) for n in names]
    after: list[set[int]] = []
    for i, name in enumerate(names):
        wanted = needs.get(name or "", set())
        earlier_steps = {
            j for j in range(i) if chains[j] is not None and chains[j] == chains[i]
        }
        after.append({j for j, n in enumerate(names) if n in wanted} | earlier_steps)

    ordered: list[int] = []
    while len(ordered) < len(gains):
        ready = next(
            i
            for i in range(len(gains))
            if i not in ordered and after[i] <= set(ordered)
        )
        ordered.append(ready)

    return [gains[i] for i in ordered]


def _chain(name: str | None) -> str | None:
    """A skill's chain (the skill itself if it isn't a chain step)."""
    if name is None:
        return None

    step = chain_and_step(name)
    return step[0] if step else name


def _needs(purchase: Purchase, dataset: DataSet) -> tuple[int, int]:
    """Sort key: (CP that must already be spent, Chosen Weapon after the rest)."""
    table = {r.level: r for r in dataset.casting_rank_to_learn}
    spent = 0
    if isinstance(purchase, CastingPurchase):
        level = dataset.casting_list(purchase.casting_list).entry(purchase.entry).level
        rank = table[level].instant_cast if level in table else None
        if level >= _HIGH_LEVEL and rank is not None:
            spent = rank * 10
    elif isinstance(purchase, SkillPurchase):
        base = skill_base_name(purchase.skill)
        if (
            base in ("Magic Ritual", "Religious Ceremony")
            and purchase.level >= _HIGH_LEVEL
        ):
            spent = table[purchase.level].ritual * 10 if purchase.level in table else 0
        elif base == "Create Trap":
            spent = TRAP_RANK_TO_LEARN.get(purchase.level, 0) * 10
        elif base.startswith(tuple(f"{c} " for c in LORE_CHAINS)):
            step = MASTERY_STEPS.index(base.split(" ", 2)[2])
            spent = TRAP_RANK_TO_LEARN.get(step, 0) * 10

        if base == "Chosen Weapon":
            return spent, 1

    return spent, 0
