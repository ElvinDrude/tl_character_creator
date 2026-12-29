"""Purchase identity checks (`rules/PURCHASE_IDENTITY_DRAFT.md`, rulings R119-R125).

- **Details:** a purchase's detail must be the kind its row takes, and fit it (a 1H
  Weapon step is 1H Sharp or 1H Blunt; Subdue only for melee weapon types; an Adept
  ability exists, at its own level; a Magic Adept's chain is a spell chain of that
  list). A missing detail is a warning (R123), except where the price needs it
  (Subdue, Favoured / Chosen Weapon: their weapon type), which blocks.
- **Limits:** a purchase can't be owned twice (each weapon type, armour layer, pair,
  trap, casting, ...); Favoured and Chosen Weapon at most twice each. Adepts and
  Lethal Strike are uses, bought any number of times. A background skill is owned
  once per level (Proficiency, Expertise, Mastery: 0-2), each after the one before,
  and must be on the Backgrounds page (R124). Only Summon Undead Servant may be
  learnt again as a new instance (a second servant).
- **Traps** (Scouting Lore): a Create Trap purchase names a trap of the trap table, at
  the trap's level; it needs the earlier traps in its row and its description's
  prerequisites (Fracture Trap: Spike Trap 20).
- **Combined skills:** a Multitrap combines traps, a Multicast spells and a Combined
  Prayer miracles (instant casts: no rituals or ceremonies, and no spell with a
  miracle), each of a different type, and each already known.
- **Prerequisites between skills:** the Skills page's stated ones (Creature Lore
  needs Recognise Creature, ...); Subdue needs that weapon type's Proficiency; Lethal
  Strike needs Dagger Proficiency; Combination needs Expertise in two armour skills,
  Enhanced Combination Mastery in both armours of its pair (two layers if the same
  armour; R120); the Adept rules curated in `data/curated/adepts.yaml`.
- **Refocusing** a Favoured / Chosen Weapon onto another weapon costs no CP (R17).
"""

from __future__ import annotations

from collections.abc import Callable

from ..engine import (
    CastingPurchase,
    CombinedPurchase,
    CostEngine,
    Purchase,
    SkillPurchase,
)
from ..engine.details import (
    AdeptDetail,
    ArmourDetail,
    ArmourPairDetail,
    BackgroundDetail,
    Detail,
    DetailKind,
    FavouredDetail,
    TrapDetail,
    WeaponDetail,
    describe,
    detail_kind,
    identity,
    implied_detail,
)
from ..rules.adepts import AdeptCuration, Need, SkillNeed
from ..rules.backgrounds import BACKGROUND_LEVELS
from ..rules.castings import (
    DISABLE_TRAP,
    REPEATABLE_CASTINGS,
    CastingKind,
    CastingList,
)
from ..rules.dataset import DataSet
from ..rules.equipment import ARMOUR_LAYERS
from ..rules.hero_abilities import ExtraAdept
from ..rules.names import chain_and_step, chain_name, skill_base_name
from ..rules.prerequisites import CastingRequirement, stated_prerequisites
from ..rules.skill_names import (
    ADEPT_ROWS,
    FAVOURED_ROWS,
    MOST_FAVOURED,
    MasteryStep,
    SkillChain,
    SkillName,
    chain_step,
)
from ..rules.weapons import ARMOUR_CHAINS, WEAPON_CHAINS, weapon_types
from .events import Refocus
from .heroes import extra_adepts
from .state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    Missing,
    Owned,
    block,
    purchase_name,
    unowned,
    warning,
)

REPEATABLE_ROWS = (*ADEPT_ROWS, SkillName.LETHAL_STRIKE)
"""Rows bought any number of times: each Adept or Lethal Strike purchase is one use
per hour (Skills page)."""

MOST_OWNED: dict[str, int] = dict.fromkeys(FAVOURED_ROWS, MOST_FAVOURED)
"""Rows with a limit on purchases (`MOST_FAVOURED`)."""

