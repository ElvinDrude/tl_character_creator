"""The Kingdom Favour tab's contents (650; R128-R135): the ledger (Favour due from
Rank, adjustments, boons spent, balance), the Hero Abilities held, what each Tuition
can buy, and a boon's preview (the timeline replayed with it). No Qt here.
"""

from __future__ import annotations

from ..character import (
    AdjustFavour,
    Character,
    Event,
    EventResult,
    Replay,
    Replayer,
)
from ..character.favour import favour_ledger
from ..character.state import HeroSource, purchase_name
from ..engine import CostEngine, Purchase, Severity, StatPurchase
from ..rules.favour import (
    TUITION_CATEGORIES,
    TUITION_POINTS,
    TUITION_STATS,
    TuitionKind,
)
from ..rules.frozen import FrozenModel
from ..rules.stats import ThresholdStat
from .catalogue import (
    StepStatus,
    casting_choices,
    casting_kind,
    categories,
    skill_tab,
    tab_title,
)
from .choice_rows import ChoiceRow
from .glyphs import ELLIPSIS


class LedgerLine(FrozenModel):
    """A line of the ledger: an adjustment, or a boon spent."""

    text: str
    favour: int
    """The Favour it adds (an adjustment) or spends (a boon)."""
    index: int
    """Its event, to take it off."""
    note: str | None = None


class HeroLine(FrozenModel):
    """A Hero Ability held."""

    name: str
    tier: int
    """The Kingdom Favour put into it, all told."""
    source: str
    """Where it came from (e.g. "Kingdom Favour", "granted")."""
    granted: int | None
    """The event of a GM's grant, to take it off (None: not granted; a boon's is
    taken off with the boon)."""
    note: str | None = None
    """Why it was granted (a GM's grant's note)."""


class FavourView(FrozenModel):
    """The character's Kingdom Favour."""

    rank: int
    due: int
    """From Rank: Rank / 20, rounded down."""
    adjustments: list[LedgerLine]
    spent: list[LedgerLine]
    balance: int
    """Due, plus adjustments, less what's spent (negative: overspent)."""
    heroes: list[HeroLine]
    influences: list[str]
    """The Spiritual Influences held, which Restoration of the Spirit can remove."""


def favour_view(replay: Replay) -> FavourView:
    """The Kingdom Favour tab for a replayed character: the sheet's ledger
    (`favour_ledger`), with each line's event to take it off."""
    state = replay.state
    ledger = favour_ledger(state)
    adjustments = [
        LedgerLine(
            text="Given" if event.amount > 0 else "Withheld",
            favour=event.amount,
            index=result.index,
            note=event.note,
        )
        for result in replay.results
        if isinstance(event := result.event, AdjustFavour)
    ]
    return FavourView(
        rank=state.rank,
        due=ledger.due,
        adjustments=adjustments,
        spent=[
            LedgerLine(
                text=s.what,
                favour=s.favour,
                index=s.index,
                note=replay.results[s.index].event.note,
            )
            for s in state.favour_spent
        ],
        balance=ledger.balance,
        heroes=[
            HeroLine(
                name=h.ability.name,
                tier=h.ability.tier,
                source=h.source_label(),
                granted=h.index if h.source is HeroSource.GRANTED else None,
                note=replay.results[h.index].event.note
                if h.source is HeroSource.GRANTED
                else None,
            )
            for h in state.hero_abilities
        ],
        influences=[i.influence.name for i in state.influences if not i.removed],
    )


def preview(replayer: Replayer, character: Character, event: Event) -> EventResult:
    """What adding `event` at the end of the timeline would give: its cost in CP
    and its findings, as the replay finds them."""
    events = [*character.events, event]
    return replayer.replay(character.model_copy(update={"events": events})).results[-1]


class TuitionOffer(FrozenModel):
    """Something a Tuition can buy: a step, or a row bought once per choice (an
    Adept, a Favoured Weapon ...: R252), whose card asks what exactly."""

    label: str
    buys: Purchase | ChoiceRow


