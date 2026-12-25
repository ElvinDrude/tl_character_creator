"""Player-created spells and miracles: researched with the ritual level for them, or
taught; chains of them; learnt as an instant cast once refined (R148-R151)."""

import pytest

from tl_character_creator.character import (
    Buy,
    Character,
    CharacterCheck,
    Created,
    Event,
    GainCreatedCasting,
    Replay,
    Replayer,
)
from tl_character_creator.character.abilities import character_sheet
from tl_character_creator.engine import (
    CastingPurchase,
    CostEngine,
    CreatedCasting,
    Severity,
    SkillPurchase,
)
from tl_character_creator.rules import DataSet, load_curation, load_dataset


@pytest.fixture(scope="module")
def data() -> DataSet:
    return load_dataset()


@pytest.fixture(scope="module")
def engine(data: DataSet) -> CostEngine:
    return CostEngine(data, load_curation())


@pytest.fixture(scope="module")
def replayer(data: DataSet, engine: CostEngine) -> Replayer:
    return Replayer(data, engine)


def play(replayer: Replayer, *events: Event) -> Replay:
    """Replay a timeline."""
    return replayer.replay(Character(name="Test", events=list(events)))


def checks(replay: Replay, index: int) -> list[tuple[str, Severity]]:
    """One event's own findings as (check, severity) pairs (not the engine's)."""
    own = {c.value for c in CharacterCheck}
    return [
        (f.check, f.severity) for f in replay.results[index].findings if f.check in own
    ]


def ritual(level: int) -> Buy:
    """Buy a level of Magic Ritual (Fire)."""
    return Buy(
        purchase=SkillPurchase(skill="Magic Ritual", level=level, casting_list="Fire")
    )


def spell(entry: str, approved: list[str] | None = None) -> Buy:
    """Buy a Fire spell (listed or created) as an instant cast."""
    purchase = CastingPurchase(casting_list="Fire", entry=entry)
    return Buy(purchase=purchase, approved=list(approved or []))


def gain(
    name: str, level: int, follows: str | None = None, taught_by: str | None = None
) -> GainCreatedCasting:
    """A created Fire casting, researched (or taught)."""
    casting = CreatedCasting(
        casting_list="Fire", name=name, level=level, follows=follows
    )
    return GainCreatedCasting(casting=casting, taught_by=taught_by)


MAGE = Created(race="Human", classes=["Mage"], cp=600)
CREATED = (CharacterCheck.CREATED_CASTING, Severity.BLOCK)
REFINED = (CharacterCheck.REFINED, Severity.WARNING)


def test_research_needs_the_ritual_level(
    replayer: Replayer, engine: CostEngine
) -> None:
    """797: "To create a spell/miracle of a given level, the character must have the
    appropriate Ritual Magic/Religious Ceremony skill at that level (or higher)"."""
    without = play(replayer, MAGE, gain("Sear Flesh 4", 0))
    assert CREATED in checks(without, 1)
    too_low = play(replayer, MAGE, ritual(0), gain("Sear Flesh 9", 1))
    assert CREATED in checks(too_low, 2)
    replay = play(replayer, MAGE, ritual(0), ritual(1), gain("Sear Flesh 9", 1))
    assert checks(replay, 3) == []
    [known] = character_sheet(replay.state, engine).created_castings
    assert (known.name, known.level) == ("Sear Flesh 9", 1)


def test_an_instant_cast_costs_as_usual_once_refined(replayer: Replayer) -> None:
    """797: "he can refine it to an instant-cast spending the appropriate CPs as
    usual": priced as a level 0 Fire spell, with a warning to approve (R149)."""
    replay = play(
        replayer,
        MAGE,
        ritual(0),
        gain("Sear Flesh 4", 0),
        spell("Ignite"),
        spell("Sear Flesh 4"),
    )
    assert replay.results[4].cost == replay.results[3].cost
    assert REFINED in checks(replay, 4)
    approved = play(
        replayer,
        MAGE,
        ritual(0),
        gain("Sear Flesh 4", 0),
        spell("Sear Flesh 4", approved=["refined"]),
    )
    assert approved.unapproved == []
    assert approved.blocked == []


def test_a_created_chain_is_learnt_in_order(replayer: Replayer) -> None:
    """R150: "Sear Flesh 9" follows "Sear Flesh 4", which must be learnt first; the
    earlier casting must be one the character knows."""
    events = [
        MAGE,
        ritual(0),
        ritual(1),
        gain("Sear Flesh 4", 0),
        gain("Sear Flesh 9", 1, follows="Sear Flesh 4"),
    ]
    early = play(replayer, *events, spell("Sear Flesh 9", approved=["refined"]))
    assert (CharacterCheck.PREREQUISITE, Severity.BLOCK) in checks(early, 5)
    ordered = play(
        replayer,
        *events,
        spell("Sear Flesh 4", approved=["refined"]),
        spell("Sear Flesh 9", approved=["refined"]),
    )
    assert ordered.blocked == []
    unknown = play(replayer, MAGE, ritual(0), gain("Sear Flesh 9", 0, follows="Sear"))
    assert CREATED in checks(unknown, 2)


def test_taught_castings_need_no_ritual(replayer: Replayer) -> None:
    """R151: a casting taught by its creator; above level 10 it can't be refined to an
    instant cast (797)."""
    taught = play(replayer, MAGE, gain("Flash Fire", 0, taught_by="Jecub"))
    assert checks(taught, 1) == []
    high = play(
        replayer, MAGE, gain("Inferno", 11, taught_by="Jecub"), spell("Inferno")
    )
    assert CREATED in checks(high, 2)


def test_a_created_casting_must_fit_its_list(replayer: Replayer) -> None:
    """A name the list already has is refused, as is a guild list (not a School, Path
    or Sect)."""
    listed = play(replayer, MAGE, gain("Ignite", 0, taught_by="Jecub"))
    assert CREATED in checks(listed, 1)
    casting = CreatedCasting(casting_list="Illuminati", name="Glow", level=0)
    guild = play(replayer, MAGE, GainCreatedCasting(casting=casting, taught_by="A"))
    assert CREATED in checks(guild, 1)
