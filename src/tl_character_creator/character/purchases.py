"""Buying: a purchase priced (with the state as it stood just before it), checked
and added; names the rules don't have; conditional prices (R152); a combined
casting's cost (what was paid for its parts); the school / Path / Sect order it
sets."""

from __future__ import annotations

from ..engine import (
    CombinedPurchase,
    CostEngine,
    NotPurchasableError,
    Price,
    Purchase,
    Severity,
    SkillPurchase,
    StatPurchase,
)
from ..rules.castings import CastingKind
from ..rules.changelog import ChangeKind
from .changes import servant_sacrifice
from .checks import (
    alternation_findings,
    barred_path_findings,
    free_skill_findings,
    membership_findings,
    path_balance_findings,
    path_restriction_findings,
    primary_only_findings,
    school_balance_findings,
)
from .companions import (
    one_school_findings,
)
from .created import created_purchase_findings
from .events import (
    Buy,
    GrantFree,
)
from .heroes import (
    difference_price,
)
from .identity import (
    identity_findings,
    normalise,
)
from .outdated import find_outdated, renamed_purchase
from .paths import adjacent_access, follow
from .prerequisites import prerequisite_findings
from .schools import learn_school, order_list
from .state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    FreeOrigin,
    Owned,
    block,
    note,
    overspent,
    purchase_name,
)


def add_purchase(
    event: Buy | GrantFree,
    index: int,
    state: CharacterState,
    engine: CostEngine,
    cost_as: str | None = None,
    free: FreeOrigin | None = None,
) -> list[EventFinding]:
    """Price, check and add a purchase (its cost added to CP spent). `cost_as`: a
    Kingdom Favour tuition's class (its base cost, no guild reduction); `free`:
    where a purchase the replay grants itself comes from (Kingdom Favour)."""
    findings: list[EventFinding] = []
    purchase = normalise(event.purchase)
    outdated = find_outdated(purchase, engine.curation)
    if outdated is not None:
        message = outdated.change.describe(outdated.name)
        findings.append(note(CharacterCheck.RULES_CHANGE, message))
        if outdated.change.change is not ChangeKind.RENAMED:
            return findings  # refunded: kept on the timeline, not owned (R156)

        purchase = renamed_purchase(purchase, outdated)
        if state.owns(purchase):  # two old chains merged into one (R160)
            message = f"already owned as {purchase_name(purchase)}: refunded"
            findings.append(note(CharacterCheck.RULES_CHANGE, message))
            return findings

    unknown = unknown_name(purchase, state, engine)
    if unknown is not None:
        findings.append(block(CharacterCheck.UNKNOWN_NAME, unknown))
        return findings

    if isinstance(purchase, StatPurchase):
        purchase = purchase.model_copy(
            update={"bought_before": state.stat_points(purchase.stat)}
        )

    findings += purchase_findings(purchase, state, engine)
    context = state.context()
    if cost_as is not None:
        context = context.model_copy(update={"cost_as": cost_as})

    if (
        isinstance(purchase, SkillPurchase)
        and purchase.casting_list is not None
        and purchase.casting_list not in context.casting_order
        and adjacent_access(purchase, state, engine)
    ):  # an Artificer's Consecrate Item for an adjacent Path: +1 (user ruling)
        order = {**context.casting_order, purchase.casting_list: 1}
        context = context.model_copy(update={"casting_order": order})

    if isinstance(event, GrantFree):
        free = FreeOrigin(event.source.value)

    entitlement = None
    if free is not None:
        more, entitlement = free_skill_findings(purchase, free, state, engine)
        findings += more

    cost = 0
    blocked = any(f.severity is Severity.BLOCK for f in findings)
    if free is None and isinstance(event, Buy):
        try:
            price = engine.price(purchase, context)
            cost = conditional_cost(price, event.condition_met, findings)
            engine_findings = engine.check(purchase, context).findings
        except NotPurchasableError as error:
            findings.append(block(CharacterCheck.NOT_PURCHASABLE, str(error)))
            engine_findings = []
        except ValueError:
            if not blocked:  # e.g. a miracle outside the Path has no order
                raise

            engine_findings = []

        if isinstance(purchase, CombinedPurchase):
            cost = _paid_for_parts(purchase, state, cost)

        difference = difference_price(purchase, state, engine)
        if difference is not None and cost_as is None:
            cost, reason = difference
            findings.append(note(CharacterCheck.HERO_ABILITY, f"{reason}: {cost}"))

        if event.cost_override is not None:
            cost = event.cost_override

        for finding in engine_findings:
            findings.append(
                EventFinding(
                    check=finding.check.value,
                    severity=finding.severity,
                    message=finding.message,
                    source=finding.source,
                )
            )

    state.owned.append(
        Owned(
            purchase=purchase,
            cost=cost,
            index=index,
            free=free,
            entitlement=entitlement,
            guild_rank=state.guild_rank,
        )
    )
    state.cp_spent += cost
    findings += servant_sacrifice(event, purchase, index, state, engine)
    findings += overspent(state)

    findings += school_balance_findings(state, engine)
    return findings