class TuitionSection(FrozenModel):
    """Where a Tuition's offers are listed: a category's own rows (its skills,
    Adepts and the like), or a school / Path / Sect of a casting tab (Arcane)."""

    title: str
    category: str
    """The race-table category of its tab."""
    casting_list: str | None = None
    """The list it shows, on a casting tab (None: the category's own rows)."""


def tuition_sections(
    replay: Replay, engine: CostEngine, kind: TuitionKind
) -> list[TuitionSection]:
    """Where a Tuition of `kind` finds what it can buy (R129, R252): any row of its
    categories (Battle: weapons, armour and shields; Scouting: knowledge and
    subterfuge; Arcane: the Magic and Religious skills), and for Arcane every list
    the casting tabs offer. Listing them is quick; their offers are worked out one
    section at a time (every list's took over a second)."""
    state = replay.state
    race = engine.dataset.race(state.race)
    sections: list[TuitionSection] = []
    for category in categories(race):
        if category not in TUITION_CATEGORIES[kind]:
            continue

        casting = casting_kind(race, category)
        title = f"{tab_title(category)} skills" if casting else category
        sections.append(TuitionSection(title=title, category=category))
        if casting is not None:
            sections += [
                TuitionSection(title=c.name, category=category, casting_list=c.name)
                for c in casting_choices(casting, state, engine)
            ]

    return sections


def tuition_offers(
    replay: Replay, engine: CostEngine, section: TuitionSection
) -> list[TuitionOffer]:
    """What a Tuition can buy from one section, one purchase each (R129): a list's
    steps not owned yet (its spells or miracles, and skills such as its ritual
    levels), or a category's steps and its rows bought once per choice (R252).
    Whether the character may have it at the tuition class's cost is the replay's
    to say (the preview)."""
    tab = skill_tab(replay, engine, section.category, section.casting_list)
    rows: list[ChoiceRow] = []
    if section.casting_list is not None:
        ladders = [ladder for shown in tab.sections for ladder in shown.ladders]
    else:
        ladders = list(tab.ladders)
        if tab.kind is None:  # (a casting tab's sections are its list's)
            ladders += [ladder for shown in tab.sections for ladder in shown.ladders]

        rows = [row for row in tab.choice_rows if row.closed is None]

    steps: list[TuitionOffer] = [
        TuitionOffer(label=purchase_name(step.purchase), buys=step.purchase)
        for ladder in ladders
        for step in ladder.steps
        if step.status not in (StepStatus.OWNED, StepStatus.FREE)
    ]
    return steps + [
        TuitionOffer(label=f"{row.title}{ELLIPSIS}", buys=row) for row in rows
    ]


def tuition_points(kind: TuitionKind) -> tuple[tuple[ThresholdStat, ...], int]:
    """The stats a Tuition of `kind` may buy points of instead, and how many at most
    (Arcane: 10 Mana or Standing, Battle: 6 Life)."""
    return TUITION_STATS.get(kind, ()), TUITION_POINTS.get(kind, 0)


def points(stat: ThresholdStat, count: int) -> list[Purchase]:
    """`count` points of a threshold stat, as a Tuition's purchases."""
    return [StatPurchase(stat=stat) for _ in range(count)]


class BoonPreview(FrozenModel):
    """What spending Favour on a boon would do, as the card says it."""

    lines: list[str]
    blocked: bool
    """A block stops it (it can't be had); warnings can be approved after."""


def boon_preview(result: EventResult, favour: int, balance: int) -> BoonPreview:
    """A boon's replayed result (`preview`) in words: the Favour it costs and what's
    left, any CP (a Tuition's purchase), and its blocks and warnings."""
    left = balance - favour
    after = f"{left} left" if left >= 0 else f"{-left} more than you have"
    lines = [f"Costs {favour} Kingdom Favour ({after})."]
    if result.cost:
        lines.append(f"Costs {result.cost} CP.")

    for finding in result.findings:
        if finding.severity is Severity.BLOCK:
            lines.append(f"Can't: {finding.message}.")
        elif finding.severity is Severity.WARNING:
            lines.append(f"Needs approval: {finding.message}.")
        else:
            lines.append(f"Note: {finding.message}.")

    return BoonPreview(lines=lines, blocked=result.blocked)
