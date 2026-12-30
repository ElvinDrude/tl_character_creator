"""The skill tabs: the race's table as ladders of owned, available and locked steps."""

from pathlib import Path

import pytest

from tests.helpers import armour_skill, member, play, skill, weapon_skill
from tl_character_creator.character import (
    Buy,
    Created,
    EarnCP,
    FreeSource,
    GrantFree,
    Replayer,
)
from tl_character_creator.character.checks import GuildFree
from tl_character_creator.engine import (
    CostEngine,
    NotPurchasableError,
    SkillPurchase,
    StatPurchase,
)
from tl_character_creator.engine.details import AdeptDetail
from tl_character_creator.gui.catalogue import (
    Ladder,
    SkillTab,
    Step,
    StepStatus,
    offer,
    owned_counts,
    skill_tab,
    skill_tabs,
)
from tl_character_creator.rules.skill_names import SkillChain, SkillName
from tl_character_creator.rules.stats import Stat
from tl_character_creator.rules.weapons import WeaponType
from tl_character_creator.saves import load_character

WARRIOR = Created(race="Human", classes=["Warrior"])
GOLDEN = Path(__file__).parents[1] / "saves" / "golden"
"""The golden saves (the transcribed characters)."""


def tabs_of(
    replayer: Replayer, engine: CostEngine, *events: object
) -> dict[str, SkillTab]:
    """The skill tabs of a Human Warrior after these events, by category."""
    replay = play(replayer, WARRIOR, *events)  # pyright: ignore[reportArgumentType]
    return {tab.category: tab for tab in skill_tabs(replay, engine)}


def ladder(tab: SkillTab, title: str) -> Ladder:
    """A tab's ladder by title."""
    return next(found for found in tab.ladders if found.title == title)


def test_a_multi_classs_cost_note_is_both_classes_averaged(
    replayer: Replayer, engine: CostEngine
):
    """A levelled skill's note gives its cost formula: a multi-class's is both
    classes', averaged, as it's priced (it was the first class's alone); one
    class's when the two are the same."""

    def toughness_note(classes: list[str]) -> str | None:
        """The note under Toughness for a Human of these classes."""
        replay = play(replayer, Created(race="Human", classes=classes))
        physical = skill_tab(replay, engine, "Physical/Mental")
        return next(
            found.note
            for found in physical.ladders
            if found.title.startswith("Toughness")
        )

    assert toughness_note(["Warrior", "Scout"]) == (
        "average of Warrior 10 x level and Scout 15 x level"
    )
    assert toughness_note(["Priest", "Scout"]) == "15 x level"


def test_one_tab_per_category_in_the_race_tables_order(
    replayer: Replayer, engine: CostEngine
):
    """The tabs follow the race table's categories."""
    tabs = tabs_of(replayer, engine)
    race = engine.dataset.race("Human")
    assert list(tabs) == list(dict.fromkeys(row.category for row in race.skills))


def test_a_weapon_chain_is_a_ladder_per_weapon_type(
    replayer: Replayer, engine: CostEngine
):
    """1H Weapon is bought for 1H Sharp and 1H Blunt separately: two ladders; a
    Dagger chain has one type, so one ladder."""
    weapons = tabs_of(replayer, engine)["Weapons and Shields"]
    titles = [found.title for found in weapons.ladders]
    assert "1H Weapon (1H Sharp)" in titles
    assert "1H Weapon (1H Blunt)" in titles
    assert "Dagger" in titles
    sharp = ladder(weapons, "1H Weapon (1H Sharp)")
    assert [s.label for s in sharp.steps] == [
        "Prof",
        "Spec",
        "Exp",
        "Mastery",
        "Adv",
        "Legend",
    ]
    assert sharp.steps[0].cost == 3  # Human Warrior 1H Weapon Proficiency


