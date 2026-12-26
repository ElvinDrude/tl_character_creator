"""Casting effects as data: curated from the descriptions, each quoting its words, and
every casting that may change weapon damage reviewed (M5b slice 1b, R169-R173)."""

import pytest

from tl_character_creator.rules import Curation, DataSet, load_curation, load_dataset
from tl_character_creator.rules.casting_effects import (
    CastDamageReduction,
    CastingEffects,
    NormalArmour,
    NormalDamage,
    PieceProtection,
    PowerArmour,
    PowerDamage,
    StrengthLevels,
    armour_candidates,
    shield_candidates,
    weapon_candidates,
)
from tl_character_creator.rules.equipment import DamageType


@pytest.fixture(scope="module")
def data() -> DataSet:
    return load_dataset()


@pytest.fixture(scope="module")
def curation() -> Curation:
    return load_curation()


def entry(curation: Curation, casting: str) -> CastingEffects:
    """The curated entry for a description title."""
    return next(e for e in curation.casting_effects if e.casting == casting)


def test_every_quote_is_still_on_its_page(data: DataSet, curation: Curation) -> None:
    """Each entry's casting is described on each of its lists, with the quoted words
    in its Effect text, so a reworded page is noticed."""
    for effects in curation.casting_effects:
        for list_name in effects.lists:
            description = (
                data.created_example(effects.casting)
                if effects.created
                else data.casting_list(list_name).description(effects.casting)
            )
            assert effects.text in (description.effect or ""), (
                f"{effects.casting} ({list_name}): {effects.text!r}"
            )


def test_every_candidate_is_reviewed(data: DataSet, curation: Curation) -> None:
    """Every casting that may change a weapon's damage has an entry (with no effects
    if it doesn't), so a new or reworded casting isn't missed."""
    curated = {(lst, e.casting) for e in curation.casting_effects for lst in e.lists}
    missing = [c for c in weapon_candidates(data) if c not in curated]
    assert missing == []


def test_every_armour_candidate_is_reviewed(data: DataSet, curation: Curation) -> None:
    """Every casting that may change protection has an entry (with no effects if it
    doesn't)."""
    curated = {(lst, e.casting) for e in curation.casting_effects for lst in e.lists}
    missing = [c for c in armour_candidates(data) if c not in curated]
    assert missing == []


def test_every_shield_candidate_is_reviewed(data: DataSet, curation: Curation) -> None:
    """Every casting that mentions a Breakage Value has an entry."""
    curated = {(lst, e.casting) for e in curation.casting_effects for lst in e.lists}
    missing = [c for c in shield_candidates(data) if c not in curated]
    assert missing == []


def test_mystic_armour(curation: Curation) -> None:
    """Mystic Armour: "<n> points of Normal armour and <n> Power armour"."""
    normal, power = entry(curation, "Mystic Armour <n>").effects
    assert isinstance(normal, NormalArmour) and isinstance(power, PowerArmour)
    assert (normal.amount(3), power.amount(3)) == (3, 3)


def test_bless_on_a_person_is_a_note(curation: Curation) -> None:
    """Bless on a person: "2x<n> Normal Armour ... effective against all Undead
    attacks", with its targets (R193)."""
    armour = [
        e for e in entry(curation, "Bless <n>").effects if isinstance(e, NormalArmour)
    ]
    assert [(a.amount(2), a.against) for a in armour] == [(4, "Undead attacks")]


def test_strengthen_on_a_suit_is_halved(curation: Curation) -> None:
    """Strengthen on a whole suit: "The increase in Normal Protection is only <n/2>"
    (R195)."""
    [piece] = [
        e
        for e in entry(curation, "Strengthen <n>").effects
        if isinstance(e, PieceProtection)
    ]
    assert (piece.amount(4), piece.suit_divisor) == (4, 2)


def test_a_form_s_selections_all_on_damage_reduction(curation: Curation) -> None:
    """Fire Form 3: "DR2 [Normal, Fire]. Additional selections increase the DR by 2
    each time", every selection on it (R192): DR 6."""
    [dr] = entry(curation, "Fire Form <n>").effects
    assert isinstance(dr, CastDamageReduction)
    assert (dr.amount(3), dr.types) == (6, ["Normal", "Fire"])


def test_metal_immunity_is_a_fixed_ten(curation: Curation) -> None:
    """Metal Immunity "provides DR10 [Metal]", whatever its level."""
    [dr] = entry(curation, "Metal Immunity (S)/(T)").effects
    assert isinstance(dr, CastDamageReduction)
    assert (dr.amount(1), dr.types) == (10, ["Metal"])


def test_blade_sharp(curation: Curation) -> None:
    """Blade Sharp: +n Normal damage up to the base on bladed weapons, raising the
    Strength limit (R162)."""
    [sharp] = entry(curation, "Blade Sharp <n>").effects
    assert isinstance(sharp, NormalDamage)
    assert (sharp.damage_type, sharp.raises_strength_limit) == (DamageType.SHARP, True)
    assert sharp.amount(3) == 3


def test_ice_blade(curation: Curation) -> None:
    """Ice Blade: "adds <n> cold Power damage", called "Ice <n>", against anyone."""
    [ice] = entry(curation, "Ice Blade <n>").effects
    assert isinstance(ice, PowerDamage)
    assert (ice.call, ice.against, ice.amount(2)) == ("Ice", None, 2)


def test_bless_notes_its_targets(curation: Curation) -> None:
    """Bless on a weapon: Holy <n>, "only effective against Undead and extra planar
    creatures of ...", shown with a note of its targets (R170)."""
    [holy] = [
        e for e in entry(curation, "Bless <n>").effects if isinstance(e, PowerDamage)
    ]
    assert holy.call == "Holy"
    assert holy.against is not None and holy.against.startswith("Undead")


def test_shillelagh_is_one_option_or_the_other(curation: Curation) -> None:
    """Shillelagh: Normal or Power damage, chosen when cast, both at most the base
    (R173), on non-metal weapons."""
    shillelagh = entry(curation, "Shillelagh <n>")
    normal, power = (option.effects[0] for option in shillelagh.options)
    assert isinstance(normal, NormalDamage) and normal.non_metal
    assert isinstance(power, PowerDamage) and power.limited_to_base


def test_the_strength_casting_on_every_list(curation: Curation) -> None:
    """The Strength casting is on the Earth, Spellsword, Order and Animal lists."""
    strength = entry(curation, "<Strength> Strength")
    assert strength.lists == ["Earth", "Spellsword", "Order", "Animal"]
    assert isinstance(strength.effects[0], StrengthLevels)