_COMBINED_CASTINGS: dict[str, CastingKind] = {
    SkillName.MULTICAST: CastingKind.SPELL,
    SkillName.COMBINED_PRAYER: CastingKind.MIRACLE,
}
"""What a Multicast or Combined Prayer combines: "You CANNOT combine a spell and a
miracle into a Multicast" (Skills page)."""

_PRICED_BY_WEAPON = (SkillName.SUBDUE_PROFICIENCY, *FAVOURED_ROWS)
"""Rows priced "As Weapon ...", whose weapon type is needed for the price."""

_MISSING = {
    DetailKind.WEAPON: "which weapon type",
    DetailKind.ARMOUR: "which layer",
    DetailKind.ARMOUR_PAIR: "which two armours",
    DetailKind.ADEPT: "which ability",
    DetailKind.FAVOURED: "which weapon",
    DetailKind.BACKGROUND: "which background skill",
    DetailKind.TRAP: "which trap",
}


def normalise(purchase: Purchase) -> Purchase:
    """The purchase with the detail its row implies, if it gives none (Dagger
    Proficiency: the Dagger type; an armour step: the first layer)."""
    if isinstance(purchase, SkillPurchase) and purchase.detail is None:
        implied = implied_detail(purchase.skill)
        if implied is not None:
            return purchase.model_copy(update={"detail": implied})

    return purchase


