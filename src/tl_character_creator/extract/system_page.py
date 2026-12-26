"""Read The System page's equipment tables: the Normal Damage table (each weapon kind's
base damage, material and damage type) and the weapon, shield and armour quality
bonuses."""

from __future__ import annotations

import re

from bs4 import BeautifulSoup, Tag

from tl_character_creator.rules.equipment import (
    ArmourGroup,
    ArmourKind,
    CoverageDR,
    DamageMode,
    DamageType,
    Material,
    Quality,
    QualityBonuses,
    StrengthClass,
    WeaponCategory,
    WeaponKind,
)
from tl_character_creator.rules.weapons import ARMOUR_SKILLS, WeaponType

from .pages import (
    SnapshotPages,
    cells,
    own_text,
    table_after,
)

SYSTEM_PAGE = "The System"

SECTIONS = {
    "Melee Weapon": WeaponCategory.MELEE,
    "Missile Weapon": WeaponCategory.MISSILE,
    "Thrown Weapon": WeaponCategory.THROWN,
}
"""The Normal Damage table's section rows."""

QUALITIES = {
    "Superior": Quality.SUPERIOR,
    "Master": Quality.MASTERWORK,
    "Masterwork": Quality.MASTERWORK,
    "Legendary": Quality.LEGENDARY,
}

SPECIAL_TYPES = {
    "Fist": [WeaponType.FIST],
    "Claws": [WeaponType.CLAW],
    "1H Dagger": [WeaponType.DAGGER],
    # "staves are considered a subcategory of polearm, and as such may be wielded
    # using either Polearm or Staff skills"
    "2H Staff": [WeaponType.STAFF, WeaponType.TWO_HANDED_POLEARM],
    "2H Spear": [WeaponType.TWO_HANDED_POLEARM],
    "Longbow": [WeaponType.LONGBOW],
    "1H Crossbow": [WeaponType.ONE_HANDED_CROSSBOW],
    "2H Crossbow": [WeaponType.TWO_HANDED_CROSSBOW],
}
"""Weapon kinds whose skill isn't read from their size and damage type."""

_DAMAGE = re.compile(r"^(\d+)\+?$")


def _material(name: str, text: str) -> Material:
    """A weapon kind's material from the table's Material column: blank for fists and
    claws, one material ("Metal"), or one per part ("Head: Metal, Haft: Wood"), where
    any metal part makes it metal (R226)."""
    if not text:
        return Material.BODY

    parts = {Material(part.split(":")[-1].strip()) for part in text.split(",")}
    if Material.METAL in parts:
        return Material.METAL

    if len(parts) != 1:
        raise ValueError(f"{SYSTEM_PAGE}: {name}: unexpected materials {text!r}")

    return parts.pop()


def extract_weapons(pages: SnapshotPages) -> list[WeaponKind]:
    """The Normal Damage table's weapon kinds."""
    table = _table_after(pages.soup(SYSTEM_PAGE), "normal")
    found: list[WeaponKind] = []
    category: WeaponCategory | None = None
    for row in table.find_all("tr")[1:]:
        values = [own_text(c) for c in cells(row)]
        if values[0] in SECTIONS:
            category = SECTIONS[values[0]]
            continue

        if category is None or len(values) < 4:
            raise ValueError(f"{SYSTEM_PAGE}: unexpected weapon row {values}")

        name, damage, material, damage_type = values[:4]
        characteristics = values[4] if len(values) > 4 and values[4] else None
        found.append(
            WeaponKind(
                name=name,
                category=category,
                modes=_modes(name, damage, damage_type),
                material=_material(name, material),
                weapon_types=_weapon_types(name, category, damage_type),
                strength_class=_strength_class(name),
                soft="is Soft" in (characteristics or ""),
                characteristics=characteristics,
            )
        )

    return found


_COVERAGE = re.compile(
    r"If (\d)/6 of your body locations are covered by (?P<material>.+?)(?: armour)? "
    r"then you gain the benefit of (?:\d+ points? of )?DR (\d+) \[(\w+)\]"
)


def extract_armours(pages: SnapshotPages) -> list[ArmourKind]:
    """The armour table's armour kinds. A Type cell spans its group's rows, and a
    Characteristics cell may span rows (Troll Skin's covers Reinforced Troll Skin); a
    row of alternatives ("Magnetic Beast Alloy Chain/Scale/Banded/Plate", "4/5/5/6") is
    one kind each."""
    table = _table_after(pages.soup(SYSTEM_PAGE), "armour")
    found: list[ArmourKind] = []
    groups = {g.value: g for g in ArmourGroup}
    group: ArmourGroup | None = None
    shared: str | None = None
    shared_rows = 0
    for row in table.find_all("tr")[1:]:
        row_cells = cells(row)
        if own_text(row_cells[0]) in groups:
            group = groups[own_text(row_cells[0])]
            row_cells = row_cells[1:]

        if group is None or len(row_cells) < 3:
            raise ValueError(f"{SYSTEM_PAGE}: unexpected armour row {row_cells}")

        name, normal, skill = (own_text(c) for c in row_cells[:3])
        if len(row_cells) > 3:
            shared = own_text(row_cells[3]) or None
            shared_rows = int(str(row_cells[3].get("rowspan") or 1))
        elif shared_rows <= 0:
            shared = None

        shared_rows -= 1
        skills = skill.split("/")
        normals = normal.split("/")
        prefix = name.removesuffix(skill) if len(skills) > 1 else ""
        names = [prefix + s for s in skills] if prefix else [name]
        if not len(names) == len(normals) == len(skills):
            raise ValueError(f"{SYSTEM_PAGE}: armour row {name!r} doesn't line up")

        for kind_name, kind_normal, kind_skill in zip(
            names, normals, skills, strict=True
        ):
            found.append(
                ArmourKind(
                    name=kind_name,
                    group=group,
                    normal=int(kind_normal),
                    skill=ARMOUR_SKILLS.get(kind_skill, kind_skill),
                    coverage_dr=_coverage_dr(shared),
                    characteristics=shared,
                )
            )

    return found


