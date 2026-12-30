"""The Magic and Religious tabs: castings one school, Path or Sect at a time, with
its ritual and item skills and its Runes, priced as the replay prices them."""

import pytest
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QComboBox, QToolButton, QWidget

from tests.helpers import casting, play, ritual
from tl_character_creator.character import (
    Buy,
    ChangePath,
    Created,
    GuildJoining,
    Replayer,
)
from tl_character_creator.engine import CastingPurchase, CostEngine, SkillPurchase
from tl_character_creator.gui.catalogue import (
    CastingChoice,
    Ladder,
    SkillTab,
    StepStatus,
    skill_tab,
)
from tl_character_creator.gui.combos import NO_PATH
from tl_character_creator.gui.glyphs import TIMES
from tl_character_creator.gui.session import Session
from tl_character_creator.gui.skill_page import SkillPage
from tl_character_creator.gui.window import MainWindow

from .widgets import skill_page, step_button

MAGE = Created(race="Human", classes=["Mage"], cp=300)
PRIEST = Created(race="Human", classes=["Priest"], cp=300)


def tab_of(
    replayer: Replayer,
    engine: CostEngine,
    created: Created,
    *events: Buy,
    category: str = "Magic",
    chosen: str | None = None,
) -> SkillTab:
    """A casting tab after these events, showing the list `chosen`."""
    return skill_tab(play(replayer, created, *events), engine, category, chosen)


def ladder(tab: SkillTab, title: str) -> Ladder:
    """A ladder of the list shown, by title."""
    return next(
        found
        for section in tab.sections
        for found in section.ladders
        if found.title == title
    )


def choices(tab: SkillTab) -> dict[str, CastingChoice]:
    """The lists the tab can show, by name."""
    return {choice.name: choice for choice in tab.lists}


def test_a_new_mage_may_start_with_any_school(replayer: Replayer, engine: CostEngine):
    """Nothing learnt yet: every school open to players is offered, none in the
    order, and the first is shown."""
    magic = tab_of(replayer, engine, MAGE)
    assert list(choices(magic)) == ["General", "Fire", "Earth", "Water", "Air", "Light"]
    assert all(choice.order is None for choice in magic.lists)
    assert magic.chosen == "General"


def test_a_line_is_a_ladder_of_its_castings(replayer: Replayer, engine: CostEngine):
    """Fire Dart's line is labelled by its powers, with each casting's level; a
    line of two chains (Ignite, then Combust) is titled by both, its steps by their
    names."""
    fire = tab_of(replayer, engine, MAGE, chosen="Fire")
    darts = ladder(fire, "Fire Dart")
    assert [s.label for s in darts.steps[:3]] == ["2", "4", "6"]
    assert [s.level for s in darts.steps[:3]] == [1, 2, 3]
    combust = ladder(fire, "Ignite / Combust")
    assert [s.label for s in combust.steps[:2]] == ["Ignite", "Combust 2"]


def test_multipliers_are_labelled_as_factors(replayer: Replayer, engine: CostEngine):
    """In a level column there's no room for "Quadruple Grip (T)": Earth's Grip
    line is labelled (T), (R), x2 (T) ..., and its Strength line x1 to x5 (with
    the times sign)."""
    earth = tab_of(replayer, engine, MAGE, chosen="Earth")
    grip = [s.label for s in ladder(earth, "Grip").steps[:4]]
    assert grip == ["(T)", "(R)", f"{TIMES}2 (T)", f"{TIMES}2 (R)"]
    strength = [s.label for s in ladder(earth, "Strength").steps]
    assert strength == [f"{TIMES}{n}" for n in range(1, 6)]


def test_a_spell_from_a_new_school_is_priced_as_the_replay_prices_it(
    replayer: Replayer, engine: CostEngine
):
    """Fire Dart 2 (level 1) from Fire, not learnt yet: the replay makes Fire the
    primary school as it buys it, so the step's price is the replay's (a Mage's
    3 x (1 + 1), no surcharge)."""
    step = ladder(tab_of(replayer, engine, MAGE, chosen="Fire"), "Fire Dart").steps[0]
    bought = play(replayer, MAGE, casting("Fire", "Fire Dart 2"))
    assert step.cost == bought.results[-1].cost == 6


