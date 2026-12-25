"""Casting effects as data: curated from the descriptions, each quoting its words, and
every casting that may change weapon damage reviewed (M5b slice 1b, R169-R173)."""

import pytest

from tl_character_creator.rules import Curation, DataSet, load_curation, load_dataset
from tl_character_creator.rules.casting_effects import (
    CastingEffects,
    NormalDamage,
    PowerDamage,
    StrengthLevels,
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
            description = data.casting_list(list_name).description(effects.casting)
            assert effects.text in (description.effect or ""), (
                f"{effects.casting} ({list_name}): {effects.text!r}"
            )


def test_every_candidate_is_reviewed(data: DataSet, curation: Curation) -> None:
    """Every casting that may change a weapon's damage has an entry (with no effects
    if it doesn't), so a new or reworded casting isn't missed."""
    curated = {(lst, e.casting) for e in curation.casting_effects for lst in e.lists}
    missing = [c for c in weapon_candidates(data) if c not in curated]
    assert missing == []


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
    [holy] = entry(curation, "Bless <n>").effects
    assert isinstance(holy, PowerDamage)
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