def identity_findings(
    purchase: Purchase, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Findings on a purchase's detail and on owning it again."""
    if isinstance(purchase, CastingPurchase):
        return _casting_findings(purchase, state)

    if isinstance(purchase, CombinedPurchase):
        return _combined_findings(purchase, state, engine)

    if not isinstance(purchase, SkillPurchase):
        return []

    base = skill_base_name(purchase.skill)
    kind = detail_kind(base)
    detail = purchase.detail
    if detail is None:
        if kind is None:
            return _limit_findings(purchase, state)

        if base in _PRICED_BY_WEAPON:
            return [block(CharacterCheck.DETAIL, f"{base} needs its weapon type")]

        return [warning(CharacterCheck.DETAIL, f"{base}: say {_MISSING[kind]}")]

    if kind is None or detail.kind != kind:
        expected = "no detail" if kind is None else f"a {kind.value} detail"
        return [block(CharacterCheck.DETAIL, f"{base} takes {expected}")]

    problems = _detail_problems(base, purchase.level, detail, state, engine)
    findings = [block(CharacterCheck.DETAIL, p) for p in problems]
    if isinstance(detail, AdeptDetail):
        findings += _adept_warnings(base, detail)

    if isinstance(detail, FavouredDetail) and detail.weapon is None:
        findings.append(warning(CharacterCheck.DETAIL, f"{base}: name the weapon"))

    return findings + _limit_findings(purchase, state)


def _detail_problems(
    base: str,
    level: int,
    detail: Detail,
    state: CharacterState,
    engine: CostEngine,
) -> list[str]:
    """What's wrong with a detail of the right kind for its row."""
    groups = engine.curation.skill_groups.groups
    if isinstance(detail, WeaponDetail):
        if base == SkillName.SUBDUE_PROFICIENCY:
            if WEAPON_CHAINS[detail.type] not in groups["subdue_weapons"]:
                return [f"{base} is for melee weapons, not {detail.type}"]

            return []

        step = chain_and_step(base)
        if step is not None and detail.type not in weapon_types(step[0]):
            return [f"{detail.type} isn't bought on {step[0]}"]

    if isinstance(detail, FavouredDetail) and WEAPON_CHAINS[detail.type] is None:
        return [f"{base} has no {detail.type} chain to be priced as"]

    if isinstance(detail, ArmourPairDetail):
        return [
            f"{a} isn't an armour" for a in detail.armours if a not in ARMOUR_CHAINS
        ]

    if isinstance(detail, AdeptDetail):
        return _adept_problems(base, level, detail, state, engine)

    if isinstance(detail, BackgroundDetail):
        if detail.name not in engine.dataset.background_skills:
            return [f"no background skill {detail.name!r}"]

        if not 0 <= level < len(BACKGROUND_LEVELS):
            return [f"background skills have levels 0-{len(BACKGROUND_LEVELS) - 1}"]

    if isinstance(detail, TrapDetail):
        try:
            trap = engine.dataset.traps.entry(detail.trap)
        except KeyError:
            return [f"no trap {detail.trap!r}"]

        if trap.level != level:
            return [f"{detail.trap} is level {trap.level}, not {level}"]

    return []


def _adept_problems(
    base: str,
    level: int,
    detail: AdeptDetail,
    state: CharacterState,
    engine: CostEngine,
) -> list[str]:
    """What's wrong with an Adept purchase's ability (at its own level, which
    prices it) and subject. A Hero Ability may allow one the Adept skill doesn't
    have, for one chain (Air Blast Adept)."""
    ability = next(
        (
            a
            for a in engine.dataset.adept_abilities
            if a.adept == base and a.name == detail.ability
        ),
        None,
    )
    extra = _extra_adept(base, detail, state, engine)
    if ability is not None:
        expected = ability.level
    elif extra is not None:
        expected = extra.level
    else:
        return [f"{base} has no ability {detail.ability!r}"]

    problems: list[str] = []
    if level != expected:
        problems.append(f"{detail.ability} is level {expected}, not {level}")

    curation = _curation(base, engine)
    excluded = curation.not_for.get(detail.ability) if curation else None
    if detail.type is not None and excluded and detail.type in excluded.types:
        problems.append(f"{detail.ability} can't be bought for {detail.type}")

    if base == SkillName.WEAPON_ADEPT:
        if detail.casting_list or detail.chain:
            problems.append(f"{base} is for a weapon type, not a chain")
    elif base == SkillName.ARMOUR_ADEPT:
        if detail.type or detail.casting_list or detail.chain:
            problems.append(f"{base} is for no weapon or chain")
    else:
        if detail.type is not None:
            problems.append(f"{base} is for a chain, not a weapon type")

        if detail.casting_list is not None and detail.chain is not None:
            problems += _chain_problems(base, detail.casting_list, detail.chain, engine)

    return problems


def _chain_problems(
    base: str, casting_list: str, chain: str, engine: CostEngine
) -> list[str]:
    """A Magic Adept's chain must be a spell chain of its list (Miracle: miracle)."""
    try:
        listed = engine.dataset.casting_list(casting_list)
    except KeyError:
        return [f"no casting list {casting_list!r}"]

    kind = CastingKind.SPELL if base == SkillName.MAGIC_ADEPT else CastingKind.MIRACLE
    if listed.casting_kind is not kind:
        has = listed.casting_kind.value
        return [f"{base} is for {kind.value}s, and {casting_list} has {has}s"]

    if not listed.has_chain(chain):
        return [f"{casting_list} has no chain {chain!r}"]

    return []


def _adept_warnings(base: str, detail: AdeptDetail) -> list[EventFinding]:
    """A warning if an Adept purchase doesn't say what it's for (R123)."""
    if base == SkillName.WEAPON_ADEPT and detail.type is None:
        return [
            warning(CharacterCheck.DETAIL, f"{detail.ability}: say which weapon type")
        ]

    if base in (SkillName.MAGIC_ADEPT, SkillName.MIRACLE_ADEPT) and (
        detail.casting_list is None or detail.chain is None
    ):
        return [warning(CharacterCheck.DETAIL, f"{detail.ability}: say which chain")]

    return []


def buyable_again(purchase: Purchase) -> bool:
    """Whether a purchase may be owned more than once as it stands: each Adept or
    Lethal Strike purchase is one more use (`REPEATABLE_ROWS`); a Favoured / Chosen
    Weapon whose weapon isn't named may be another weapon of the same style (two
    1H Sharp swords used ambidextrously: R242), up to the row's limit."""
    if not isinstance(purchase, SkillPurchase):
        return False

    base = skill_base_name(purchase.skill)
    if base in REPEATABLE_ROWS:
        return True

    detail = purchase.detail
    return (
        base in FAVOURED_ROWS
        and isinstance(detail, FavouredDetail)
        and detail.weapon is None
    )


def _limit_findings(
    purchase: SkillPurchase, state: CharacterState
) -> list[EventFinding]:
    """A block if this purchase is owned already, or its row's limit is reached."""
    base = skill_base_name(purchase.skill)
    if base in REPEATABLE_ROWS:
        return []

    most = MOST_OWNED.get(base)
    if most is not None:
        owned = state.all_owned(SkillPurchase(skill=base, level=purchase.level))
        if len(owned) >= most:
            return [block(CharacterCheck.DUPLICATE, f"at most {most} {base} purchases")]

    if not buyable_again(purchase) and state.owns(purchase):
        return [
            block(
                CharacterCheck.DUPLICATE, f"{purchase_name(purchase)} is owned already"
            )
        ]

    return []


def _combined_findings(
    purchase: CombinedPurchase, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """A Multitrap's parts must be traps (not Disable Trap, which "is not a trap":
    Scouting Lore), a Multicast's spells and a Combined Prayer's miracles, each of a
    different type: "if one spell is Fire Dart 6 you can't have any other Fire Dart
    spell" (likewise Heal Life, Spike Trap: Skills page)."""
    base = skill_base_name(purchase.skill)
    kind = _COMBINED_CASTINGS.get(base)
    if base == SkillName.MULTITRAP:
        what = "traps"
        names = [
            p.detail.trap
            for p in purchase.parts
            if isinstance(p, SkillPurchase)
            and isinstance(p.detail, TrapDetail)
            and is_trap(p.detail.trap)
        ]
    elif kind is not None:
        what = f"{kind.value}s"
        context = state.context()
        known = {c.name for c in engine.dataset.castings}
        names = [
            p.entry
            for p in purchase.parts
            if isinstance(p, CastingPurchase)
            and p.casting_list in known
            and engine.casting_list(p.casting_list, context).casting_kind is kind
        ]
    else:
        return []

    if len(names) != len(purchase.parts):
        return [block(CharacterCheck.DETAIL, f"a {base} combines {what} only")]

    chains = [chain_name(n) for n in names]
    repeated = sorted({c for c in chains if chains.count(c) > 1})
    if repeated:
        return [
            block(CharacterCheck.DETAIL, f"more than one {repeated[0]} in a {base}")
        ]

    return []


def _casting_findings(
    purchase: CastingPurchase, state: CharacterState
) -> list[EventFinding]:
    """Blocks for a casting owned already, or a second instance of one that can't
    have one."""
    if purchase.instance > 1 and chain_name(purchase.entry) not in REPEATABLE_CASTINGS:
        return [
            block(CharacterCheck.DUPLICATE, f"{purchase.entry} can only be learnt once")
        ]

    if state.owns(purchase):
        return [
            block(
                CharacterCheck.DUPLICATE, f"{purchase_name(purchase)} is owned already"
            )
        ]

    return []


# Refocusing ---------------------------------------------------------------------------


def refocus(event: Refocus, state: CharacterState) -> list[EventFinding]:
    """Move the Favoured and Chosen Weapon purchases for one weapon to another, at no
    CP (R17); blocks if there's none for the old weapon, or the new one has one."""
    if any(_is_favoured(o, event.new) for o in state.held()):
        new = describe(event.new)
        return [block(CharacterCheck.DUPLICATE, f"{new} is a Favoured Weapon already")]

    moved = [o for o in state.held() if _is_favoured(o, event.old)]
    if not moved:
        old = describe(event.old)
        return [block(CharacterCheck.DETAIL, f"no Favoured Weapon for {old}")]

    for owned in moved:
        purchase = owned.purchase
        assert isinstance(purchase, SkillPurchase)
        owned.purchase = purchase.model_copy(update={"detail": event.new})

    return []


def _is_favoured(owned: Owned, detail: FavouredDetail) -> bool:
    """Whether an owned purchase is a Favoured / Chosen Weapon for this weapon."""
    have = owned.purchase
    return (
        isinstance(have, SkillPurchase)
        and skill_base_name(have.skill) in FAVOURED_ROWS
        and identity(have.detail) == identity(detail)
    )


# Prerequisites ------------------------------------------------------------------------


def identity_prerequisites(
    purchase: SkillPurchase, state: CharacterState, engine: CostEngine
) -> list[Missing]:
    """What a skill needs first besides its own chain: the Skills page's stated
    prerequisites and the rules above."""
    base = skill_base_name(purchase.skill)
    detail = purchase.detail
    missing = [
        m
        for p in engine.dataset.skill_prerequisites
        if p.skill == base
        for m in unowned(state, SkillPurchase(skill=p.needs))
    ]
    if base == SkillName.SUBDUE_PROFICIENCY and isinstance(detail, WeaponDetail):
        chain = WEAPON_CHAINS[detail.type]  # None: Claw, which has no chain (R125)
        if chain is not None:
            proficiency = chain_step(chain, MasteryStep.PROFICIENCY)
            missing += unowned(state, SkillPurchase(skill=proficiency, detail=detail))

    if base == SkillName.LETHAL_STRIKE:
        dagger = chain_step(SkillChain.DAGGER, MasteryStep.PROFICIENCY)
        missing += unowned(state, SkillPurchase(skill=dagger))

    if (
        base == SkillName.COMBINATION
        and len(armours_at(state, MasteryStep.EXPERTISE)) < 2
    ):
        missing.append(Missing("Expertise in two armour skills"))

    if base == SkillName.ENHANCED_COMBINATION and isinstance(detail, ArmourPairDetail):
        missing += _pair_missing(detail, state)

    if base in ADEPT_ROWS and isinstance(detail, AdeptDetail):
        missing += _adept_missing(base, detail, state, engine)
        missing += _adept_casting_missing(base, detail, state, engine)

    if isinstance(detail, TrapDetail):
        missing += _trap_missing(detail, state, engine)

    if isinstance(detail, BackgroundDetail) and purchase.level > 0:
        lower = purchase.model_copy(update={"level": purchase.level - 1})
        if not state.owns(lower):
            name = f"{detail.name} {BACKGROUND_LEVELS[purchase.level - 1]}"
            missing.append(Missing(name, lower))

    return missing


def is_trap(name: str) -> bool:
    """Whether an entry of the trap table is a trap (Disable Trap isn't:
    `DISABLE_TRAP`)."""
    return chain_name(name) != chain_name(DISABLE_TRAP)


def trap_purchase(name: str, engine: CostEngine) -> SkillPurchase:
    """The Create Trap purchase of an entry of the trap table, at its level."""
    level = engine.dataset.traps.entry(name).level
    return SkillPurchase(
        skill=SkillName.CREATE_TRAP, level=level, detail=TrapDetail(trap=name)
    )


def _trap_missing(
    detail: TrapDetail, state: CharacterState, engine: CostEngine
) -> list[Missing]:
    """The traps (and anything else) a trap needs first: the earlier traps in its
    row, and its description's prerequisites."""
    traps = engine.dataset.traps
    if not traps.has(detail.trap):
        return []  # an unknown trap is blocked already

    def purchase_for(casting_list: str, entry: str, instance: int) -> Purchase:
        """A trap's Create Trap purchase, or a casting's."""
        if casting_list == traps.name:
            return trap_purchase(entry, engine)

        return CastingPurchase(
            casting_list=casting_list, entry=entry, instance=instance
        )

    return listed_missing(traps, detail.trap, purchase_for, state, engine.dataset)


def listed_missing(
    listing: CastingList,
    entry: str,
    purchase_for: Callable[[str, str, int], Purchase],
    state: CharacterState,
    dataset: DataSet,
    instance: int = 1,
) -> list[Missing]:
    """What an entry of a casting or trap list needs first: the earlier entries in
    its row (this instance of them), then its description's stated prerequisites
    (R38): a casting or trap, or a skill. Each comes with the purchase that would
    provide it (`purchase_for(list, entry, instance)`)."""
    missing: list[Missing] = []
    for earlier in listing.line_of(entry).entries:
        if earlier.name == entry:
            break

        wanted = purchase_for(listing.name, earlier.name, instance)
        if not state.owns(wanted):
            missing.append(Missing(earlier.name, wanted))

    for need in stated_prerequisites(dataset, listing, entry):
        if isinstance(need, CastingRequirement):
            wanted = purchase_for(need.casting_list, need.entry, 1)
            if not state.owns(wanted):
                missing.append(Missing(need.entry, wanted))
        elif not any(
            isinstance(o.purchase, SkillPurchase)
            and skill_base_name(o.purchase.skill).startswith(need.skill)
            for o in state.held()
        ):
            missing.append(Missing(need.skill))

    return missing


def armours_at(state: CharacterState, step: str) -> set[tuple[str, int]]:
    """The armour skills (armour, layer) owned at a step (e.g. Combination needs
    two at Expertise: R120)."""
    found: set[tuple[str, int]] = set()
    for owned in state.held():
        have = owned.purchase
        if not isinstance(have, SkillPurchase):
            continue

        where = chain_and_step(have.skill)
        if where and where[0] in ARMOUR_CHAINS and where[1] == step:
            layer = have.detail.layer if isinstance(have.detail, ArmourDetail) else 1
            found.add((where[0], layer))

    return found


def _pair_missing(detail: ArmourPairDetail, state: CharacterState) -> list[Missing]:
    """Enhanced Combination's armours at Mastery: both layers if it's one armour."""
    owned = armours_at(state, MasteryStep.MASTERY)
    first, second = detail.armours
    if first == second:
        return [
            Missing(
                f"{first} Mastery (layer {layer})",
                SkillPurchase(
                    skill=chain_step(first, MasteryStep.MASTERY),
                    detail=ArmourDetail(layer=layer),
                ),
            )
            for layer in range(1, ARMOUR_LAYERS + 1)
            if (first, layer) not in owned
        ]

    return [
        Missing(
            chain_step(armour, MasteryStep.MASTERY),
            SkillPurchase(skill=chain_step(armour, MasteryStep.MASTERY)),
        )
        for armour in detail.armours
        if not any(a == armour for a, _ in owned)
    ]


def _curation(base: str, engine: CostEngine) -> AdeptCuration | None:
    """The curated rules for an Adept skill."""
    return engine.curation.adept(base)


def _uses(state: CharacterState, base: str, detail: AdeptDetail, ability: str) -> int:
    """How many uses of an ability the character owns for the same subject."""
    return sum(1 for owned in state.held() if _is_use(owned, base, detail, ability))


def _is_use(owned: Owned, base: str, detail: AdeptDetail, ability: str) -> bool:
    """Whether an owned purchase is a use of `ability` for `detail`'s subject."""
    have = owned.purchase
    return (
        isinstance(have, SkillPurchase)
        and skill_base_name(have.skill) == base
        and isinstance(have.detail, AdeptDetail)
        and have.detail.ability == ability
        and (have.detail.type, have.detail.casting_list, have.detail.chain)
        == (detail.type, detail.casting_list, detail.chain)
    )


def _adept_missing(
    base: str, detail: AdeptDetail, state: CharacterState, engine: CostEngine
) -> list[Missing]:
    """The curated Adept prerequisites this purchase lacks (or a Hero Ability's
    extra Adept's)."""
    curation = _curation(base, engine)
    rules = curation.abilities.get(detail.ability) if curation else None
    if rules is None:
        extra = _extra_adept(base, detail, state, engine)
        if extra is None:
            return []

        wanted = _uses(state, base, detail, detail.ability) + 1
        return [
            _use_missing(base, detail, other, wanted, engine)
            for other in extra.uses_of
            if _uses(state, base, detail, other) < wanted
        ]

    skips: list[str] = []
    if curation and curation.missile_skips and detail.type is not None:
        missile = engine.curation.skill_groups.groups["missile_weapons"]
        if WEAPON_CHAINS[detail.type] in missile:
            skips = curation.missile_skips.abilities

    wanted = _uses(state, base, detail, detail.ability) + 1
    missing = [
        _use_missing(base, detail, other, wanted, engine)
        for other in rules.uses_of
        if other not in skips and _uses(state, base, detail, other) < wanted
    ]
    if rules.needs_any and not any(_meets(n, state, engine) for n in rules.needs_any):
        missing.append(Missing(f"one of: {rules.text}"))

    return missing


def _adept_casting_missing(
    base: str, detail: AdeptDetail, state: CharacterState, engine: CostEngine
) -> list[Missing]:
    """A Magic / Miracle Adept needs a casting of its chain ("To learn Entangle(R)
    extended to 40', you just need to know Entangle(R)", Skills): none held, its
    chain's first entry is missing. A chain its list doesn't have is a detail
    problem (`_chain_problems`), not this."""
    if (
        base not in (SkillName.MAGIC_ADEPT, SkillName.MIRACLE_ADEPT)
        or detail.casting_list is None
        or detail.chain is None
    ):
        return []

    try:
        listed = engine.casting_list(detail.casting_list, state.context())
    except KeyError:
        return []

    wanted = chain_name(detail.chain)
    chain = [e for e in listed.entries if chain_name(e.name) == wanted]
    held = any(
        isinstance(o.purchase, CastingPurchase)
        and o.purchase.casting_list == listed.name
        and chain_name(o.purchase.entry) == wanted
        for o in state.held()
    )
    if held or not chain:
        return []

    first = CastingPurchase(casting_list=listed.name, entry=chain[0].name)
    return [Missing(chain[0].name, first)]


def _use_missing(
    base: str, detail: AdeptDetail, ability: str, wanted: int, engine: CostEngine
) -> Missing:
    """A missing use of another Adept ability for the same subject, with the purchase
    of one more use (at the ability's level)."""
    level = next(
        (
            a.level
            for a in engine.dataset.adept_abilities
            if a.adept == base and a.name == ability
        ),
        None,
    )
    name = f"{wanted} use(s) of {ability}"
    if level is None:
        return Missing(name)

    use = SkillPurchase(
        skill=base, level=level, detail=detail.model_copy(update={"ability": ability})
    )
    return Missing(name, use)


def _extra_adept(
    base: str, detail: AdeptDetail, state: CharacterState, engine: CostEngine
) -> ExtraAdept | None:
    """A Hero Ability's extra Adept ability matching this purchase: the same Adept
    skill and ability, for the Hero Ability's chain."""
    for extra, parameters in extra_adepts(state, engine):
        chain = parameters.get("chain")
        if (
            extra.adept == base
            and extra.ability == detail.ability
            and detail.casting_list == parameters.get("casting_list")
            and chain is not None
            and detail.chain is not None
            and chain_name(detail.chain) == chain_name(chain)
        ):
            return extra

    return None


def _meets(need: Need, state: CharacterState, engine: CostEngine) -> bool:
    """Whether the character owns a skill meeting a curated need."""
    if isinstance(need, SkillNeed):
        return state.owns(SkillPurchase(skill=need.skill, level=need.level))

    chains = engine.curation.skill_groups.groups.get(need.group, [])
    return any(
        state.owns(SkillPurchase(skill=chain_step(chain, need.step)))
        for chain in chains
    )
