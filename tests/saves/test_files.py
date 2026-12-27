"""Save files: a character written as YAML and read back, re-priced under the current
rules, with readable errors for a file that can't be read."""

from datetime import date
from pathlib import Path

import pytest

from tests.helpers import background, piece, weapon_skill
from tl_character_creator import __version__
from tl_character_creator.character import (
    AdjustFavour,
    Adjustment,
    BackgroundApprenticeship,
    Buy,
    ChangePath,
    ChangeSchool,
    ChangeStat,
    Character,
    CharacterCheck,
    ChooseBackground,
    Created,
    Demoted,
    EarnCP,
    Event,
    EventType,
    FreeSource,
    GainCreatedCasting,
    GainHeroAbility,
    GainInfluence,
    GrantFree,
    GuildJoining,
    HeroAbility,
    ImproveCompanion,
    JoinGuild,
    LeaveGuild,
    MakeChoice,
    NameTitle,
    Promoted,
    ReduceSurcharge,
    Refocus,
    RemoveInfluence,
    RemovePurchases,
    Replayer,
    SpendCP,
    SpendFavour,
    SpendMP,
    ThresholdIncrease,
    UseInfluence,
)
from tl_character_creator.character.events import ChangeReason, RemovalReason
from tl_character_creator.character.inventory import (
    ItemCasting,
    ShieldItem,
    WeaponFocus,
    WeaponItem,
    WornItem,
)
from tl_character_creator.engine import (
    CastingPurchase,
    ChoiceValue,
    CombinedPurchase,
    CreatedCasting,
    FavouredDetail,
    SkillPurchase,
    StatPurchase,
)
from tl_character_creator.rules.companions import CompanionAbility
from tl_character_creator.rules.equipment import BodyLocation, ItemUse
from tl_character_creator.rules.stats import Stat
from tl_character_creator.rules.weapons import WeaponType
from tl_character_creator.saves import (
    SaveError,
    Totals,
    load_character,
    loaded,
    read_save,
    save_character,
    save_file,
    save_text,
)

FAVOURED = FavouredDetail(weapon="Uklor's Revenge", type=WeaponType.ONE_HANDED_SHARP)
"""A Favoured Weapon, for `Refocus`."""

ABILITY = HeroAbility(name="Iron Will", tier=2, parameters={"to": "2H Blunt"})
"""A Hero Ability with a variant."""

EVERY_EVENT: list[Event] = [
    Created(
        race="Human",
        classes=["Warrior", "Mage"],
        cp=40,
        background="Soldier",
        joins=GuildJoining(guild="Druids", subtype="Tree", choices={"a": ["b"]}),
        note="Two lines\nof notes",
    ),
    EarnCP(cp=12),
    SpendMP(mp=30),
    Adjustment(cp=7, counts_for_rank=True, note="+7 Destiny"),
    *weapon_skill("1H Weapon", WeaponType.ONE_HANDED_SHARP, 1),
    Buy(purchase=StatPurchase(stat=Stat.LIFE), approved=[CharacterCheck.NOT_ENOUGH_CP]),
    Buy(purchase=CastingPurchase(casting_list="Fire", entry="Fire Dart 2")),
    Buy(
        purchase=CombinedPurchase(
            skill="Multicast",
            parts=[
                CastingPurchase(casting_list="Fire", entry="Fire Dart 2"),
                CastingPurchase(casting_list="Fire", entry="Ignite"),
            ],
        ),
        cost_override=10,
    ),
    GrantFree(purchase=background("Climbing"), source=FreeSource.BACKGROUND),
    LeaveGuild(),
    JoinGuild(guild="Towers"),
    MakeChoice(choice="specialised_chain", value=ChoiceValue(skill="Enhance Mana")),
    Promoted(title="Corporal", bought=True),
    Demoted(title="Private"),
    Refocus(old=FAVOURED, new=FAVOURED.model_copy(update={"weapon": "Spare"})),
    ChangePath(path="Justice"),
    ReduceSurcharge(casting_list="Earth"),
    SpendCP(cp=5, note="Trigger Trap"),
    AdjustFavour(amount=-1),
    SpendFavour(boon=ThresholdIncrease(stat=Stat.MANA)),
    SpendFavour(boon=BackgroundApprenticeship(skill="Cooking")),
    GainHeroAbility(ability=ABILITY),
    GainInfluence(
        name="Kiss of Chaos",
        casting_list="Chaos",
        level=2,
        started=date(2026, 5, 1),
        ends=date(2027, 5, 2),
        uses=3,
        hero_ability=ABILITY,
    ),
    UseInfluence(name="Kiss of Chaos", times=2),
    RemoveInfluence(name="Kiss of Chaos"),
    ChangeStat(stat=Stat.LIFE, amount=-2, reason=ChangeReason.SOUL_RIP),
    ChooseBackground(background="Noble"),
    RemovePurchases(
        purchases=[SkillPurchase(skill="Ambidexterity")],
        refund=False,
        reason=RemovalReason.REBIRTH,
    ),
    ImproveCompanion(ability=CompanionAbility.TOUGHNESS, level=3),
    ChangeSchool(school="Water"),
    NameTitle(name="Oak"),
    GainCreatedCasting(
        casting=CreatedCasting(casting_list="Fire", name="Ember", level=3),
        taught_by="Kelvor",
    ),
]
"""A timeline with one event of every type (not a legal one: it's only saved and
read back), with lists, nested unions, dates and multi-line text."""

