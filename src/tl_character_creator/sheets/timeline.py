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
    GuildJoining,
    ImproveCompanion,
    SpendCP,
)
from ..character.ordering import buying_order, spent_needed
from ..engine import (
    CostEngine,
    NotPurchasableError,
    Purchase,
    SkillPurchase,
)
from ..engine.details import ArmourDetail
from ..rules.dataset import DataSet
from ..rules.formulas import Free
from ..rules.models import Race
from .report import line_price
from .sheet import (
    Line,
    Sheet,
    SheetError,
    casting_purchase,
    companion_improvement,
    skill_purchases,
)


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
        joins=None
        if sheet.guild is None
        else GuildJoining(
            guild=sheet.guild,
            subtype=sheet.guild_subtype,
            choices={
                k: [v] if isinstance(v, str) else v
                for k, v in sheet.guild_choices.items()
            },
        ),
    )
    gains: list[tuple[Purchase, bool]] = []
    for line in sheet.skills:
        gains += bought(line, skill_purchases(line.text, sheet, race))

    for lists in (sheet.spells, sheet.miracles):
        for list_name, lines in lists.items():
            for line in lines:
                gains += bought(line, [casting_purchase(list_name, line.text, dataset)])

    gains = [g for g in _layers(gains) if not _free_from_creation(g[0], sheet, race)]
    ordered = [gains[i] for i in buying_order([p for p, _ in gains], dataset)]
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
        if companion and spent_needed(purchase, dataset) > 0:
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