def test_the_first_school_sets_the_order_and_closes_its_opposite(
    replayer: Replayer, engine: CostEngine
):
    """After a Fire spell: Fire is primary, its neighbours Earth and Air
    secondary (learnt together), Water closed; an Earth spell is priced with the
    secondary surcharge, as the replay prices it, and a Water spell is locked."""
    dart = casting("Fire", "Fire Dart 2")
    magic = tab_of(replayer, engine, MAGE, dart)
    lists = choices(magic)
    assert magic.chosen == "Fire"
    assert (lists["Fire"].order, lists["Earth"].order, lists["Air"].order) == (0, 1, 1)
    assert lists["Water"].blocks == [
        "Water is closed: its opposite Fire was learnt first"
    ]
    assert lists["Water"].note == f"Blocked: {lists['Water'].blocks[0]}."
    assert lists["Earth"].note == "Secondary (order +1)."
    places = [lists[name].place for name in ("Fire", "Earth", "Water", "Light")]
    assert places == ["Primary", "Secondary", "Blocked", "Not learnt"]
    assert lists["Fire"].owned == 1
    earth = tab_of(replayer, engine, MAGE, dart, chosen="Earth")
    first = earth.sections[-1].ladders[0].steps[0]
    bought = play(replayer, MAGE, dart, Buy(purchase=first.purchase))
    assert first.cost == bought.results[-1].cost
    water = tab_of(replayer, engine, MAGE, dart, chosen="Water")
    locked = water.sections[-1].ladders[0].steps[0]
    assert locked.status is StepStatus.LOCKED
    assert any("closed" in block for block in locked.blocks)


def test_a_schools_ritual_levels_are_bought_for_it(
    replayer: Replayer, engine: CostEngine
):
    """Magic Ritual for Fire, levels 0 to 4: choosing level 2 buys levels 0, 1 and
    2 for Fire; Fire's choice then shows ritual 2 and three purchases."""
    fire = tab_of(replayer, engine, MAGE, chosen="Fire")
    assert fire.sections[0].title.startswith("Fire:")
    ritual = ladder(fire, "Magic Ritual")
    assert [s.label for s in ritual.steps] == ["0", "1", "2", "3", "4"]
    wanted = [s.purchase for s in ritual.to_buy(2)]
    assert wanted == [
        SkillPurchase(skill="Magic Ritual", level=level, casting_list="Fire")
        for level in range(3)
    ]
    after = tab_of(
        replayer, engine, MAGE, *[Buy(purchase=p) for p in wanted], chosen="Fire"
    )
    assert (choices(after)["Fire"].ritual, choices(after)["Fire"].owned) == (2, 3)
    assert ladder(after, "Read/Write School Runes (Fire)").steps[0].cost is not None


def test_miracles_wait_for_a_path(replayer: Replayer, engine: CostEngine):
    """No Path yet: no lists to show (the tab asks for a Path)."""
    religious = tab_of(replayer, engine, PRIEST, category="Religious")
    assert religious.path is None
    assert (religious.lists, religious.sections) == ([], [])


def test_a_paths_lists_are_its_own_and_its_principles(
    replayer: Replayer, engine: CostEngine
):
    """Justice: its own list, then its Principles Life and Order (learnt a level
    higher); the Path's ceremony, consecrating and Runes, with the Runes of the
    Paths beside it; a Life miracle priced as the replay prices it."""
    justice = PRIEST.model_copy(update={"path": "Justice"})
    religious = tab_of(replayer, engine, justice, category="Religious")
    assert [(c.name, c.order) for c in religious.lists] == [
        ("Justice", 0),
        ("Life", 1),
        ("Order", 1),
    ]
    assert [found.title for found in religious.sections[0].ladders] == [
        "Religious Ceremony",
        "Consecrate Item",
        "Read/Write Path Runes (Justice)",
        "Read/Write Path Runes (Life)",
        "Read/Write Path Runes (Order)",
    ]
    life = tab_of(replayer, engine, justice, category="Religious", chosen="Life")
    assert life.sections[-1].note == "A Principle of Justice: learnt 1 level higher."
    first = life.sections[-1].ladders[0].steps[0]
    bought = play(replayer, justice, Buy(purchase=first.purchase))
    assert first.cost == bought.results[-1].cost


