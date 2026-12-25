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

from pydantic import BaseModel, ConfigDict


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class SkillPrerequisite(_Model):
    """A race-table skill that needs another one first."""

    skill: str
    needs: str


class PathRestriction(_Model):
    """A skill that followers of these Paths can't take, and whose holders can't
    follow them."""

    skill: str
    paths: list[str]


class AdeptAbility(_Model):
    """One ability an Adept skill can be bought as."""

    adept: str
    """The race-table row, without "(per level)": "Weapon Adept"."""
    name: str
    level: int
    prerequisites: str | None = None
    """The page's prerequisite text, as written (None: the page gives none)."""
