"""Things renamed or removed by rules changes since 2019-10-8: a renamed one replays
as its new name, a removed or rescaled one is refunded and flagged (R155-R158)."""

import pytest

from tl_character_creator.character import (
    Buy,
    Character,
    CharacterCheck,
    Created,
    Event,
    Replay,
    Replayer,
)
from tl_character_creator.engine import CastingPurchase, CostEngine, SkillPurchase
from tl_character_creator.engine.details import TrapDetail, WeaponDetail
from tl_character_creator.rules import (
    Curation,
    DataSet,
    load_curation,
    load_dataset,
)
from tl_character_creator.rules.changelog import ChangedItem, ChangeKind
from tl_character_creator.rules.weapons import WeaponType


@pytest.fixture(scope="module")
def data() -> DataSet:
    return load_dataset()


@pytest.fixture(scope="module")
def curation() -> Curation:
    return load_curation()


@pytest.fixture(scope="module")
def replayer(data: DataSet, curation: Curation) -> Replayer:
    return Replayer(data, CostEngine(data, curation))


def play(replayer: Replayer, *events: Event) -> Replay:
    """Replay a timeline."""
    return replayer.replay(Character(name="Test", events=list(events)))


def notes(replay: Replay, index: int) -> list[str]:
    """One event's rules-change notes."""
    return [
        f.message
        for f in replay.results[index].findings
        if f.check == CharacterCheck.RULES_CHANGE
    ]


def skill(name: str, **extra: object) -> Buy:
    """Buy a skill (extra: the purchase's other fields)."""
    return Buy(purchase=SkillPurchase(skill=name, **extra))  # pyright: ignore[reportArgumentType]


def test_the_map_fits_the_current_rules(data: DataSet, curation: Curation) -> None:
    """Old names are gone from the current rules; exact new names exist."""
    race = data.races[0]
    skills = {r.skill for r in race.skills}
    castings = {
        (c.name, e.name)
        for c in data.castings
        for line in c.lines
        for e in line.entries
    }
    traps = {e.name for line in data.traps.lines for e in line.entries}
    for change in curation.rules_changes:
        if change.item is ChangedItem.SKILL:
            names = skills
        elif change.item is ChangedItem.TRAP:
            names = traps
        else:
            names = {
                name
                for listed, name in castings
                if change.casting_list in (None, listed)
            }

        assert not any(change.matches(n) for n in names), change.old
        if change.change is ChangeKind.RENAMED and not change.prefix:
            assert change.renamed(change.old) in names, change.new


def test_a_renamed_skill_replays_as_its_new_name(replayer: Replayer) -> None:
    """2023: "Throatslit: Removed and replaced with Lethal Strike" (the user counts it
    a rename): owned and priced as Lethal Strike, with a note."""
    scout = Created(race="Human", classes=["Scout"], cp=400)
    old = play(replayer, scout, skill("Dagger Proficiency"), skill("Throatslit"))
    new = play(replayer, scout, skill("Dagger Proficiency"), skill("Lethal Strike"))
    [message] = notes(old, 2)
    assert message.startswith("Throatslit is now Lethal Strike")
    assert old.results[2].cost == new.results[2].cost
    assert old.state.owns(SkillPurchase(skill="Lethal Strike"))


def test_a_prefix_rename_keeps_the_step(replayer: Replayer) -> None:
    """2025: "Medium Shields ... are now small shields"."""
    warrior = Created(race="Human", classes=["Warrior"], cp=100)
    replay = play(replayer, warrior, skill("Medium Shield Proficiency"))
    assert replay.state.owns(SkillPurchase(skill="Small Shield Proficiency"))
    assert replay.blocked == []


def test_a_removed_skill_is_refunded(replayer: Replayer) -> None:
    """2026: "Removed Speed Cast": kept on the timeline, 0 CP, not owned."""
    mage = Created(race="Human", classes=["Mage"], cp=100)
    replay = play(replayer, mage, skill("Speed Cast"))
    [message] = notes(replay, 1)
    assert "was removed: refunded" in message
    assert replay.results[1].cost == 0
    assert not replay.state.owns(SkillPurchase(skill="Speed Cast"))
    assert replay.blocked == []


