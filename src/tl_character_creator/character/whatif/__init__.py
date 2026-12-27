"""The what-if values: what the character's weapons and armour give with the
character's own castings on (at full strength and down-cast) and abilities in use (M5b).

- `castings`: the character's castings, down-casting, stacking groups and guild
  casting modifiers, shared by both; and the castings the inventory's items hold
  (Permanent ones are also on the plain sheet: `plain_weapon_damage`,
  `plain_armour`, `plain_shield`).
- `weapons`: each weapon's damage (and claws from Claw Hand), with abilities' rows
  (Rage, Gladiator Points, Favoured / Chosen as Mystic).
- `armour`: the protection at each location, penalties and damage reduction.
- `shields`: each shield's Breakage Value.
"""

from .armour import ArmourCase, armour_what_if, plain_armour
from .castings import BestFor
from .shields import ShieldCase, ShieldWhatIf, plain_shield, shield_what_if
from .weapons import WeaponCase, WeaponWhatIf, plain_weapon_damage, weapon_what_if

__all__ = [
    "ArmourCase",
    "BestFor",
    "ShieldCase",
    "ShieldWhatIf",
    "WeaponCase",
    "WeaponWhatIf",
    "armour_what_if",
    "plain_armour",
    "plain_shield",
    "plain_weapon_damage",
    "shield_what_if",
    "weapon_what_if",
]
