"""Access checks: may the character buy this, and what needs approval?

Findings are hard **blocks** (not allowed), **warnings** (allowed once approved, and the
approval is saved on the character) or **notes** (shown only). User rulings:

- **Rank to learn** (block, Castings page): spells / miracles at their level (instant
  cast column), Magic Ritual / Religious Ceremony at their level (ritual column),
  traps at levels 3 / 4 / 5 and Creature / Forager Lore Mastery and above (Rank 20 /
  40 / 70, Scouting Lore). Castings and rituals of levels 0-4 compare the character's
  Rank; level 5+ castings and rituals, and every trap or Lore step with a Rank, need
  that Rank's CP *already spent* before the purchase (user rulings: traps and Lore
  follow the castings' rule).
- **[RESTRICTED]** needs the guild's Advanced Training, guild or not (warning: not
  taught). An OutKingdom class's `restricted` effects work the same way.
- **[REQUEST]** always needs the Character Ref's approval (warning). For castings,
  rituals and ceremonies, a guild member also needs the guild's Advanced Training,
  and a character with no guild doesn't (Castings page). Other [REQUEST] rows
  (Legendary Mastery, Create Trap 4+) always need training too.
- Advanced Training with a condition the engine can't check ("melee weapons only")
  counts as taught, with a note.
- Skills the guild forbids (`forbid_skills`): warning.
- Skills the guild has its members request (`request_skills`, e.g. a Tower Mage's
  other schools, R256): warning, as [REQUEST] but with no Advanced Training needed.
- Guild-only casting lists for non-members, and lists not for PCs: warning.

Prerequisites (chains, explicit prerequisites, Recognise Tracks for traps) need the
character's purchases, so the character model (M4) checks them.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import Field

from ..rules.castings import (
    Availability,
    CastingList,
    rank_to_learn,
)
from ..rules.characters import CP_PER_RANK
from ..rules.curation import GuildPart
from ..rules.effects import (
    CastingListAccess,
    ForbidSkills,
    RequestSkills,
    Restricted,
    TrainingAccess,
    TrainingFromGuild,
)
from ..rules.frozen import FrozenModel
from ..rules.models import Race, RestrictionKind
from ..rules.names import skill_base_name
from ..rules.skill_names import RITUAL_SKILLS
from .base import ActiveEffect, RulesView, Section, Target, value_covers
from .context import PricingContext, Purchase


class Severity(StrEnum):
    """How serious a finding is."""

    BLOCK = "block"
    """Not allowed."""
    WARNING = "warning"
    """Allowed once approved (the approval is saved on the character)."""
    NOTE = "note"
    """Shown only."""


class Check(StrEnum):
    """Which rule a finding comes from."""

    RANK_TO_LEARN = "rank_to_learn"
    NOT_TAUGHT = "not_taught"
    REQUEST = "request"
    TAUGHT_IF = "taught_if"
    FORBIDDEN = "forbidden"
    CLOSED_LIST = "closed_list"


class Finding(FrozenModel):
    """One reason a purchase is blocked, needs approval, or deserves a note."""

    check: Check
    severity: Severity
    message: str
    source: str | None = None
    """The site text behind it (a guild bonus, requirement or restriction), if any."""
    rank: int | None = None
    """A Rank to learn block's Rank needed (None for one that no Rank opens: an
    instant cast at a level there isn't)."""


class AccessResult(FrozenModel):
    """Everything the access checks found for one purchase."""

    findings: list[Finding] = Field(default_factory=list[Finding])

    @property
    def allowed(self) -> bool:
        """No hard blocks (warnings may still need approval)."""
        return all(f.severity is not Severity.BLOCK for f in self.findings)

    def of(self, check: Check) -> list[Finding]:
        """The findings from one check."""
        return [f for f in self.findings if f.check is check]