def test_owned_steps_and_what_a_click_buys_or_removes(
    replayer: Replayer, engine: CostEngine
):
    """With Dagger Proficiency and Specialisation bought, choosing Mastery buys
    Expertise and Mastery; choosing Proficiency removes both bought steps."""
    events = [EarnCP(cp=100), *weapon_skill(SkillChain.DAGGER, WeaponType.DAGGER, 2)]
    dagger = ladder(tabs_of(replayer, engine, *events)["Weapons and Shields"], "Dagger")
    statuses = [s.status for s in dagger.steps[:3]]
    assert statuses == [StepStatus.OWNED, StepStatus.OWNED, StepStatus.AVAILABLE]
    assert [s.index for s in dagger.steps[:2]] == [2, 3]
    assert [s.name for s in dagger.to_buy(3)] == ["Dagger Expertise", "Dagger Mastery"]
    assert dagger.to_remove(0) == [2, 3]
    assert dagger.to_remove(1) == [3]


def test_steps_needing_approval_are_marked_not_locked(
    replayer: Replayer, engine: CostEngine
):
    """Without a guild, Advanced Mastery needs Advanced Training and Legendary
    Mastery a request to the Character Ref: warnings to approve, not blocks."""
    dagger = ladder(tabs_of(replayer, engine)["Weapons and Shields"], "Dagger")
    advanced, legendary = dagger.steps[4], dagger.steps[5]
    assert advanced.status is StepStatus.AVAILABLE
    assert advanced.warnings
    assert not advanced.request
    assert legendary.request
    assert (advanced.tag, legendary.tag) == ("!", "REF")


def test_a_rank_to_learn_locks_a_step(replayer: Replayer, engine: CostEngine):
    """Creature Lore Mastery needs Rank 20: locked for a new character, and nothing
    above it can be bought by choosing a higher step."""
    lore = ladder(tabs_of(replayer, engine)["Knowledge"], "Creature Lore")
    mastery = lore.steps[3]
    assert mastery.status is StepStatus.LOCKED
    assert "Rank 20" in mastery.blocks[0]
    assert lore.to_buy(4) == []
    assert (mastery.rank, mastery.tag) == (20, "R20")


def test_a_free_race_skill_is_owned_but_not_removable(
    replayer: Replayer, engine: CostEngine
):
    """Recognise Creature Proficiency is known from creation (race table)."""
    creature = ladder(tabs_of(replayer, engine)["Knowledge"], "Recognise Creature")
    assert creature.steps[0].status is StepStatus.FREE
    assert creature.to_remove(0) == []


def test_a_guilds_free_skill_is_offered_free(replayer: Replayer, engine: CostEngine):
    """A Warden's first Armour Proficiency is free (Defenders: "They gain one Armour
    Proficiency of their choice"): each one's step costs nothing and is taken as the
    guild's free skill (it was always bought). Once one is taken, it can be removed
    like a bought step, and the others cost CP again."""
    warden = member("Wardens", cp=100)
    armour = skill_tab(play(replayer, warden), engine, "Armour")
    chain, plate = ladder(armour, "Chain"), ladder(armour, "Plate")
    proficiency = chain.steps[0]
    assert proficiency.free is not None and proficiency.free.guild == "Wardens"
    assert proficiency.cost == 0
    assert proficiency.event() == GrantFree(
        purchase=proficiency.purchase, source=FreeSource.GUILD
    )
    assert plate.steps[0].free is not None
    assert chain.steps[1].free is None  # Specialisation isn't free
    assert [s.event() for s in chain.to_buy(1)][1] == Buy(
        purchase=chain.steps[1].purchase
    )
    taken = play(replayer, warden, proficiency.event())
    assert taken.results[-1].findings == []
    armour = skill_tab(taken, engine, "Armour")
    chain, plate = ladder(armour, "Chain"), ladder(armour, "Plate")
    assert chain.steps[0].status is StepStatus.OWNED
    assert chain.to_remove(0) == [1]
    assert plate.steps[0].free is None
    assert (plate.steps[0].cost or 0) > 0


