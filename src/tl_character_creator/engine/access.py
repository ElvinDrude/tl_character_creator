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
- Guild-only casting lists for non-members, and lists not for PCs: warning.

Prerequisites (chains, explicit prerequisites, Recognise Tracks for traps) need the
character's purchases, so the character model (M4) checks them.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from ..rules.castings import TRAP_RANK_TO_LEARN, Availability, CastingList
from ..rules.effects import (
    CastingListAccess,
    ForbidSkills,
    Restricted,
    TrainingAccess,
    TrainingFromGuild,
)
from ..rules.models import Race, RestrictionKind
from ..rules.names import MASTERY_STEPS, skill_base_name
from ..rules.skill_names import SkillChain, SkillName
from .base import ActiveEffect, RulesView, Section, Target, value_covers
from .context import GuildMembership, PricingContext, Purchase


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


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


class Finding(_Model):
    """One reason a purchase is blocked, needs approval, or deserves a note."""

    check: Check
    severity: Severity
    message: str
    source: str | None = None
    """The site text behind it (a guild bonus, requirement or restriction), if any."""


class AccessResult(_Model):
    """Everything the access checks found for one purchase."""

    findings: list[Finding] = Field(default_factory=list[Finding])

    @property
    def allowed(self) -> bool:
        """No hard blocks (warnings may still need approval)."""
        return all(f.severity is not Severity.BLOCK for f in self.findings)

    def of(self, check: Check) -> list[Finding]:
        """The findings from one check."""
        return [f for f in self.findings if f.check is check]


LORE_CHAINS = (SkillChain.CREATURE_LORE, SkillChain.FORAGER_LORE)
"""Chains whose Mastery / Advanced / Legendary Mastery need Rank 20 / 40 / 70, like
trap levels 3 / 4 / 5 (Scouting Lore (New)), with that Rank's CP already spent (user
ruling)."""

_RITUAL_SKILLS = (SkillName.MAGIC_RITUAL, SkillName.RELIGIOUS_CEREMONY)
"""Skills that use the ritual column of Rank to learn (user ruling: "rituals /
ceremonies" on the Castings page; not Enchant Item or Consecrate Item)."""

_HIGH_LEVEL = 5
"""Castings and rituals from this level need CP already spent (and a Ref request)."""


class AccessChecker(RulesView):
    """Checks whether purchases are allowed."""

    def check(self, purchase: Purchase, context: PricingContext) -> AccessResult:
        """Blocks, warnings and notes for buying this now. A Multicast / Combined
        Prayer / Multitrap is checked on its own row; check its parts separately."""
        race = self.race(context)
        target = self.target(purchase, context)
        section = self.section(context)
        effects = self.effects(
            context, ("bonuses", "advanced_training", "requirements", "restrictions")
        )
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
        base = skill_base_name(target.row.skill)
        level = target.level
        if base == SkillName.CREATE_TRAP:
            required = TRAP_RANK_TO_LEARN.get(level)
            if required is None:
                return []

            return self._spent_check(target, required, context)

        lore = next((c for c in LORE_CHAINS if base.startswith(f"{c} ")), None)
        if lore is not None:
            step = MASTERY_STEPS.index(base.removeprefix(f"{lore} "))
            required = TRAP_RANK_TO_LEARN.get(step)
            return (
                [] if required is None else self._spent_check(target, required, context)
            )

        if target.casting is None and base not in _RITUAL_SKILLS:
            return []

        table = {r.level: r for r in self._dataset.casting_rank_to_learn}
        if level not in table:
            return [self._rank_block(target, f"a level {level} that doesn't exist")]

        row = table[level]
        required = row.instant_cast if target.casting is not None else row.ritual
        if required is None:
            return [
                self._rank_block(target, "a ritual (no instant cast at this level)")
            ]

        if level < _HIGH_LEVEL:
            if context.rank >= required:
                return []

            return [self._rank_block(target, f"Rank {required}")]

        return self._spent_check(target, required, context)

    def _spent_check(
        self, target: Target, required: int, context: PricingContext
    ) -> list[Finding]:
        """A block unless the CP already spent reach the required Rank x 10."""
        if context.cp_spent >= required * 10:
            return []

        return [
            self._rank_block(
                target,
                f"Rank {required}, with {required * 10} CP already spent "
                f"({context.cp_spent} spent so far)",
            )
        ]

    @staticmethod
    def _rank_block(target: Target, needs: str) -> Finding:
        """A Rank to learn block."""
        return Finding(
            check=Check.RANK_TO_LEARN,
            severity=Severity.BLOCK,
            message=f"{target.name} needs {needs}",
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
            or skill_base_name(target.row.skill) in _RITUAL_SKILLS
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

        if RestrictionKind.REQUEST in kinds:
            findings.append(
                Finding(
                    check=Check.REQUEST,
                    severity=Severity.WARNING,
                    message=f"{target.name} must be requested from the Character Ref",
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
                        GuildMembership(guild=active.effect.guild),
                        context,
                        ("advanced_training",),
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
        member = (
            section is not None
            and section.curation.guild == casting_list.guild
            and casting_list.guild_subtype in (None, section.membership.subtype)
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
    Order"; when the target's list was matched against the effect's lists, it's
    already checked.
    """
    effect = active.effect
    if effect.condition is None:
        return False

    castings = getattr(effect, "castings", None)
    list_checked = castings is not None and (
        target.casting is not None
        or (target.order_list is not None and bool(castings.lists))
    )
    return not list_checked
