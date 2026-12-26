"""The what-if values: what the character's weapons and armour give with the
character's own castings on (at full strength and down-cast) and abilities in use (M5b).

- `castings`: the character's castings, down-casting, stacking groups and guild
  casting modifiers, shared by both.
- `weapons`: each weapon's damage (and claws from Claw Hand), with abilities' rows
  (Rage, Gladiator Points, Favoured / Chosen as Mystic).
- `armour`: the protection at each location, penalties and damage reduction.
"""

from .armour import ArmourCase, armour_what_if
from .castings import BestFor
from .weapons import WeaponCase, WeaponWhatIf, weapon_what_if

__all__ = [
    "ArmourCase",
    "BestFor",
    "WeaponCase",
    "WeaponWhatIf",
    "armour_what_if",
    "weapon_what_if",
]