def unknown_name(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> str | None:
    """What a purchase (a combined one's own skill, or a part) names that the rules
    don't have, including the list it counts towards (`order_list`), or a list it
    needs but doesn't name, if anything: nothing can be priced or checked with it, so
    a saved typo blocks rather than stopping the replay."""
    context = state.context()
    try:
        if isinstance(purchase, CombinedPurchase):
            engine.race(context).skill(purchase.skill)

        parts = purchase.parts if isinstance(purchase, CombinedPurchase) else [purchase]
        for part in parts:
            engine.target(part, context)
            order_list(part, engine)
    except (KeyError, ValueError) as error:
        return str(error.args[0])

    return None


def conditional_cost(
    price: Price, confirmed: bool, findings: list[EventFinding]
) -> int:
    """The CP charged for a price with cheaper conditional offers (R152): the cheapest
    offer once the player confirms its condition, else the full price with a note
    offering each."""
    offers = sorted(price.conditional, key=lambda o: o.cost)
    if confirmed and offers:
        best = offers[0]
        message = f"{best.cost} CP, as confirmed: {best.condition}"
        findings.append(note(CharacterCheck.CONDITION, message))
        return best.cost

    if confirmed:
        message = "confirmed a condition, but no conditional price applies"
        findings.append(note(CharacterCheck.CONDITION, message))

    for offer in offers:
        message = f"{offer.cost} CP if confirmed: {offer.condition}"
        findings.append(note(CharacterCheck.CONDITION, message))

    return price.cost


def _paid_for_parts(
    purchase: CombinedPurchase, state: CharacterState, priced: int
) -> int:
    """A Multicast / Combined Prayer / Multitrap costs what was actually paid for
    its parts (user ruling), not their price now. If a part isn't owned (already
    blocked), the engine's price stands."""
    records = [state.find_owned(part) for part in purchase.parts]
    paid = [r.cost for r in records if r is not None]
    return sum(paid) if len(paid) == len(records) else priced


def purchase_findings(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """The checks of a purchase made before it's priced, in order: the Principles'
    balance and alternation, a Witch Doctor's one school, the school / Path / Sect
    order (which it updates, setting the Path the first time: `order_findings`),
    the guild's requirements on a Path just set, then identity and limits, Forms,
    created castings, Path restrictions and prerequisites. The state is changed, so
    a step that isn't bought yet is checked on a copy (e.g. `catalogue._trial`)."""
    had_path = state.path is not None
    findings = [
        *path_balance_findings(purchase, state, engine),
        *alternation_findings(purchase, state, engine),
        *one_school_findings(purchase, state, engine),
        *order_findings(purchase, state, engine),
    ]
    if not had_path and state.path is not None:  # this purchase set the Path
        findings += membership_findings(state, engine)
        findings += barred_path_findings(state, engine)

    return [
        *findings,
        *identity_findings(purchase, state, engine),
        *primary_only_findings(purchase, state, engine),
        *created_purchase_findings(purchase, state),
        *path_restriction_findings(purchase, state, engine),
        *prerequisite_findings(purchase, state, engine),
    ]


def order_findings(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Update the school / Path / Sect order for this purchase; findings if the
    list is closed to the character."""
    casting_list = order_list(purchase, engine)
    if casting_list is None:
        return []

    if casting_list.casting_kind is CastingKind.SPELL:
        return learn_school(casting_list.name, state, engine)

    return follow(casting_list, purchase, state, engine)
