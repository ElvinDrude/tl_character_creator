"""Hero Abilities and Spiritual Influences (`rules/KINGDOM_FAVOUR_DRAFT.md` sections 3
and 4; R130, R134).

- A Hero Ability comes from Kingdom Favour (the boon; buying it again adds Favour to
  the one held), a GM grant, or a Spiritual Influence. A known one
  (`data/curated/hero_abilities.yaml`) has the effects of its tiers; any other is
  text (a note says so).
- `price_difference` (Flexible Fighter): a skill of the `to` weapon type costs the
  difference between its price and the `from` type's skill of the same step, when
  that's owned; on gaining it, what was paid above that is refunded.
- `extra_adept` (Air Blast Adept): an Adept ability for the parameters' chain, which
  the identity checks allow (`identity`).
- A Spiritual Influence has a start date chosen apart from when it's entered, and may
  end on a date or after a number of uses (R134). Removing it removes its Hero
  Ability.
"""

from __future__ import annotations

from collections.abc import Iterator

from ..engine import (
    CostEngine,
    FavouredDetail,
    PricingContext,
    Purchase,
    SkillPurchase,
    WeaponDetail,
)
from ..rules.hero_abilities import (
    ExtraAdept,
    HeroAbilityCuration,
    HeroEffect,
    PriceDifference,
    effects_at,
)
from ..rules.names import chain_and_step, skill_base_name
from ..rules.skill_names import FAVOURED_ROWS, SkillName, chain_step
from ..rules.weapons import WEAPON_CHAINS, WeaponType
from .events import GainInfluence, HeroAbility, Influence, UseInfluence
from .state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    HeroAbilityHeld,
    HeroSource,
    InfluenceHeld,
    block,
    note,
)


def known(name: str, engine: CostEngine) -> HeroAbilityCuration | None:
    """The curated Hero Ability of this name, if it's a known one."""
    return next((h for h in engine.curation.hero_abilities if h.name == name), None)


def hero_effects(
    state: CharacterState, engine: CostEngine
) -> Iterator[tuple[HeroAbilityHeld, HeroEffect]]:
    """The effects in force from the character's Hero Abilities."""
    for held in state.hero_abilities:
        curation = known(held.ability.name, engine)
        if curation is not None:
            for effect in effects_at(curation, held.ability.tier):
                yield held, effect


def gain_hero_ability(
    ability: HeroAbility,
    source: HeroSource,
    index: int,
    state: CharacterState,
    engine: CostEngine,
    influence: str | None = None,
) -> list[EventFinding]:
    """Add a Hero Ability (or Favour to one held from Kingdom Favour), applying the
    refunds of any `price_difference` it newly brings."""
    findings: list[EventFinding] = []
    curation = known(ability.name, engine)
    if curation is None:
        findings.append(
            note(
                CharacterCheck.HERO_ABILITY,
                f"{ability.name} isn't a known Hero Ability: text only",
            )
        )

    defaults = dict(curation.parameters) if curation else {}
    held = next(
        (
            h
            for h in state.hero_abilities
            if h.ability.name == ability.name
            and h.source is source is HeroSource.KINGDOM_FAVOUR
        ),
        None,
    )
    if held is not None:
        earlier = held.ability
        held.ability = earlier.model_copy(
            update={
                "tier": earlier.tier + ability.tier,
                "parameters": earlier.parameters | ability.parameters,
            }
        )
    else:
        parameters = defaults | ability.parameters
        held = HeroAbilityHeld(
            ability=ability.model_copy(update={"parameters": parameters}),
            source=source,
            index=index,
            influence=influence,
        )
        state.hero_abilities.append(held)

    findings += _refunds(held, state, engine)
    return findings