def test_the_path_of_nature_offers_its_sects(replayer: Replayer, engine: CostEngine):
    """A follower of Nature chooses among the Sects, each with its own ceremony."""
    nature = PRIEST.model_copy(update={"path": "Nature"})
    religious = tab_of(replayer, engine, nature, category="Religious")
    assert list(choices(religious)) == ["Tree", "Animal", "Weather", "Seasonal"]
    assert religious.sections[0].title.startswith("Tree:")


def test_a_guilds_list_is_shown_with_the_list_it_extends(
    replayer: Replayer, engine: CostEngine
):
    """The Illuminati's spells are offered with Light, to members only."""
    member = MAGE.model_copy(update={"joins": GuildJoining(guild="Illuminati")})

    def guild_lines(created: Created) -> list[str]:
        """The titles of Light's lines from the Illuminati's list."""
        light = tab_of(replayer, engine, created, chosen="Light")
        return [
            found.title
            for found in light.sections[-1].ladders
            if found.title.endswith("(Illuminati)")
        ]

    assert guild_lines(member)
    assert not guild_lines(MAGE)


@pytest.fixture
def window(qapp: object, replayer: Replayer) -> MainWindow:
    """A window on a Human Mage with 300 CP."""
    session = Session.new(replayer, "Wren", "Human", ["Mage"])
    session.set_cp_earned(300)
    return MainWindow(session)


def chip(window: MainWindow, name: str) -> QToolButton:
    """A list's button on the Magic page."""
    return next(
        button
        for button in skill_page(window, "Magic").findChildren(QToolButton)
        if button.accessibleName() == f"{name} list"
    )


def test_choosing_a_school_shows_its_spells_and_buys_a_line(window: MainWindow):
    """Choosing Fire shows its spells; clicking Fire Dart 6 buys Fire Dart 2, 4
    and 6; Fire stays chosen."""
    chip(window, "Fire").click()
    step_button(window, "Fire Dart 6").click()
    bought = [
        e.purchase.entry
        for e in window.session.character.events
        if isinstance(e, Buy) and isinstance(e.purchase, CastingPurchase)
    ]
    assert bought == ["Fire Dart 2", "Fire Dart 4", "Fire Dart 6"]
    assert chip(window, "Fire").isChecked()


def test_show_goes_to_a_spells_school(window: MainWindow):
    """Show on a Fire spell, with General shown, chooses Fire and focuses the
    spell's step."""
    window.show()
    assert QTest.qWaitForWindowActive(window)
    window.session.add(casting("Fire", "Fire Dart 2"))
    window.refresh()
    chip(window, "General").click()
    window.show_event(1)
    QApplication.processEvents()
    assert window.skill_tabs.currentWidget() is skill_page(window, "Magic")
    assert chip(window, "Fire").isChecked()
    focused = QApplication.focusWidget()
    assert focused is not None
    assert focused.accessibleName() == "Fire Dart 2"


def test_a_spell_bought_keeps_the_focus_not_the_skill_of_its_name(
    window: MainWindow,
):
    """With General shown, the Magic tab has both the skill and the spell
    Transcend Armour 1: Space on the spell leaves the spell focused (the focus went
    to the skill, found first by name), so a second Space removes it again."""
    window.show()
    assert QTest.qWaitForWindowActive(window)
    chip(window, "General").click()
    magic = skill_page(window, "Magic")
    window.skill_tabs.setCurrentWidget(magic)
    spell = CastingPurchase(casting_list="General", entry="Transcend Armour 1")
    magic.reveal(spell)
    focused = QApplication.focusWidget()
    assert focused is not None
    QTest.keyClick(focused, Qt.Key.Key_Space)
    events = window.session.character.events
    assert [e.purchase for e in events if isinstance(e, Buy)] == [spell]
    focused = QApplication.focusWidget()
    assert focused is not None
    QTest.keyClick(focused, Qt.Key.Key_Space)
    assert len(window.session.character.events) == 1