def _coverage_dr(characteristics: str | None) -> CoverageDR | None:
    """The damage reduction an armour's material gives for covering enough locations,
    from its Characteristics."""
    match = _COVERAGE.search(characteristics or "")
    if match is None:
        return None

    return CoverageDR(
        material=match["material"],
        locations=int(match[1]),
        amount=int(match[3]),
        against=match[4],
    )


_SHIELD_BREAKAGE = re.compile(
    r"If an attack does more than (\d+) points of Normal damage, it will break any "
    r"shield"
)


def extract_shield_breakage(pages: SnapshotPages) -> int:
    """A shield's base Breakage Value: "If an attack does more than 12 points of Normal
    damage, it will break any shield that it strikes"."""
    words = " ".join(pages.soup(SYSTEM_PAGE).get_text().split())
    match = _SHIELD_BREAKAGE.search(words)
    if match is None:
        raise ValueError(f"{SYSTEM_PAGE}: no shield breakage")

    return int(match[1])


def extract_quality(pages: SnapshotPages) -> QualityBonuses:
    """The weapon, armour and shield quality tables."""
    soup = pages.soup(SYSTEM_PAGE)
    return QualityBonuses(
        weapon=_quality(_table_after(soup, "weaponquality")),
        armour=_quality(_table_after(soup, "armourquality")),
        shield=_quality(_table_after(soup, "shieldquality")),
    )


def _table_after(soup: BeautifulSoup, heading_id: str) -> Tag:
    """The first table after a heading."""
    table = table_after(soup, heading_id)
    if table is None:
        raise ValueError(f"{SYSTEM_PAGE}: no table after #{heading_id}")

    return table


def _quality(table: Tag) -> dict[Quality, int]:
    """A quality table: quality -> bonus (Standard: 0)."""
    bonuses = {Quality.STANDARD: 0}
    for row in table.find_all("tr")[1:]:
        name, bonus = (own_text(c) for c in cells(row))
        bonuses[QUALITIES[name]] = int(bonus.removeprefix("+"))

    return bonuses


def _strength_class(name: str) -> StrengthClass:
    """A weapon kind's row of the Strength table: Fist, Claws, 2H weapons (a Longbow
    too), else 1H (thrown weapons as 1H, missile weapons by their size: R167)."""
    special = {"Fist": StrengthClass.FIST, "Claws": StrengthClass.CLAWS}
    if name in special:
        return special[name]

    if name.startswith("2H") or name == "Longbow":
        return StrengthClass.TWO_HANDED

    return StrengthClass.ONE_HANDED


def _modes(name: str, damage: str, damage_type: str) -> list[DamageMode]:
    """A weapon's damage and type, or each of them ("7/6", "Sharp/Blunt")."""
    amounts = damage.split("/")
    kinds = damage_type.split("/")
    if len(amounts) != len(kinds):
        raise ValueError(f"{SYSTEM_PAGE}: {name}: damage {damage!r} vs {damage_type!r}")

    modes: list[DamageMode] = []
    for amount, kind in zip(amounts, kinds, strict=True):
        match = _DAMAGE.match(amount.strip())
        if match is None:
            raise ValueError(f"{SYSTEM_PAGE}: {name}: damage {amount!r}")

        modes.append(DamageMode(damage=int(match[1]), damage_type=DamageType(kind)))

    return modes


def _weapon_types(
    name: str, category: WeaponCategory, damage_type: str
) -> list[WeaponType]:
    """The weapon types whose skills a weapon kind uses."""
    if name in SPECIAL_TYPES:
        return SPECIAL_TYPES[name]

    sharp = DamageType(damage_type) is DamageType.SHARP
    if category is WeaponCategory.THROWN:
        return [WeaponType.THROWING_SHARP if sharp else WeaponType.THROWING_BLUNT]

    if category is WeaponCategory.MELEE and name.startswith("1H "):
        return [WeaponType.ONE_HANDED_SHARP if sharp else WeaponType.ONE_HANDED_BLUNT]

    if category is WeaponCategory.MELEE and name.startswith("2H "):
        return [WeaponType.TWO_HANDED_SHARP if sharp else WeaponType.TWO_HANDED_BLUNT]

    raise ValueError(f"{SYSTEM_PAGE}: no weapon type for {name!r}")