def _refunds(
    held: HeroAbilityHeld, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Give back what was paid above the price difference for the skills a
    `price_difference` covers ("Points spent on these skills before buying this
    ability are refunded")."""
    curation = known(held.ability.name, engine)
    if curation is None:
        return []

    findings: list[EventFinding] = []
    for effect in effects_at(curation, held.ability.tier):
        if not (isinstance(effect, PriceDifference) and effect.refund):
            continue

        for owned in state.held():
            if owned.free is not None:
                continue

            difference = _difference(owned.purchase, held, effect, state, engine)
            if difference is not None and difference < owned.cost:
                refund = owned.cost - difference
                state.cp_spent -= refund
                owned.cost = difference
                findings.append(
                    note(
                        CharacterCheck.HERO_ABILITY,
                        f"{held.ability.name}: {refund} CP refunded for "
                        f"{skill_base_name(_skill(owned.purchase))}",
                    )
                )

    return findings


def _skill(purchase: Purchase) -> str:
    """A purchase's skill name (for messages)."""
    return purchase.skill if isinstance(purchase, SkillPurchase) else ""


def difference_price(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> tuple[int, str] | None:
    """A purchase's price under a held `price_difference`, with a note (None: none
    applies)."""
    for held, effect in hero_effects(state, engine):
        if isinstance(effect, PriceDifference):
            difference = _difference(purchase, held, effect, state, engine)
            if difference is not None:
                return difference, f"{held.ability.name}: the price difference"

    return None


def _difference(
    purchase: Purchase,
    held: HeroAbilityHeld,
    effect: PriceDifference,
    state: CharacterState,
    engine: CostEngine,
) -> int | None:
    """The price difference for a purchase a `price_difference` covers, when the
    `from` type's counterpart is owned (None: not covered, or no counterpart)."""
    counterpart = _counterpart(purchase, held, effect, state)
    if counterpart is None:
        return None

    context: PricingContext = state.context()
    to_price = engine.price(purchase, context).cost
    from_price = engine.price(counterpart, context).cost
    return max(0, to_price - from_price)


def _counterpart(
    purchase: Purchase,
    held: HeroAbilityHeld,
    effect: PriceDifference,
    state: CharacterState,
) -> SkillPurchase | None:
    """The owned `from` skill of the same step as a covered `to` purchase."""
    if not isinstance(purchase, SkillPurchase):
        return None

    try:
        to_type = WeaponType(held.ability.parameters["to"])
        from_type = WeaponType(held.ability.parameters["from"])
    except (KeyError, ValueError):
        return None

    base = skill_base_name(purchase.skill)
    detail = purchase.detail
    if base in FAVOURED_ROWS:
        if not (effect.favoured and isinstance(detail, FavouredDetail)):
            return None

        if detail.type is not to_type:
            return None

        found = [
            o.purchase
            for o in state.held()
            if isinstance(o.purchase, SkillPurchase)
            and skill_base_name(o.purchase.skill) == base
            and isinstance(o.purchase.detail, FavouredDetail)
            and o.purchase.detail.type is from_type
        ]
        return found[0] if found else None

    if not (isinstance(detail, WeaponDetail) and detail.type is to_type):
        return None

    if base == SkillName.SUBDUE_PROFICIENCY:
        wanted = SkillPurchase(skill=base, detail=WeaponDetail(type=from_type))
    else:
        step = chain_and_step(base)
        from_chain = WEAPON_CHAINS[from_type]
        if step is None or from_chain is None:
            return None

        wanted = SkillPurchase(
            skill=chain_step(from_chain, step[1]), detail=WeaponDetail(type=from_type)
        )

    return wanted if state.owns(wanted) else None


def extra_adepts(
    state: CharacterState, engine: CostEngine
) -> list[tuple[ExtraAdept, dict[str, str]]]:
    """The extra Adept abilities the character's Hero Abilities allow, with their
    parameters (the chain they're for)."""
    return [
        (effect, held.ability.parameters)
        for held, effect in hero_effects(state, engine)
        if isinstance(effect, ExtraAdept)
    ]


# Spiritual Influences -----------------------------------------------------------------


def gain_influence(
    event: GainInfluence, index: int, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Add a Spiritual Influence, and its Hero Ability if it has one."""
    if _held(event.name, state) is not None:
        return [block(CharacterCheck.INFLUENCE, f"{event.name} is held already")]

    if event.casting_list not in {c.name for c in engine.dataset.castings}:
        message = f"no casting list {event.casting_list!r}"
        return [block(CharacterCheck.UNKNOWN_NAME, message)]

    influence = Influence(**event.model_dump(include=set(Influence.model_fields)))
    state.influences.append(InfluenceHeld(influence))
    if event.hero_ability is None:
        return []

    return gain_hero_ability(
        event.hero_ability, HeroSource.INFLUENCE, index, state, engine, event.name
    )


def use_influence(event: UseInfluence, state: CharacterState) -> list[EventFinding]:
    """Use up uses of a Spiritual Influence."""
    held = _held(event.name, state)
    if held is None:
        return [
            block(CharacterCheck.INFLUENCE, f"no Spiritual Influence {event.name!r}")
        ]

    uses = held.influence.uses
    if uses is None:
        return [block(CharacterCheck.INFLUENCE, f"{event.name} has no number of uses")]

    held.used += event.times
    if held.used > uses:
        return [
            block(
                CharacterCheck.INFLUENCE,
                f"{event.name} has {uses} uses, {held.used} used",
            )
        ]

    return []


def remove_influence(name: str, state: CharacterState) -> list[EventFinding]:
    """Remove a Spiritual Influence and its Hero Ability."""
    held = _held(name, state)
    if held is None:
        return [block(CharacterCheck.INFLUENCE, f"no Spiritual Influence {name!r}")]

    held.removed = True
    state.hero_abilities = [h for h in state.hero_abilities if h.influence != name]
    return []


def _held(name: str, state: CharacterState) -> InfluenceHeld | None:
    """A Spiritual Influence held now (not removed), by name."""
    return next(
        (i for i in state.influences if i.influence.name == name and not i.removed),
        None,
    )