def test_the_religious_tab_picks_the_path(window: MainWindow):
    """Picking a Path on the Religious tab sets it from creation, as Basics
    does."""
    box = next(
        b
        for b in skill_page(window, "Religious").findChildren(QComboBox)
        if b.accessibleName() == "Path"
    )
    box.setCurrentText("Life")
    box.activated.emit(box.currentIndex())
    assert window.session.character.created.path == "Life"


def path_boxes(window: MainWindow) -> list[QComboBox]:
    """Basics' Path picker, then the Religious tab's."""
    pages = (window.basics, skill_page(window, "Religious"))
    return [
        next(b for b in found.findChildren(QComboBox) if b.accessibleName() == "Path")
        for found in pages
    ]


def test_both_path_pickers_show_the_creations_path(qapp: object, replayer: Replayer):
    """Both pickers show the Path set at creation (the Religious tab showed the one
    a first miracle set, Basics none), and picking it again changes nothing (after
    a Path change, the tab offered the new Path, which picked again was written
    into the creation)."""
    session = Session.new(replayer, "Wren", "Human", ["Priest"])
    session.set_cp_earned(300)
    session.add(casting("Life", "Discern Death"))
    window = MainWindow(session)
    assert [b.currentText() for b in path_boxes(window)] == [NO_PATH, NO_PATH]
    session.set_path("Life")
    session.add(ChangePath(path="Order"))
    window.refresh()
    boxes = path_boxes(window)
    assert [b.currentText() for b in boxes] == ["Life", "Life"]
    character = window.session.character
    boxes[1].activated.emit(boxes[1].currentIndex())
    assert window.session.character is character


@pytest.mark.parametrize(
    ("category", "chosen", "other_skill", "first_casting"),
    [
        ("Magic", "Fire", "Meditate", "Fire Dart 2"),
        ("Religious", "Justice", "Prayer", "Detect Lie 1"),
    ],
)
def test_a_casting_tabs_lists_sit_just_above_their_castings(
    window: MainWindow, category: str, chosen: str, other_skill: str, first_casting: str
):
    """A casting tab shows its Path picker (miracles), then its other skills, then
    the lists' buttons just above the chosen list's castings, as the other skills
    don't depend on the list chosen (user, 2026-12-29)."""
    window.session.set_path("Justice")
    window.refresh()
    shown = skill_page(window, category)
    window.skill_tabs.setCurrentWidget(shown)
    window.show()
    next(
        b
        for b in shown.findChildren(QToolButton)
        if b.accessibleName() == f"{chosen} list"
    ).click()
    QApplication.processEvents()
    shown = skill_page(window, category)  # rebuilt with the list chosen
    body = shown.widget()
    assert body is not None

    def top(name: str) -> int:
        """How far down the page the widget of this accessible name is (e.g.
        "Fire list")."""
        found = next(
            w for w in body.findChildren(QWidget) if w.accessibleName() == name
        )
        return found.mapTo(body, QPoint(0, 0)).y()

    order = [other_skill, f"{chosen} list", first_casting]
    if category == "Religious":
        order.insert(0, "Path")

    tops = [top(name) for name in order]
    assert tops == sorted(tops), dict(zip(order, tops, strict=True))


