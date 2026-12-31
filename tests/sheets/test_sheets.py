"""Character sheet files: the line format, and every sheet in tests/characters."""

from pathlib import Path

import pytest
import yaml

from tests.helpers import sheet_files
from tl_character_creator.character import FreeSource, GrantFree, Promoted, Replayer
from tl_character_creator.character.inventory import WeaponItem
from tl_character_creator.engine import (
    CastingPurchase,
    CombinedPurchase,
    CostEngine,
    SkillPurchase,
    StatPurchase,
)
from tl_character_creator.engine.details import (
    AdeptDetail,
    ArmourDetail,
    ArmourPairDetail,
    BackgroundDetail,
    FavouredDetail,
    TrapDetail,
    WeaponDetail,
)
from tl_character_creator.rules import DataSet, WeaponType
from tl_character_creator.rules.equipment import Quality
from tl_character_creator.rules.skill_names import MasteryStep, chain_step
from tl_character_creator.sheets import (
    Sheet,
    SheetError,
    Status,
    check_sheet,
    load_sheet,
)
from tl_character_creator.sheets.sheet import casting_purchase, skill_purchases
from tl_character_creator.sheets.timeline import sheet_to_character


def sheet(text: str) -> Sheet:
    """A sheet from YAML text."""
    return Sheet.model_validate(yaml.safe_load(text))


MAGE = sheet(
    """
name: Test
race: Elf
class: Mage
schools: [General, Fire, [Earth, Air]]
spells:
  Fire:
    - Ignite: 2
    - Fire Dart 2: 4
"""
)


def purchases(text: str, data: DataSet, on: Sheet = MAGE) -> list[object]:
    """The purchases a skill line stands for."""
    return list(skill_purchases(text, on, data.race(on.race)))


# The line format -------------------------------------------------------------------


def test_single_steps_and_ranges(data: DataSet) -> None:
    """A skill line is one step, or "X to Y" for the steps between, in any case
    (e.g. "dagger proficiency to expertise")."""
    assert purchases("Recognise Creature Specialisation", data) == [
        SkillPurchase(skill="Recognise Creature Specialisation")
    ]
    assert purchases("dagger proficiency to expertise", data) == [
        SkillPurchase(skill=chain_step("Dagger", s)) for s in list(MasteryStep)[:3]
    ]
    assert purchases("Furs/Leather Advanced Mastery to Legendary Mastery", data) == [
        SkillPurchase(skill="Furs/Leather Advanced Mastery"),
        SkillPurchase(skill="Furs/Leather Legendary Mastery"),
    ]


def test_levels_and_threshold_points(data: DataSet) -> None:
    """A number after a per-level skill is its level and a range buys each level;
    Enhance Mana 1 to 3 is three Threshold Point purchases."""
    assert purchases("Dexterity 3", data) == [
        SkillPurchase(skill="Dexterity (per level)", level=3)
    ]
    assert len(purchases("Toughness 1 to 4", data)) == 4
    assert purchases("Enhance Mana 1 to 3", data) == [
        StatPurchase(stat="mana", bought_before=n)  # pyright: ignore[reportArgumentType]
        for n in (0, 1, 2)
    ]


