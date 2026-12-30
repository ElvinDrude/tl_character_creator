"""What a purchase needs owned first: the earlier steps of a skill chain, the
previous level of a level skill (not Adepts: each is one ability at its own
level), the earlier entries in a casting's row and its stated prerequisites,
Recognise Tracks for a trap's level, Favoured Weapon before Chosen Weapon, a
combined casting's parts, and what `identity` adds."""

from __future__ import annotations

from ..engine import (
    CastingPurchase,
    CombinedPurchase,
    CostEngine,
    Purchase,
    SkillPurchase,
)
from ..rules.formulas import FormulaKind
from ..rules.names import (
    chain_and_step,
    skill_base_name,
)
from ..rules.skill_names import (
    ADEPT_ROWS,
    ORDER_SKILLS,
    MasteryStep,
    SkillChain,
    SkillName,
    chain_step,
)
from .identity import (
    identity_prerequisites,
    listed_missing,
)
from .state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    Missing,
    block,
    purchase_name,
    unowned,
)


def prerequisite_findings(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Blocks for anything that must be owned first, each with the purchase that
    would provide it where there is one."""
    return [
        block(CharacterCheck.PREREQUISITE, f"needs {m.name} first", wanted=m.purchase)
        for m in missing_prerequisites(purchase, state, engine)
    ]


def missing_prerequisites(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> list[Missing]:
    """What a purchase needs owned first and isn't."""
    missing: list[Missing] = []
    if isinstance(purchase, SkillPurchase):
        missing = _skill_prerequisites(purchase, state, engine)
        missing += identity_prerequisites(purchase, state, engine)
    elif isinstance(purchase, CastingPurchase):
        casting_list = engine.casting_list(purchase.casting_list, state.context())
        missing = listed_missing(
            casting_list,
            purchase.entry,
            _casting_purchase,
            state,
            engine.dataset,
            purchase.instance,
        )
    elif isinstance(purchase, CombinedPurchase):
        missing = [
            Missing(purchase_name(p), p) for p in purchase.parts if not state.owns(p)
        ]

    return missing


def _skill_prerequisites(
    purchase: SkillPurchase, state: CharacterState, engine: CostEngine
) -> list[Missing]:
    """What a skill step or level needs first."""
    race = engine.dataset.race(state.race)
    base = skill_base_name(purchase.skill)
    split = chain_and_step(base)
    if split is not None and split[1].position > 0:  # the step below
        chain, step = split
        previous = MasteryStep.numbered(step.number - 1)
        lower = SkillPurchase(skill=chain_step(chain, previous), detail=purchase.detail)
        return unowned(state, lower)

    if base == SkillName.CHOSEN_WEAPON:
        favoured = SkillName.FAVOURED_WEAPON
        return unowned(state, SkillPurchase(skill=favoured, detail=purchase.detail))

    if base == SkillName.CREATE_TRAP:
        step = MasteryStep.numbered(purchase.level + 1)
        tracks = chain_step(SkillChain.RECOGNISE_TRACKS, step)
        return unowned(state, SkillPurchase(skill=tracks))

    kinds = {f.kind for f in race.skill(purchase.skill).costs.values()}
    levelled = kinds & {
        FormulaKind.PER_LEVEL,
        FormulaKind.PLUS_LEVEL,
        FormulaKind.PRINCIPLES_TIMES_PLUS_LEVEL,
    }
    lowest = 0 if base in ORDER_SKILLS else 1
    # An Adept is one ability at its own level, learnt as often as wanted (Skills
    # page): no level chain.
    if levelled and purchase.level > lowest and base not in ADEPT_ROWS:
        return unowned(state, purchase.model_copy(update={"level": purchase.level - 1}))

    return []


def _casting_purchase(casting_list: str, entry: str, instance: int) -> Purchase:
    """A casting's purchase (for `listed_missing`)."""
    return CastingPurchase(casting_list=casting_list, entry=entry, instance=instance)