def test_show_scrolls_to_a_spell_low_on_its_school(
    window: MainWindow, engine: CostEngine
):
    """Show on a spell of Fire's last line, with the Magic page at its top showing
    General, chooses Fire and scrolls the page to the spell (the page is rebuilt
    for Fire, and its old scroll position isn't put back over the spell's)."""
    window.resize(900, 600)
    window.show()
    assert QTest.qWaitForWindowActive(window)
    fire = skill_tab(window.session.replay, engine, "Magic", "Fire")
    low = fire.sections[-1].ladders[-1].steps[0].name
    window.session.add(casting("Fire", low))
    window.refresh()
    window.skill_tabs.setCurrentWidget(skill_page(window, "Magic"))
    chip(window, "General").click()
    window.show_event(1)
    QTest.qWait(50)
    magic = window.skill_tabs.currentWidget()
    assert isinstance(magic, SkillPage)
    assert magic.category == "Magic"
    target = step_button(window, low)
    corner = target.mapTo(magic.viewport(), QPoint(0, 0))
    assert magic.verticalScrollBar().value() > 0
    assert magic.viewport().rect().contains(corner)


def test_a_list_outside_the_path_says_why_it_is_blocked(
    replayer: Replayer, engine: CostEngine
):
    """A follower of Life with a Chaos miracle (blocked on its event): Chaos is
    offered, so it can be seen and removed, and says why it's blocked."""
    life = PRIEST.model_copy(update={"path": "Life"})
    first = engine.dataset.casting_list("Chaos").entries[0].name
    religious = tab_of(
        replayer, engine, life, casting("Chaos", first), category="Religious"
    )
    chaos = choices(religious)["Chaos"]
    assert chaos.owned == 1
    assert chaos.blocks == ["Chaos miracles aren't open to a follower of Life"]


def test_a_form_is_locked_unless_its_school_is_primary(
    replayer: Replayer, engine: CostEngine
):
    """Fire Form "can only be learnt and cast if Fire is the primary School": with
    Earth primary, Fire's Form steps are locked, saying why, as the replay blocks
    them (they were offered as buyable)."""
    fire = tab_of(
        replayer,
        engine,
        MAGE,
        casting("Earth", "Endurance 3"),
        casting("Fire", "Fire Dart 2"),
        chosen="Fire",
    )
    form = ladder(fire, "Fire Form").steps[0]
    assert form.status is StepStatus.LOCKED
    assert form.blocks == [
        "Fire Form 1 can only be learnt if Fire is the primary School (the primary "
        "School is Earth)"
    ]


def test_a_witch_doctors_rituals_are_of_one_school(
    replayer: Replayer, engine: CostEngine
):
    """A Witch Doctor uses Magic Rituals from one School only (R137): after Magic
    Ritual (Fire) 0, Air's Magic Ritual is locked, as the replay blocks it."""
    witch_doctor = Created(race="Barbarian", classes=["Witch Doctor"], cp=300)
    air = tab_of(replayer, engine, witch_doctor, ritual("Fire", 0), chosen="Air")
    levels = ladder(air, "Magic Ritual").steps[0]
    assert levels.status is StepStatus.LOCKED
    assert levels.blocks == [
        "Witch Doctors use Magic Rituals from ONE School only: Fire, not Air"
    ]


def test_a_miracle_out_of_turn_is_marked(replayer: Replayer, engine: CostEngine):
    """A follower of Justice learns its Principles' miracles in turn: after one of
    Life's, the next of Life's carries the replay's warning (it had no tag)."""
    justice = PRIEST.model_copy(update={"path": "Justice"})
    life = tab_of(
        replayer,
        engine,
        justice,
        casting("Life", "Discern Death"),
        category="Religious",
        chosen="Life",
    )
    detect = ladder(life, "Detect Undead").steps[0]
    assert detect.status is StepStatus.AVAILABLE
    assert detect.warnings == ["learn a miracle from Order before another from Life"]
    assert detect.tag == "!"


def test_a_blocked_school_says_why_on_hover(window: MainWindow):
    """After a Fire spell, Water's button says it's blocked, and its tooltip why."""
    window.session.add(casting("Fire", "Fire Dart 2"))
    window.refresh()
    water = chip(window, "Water")
    assert "Blocked" in water.text()
    assert "Water is closed: its opposite Fire was learnt first" in water.toolTip()