def test_details_in_brackets(data: DataSet) -> None:
    """Brackets carry details: a casting list, weapon or armour type, favoured
    weapon, Adept ability, background or trap; a bad weapon type is an error."""
    sharp = WeaponDetail(type=WeaponType("1H Sharp"))
    assert purchases("Magic Ritual (Fire) 0 to 1", data) == [
        SkillPurchase(skill="Magic Ritual", level=n, casting_list="Fire")
        for n in (0, 1)
    ]
    assert purchases("Favoured Weapon (Uklor's Revenge, 1H Blunt)", data) == [
        SkillPurchase(
            skill="Favoured Weapon",
            detail=FavouredDetail(
                type=WeaponType("1H Blunt"), weapon="Uklor's Revenge"
            ),
        )
    ]
    assert purchases("Subdue Proficiency (1h sharp)", data) == [
        SkillPurchase(skill="Subdue Proficiency", detail=sharp)
    ]
    assert purchases("1H Weapon (Sharp) Proficiency", data) == [
        SkillPurchase(skill="1H Weapon Proficiency", detail=sharp)
    ]
    assert purchases("2H Weapon (Polearm) Proficiency", data) == [
        SkillPurchase(
            skill="2H Weapon Proficiency",
            detail=WeaponDetail(type=WeaponType("2H Polearm")),
        )
    ]
    assert purchases("Chain (worn over plate, layer 2) Proficiency", data) == [
        SkillPurchase(
            skill="Chain Proficiency",
            detail=ArmourDetail(layer=2, label="worn over plate"),
        )
    ]
    assert purchases("Enhanced Combination (Furs/Leather & Chain)", data) == [
        SkillPurchase(
            skill="Enhanced Combination",
            detail=ArmourPairDetail(armours=("Furs/Leather", "Chain")),
        )
    ]
    assert purchases("Weapon Adept 3 (Through, 2H Polearm)", data) == [
        SkillPurchase(
            skill="Weapon Adept (per level)",
            level=3,
            detail=AdeptDetail(ability="Through", type=WeaponType("2H Polearm")),
        )
    ]
    assert purchases("Background Skills (Climbing)", data) == [
        SkillPurchase(
            skill="Background Skills", detail=BackgroundDetail(name="Climbing")
        )
    ]
    with pytest.raises(SheetError, match="weapon type"):
        purchases("Favoured Weapon (1H Weapon)", data)

    assert purchases("Read/Write School Runes (Earth)", data) == [
        SkillPurchase(skill="Read/Write School Runes", casting_list="Earth")
    ]
    assert purchases("Create Trap 2 (Spike Trap 15)", data) == [
        SkillPurchase(
            skill="Create Trap", level=2, detail=TrapDetail(trap="Spike Trap 15")
        )
    ]
    assert purchases("Religious Ceremony (Justice) 0", data) == [
        SkillPurchase(skill="Religious Ceremony", level=0, casting_list="Justice")
    ]


def test_multicast_parts_come_from_the_sheet(data: DataSet) -> None:
    """Multicast's parts are castings on the sheet; one that isn't is an error."""
    assert purchases("Multicast (Ignite + Fire Dart 2)", data) == [
        CombinedPurchase(
            skill="Multicast",
            parts=[
                CastingPurchase(casting_list="Fire", entry="Ignite"),
                CastingPurchase(casting_list="Fire", entry="Fire Dart 2"),
            ],
        )
    ]
    with pytest.raises(SheetError, match="isn't among"):
        purchases("Multicast (Ignite + Fire Ball 2)", data)


def test_unknown_names_get_suggestions(data: DataSet) -> None:
    """An unknown skill or casting name gets a suggestion; Magic Ritual without a
    list asks which."""
    with pytest.raises(SheetError, match="did you mean Ambidexterity"):
        purchases("Ambidextrity", data)

    with pytest.raises(SheetError, match="did you mean Fire Dart 2"):
        casting_purchase("Fire", "Fire Dart2", data)

    with pytest.raises(SheetError, match="say which list"):
        purchases("Magic Ritual 2", data)


def test_casting_order_from_schools_and_path() -> None:
    """Each list's order surcharge comes from the schools (a bracketed group shares a
    step), the Path (e.g. Balance 0, Life 1) or the Sects."""
    assert MAGE.casting_order() == {"General": 0, "Fire": 1, "Earth": 2, "Air": 2}
    priest = sheet("{name: P, race: Human, class: Priest, path: Balance}")
    assert priest.casting_order() == {
        "Balance": 0,
        "Life": 1,
        "Order": 1,
        "Chaos": 1,
        "Death": 1,
    }
    druid = sheet(
        "{name: D, race: Human, class: Priest, path: Nature, sects: [Animal, Tree]}"
    )
    assert druid.casting_order() == {"Animal": 0, "Tree": 1}


