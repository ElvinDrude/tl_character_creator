"""Rules about skills stated on the Skills page, beyond the race cost tables.

- **Prerequisites between skills**, from the page's fixed sentence "The skill X must
  already have been taken" (Creature Lore Proficiency needs Recognise Creature
  Specialisation). Sentences about the previous step of the same chain "in the weapon
  type" (`<Melee Weapon> Proficiency`) are left out: the character model checks chain
  steps itself.
- **Adept abilities**: each Weapon / Armour / Magic / Miracle Adept ability with its
  level and prerequisite text, as the page lists them ("Through", "Level: 3",
  "Prerequisites: For each use of Through you buy, ... Piercing"). What the
  prerequisite text means is curated (`data/curated/adepts.yaml`).
- **Path restrictions**: "this skill cannot be taken by characters who follow the Path
  of Life, Justice or Freedom and a character cannot follow the Path of Life, Justice or
  Freedom once they have taken this skill" (Lethal Strike, Backstab and Sniping
  Specialisation).
"""

from __future__ import annotations

from .equipment import StrengthClass
from .frozen import FrozenModel
from .skill_names import MasteryStep


class SkillPrerequisite(FrozenModel):
    """A race-table skill that needs another one first."""

    skill: str
    needs: str


class StrengthDamage(FrozenModel):
    """A row of the Skills page's Strength table: the damage each level of Strength
    adds with a kind of weapon, and whether it's "limited to the base weapon damage"
    (1H and 2H weapons; not claws or fists)."""

    strength_class: StrengthClass
    per_level: int
    limited_to_base: bool


class WeaponSkillRules(FrozenModel):
    """The Skills page's damage numbers: each weapon skill step's extra damage (the same
    for melee, throwing and missile weapons), Strength's table, and Favoured / Chosen
    Weapon's change to the base."""

    step_damage: dict[MasteryStep, int]
    """Damage per step: Specialisation 2, ... Legendary Mastery 10 (Proficiency 0)."""
    strength: list[StrengthDamage]
    favoured_bonus: int
    """"The base damage for the specified weapon is increased by 1"."""
    chosen_bonus: int
    """Chosen Weapon: "The base damage for the specified weapon is increased by 3"."""
    chosen_elsewhere: int
    """Chosen Weapon: "all other weapons have their base damage reduced by 1" (-1)."""
    focus_call: str
    """What Favoured / Chosen Weapon's bonus can be converted to: "convert the bonus
    Normal damage from Favoured Weapon to Mystic damage" (R180)."""
    backstab: dict[MasteryStep, int]
    """Backstab's extra Normal damage per step (Proficiency 3 ... Legendary Mastery
    18) "if an opponent has their back turned to them, is Stunned, or is helpless"."""
    sniping: dict[MasteryStep, int]
    """Sniping's, the same for missile and thrown weapons."""

    def strength_for(self, strength_class: StrengthClass) -> StrengthDamage:
        """The Strength table's row for a kind of weapon."""
        return next(s for s in self.strength if s.strength_class is strength_class)


class ArmourSkillRules(FrozenModel):
    """The Skills page's armour numbers: each armour skill step's extra protection, its
    cap, and Combination / Enhanced Combination's bonus for two layers."""

    step_protection: dict[MasteryStep, int]
    """Protection per step: Specialisation 1, ... Legendary Mastery 5 (Proficiency
    0)."""
    cap_multiple: int
    """"The total protection provided from the armour and this skill cannot exceed
    double the base Normal protection" (2)."""
    combination: int
    """"With this skill the amount of protection is the sum of the two armour types
    plus one"."""
    combination_step: MasteryStep
    """"The character needs to have learnt Expertise in both types of armour"."""
    enhanced_combination: int
    """Enhanced Combination: "the sum of the two armour types plus 2"."""
    enhanced_combination_step: MasteryStep
    """"The character needs to have learnt Mastery in both types of armour"."""
    manoeuvre_per_level: int
    """Manoeuvre in Armour: "Every level of this skill reduces a character's Dexterity
    Penalty by 1"."""
    transcend_per_level: int
    """Transcend Armour: "offsets the casting penalty for wearing metal armour whilst
    casting spells by 1 per level"."""


class ShieldSkillRules(FrozenModel):
    """The Skills page's shield numbers: each shield skill step's extra breakage, and
    the sizes by area."""

    step_breakage: dict[MasteryStep, int]
    """"Increases the amount of damage required to break the shield by 3"
    (Specialisation) ... 15 (Legendary Mastery); Proficiency 0."""
    small_below: int
    """"A small shield has a surface area less than 4 square feet" (4 or more is Large:
    R205)."""
    strength_above: int
    """Square feet above which a large shield needs Strength (6)."""
    strength_every: int
    """"Each additional 2 square feet, or part thereof, above 6 square feet requires the
    character to have a level of strength" (2)."""


class PathRestriction(FrozenModel):
    """A skill that followers of these Paths can't take, and whose holders can't
    follow them."""

    skill: str
    paths: list[str]


class AdeptAbility(FrozenModel):
    """One ability an Adept skill can be bought as."""

    adept: str
    """The race-table row, without "(per level)": "Weapon Adept"."""
    name: str
    level: int
    prerequisites: str | None = None
    """The page's prerequisite text, as written (None: the page gives none)."""