def test_renamed_and_removed_castings(replayer: Replayer) -> None:
    """2023: "Renamed Freedom 1,2,3,4 to Freedom, Double Freedom, ..."; 2024:
    "Discern Spiritual Strength removed from Life", though it's still a skill."""
    priest = Created(race="Human", classes=["Priest"], cp=400, path="Freedom")
    freedom = Buy(purchase=CastingPurchase(casting_list="Freedom", entry="Freedom 1"))
    replay = play(replayer, priest, freedom)
    assert replay.state.owns(CastingPurchase(casting_list="Freedom", entry="Freedom"))
    life = Created(race="Human", classes=["Priest"], cp=400, path="Life")
    discern = CastingPurchase(casting_list="Life", entry="Discern Spiritual Strength")
    removed = play(replayer, life, Buy(purchase=discern))
    assert removed.results[1].cost == 0
    assert "now a Medical skill" in notes(removed, 1)[0]


def test_a_rescaled_casting_is_flagged(replayer: Replayer) -> None:
    """2019-10-8: "Tree Merge changed to Tree Withdraw, lowered in level": refunded,
    with what replaced it."""
    druid = Created(race="Elf", classes=["Priest"], cp=400, path="Nature")
    merge = CastingPurchase(casting_list="Tree", entry="Tree Merge 2")
    [message] = notes(play(replayer, druid, Buy(purchase=merge)), 1)
    assert "was rescaled" in message and "Tree Withdraw (S) is level 1" in message


def test_a_renamed_trap(replayer: Replayer) -> None:
    """2025: "Mass Fear trap renamed Mass Scare trap"."""
    scout = Created(race="Human", classes=["Scout"], cp=400)
    trap = skill("Create Trap", level=1, detail=TrapDetail(trap="Mass Fear Trap 1"))
    replay = play(replayer, scout, trap)
    [message] = notes(replay, 1)
    assert "Mass Fear Trap 1 is now Mass Scare Trap 1" in message


def test_old_weapon_skills_move_to_their_weapon_type(replayer: Replayer) -> None:
    """2026: "Melee weapon skills have been consolidated to 1/2H Sharp, 1/2H Blunt,
    ...": 1H Axe and 1H Sword are both 1H Sharp now, so a second Proficiency is
    refunded (R159, R160)."""
    warrior = Created(race="Human", classes=["Warrior"], cp=200)
    replay = play(
        replayer,
        warrior,
        skill("1H Axe Proficiency"),
        skill("1H Sword Proficiency"),
        skill("1H Sword Specialisation"),
    )
    sharp = WeaponDetail(type=WeaponType.ONE_HANDED_SHARP)
    for step in ("Proficiency", "Specialisation"):
        owned = SkillPurchase(skill=f"1H Weapon {step}", detail=sharp)
        assert replay.state.owns(owned)

    assert "already owned as" in notes(replay, 2)[-1]
    assert replay.results[2].cost == 0
    assert replay.blocked == []


def test_hammer_axes_and_old_subdue_steps_are_refunded(replayer: Replayer) -> None:
    """A Hammer-Axe could be Sharp or Blunt, so it's flagged; the 2023 Subdue rework
    left one skill, so old Specialisation and above are refunded (R159, R161)."""
    warrior = Created(race="Human", classes=["Warrior"], cp=200)
    replay = play(
        replayer,
        warrior,
        skill("1H Hammer-Axe Proficiency"),
        skill("Subdue Specialisation"),
    )
    assert "choose 1H Sharp or 1H Blunt" in notes(replay, 1)[0]
    assert "Subdue is now one skill" in notes(replay, 2)[0]
    assert [r.cost for r in replay.results[1:]] == [0, 0]


def test_an_old_bow_is_a_longbow(replayer: Replayer) -> None:
    """2026: "Missile weapon skills consolidated to Longbow, 1/2H Crossbow"."""
    scout = Created(race="Human", classes=["Scout"], cp=100)
    replay = play(replayer, scout, skill("Shortbow Proficiency"))
    longbow = WeaponDetail(type=WeaponType.LONGBOW)
    assert replay.state.owns(SkillPurchase(skill="Longbow Proficiency", detail=longbow))
