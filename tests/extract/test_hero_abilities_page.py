"""The Example Hero Abilities page (742): each one's name, cost, and what it does
(shown on the Spend Kingdom Favour card)."""

from tl_character_creator.extract.hero_abilities_page import extract_hero_abilities
from tl_character_creator.extract.pages import RULES_DIR, SnapshotPages


def test_each_example_says_what_it_does() -> None:
    """The effect text leaves out the "Cost:" line and the "Effect:" label, keeps
    paragraphs apart by a blank line, and lines within one (e.g. a Fetch's stats)."""
    found = {e.name: e for e in extract_hero_abilities(SnapshotPages(RULES_DIR))}
    assert len(found) == 18
    assert all(e.effect for e in found.values())
    medic = found["Battlefield Medic"]
    assert medic.cost == "1 KF"
    assert medic.effect.startswith("Once per hour the character can use a medical")
    fighter = found["Flexible Fighter"].effect
    assert fighter.startswith("For 1 KF: The character can buy 2 Handed sword")
    assert "\n\nFor 2 KF: All of the above" in fighter
    blessed = next(e for name, e in found.items() if "Blessed by the" in name)
    assert "Life: 12\nMana/Standing: 3\nWill: 0" in blessed.effect
    assert not any("Cost:" in e.effect for e in found.values())