EVERYTHING = Character(
    name="Everything",
    notes="First line\nsecond line",
    events=EVERY_EVENT,
    inventory=[
        WeaponItem(
            weapon="1H Sharp", name="Uklor's Revenge", focus=WeaponFocus.FAVOURED
        ),
        piece("Chain", BodyLocation.CHEST, BodyLocation.LEFT_ARM),
        ShieldItem(area=300),
        WornItem(
            name="Ring",
            castings=[
                ItemCasting(
                    casting_list="Fire", entry="Ignite", use=ItemUse.CHARGED, charges=3
                )
            ],
        ),
    ],
)

SIMPLE = Character(
    name="Simple",
    events=[
        Created(race="Human", classes=["Warrior"]),
        EarnCP(cp=36),
        *weapon_skill("1H Weapon", WeaponType.ONE_HANDED_SHARP, 2),
        Buy(purchase=StatPurchase(stat=Stat.LIFE)),
    ],
)
"""A small character that replays without problems."""


def test_every_event_type_is_saved_and_read_back(replayer: Replayer) -> None:
    """A timeline with one event of each type, and items of each kind, comes back
    from its file exactly as it was."""
    assert {e.type for e in EVERY_EVENT} == set(EventType)
    save = save_file(EVERYTHING, replayer)
    assert read_save(save_text(save)) == save


def test_a_file_leaves_out_defaults_and_keeps_tags(replayer: Replayer) -> None:
    """Fields at their default aren't written, but each event's `type` and each
    purchase's `kind` are, first; multi-line text is a block."""
    text = save_text(save_file(SIMPLE, replayer))
    assert "null" not in text
    assert "[]" not in text
    assert "  - type: buy\n    purchase:\n      kind: stat\n      stat: life\n" in text
    multi_line = save_text(save_file(EVERYTHING, replayer))
    assert "  notes: |-\n    First line\n    second line\n" in multi_line


def test_the_header_records_the_rules_and_totals(replayer: Replayer) -> None:
    """The file says which app saved it, with which rules, and the totals then."""
    save = save_file(SIMPLE, replayer)
    assert save.saved_by == __version__
    assert save.rules_snapshot == replayer.engine.dataset.rules_snapshot
    assert save.saved_totals == Totals.of(replayer.replay(SIMPLE))
    assert (save.saved_totals.cp_earned, save.saved_totals.rank) == (56, 5.6)


def test_the_totals_count_broken_rules_and_unapproved_warnings(
    replayer: Replayer,
) -> None:
    """Every finding that breaks a rule is counted (e.g. an unknown skill), and
    every warning not yet approved (e.g. not enough CP); an approved one isn't."""
    short = Created(race="Human", classes=["Warrior"], cp=0)
    unknown = Buy(purchase=SkillPurchase(skill="Teleport"))
    ambidexterity = SkillPurchase(skill="Ambidexterity")
    open_warning = Character(
        name="Short", events=[short, Buy(purchase=ambidexterity), unknown]
    )
    approved = Character(
        name="Short",
        events=[
            short,
            Buy(purchase=ambidexterity, approved=[CharacterCheck.NOT_ENOUGH_CP]),
        ],
    )
    totals = save_file(open_warning, replayer).saved_totals
    assert (totals.rule_breaks, totals.unapproved_warnings) == (1, 1)
    totals = save_file(approved, replayer).saved_totals
    assert (totals.rule_breaks, totals.unapproved_warnings) == (0, 0)


def test_nothing_changes_on_loading_under_the_same_rules(replayer: Replayer) -> None:
    """A file loaded under the rules it was saved with has nothing to report."""
    result = loaded(read_save(save_text(save_file(SIMPLE, replayer))), replayer)
    assert result.character == SIMPLE
    assert result.changes == []