def test_report_compares_recorded_costs(engine: CostEngine, data: DataSet) -> None:
    """The report marks each line: mismatch, unknown cost, free, error, explained or
    match; a stale `differs:` is an error, not counted in the total."""
    report = check_sheet(
        sheet(
            """
name: Test
race: Elf
class: Mage
schools: [Fire]
skills:
  - Ambidexterity: 999
  - Dexterity 1 to 2: ~
  - Combination: {cost: 0, free: true}
  - Teleport: 5
  - Evaluate: {cost: 1, differs: "an old cost"}
  - Enhance Life 1: {cost: 5, differs: "stale"}
spells:
  Fire:
    - Ignite: 2
"""
        ),
        engine,
        data,
    )
    assert [r.status for r in report.lines] == [
        Status.MISMATCH,
        Status.UNKNOWN_COST,
        Status.FREE,
        Status.ERROR,
        Status.EXPLAINED,
        Status.ERROR,
        Status.MATCH,
    ]
    assert report.lines[5].message == "marked as differing, but the app now agrees"
    assert report.lines[0].price is not None
    assert report.recorded_total == 999 + 1 + 2  # the stale line isn't counted


def test_a_free_line_says_what_gave_it(engine: CostEngine, data: DataSet) -> None:
    """A line may say whose free skill it is (`free: guild`): its timeline grants
    it from the guild, so the guild's free skill isn't offered again (every free
    line was granted for another reason). `free: true` is still another reason."""
    warden = sheet(
        """
name: Test
race: Human
class: Warrior
guild: Wardens
skills:
  - Furs/Leather Proficiency: {cost: 0, free: guild}
  - Ambidexterity: {cost: 0, free: true}
"""
    )
    events = sheet_to_character(warden, data, engine).events
    sources = [e.source for e in events if isinstance(e, GrantFree)]
    assert sources == [FreeSource.GUILD, FreeSource.OTHER]


def test_ranks_and_items_come_from_the_sheet(engine: CostEngine, data: DataSet) -> None:
    """A sheet's titles are promotions just after creation (their bonus CP with
    them, besides the sheet's other bonus CP), and its items are the character's
    inventory."""
    guard = sheet(
        """
name: Test
race: Human
class: Warrior
guild: Guards
cp: 300
ranks: [Lance Corporal, Corporal]
bonus_cp: 7
items:
  - {kind: weapon, weapon: 2H Spear, quality: Superior}
"""
    )
    character = sheet_to_character(guard, data, engine)
    assert character.events[1:3] == [
        Promoted(title="Lance Corporal"),
        Promoted(title="Corporal"),
    ]
    assert character.inventory == [
        WeaponItem(weapon="2H Spear", quality=Quality.SUPERIOR)
    ]
    assert Replayer(engine).replay(character).state.cp_bonus == 12  # 5 + 7


# The sheets in tests/characters ------------------------------------------------------


@pytest.mark.parametrize("path", sheet_files(), ids=lambda p: p.stem)
def test_every_sheet_reads_without_errors(
    path: Path, engine: CostEngine, data: DataSet
) -> None:
    """Every line is understood, and every cost agrees with the app unless the line
    says why it differs (`differs:`). A new difference is either an engine bug or a
    sheet to annotate after asking the user."""
    report = check_sheet(load_sheet(path), engine, data)
    errors = [f"{r.line.text}: {r.message}" for r in report.of(Status.ERROR)]
    assert errors == []
    unexplained = [
        f"{r.line.text}: sheet {r.line.cost}, app {r.price}"
        for r in report.of(Status.MISMATCH)
    ]
    assert unexplained == []


@pytest.mark.parametrize("path", sheet_files(), ids=lambda p: p.stem)
def test_every_sheet_replays_as_a_character(
    path: Path, engine: CostEngine, data: DataSet
) -> None:
    """Bought in a valid order, every example character replays without breaking a
    hard rule (prerequisites, Rank to learn, Path, guild requirements)."""
    character = sheet_to_character(load_sheet(path), data, engine)
    replay = Replayer(engine).replay(character)
    blocks = [
        f"{r.index}: {f.message}"
        for r in replay.blocked
        for f in r.findings
        if f.severity.value == "block"
    ]
    assert blocks == []