def test_the_second_armour_layer_appears_once_the_first_is_started(
    replayer: Replayer, engine: CostEngine
):
    """Chain's second layer is offered only once a Chain step is owned."""
    before = [found.title for found in tabs_of(replayer, engine)["Armour"].ladders]
    assert "Chain (second layer)" not in before
    events = [EarnCP(cp=100), *armour_skill(SkillChain.CHAIN, 1)]
    armour = tabs_of(replayer, engine, *events)["Armour"]
    after = [found.title for found in armour.ladders]
    assert "Chain (second layer)" in after


def test_a_levelled_skill_shows_two_levels_beyond_the_highest_owned(
    replayer: Replayer, engine: CostEngine
):
    """Willpower shows levels 1 to 5, and to 6 once level 4 is owned."""
    physical = tabs_of(replayer, engine)["Physical/Mental"]
    willpower = ladder(physical, SkillName.WILLPOWER)
    assert [s.label for s in willpower.steps] == ["1", "2", "3", "4", "5"]
    row = f"{SkillName.WILLPOWER} (per level)"
    events = [EarnCP(cp=200), *(skill(row, level) for level in range(1, 5))]
    willpower = ladder(
        tabs_of(replayer, engine, *events)["Physical/Mental"], "Willpower"
    )
    assert [s.label for s in willpower.steps][-1] == "6"


def test_strength_is_one_ladder_of_its_steps(replayer: Replayer, engine: CostEngine):
    """Strength, Double Strength ... are one ladder, labelled by their multiplier."""
    strength = ladder(tabs_of(replayer, engine)["Physical/Mental"], "Strength")
    assert [s.label for s in strength.steps][:3] == ["Strength", "Double", "Triple"]


def test_a_threshold_stat_is_counted_point_by_point(
    replayer: Replayer, engine: CostEngine
):
    """Enhance Life: the points bought, the events that bought them, the next
    point's price."""
    point = Buy(purchase=StatPurchase(stat=Stat.LIFE))
    physical = tabs_of(replayer, engine, point, point)["Physical/Mental"]
    life = next(row for row in physical.stats if row.stat is Stat.LIFE)
    assert life.points == 2
    assert life.indexes == [1, 2]
    assert life.cost is not None


def test_rows_needing_a_choice_list_what_is_owned(
    replayer: Replayer, engine: CostEngine
):
    """Rows bought once per choice aren't ladders: the Magic tab has Magic Adept
    and Multicast as choice rows (nothing is left "elsewhere"), and Weapons and
    Shields lists the Weapon Adept bought, by its ability and weapon type."""
    swift = skill(
        "Weapon Adept",
        level=1,
        detail=AdeptDetail(ability="Swift", type=WeaponType.DAGGER),
    )
    tabs = tabs_of(replayer, engine, EarnCP(cp=200), swift)
    magic = tabs["Magic"]
    assert [row.title for row in magic.choice_rows] == ["Multicast", "Magic Adept"]
    assert magic.elsewhere == []
    weapons = tabs["Weapons and Shields"]
    adept = next(r for r in weapons.choice_rows if r.title == "Weapon Adept")
    assert [(b.label, b.index) for b in adept.bought] == [("Swift, Dagger", 2)]


def test_several_points_are_priced_as_the_replay_prices_them(
    replayer: Replayer, engine: CostEngine
):
    """Three more points of Life after 29 cross the threshold block at 30: their
    price together is what the replay charges for buying them."""
    point = Buy(purchase=StatPurchase(stat=Stat.LIFE))
    before = [EarnCP(cp=500), *[point] * 29]
    life = next(
        row
        for row in tabs_of(replayer, engine, *before)["Physical/Mental"].stats
        if row.stat is Stat.LIFE
    )
    spent = play(replayer, WARRIOR, *before).state.cp_spent
    after = play(replayer, WARRIOR, *before, *[point] * 3).state.cp_spent
    assert life.cost_of(3) == after - spent
    assert life.next_costs[0] < life.next_costs[2]  # the block raised the price
    assert life.cost_of(11) is None  # priced 10 ahead