def test_loading_reports_what_changed_since_saving(replayer: Replayer) -> None:
    """A file saved with other rules says so, and each total that came out
    differently (e.g. a skill's cost changed) is reported."""
    save = save_file(SIMPLE, replayer)
    then = save.saved_totals
    older = save.model_copy(
        update={
            "rules_snapshot": date(2026, 1, 2),
            "saved_totals": then.model_copy(
                update={"cp_spent": then.cp_spent - 4, "rule_breaks": 1}
            ),
        }
    )
    snapshot = replayer.engine.dataset.rules_snapshot
    assert loaded(older, replayer).changes == [
        f"Saved with the rules of 2026-01-02; re-priced with the rules of {snapshot}",
        f"CP spent: {then.cp_spent - 4} when saved, now {then.cp_spent}",
        "Rules broken: 1 when saved, now 0",
    ]


def test_a_file_is_saved_and_loaded(replayer: Replayer, tmp_path: Path) -> None:
    """A character saved to a file loads from it."""
    path = tmp_path / "simple.yaml"
    save = save_character(SIMPLE, path, replayer)
    assert path.read_text(encoding="utf-8").startswith("# A TonyLARP character")
    assert load_character(path, replayer).save == save


def test_a_file_that_isnt_text_is_an_error(replayer: Replayer, tmp_path: Path) -> None:
    """A file that isn't UTF-8 text is a save error, not a crash."""
    path = tmp_path / "picture.yaml"
    path.write_bytes(b"\xff\xd8\xff\xe0")
    with pytest.raises(SaveError) as error:
        load_character(path, replayer)

    assert error.value.problems == ["not a text file (UTF-8)"]


@pytest.fixture(scope="module")
def saved(replayer: Replayer) -> str:
    """The small character's file."""
    return save_text(save_file(SIMPLE, replayer))


@pytest.mark.parametrize(
    ("old", "new", "problems"),
    [
        (
            "race: Human",
            "race: 3",
            [
                "character.events[0] (created).race: Input should be a valid string "
                "(found 3)"
            ],
        ),
        (
            "cp: 36",
            "cp: lots",
            [
                "character.events[1] (earn_cp).cp: Input should be a valid integer, "
                "unable to parse string as an integer (found 'lots')"
            ],
        ),
        ("  - type: earn_cp\n", "  - ", ["character.events[1]: no type given"]),
        (
            "kind: stat",
            "kind: stats",
            [
                "character.events[4] (buy).purchase: unknown kind 'stats' (expected "
                "one of skill, casting, stat, combined)"
            ],
        ),
        (
            "kind: skill\n      skill: 1H Weapon Proficiency",
            "kind: skill\n      skill: [1]",
            [
                "character.events[2] (buy).purchase (skill).skill: Input should be a "
                "valid string"
            ],
        ),
        (
            "  - type: created\n",
            "  - type: earn_cp\n    cp: 1\n  - type: created\n",
            ["character: a character's first event must be 'created'"],
        ),
        (
            "  name: Simple",
            "  name: Simple\n  nmae: Simple",
            ["character.nmae: Extra inputs are not permitted (found 'Simple')"],
        ),
        (
            "format_version: 1",
            "format_version: 7",
            [
                "saved by a newer version of the app (file format 7; this app reads up "
                "to 1): update the app to load it"
            ],
        ),
        (
            "format_version: 1",
            "format_version: one",
            ["no format_version (a whole number): is this a saved character?"],
        ),
        ("format_version: 1\n", "format_version: [\n", None),
    ],
    ids=[
        "wrong type",
        "not a number",
        "no event type",
        "unknown purchase",
        "nested in a purchase",
        "created not first",
        "misspelt field",
        "newer format",
        "no format",
        "bad yaml",
    ],
)
def test_a_broken_file_says_what_is_wrong(
    saved: str, old: str, new: str, problems: list[str] | None
) -> None:
    """A file that doesn't fit the save format gives readable problems, each saying
    where in the file (e.g. "character.events[2] (buy).purchase") and what's wrong."""
    assert old in saved
    with pytest.raises(SaveError) as error:
        read_save(saved.replace(old, new, 1))

    if problems is None:
        [problem] = error.value.problems
        assert problem.startswith("not valid YAML: ")
    else:
        assert error.value.problems == problems


def test_an_unknown_event_type_lists_the_known_ones(saved: str) -> None:
    """An event of a type the app doesn't have is refused, naming every type it
    does."""
    with pytest.raises(SaveError) as error:
        read_save(saved.replace("  - type: earn_cp", "  - type: earn", 1))

    [problem] = error.value.problems
    start = "character.events[1]: unknown type 'earn' (expected one of "
    assert problem.startswith(start)
    assert set(problem.removeprefix(start).rstrip(")").split(", ")) == set(EventType)


@pytest.mark.parametrize("text", ["", "- 1\n", "just text\n"])
def test_a_file_that_isnt_a_mapping_is_not_a_character(text: str) -> None:
    """An empty file, a list or plain text is not a saved character."""
    with pytest.raises(SaveError) as error:
        read_save(text)

    assert error.value.problems == [
        "not a saved character (expected 'format_version: ...')"
    ]