class AccessChecker(RulesView):
    """Checks whether purchases are allowed."""

    def check(self, purchase: Purchase, context: PricingContext) -> AccessResult:
        """Blocks, warnings and notes for buying this now. A Multicast / Combined
        Prayer / Multitrap is checked on its own row; check its parts separately."""
        race = self.race(context)
        target = self.target(purchase, context)
        section = self.section(context)
        effects = self.effects(context, tuple(GuildPart))
        findings: list[Finding] = []
        findings += self._rank_to_learn(target, context)
        findings += self._training_and_request(target, race, context, section, effects)
        findings += [
            Finding(
                check=Check.FORBIDDEN,
                severity=Severity.WARNING,
                message=f"{section.curation.guild if section else 'The guild'} forbids "
                f"{target.name}",
                source=e.source,
            )
            for e in effects
            if isinstance(e.effect, ForbidSkills)
            and self.covers(e.effect, target, race, context)
        ]
        findings += self._closed_list(target, section, effects)
        return AccessResult(findings=findings)

    # Rank to learn ---------------------------------------------------------------

    def _rank_to_learn(self, target: Target, context: PricingContext) -> list[Finding]:
        """A block if the character's Rank (or CP spent) is too low."""
        skill = None if target.casting else skill_base_name(target.row.skill)
        needed = rank_to_learn(skill, target.level, self._dataset.casting_rank_to_learn)
        if needed is None:
            return []

        if needed.rank is None:
            what = "an instant cast" if skill is None else "a ritual"
            needs = f"{what} at level {target.level}, which there isn't"
            return [self._rank_block(target, needs, None)]

        if needed.spent:
            return self._spent_check(target, needed.rank, context)

        if context.rank >= needed.rank:
            return []

        return [self._rank_block(target, f"Rank {needed.rank}", needed.rank)]

    def _spent_check(
        self, target: Target, required: int, context: PricingContext
    ) -> list[Finding]:
        """A block unless the CP already spent reach the required Rank's CP."""
        cp = required * CP_PER_RANK
        if context.cp_spent >= cp:
            return []

        return [
            self._rank_block(
                target,
                f"Rank {required}, with {cp} CP already spent "
                f"({context.cp_spent} spent so far)",
                required,
            )
        ]

    @staticmethod
    def _rank_block(target: Target, needs: str, rank: int | None) -> Finding:
        """A Rank to learn block (`rank`: the Rank needed, if one opens it)."""
        return Finding(
            check=Check.RANK_TO_LEARN,
            severity=Severity.BLOCK,
            message=f"{target.name} needs {needs}",
            rank=rank,
        )

    # Training and requests ---------------------------------------------------------

    def _training_and_request(
        self,
        target: Target,
        race: Race,
        context: PricingContext,
        section: Section | None,
        effects: list[ActiveEffect],
    ) -> list[Finding]:
        """Not taught / request warnings and taught-if notes."""
        kinds = self._marker_kinds(target)
        restricted_by = [
            e
            for e in effects
            if isinstance(e.effect, Restricted)
            and self.covers(e.effect, target, race, context)
            and (e.effect.above is None or target.level > e.effect.above)
        ]
        casting_like = (
            target.casting is not None
            or skill_base_name(target.row.skill) in RITUAL_SKILLS
        )
        needs_training = (
            RestrictionKind.RESTRICTED in kinds
            or bool(restricted_by)
            or (
                RestrictionKind.REQUEST in kinds
                and (not casting_like or section is not None)
            )
        )
        findings: list[Finding] = []
        if needs_training and any(value_covers(v, target) for v in context.tuition):
            findings.append(
                Finding(
                    check=Check.TAUGHT_IF,
                    severity=Severity.NOTE,
                    message=f"{target.name} is taught by Kingdom Favour's Special "
                    "Tuition",
                )
            )
            needs_training = False

        if needs_training:
            teaching = self._teaching(target, race, context, effects)
            source = restricted_by[0].source if restricted_by else None
            if not teaching:
                who = (
                    f"{section.curation.guild} doesn't teach it"
                    if section is not None
                    else "the character has no guild"
                )
                findings.append(
                    Finding(
                        check=Check.NOT_TAUGHT,
                        severity=Severity.WARNING,
                        message=f"{target.name} needs Advanced Training; {who}",
                        source=source,
                    )
                )
            elif all(_unchecked_condition(e, target) for e in teaching):
                conditions = "; ".join(
                    sorted({str(e.effect.condition) for e in teaching})
                )
                findings.append(
                    Finding(
                        check=Check.TAUGHT_IF,
                        severity=Severity.NOTE,
                        message=f"{target.name} is taught only for: {conditions}",
                        source=teaching[0].source,
                    )
                )

        requested_by = [
            e
            for e in effects
            if isinstance(e.effect, RequestSkills)
            and self.covers(e.effect, target, race, context)
        ]
        if RestrictionKind.REQUEST in kinds or requested_by:
            findings.append(
                Finding(
                    check=Check.REQUEST,
                    severity=Severity.WARNING,
                    message=f"{target.name} must be requested from the Character Ref",
                    source=requested_by[0].source if requested_by else None,
                )
            )

        return findings

    @staticmethod
    def _marker_kinds(target: Target) -> set[RestrictionKind]:
        """The site's [RESTRICTED] / [REQUEST] markers that apply at this level."""
        restrictions = list(target.row.restrictions)
        if target.casting is not None:
            casting_list, name = target.casting
            restrictions += casting_list.entry(name).restrictions

        return {
            r.kind
            for r in restrictions
            if r.from_level is None or target.level >= r.from_level
        }

    def _teaching(
        self,
        target: Target,
        race: Race,
        context: PricingContext,
        effects: list[ActiveEffect],
    ) -> list[ActiveEffect]:
        """The Advanced Training effects in force that teach this target."""
        training = [e for e in effects if isinstance(e.effect, TrainingAccess)]
        for active in effects:
            if isinstance(active.effect, TrainingFromGuild):
                training += [
                    e
                    for e in self.guild_effects(
                        self.borrowed_membership(active.effect.guild, context),
                        context,
                        (GuildPart.ADVANCED_TRAINING,),
                    )
                    if isinstance(e.effect, TrainingAccess)
                ]

        teaching: list[ActiveEffect] = []
        for active in training:
            effect = active.effect
            assert isinstance(effect, TrainingAccess)
            if not self.covers(effect, target, race, context):
                continue

            if effect.up_to is not None and target.level > effect.up_to:
                continue

            teaching.append(active)

        return teaching

    # Closed lists ----------------------------------------------------------------

    def _closed_list(
        self, target: Target, section: Section | None, effects: list[ActiveEffect]
    ) -> list[Finding]:
        """A warning for guild-only lists outside the guild, and lists not for PCs."""
        casting_list: CastingList | None = None
        if target.casting is not None:
            casting_list = target.casting[0]
        elif target.order_list is not None:
            casting_list = self._dataset.casting_list(target.order_list)

        if casting_list is None:
            return []

        if casting_list.availability is Availability.NOT_FOR_PCS:
            return [
                Finding(
                    check=Check.CLOSED_LIST,
                    severity=Severity.WARNING,
                    message=f"{casting_list.name} is not for player characters",
                )
            ]

        if casting_list.availability is not Availability.GUILD_ONLY:
            return []

        granted = any(
            isinstance(e.effect, CastingListAccess)
            and e.effect.casting_list == casting_list.name
            for e in effects
        )
        member = section is not None and casting_list.taught_by(
            section.curation.guild, section.membership.subtype
        )
        if granted or member:
            return []

        who = casting_list.guild or "its guild"
        if casting_list.guild_subtype:
            who = f"{casting_list.guild_subtype} {who}"

        return [
            Finding(
                check=Check.CLOSED_LIST,
                severity=Severity.WARNING,
                message=f"{casting_list.name} is only taught to {who}",
            )
        ]


def _unchecked_condition(active: ActiveEffect, target: Target) -> bool:
    """Whether a training effect's condition is one the engine couldn't check.

    A condition naming the lists ("Path of Order") only describes the skills part of
    an item like "Miracles, Religious Ceremony and Consecrate Item in the Path of
    Order"; when the target's list was matched against the effect's lists (or the
    primary school, e.g. "(his primary school only)"), it's already checked.
    """
    effect = active.effect
    if effect.condition is None:
        return False

    castings = getattr(effect, "castings", None)
    list_checked = castings is not None and (
        target.casting is not None
        or (
            target.order_list is not None
            and bool(castings.lists or castings.own_primary_school)
        )
    )
    return not list_checked