def test_the_replays_own_checks_lock_steps_too(replayer: Replayer, engine: CostEngine):
    """Steps the replay would block are shown locked: Creature Lore needs Recognise
    Creature Specialisation first (a prerequisite outside its ladder), and a follower
    of Life can't take Lethal Strike (on its card: a use bought again and again) or
    Backstab Specialisation (Path restrictions).
    A step below in the same ladder isn't counted: Backstab Proficiency is free to
    buy, as choosing a step buys those below it."""
    priest = Created(race="Human", classes=["Priest"], path="Life")
    replay = play(replayer, priest)
    tabs = {tab.category: tab for tab in skill_tabs(replay, engine)}
    lore = ladder(tabs["Knowledge"], "Creature Lore").steps[0]
    assert lore.status is StepStatus.LOCKED
    assert lore.blocks == ["needs Recognise Creature Specialisation first"]
    lethal = offer(
        SkillPurchase(skill="Lethal Strike"), "Lethal Strike", replay, engine
    )
    assert "followers of the Path of Life can't take Lethal Strike" in lethal.blocks
    backstab = ladder(tabs["Subterfuge"], "Backstab").steps
    assert backstab[0].status is StepStatus.AVAILABLE
    assert backstab[1].status is StepStatus.LOCKED


@pytest.mark.parametrize("path", sorted(GOLDEN.glob("*.yaml")), ids=lambda p: p.stem)
def test_the_quick_counts_match_the_tabs(
    path: Path, replayer: Replayer, engine: CostEngine
):
    """The owned counts worked out without pricing (for the labels of tabs not built
    yet) are what the built tabs count, for every golden save."""
    replay = load_character(path, replayer).replay
    tabs = {tab.category: tab.owned for tab in skill_tabs(replay, engine)}
    assert owned_counts(replay, engine) == tabs


def test_a_free_step_isnt_priced(
    replayer: Replayer, engine: CostEngine, monkeypatch: pytest.MonkeyPatch
):
    """A step the guild's free skill covers isn't priced, as the replay doesn't
    price a `GrantFree`: one the cost engine can't price is still offered free (it
    was locked)."""
    replay = play(replayer, member("Wardens", cp=100))

    def refuse(*_: object) -> None:
        """The cost engine refusing to price anything."""
        raise NotPurchasableError("no price")

    monkeypatch.setattr(engine, "price", refuse)
    chain = armour_skill(SkillChain.CHAIN, 1)[0].purchase
    step = offer(chain, "Chain Proficiency", replay, engine)
    assert step.status is StepStatus.AVAILABLE
    assert step.free is not None and step.cost == 0


def test_a_click_takes_no_more_free_skills_than_are_left():
    """When one free skill with one left covers two steps of a ladder, a click on
    the upper one takes the lower free and buys the upper (both were taken free,
    and the replay warned about the second), at its bought price (it was priced
    as free: 0)."""
    free = GuildFree("Wardens", "Wardens: armour", None, 1)
    steps = [
        Step(
            label=step,
            name=f"Chain {step}",
            purchase=SkillPurchase(skill=f"Chain {step}"),
            status=StepStatus.AVAILABLE,
            cost=0,
            free=free,
            bought_cost=5,
        )
        for step in ("Proficiency", "Specialisation")
    ]
    ladder = Ladder(title="Chain", steps=steps)
    events = ladder.events(1)
    assert events == [
        GrantFree(purchase=steps[0].purchase, source=FreeSource.GUILD),
        Buy(purchase=steps[1].purchase),
    ]
    paid = [
        s.paid(isinstance(e, GrantFree)) for s, e in zip(steps, events, strict=True)
    ]
    assert paid == [0, 5]
    unpriced = steps[1].model_copy(update={"bought_cost": None})
    assert unpriced.paid(False) is None  # can't be bought: not 0 CP (it said 0)
