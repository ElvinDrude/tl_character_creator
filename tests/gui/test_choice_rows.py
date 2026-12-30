"""Rows bought once per choice (Adepts, Favoured Weapons, traps, background skills,
Multicast ...): what's owned of them, the card that adds one, and its price."""

from collections.abc import Sequence

import pytest
from PySide6.QtWidgets import QPushButton

from tests.helpers import adept, armour_skill, casting, free_background, play, skill
from tests.helpers import background as background_level
from tl_character_creator.character import (
    Buy,
    Created,
    FreeSource,
    GrantFree,
    GuildJoining,
    Replayer,
)
from tl_character_creator.character.checks import free_background_levels
from tl_character_creator.character.identity import trap_purchase
from tl_character_creator.character.state import purchase_name
from tl_character_creator.engine import (
    CombinedPurchase,
    CostEngine,
    Purchase,
    SkillPurchase,
)
from tl_character_creator.engine.details import (
    AdeptDetail,
    FavouredDetail,
    WeaponDetail,
)
from tl_character_creator.gui.catalogue import (
    Step,
    StepStatus,
    Taking,
    offer,
    skill_tab,
)
from tl_character_creator.gui.choice_form import ChoiceForm
from tl_character_creator.gui.choice_rows import (
    ChoiceRow,
    adept_chains,
    adept_weapon_types,
    armours,
    combinable,
    known_chains,
    subdue_weapon_types,
    why_not_free,
)
from tl_character_creator.gui.glyphs import DASH, TIMES
from tl_character_creator.gui.session import Session
from tl_character_creator.gui.skill_page import SkillPage
from tl_character_creator.gui.step_button import StepButton
from tl_character_creator.gui.window import MainWindow
from tl_character_creator.rules.castings import CastingKind
from tl_character_creator.rules.weapons import WeaponType

from .widgets import skill_page, step_button

WARRIOR = Created(race="Human", classes=["Warrior"], cp=300)
MAGE = Created(race="Human", classes=["Mage"], cp=300)
SWIFT = AdeptDetail(ability="Swift", type=WeaponType.DAGGER)


def row_of(
    replayer: Replayer,
    engine: CostEngine,
    created: Created,
    category: str,
    title: str,
    *events: Buy,
) -> ChoiceRow:
    """A choice row of a tab, after these events."""
    tab = skill_tab(play(replayer, created, *events), engine, category)
    return next(r for r in tab.choice_rows if r.title == title)


def test_an_offer_is_priced_as_the_replay_prices_it(
    replayer: Replayer, engine: CostEngine
):
    """A Weapon Adept's Swift for Daggers costs on the card what buying it costs."""
    purchase = SkillPurchase(skill="Weapon Adept", level=1, detail=SWIFT)
    step = offer(purchase, "Swift", play(replayer, WARRIOR), engine)
    bought = play(replayer, WARRIOR, Buy(purchase=purchase))
    assert step.status is StepStatus.AVAILABLE
    assert step.cost == bought.results[-1].cost


def test_an_adept_use_can_be_bought_again(replayer: Replayer, engine: CostEngine):
    """Each Adept purchase is one use per hour: a second Disarm for 1H Sharp is
    priced as one more use, not "owned already" (user, 2026-12-29); a row bought
    once (Subdue for Daggers) is owned already."""
    disarm = SkillPurchase(
        skill="Weapon Adept",
        level=1,
        detail=AdeptDetail(ability="Disarm", type=WeaponType.ONE_HANDED_SHARP),
    )
    replay = play(replayer, WARRIOR, Buy(purchase=disarm))
    again = offer(disarm, "Disarm", replay, engine)
    assert again.status is StepStatus.AVAILABLE
    assert (
        again.cost
        == play(replayer, WARRIOR, Buy(purchase=disarm), Buy(purchase=disarm))
        .results[-1]
        .cost
    )
    subdue = SkillPurchase(
        skill="Subdue Proficiency", detail=WeaponDetail(type=WeaponType.DAGGER)
    )
    replay = play(replayer, WARRIOR, Buy(purchase=subdue))
    assert offer(subdue, "Subdue", replay, engine).owned


def test_each_through_needs_its_own_piercing(replayer: Replayer, engine: CostEngine):
    """For each use of Through, a use of Piercing for the same weapon type: with
    one of each, a second Through is blocked until a second Piercing is bought."""

    def use(ability: str, level: int) -> SkillPurchase:
        """A Weapon Adept use for a Staff."""
        detail = AdeptDetail(ability=ability, type=WeaponType.STAFF)
        return SkillPurchase(skill="Weapon Adept", level=level, detail=detail)

    piercing, through = use("Piercing", 1), use("Through", 3)
    one_each = [Buy(purchase=piercing), Buy(purchase=through)]
    second = offer(through, "Through", play(replayer, WARRIOR, *one_each), engine)
    assert second.status is StepStatus.LOCKED
    assert any("Piercing" in block for block in second.blocks)
    more = play(replayer, WARRIOR, *one_each, Buy(purchase=piercing))
    assert offer(through, "Through", more, engine).status is StepStatus.AVAILABLE


def test_the_options_follow_the_rules(replayer: Replayer, engine: CostEngine):
    """Disarm can't be a Weapon Adept for Fist or Claw. Subdue is for melee
    weapons the character has the Proficiency of ("A character must have the
    appropriate Weapon Proficiency before they can take this skill"): none at
    first, so its Add... is off and says why; with 1H Weapon Proficiency (1H
    Sharp) and Longbow Proficiency, 1H Sharp only."""
    disarm = adept_weapon_types(engine, "Disarm")
    assert WeaponType.FIST not in disarm and WeaponType.CLAW not in disarm
    assert WeaponType.FIST in adept_weapon_types(engine, "Swift")
    subdue = row_of(
        replayer, engine, WARRIOR, "Weapons and Shields", "Subdue Proficiency"
    )
    assert subdue.closed == "needs a melee Weapon Proficiency first"
    replay = play(
        replayer,
        WARRIOR,
        skill(
            "1H Weapon Proficiency",
            detail=WeaponDetail(type=WeaponType.ONE_HANDED_SHARP),
        ),
        skill("Longbow Proficiency"),
    )
    assert subdue_weapon_types(replay.state, engine) == [WeaponType.ONE_HANDED_SHARP]


def test_traps_are_a_table_like_castings(replayer: Replayer, engine: CostEngine):
    """Create Trap is the trap table, line by line, each trap at its level, as
    castings are shown (too many for a list to choose from); a trap bought is
    owned there, and counted on the tab."""
    tab = skill_tab(play(replayer, WARRIOR), engine, "Subterfuge")
    [traps] = tab.sections
    assert traps.title == "Traps"
    first = traps.ladders[0].steps[0]
    assert first.level is not None
    replay = play(replayer, WARRIOR, Buy(purchase=first.purchase))
    bought = skill_tab(replay, engine, "Subterfuge")
    assert bought.sections[0].ladders[0].steps[0].owned
    assert bought.owned == tab.owned + 1
    assert all(row.title != "Create Trap" for row in bought.choice_rows)
    disable = next(lad for lad in traps.ladders if lad.title == "Disable Trap")
    assert [s.label for s in disable.steps[:2]] == ["Prof", "Spec"]


def test_combinable_castings_are_those_owned(replayer: Replayer, engine: CostEngine):
    """A Multicast combines spells the character owns; Combined Prayer, miracles
    (none for this Mage); the chains known are those of the spells owned."""
    replay = play(
        replayer, MAGE, casting("Fire", "Fire Dart 2"), casting("Fire", "Ignite")
    )
    names = [name for name, _ in combinable(replay.state, engine, "Multicast")]
    assert names == ["Fire Dart 2", "Ignite"]
    assert combinable(replay.state, engine, "Combined Prayer") == []
    chains = known_chains(replay.state, engine, CastingKind.SPELL)
    assert chains == [("Fire", "Fire Dart"), ("Fire", "Ignite")]


@pytest.fixture
def window(qapp: object, replayer: Replayer) -> MainWindow:
    """A window on a Human Mage with 300 CP, two Fire spells and a Weapon Adept."""
    session = Session.new(replayer, "Wren", "Human", ["Mage"])
    session.set_cp_earned(300)
    session.add(
        casting("Fire", "Fire Dart 2"),
        casting("Fire", "Ignite"),
        skill("Weapon Adept", level=1, detail=SWIFT),
    )
    return MainWindow(session)


def open_card(window: MainWindow, category: str, title: str) -> ChoiceForm:
    """Click a row's "Add..." and return the card's form."""
    page = skill_page(window, category)
    add = next(
        b
        for b in page.findChildren(QPushButton)
        if b.accessibleName() == f"Add {title}"
    )
    add.click()
    assert window.dialog is not None
    form = window.dialog.findChild(ChoiceForm)
    assert form is not None
    return form


def test_the_card_buys_what_its_form_says(window: MainWindow):
    """The Weapon Adept card: Through for a Staff is blocked (it needs a Swift for
    the Staff first), so Buy is off; Swift for a Staff is priced and bought with
    its ability and weapon type."""
    form = open_card(window, "Weapons and Shields", "Weapon Adept")
    sheet = window.dialog
    assert sheet is not None
    ability = form.box("Ability")

    def pick(name: str) -> None:
        """Choose an ability by its name."""
        texts = [ability.itemText(i) for i in range(ability.count())]
        ability.setCurrentIndex(
            next(i for i, t in enumerate(texts) if t.startswith(name))
        )

    pick("Through")
    form.box("Weapon type").setCurrentText("Staff")
    assert "Blocked:" in form.summary.text()
    assert not sheet.button("Buy").isEnabled()
    pick("Swift")
    form.box("Weapon type").setCurrentText("Staff")
    assert "Cost:" in form.summary.text()
    sheet.button("Buy").click()
    last = window.session.character.events[-1]
    assert isinstance(last, Buy) and isinstance(last.purchase, SkillPurchase)
    assert last.purchase.detail == AdeptDetail(ability="Swift", type=WeaponType.STAFF)


def test_buy_waits_for_a_complete_purchase(window: MainWindow):
    """A Multicast needs two spells ticked: until then Buy is off (and Enter does
    nothing); with both, it's bought as a combined purchase."""
    form = open_card(window, "Magic", "Multicast")
    sheet = window.dialog
    assert sheet is not None
    assert not sheet.button("Buy").isEnabled()
    sheet.choose("Buy")  # as Enter would: refused while Buy is off
    assert window.dialog is sheet
    parts = form.parts
    assert parts is not None
    for i in range(parts.count()):
        parts.item(i).setCheckState(parts.item(i).checkState().Checked)

    assert sheet.button("Buy").isEnabled()
    sheet.button("Buy").click()
    last = window.session.character.events[-1]
    assert isinstance(last, Buy) and isinstance(last.purchase, CombinedPurchase)
    assert [p.entry for p in last.purchase.parts] == ["Fire Dart 2", "Ignite"]  # type: ignore[union-attr]


def test_add_is_off_with_nothing_to_choose(qapp: object, replayer: Replayer):
    """A Magic Adept needs a spell chain known: with none, its Add... is off and
    says why (so is a Multicast's, with nothing to combine)."""
    window = MainWindow(Session.new(replayer, "Wren", "Human", ["Mage"]))
    page = skill_page(window, "Magic")
    page.ensure_loaded()
    buttons = {b.accessibleName(): b for b in page.findChildren(QPushButton)}
    adept = buttons["Add Magic Adept"]
    assert not adept.isEnabled()
    assert "needs a spell known first" in adept.toolTip()
    assert not buttons["Add Multicast"].isEnabled()


def test_one_less_removes_the_last_use(window: MainWindow):
    """A Weapon Adept's "one less" removes the use bought (its event)."""
    before = len(window.session.character.events)
    step_button(window, "Weapon Adept 1 (Swift, Dagger): one less").click()
    assert len(window.session.character.events) == before - 1


def test_show_finds_a_choice_rows_purchase(window: MainWindow):
    """Show on the Weapon Adept's event goes to its button on its tab."""
    window.show_event(len(window.session.character.events) - 1)
    page = window.skill_tabs.currentWidget()
    assert isinstance(page, SkillPage)
    assert page.category == "Weapons and Shields"


def test_counts_include_choice_rows(replayer: Replayer, engine: CostEngine):
    """A Weapon Adept counts towards its tab's owned steps."""
    row = row_of(
        replayer,
        engine,
        WARRIOR,
        "Weapons and Shields",
        "Weapon Adept",
        Buy(purchase=SkillPurchase(skill="Weapon Adept", level=1, detail=SWIFT)),
    )
    assert [b.label for b in row.bought] == ["Swift, Dagger"]


def test_the_card_buys_another_use(qapp: object, replayer: Replayer):
    """With a Disarm for 1H Sharp owned, the card offers another (Buy on), says
    one is owned already, and buys it: the row shows Disarm once, with two uses."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_cp_earned(300)
    disarm = AdeptDetail(ability="Disarm", type=WeaponType.ONE_HANDED_SHARP)
    session.add(skill("Weapon Adept", level=1, detail=disarm))
    window = MainWindow(session)
    form = open_card(window, "Weapons and Shields", "Weapon Adept")
    sheet = window.dialog
    assert sheet is not None
    form.box("Ability").setCurrentIndex(0)  # Disarm, the first at level 1
    form.box("Weapon type").setCurrentText("1H Sharp")
    assert "1 owned already" in form.summary.text()
    assert sheet.button("Buy").isEnabled()
    sheet.button("Buy").click()
    shown = uses_shown(window, "Weapon Adept 1 (Disarm, 1H Sharp)")
    assert shown.cost.startswith(f"{TIMES}2,")


def uses_shown(window: MainWindow, name: str) -> StepButton:
    """The one entry showing a thing's uses, on the current Weapons page."""
    pages = [
        p
        for p in window.findChildren(SkillPage)
        if p.category == "Weapons and Shields" and p.parent() is not None
    ]
    page = pages[-1]
    page.ensure_loaded()
    found = [b for b in page.findChildren(StepButton) if b.accessibleName() == name]
    assert len(found) == 1  # one entry, however many uses
    return found[0]


def test_one_more_buys_another_use_or_says_why_not(qapp: object, replayer: Replayer):
    """A Through for a Staff, with one Piercing: "one more" is off, saying it
    needs a Piercing; one more Piercing (its own "one more") turns it on, and it
    buys a second Through."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_cp_earned(400)
    piercing = AdeptDetail(ability="Piercing", type=WeaponType.STAFF)
    through = AdeptDetail(ability="Through", type=WeaponType.STAFF)
    session.add(
        skill("Weapon Adept", level=1, detail=piercing),
        skill("Weapon Adept", level=3, detail=through),
    )
    window = MainWindow(session)
    more = step_button(window, "Weapon Adept 3 (Through, Staff): one more")
    assert not more.isEnabled()
    assert "Piercing" in more.toolTip()
    step_button(window, "Weapon Adept 1 (Piercing, Staff): one more").click()
    more = step_button(window, "Weapon Adept 3 (Through, Staff): one more")
    assert more.isEnabled()
    more.click()
    shown = uses_shown(window, "Weapon Adept 3 (Through, Staff)")
    assert shown.cost.startswith(f"{TIMES}2,")


def test_lethal_strike_is_bought_use_by_use(qapp: object, replayer: Replayer):
    """Lethal Strike is one use per purchase: its row has an Add... card with just
    the price (after Dagger Proficiency, which it needs); once it has a use, there's
    nothing else to choose, so no Add..., and "one more" buys the second."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_cp_earned(300)
    session.add(skill("Dagger Proficiency"))
    window = MainWindow(session)
    open_card(window, "Subterfuge", "Lethal Strike")
    assert window.dialog is not None
    window.dialog.button("Buy").click()
    page = next(
        p
        for p in window.findChildren(SkillPage)
        if p.category == "Subterfuge" and p.parent() is not None
    )
    page.ensure_loaded()
    names = [b.accessibleName() for b in page.findChildren(QPushButton)]
    assert "Add Lethal Strike" not in names
    step_button(window, "Lethal Strike: one more").click()
    bought = [
        e
        for e in window.session.character.events
        if isinstance(e, Buy)
        and isinstance(e.purchase, SkillPurchase)
        and e.purchase.skill == "Lethal Strike"
    ]
    assert len(bought) == 2


def test_uses_of_one_thing_are_one_entry(replayer: Replayer, engine: CostEngine):
    """Three Disarms for 1H Sharp, saved under either name of the row, are one
    entry of three uses, with their events, their cost, and the next one priced
    as the replay would price it."""
    disarm = AdeptDetail(ability="Disarm", type=WeaponType.ONE_HANDED_SHARP)
    buys = [
        Buy(purchase=SkillPurchase(skill=name, level=1, detail=disarm))
        for name in ("Weapon Adept", "Weapon Adept (per level)", "Weapon Adept")
    ]
    row = row_of(
        replayer, engine, WARRIOR, "Weapons and Shields", "Weapon Adept", *buys
    )
    assert row.repeated
    [uses] = row.uses
    assert (uses.count, uses.removable) == (3, [1, 2, 3])
    fourth = play(replayer, WARRIOR, *buys, buys[0]).results[-1].cost
    assert uses.next_cost == fourth


def test_a_second_favoured_weapon_of_one_style(qapp: object, replayer: Replayer):
    """With an unnamed 1H Sharp Favoured Weapon, the card offers a second (another
    sword, R242); the same named weapon again is owned already, and the card says a
    second weapon needs its own name."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    session.set_cp_earned(300)
    sword = FavouredDetail(type=WeaponType.ONE_HANDED_SHARP, weapon="Sword")
    session.add(
        skill(
            "Favoured Weapon", detail=FavouredDetail(type=WeaponType.ONE_HANDED_SHARP)
        ),
    )
    window = MainWindow(session)
    form = open_card(window, "Weapons and Shields", "Favoured Weapon")
    sheet = window.dialog
    assert sheet is not None
    form.box("Weapon style").setCurrentText("1H Sharp")
    assert sheet.button("Buy").isEnabled()
    sheet.button("Cancel").click()
    session.remove([len(session.character.events) - 1])
    session.add(skill("Favoured Weapon", detail=sword))
    window.refresh()
    form = open_card(window, "Weapons and Shields", "Favoured Weapon")
    form.box("Weapon style").setCurrentText("1H Sharp")
    assert form.weapon is not None
    form.weapon.setText("Sword")
    assert "Owned already" in form.summary.text()
    assert "its own name" in form.summary.text()


def test_magic_adepts_apply_to_fitting_chains(replayer: Replayer, engine: CostEngine):
    """Skills: Self To Touch is for a self only spell (Flaming Hands), Touch to
    Range for a touch spell (Fire Skin), Extend Range for one at 20' (Fire Dart);
    Swift and Undodgeable are taken as offensive at 20' (Fire Dart; to revisit);
    Instant Cast fits any. With Self To Touch bought for Flaming Hands, Touch to
    Range fits it too, and with that as well, Extend Range."""
    known = [
        casting("Fire", "Fire Dart 2"),
        casting("Fire", "Flaming Hands 2"),
        casting("Fire", "Fire Skin 1"),
    ]

    def fitting(ability: str, *more: Buy) -> list[str]:
        """The chains the ability is offered for."""
        state = play(replayer, MAGE, *known, *more).state
        return [c for _, c in adept_chains(state, engine, "Magic Adept", ability)]

    assert fitting("Self To Touch") == ["Flaming Hands"]
    assert fitting("Touch to Range") == ["Fire Skin"]
    assert fitting("Extend Range") == ["Fire Dart"]
    assert fitting("Swift") == fitting("Undodgeable") == ["Fire Dart"]
    assert fitting("Instant Cast") == ["Fire Dart", "Flaming Hands", "Fire Skin"]

    def hands(ability: str, level: int) -> Buy:
        """A Magic Adept use for Flaming Hands."""
        chain = {"casting_list": "Fire", "chain": "Flaming Hands"}
        return Buy(purchase=adept("Magic Adept", ability, level, **chain))

    to_touch = hands("Self To Touch", 2)
    assert fitting("Touch to Range", to_touch) == ["Flaming Hands", "Fire Skin"]
    both = [to_touch, hands("Touch to Range", 1)]
    assert fitting("Extend Range", *both) == ["Fire Dart", "Flaming Hands"]


def test_enhanced_combination_waits_for_two_masteries(
    replayer: Replayer, engine: CostEngine
):
    """Enhanced Combination's Add... is off until two armour skills are at Mastery
    (R120); then the card offers those armours."""
    row = row_of(replayer, engine, WARRIOR, "Armour", "Enhanced Combination")
    assert row.closed == "needs Mastery in two armour skills first"
    buys = [*armour_skill("Chain", 4), *armour_skill("Plate", 4)]
    replay = play(replayer, WARRIOR.model_copy(update={"cp": 2000}), *buys)
    tab = skill_tab(replay, engine, "Armour")
    enhanced = next(r for r in tab.choice_rows if r.title == "Enhanced Combination")
    assert enhanced.closed is None
    assert armours(replay.state) == ["Chain", "Plate"]


def test_a_background_level_past_mastery_is_listed_by_name(
    replayer: Replayer, engine: CostEngine
):
    """A level the table doesn't have (blocked on its event, e.g. a typo in a file)
    is listed by its purchase's name, to be removed: it crashed the window when
    the Knowledge tab was shown."""
    past = background_level("Riding", 3)
    row = row_of(
        replayer, engine, WARRIOR, "Knowledge", "Background Skills", Buy(purchase=past)
    )
    assert [bought.label for bought in row.bought] == [purchase_name(past)]


def test_the_card_counts_hunter_gatherer_in_background_for_amazons(
    replayer: Replayer, engine: CostEngine
):
    """The card checks free levels as the replay does: an Amazon's Hunter-Gatherer
    counts as in background whatever the background (the card refused it)."""
    townsfolk = next(
        b for b in engine.dataset.backgrounds if "Hunter-Gatherer" not in b.skills
    )
    amazon = Created(
        race="Amazon", classes=["Outrider"], cp=100, background=townsfolk.name
    )
    assert why_not_free(play(replayer, amazon).state, engine, "Hunter-Gatherer") is None


def test_free_background_levels(replayer: Replayer, engine: CostEngine):
    """Backgrounds: 4 free background skill levels up to Rank 10, from the
    character's background's skills: none without a background, none for another
    background's skill, and none once all 4 are taken."""
    background = engine.dataset.backgrounds[0]
    own = background.skills[0]
    other = next(
        n for n in engine.dataset.background_skills if n not in background.skills
    )
    plain = play(replayer, WARRIOR)
    assert why_not_free(plain.state, engine, own) == (
        "free background skills come from the background: choose it first"
    )
    chosen = WARRIOR.model_copy(update={"background": background.name})
    replay = play(replayer, chosen)
    assert why_not_free(replay.state, engine, own) is None
    assert why_not_free(replay.state, engine, other) == (
        f"{other} isn't a {background.name} background skill"
    )
    assert free_background_levels(replay.state) == (4 + 30 // 10, 7)

    young = chosen.model_copy(update={"cp": 20})  # Rank 2: four free levels
    taken = [
        free_background(name, level)
        for name in background.skills[:2]
        for level in (0, 1)
    ]
    full = play(replayer, young, *taken)
    assert free_background_levels(full.state) == (0, 4)
    assert "all 4 free background skill levels" in (
        why_not_free(full.state, engine, own) or ""
    )


def test_the_card_takes_a_free_background_level(qapp: object, replayer: Replayer):
    """With a background chosen, the card offers one of its skills free (ticked):
    taken, it's a free background level on the timeline (no CP), its button says
    "free" (as a ladder's free step does: it said "0 CP"), and it removes it, as a
    bought one's would."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    engine = replayer.engine
    background = engine.dataset.backgrounds[0]
    session.set_background(background.name)
    window = MainWindow(session)
    form = open_card(window, "Knowledge", "Background Skills")
    assert form.box("Skill").currentText() == background.skills[0]
    assert form.free is not None and form.free.isChecked()
    assert "Free" in form.summary.text()
    assert window.dialog is not None
    window.dialog.button("Buy").click()
    last = window.session.character.events[-1]
    assert isinstance(last, GrantFree) and last.source is FreeSource.BACKGROUND
    assert window.session.replay.results[-1].cost == 0
    before = len(window.session.character.events)
    name = purchase_name(last.purchase)
    pill = step_button(window, name)
    assert isinstance(pill, StepButton) and pill.cost_line() == "free"
    step_button(window, name).click()
    assert len(window.session.character.events) == before - 1


def test_one_armour_on_both_layers_opens_enhanced_combination(
    replayer: Replayer, engine: CostEngine
):
    """Chain Mastery on both layers is two armour skills (R120): Enhanced
    Combination's Add... is on (it counted armour names, so stayed off)."""
    buys = [*armour_skill("Chain", 4), *armour_skill("Chain", 4, 2)]
    rich = WARRIOR.model_copy(update={"cp": 2000})
    row = row_of(replayer, engine, rich, "Armour", "Enhanced Combination", *buys)
    assert row.closed is None


def test_a_guild_lists_chain_can_take_an_adept(replayer: Replayer, engine: CostEngine):
    """An Illuminati member's Sun Dart (on the Illuminati's list, which extends
    Light) is offered for a Magic Adept under its own list, and can be bought
    (offered under Light, every one was blocked: Light has no Sun Dart)."""
    member = MAGE.model_copy(update={"joins": GuildJoining(guild="Illuminati")})
    replay = play(replayer, member, casting("Illuminati", "Sun Dart 2"))
    chains = adept_chains(replay.state, engine, "Magic Adept", "Swift")
    assert chains == [("Illuminati", "Sun Dart")]
    detail = AdeptDetail(ability="Swift", casting_list="Illuminati", chain="Sun Dart")
    purchase = SkillPurchase(skill="Magic Adept", level=1, detail=detail)
    step = offer(purchase, "Swift", replay, engine)
    assert not any("has no chain" in block for block in step.blocks)


def test_the_background_summary_follows_the_skill(qapp: object, replayer: Replayer):
    """Picking a skill outside the background unticks Free, and the summary then
    shows its cost, not "Free" (it stayed as it was)."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    background = replayer.engine.dataset.backgrounds[0]
    session.set_background(background.name)
    window = MainWindow(session)
    form = open_card(window, "Knowledge", "Background Skills")
    assert "Free" in form.summary.text()
    other = next(
        n
        for n in replayer.engine.dataset.background_skills
        if n not in background.skills
    )
    form.box("Skill").setCurrentText(other)
    assert form.free is not None and not form.free.isChecked()
    assert "Cost:" in form.summary.text()
    assert "<b>Free</b>" not in form.summary.text()


def test_disable_trap_is_not_a_trap_to_combine(replayer: Replayer, engine: CostEngine):
    """ "Disable Trap is not a trap" (Scouting Lore): with only Disable Trap steps,
    Multitrap has nothing to combine, and a Multitrap with one is blocked."""
    disable = [
        Buy(purchase=trap_purchase(name, engine))
        for name in ("Disable Trap Proficiency", "Disable Trap Specialisation")
    ]
    row = row_of(replayer, engine, WARRIOR, "Subterfuge", "Multitrap", *disable)
    assert row.closed == "needs two traps owned to combine"
    spike = trap_purchase("Spike Trap 5", engine)
    parts = [disable[0].purchase, spike]
    mixed = CombinedPurchase(skill="Multitrap", parts=parts)  # type: ignore[arg-type]
    replay = play(replayer, WARRIOR, *disable, Buy(purchase=spike), Buy(purchase=mixed))
    assert any("combines traps only" in f.message for f in replay.results[-1].findings)


def test_a_background_level_comes_with_the_levels_below(
    qapp: object, replayer: Replayer
):
    """Mastery on the Background Skills card adds Proficiency and Expertise too,
    as a ladder's later step does (user, 2026-12-29), taking the free levels while
    they last: with 2 of 4 left, Proficiency and Expertise are free and Mastery
    costs 5 CP. A level owned already isn't added again."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    background = replayer.engine.dataset.backgrounds[0]
    used, wanted, other = background.skills[:3]
    session.set_background(background.name)
    taken = [background_level(used, level) for level in (0, 1)]
    session.add(*(GrantFree(purchase=p, source=FreeSource.BACKGROUND) for p in taken))
    session.add(Buy(purchase=background_level(other, 0)))
    window = MainWindow(session)
    form = open_card(window, "Knowledge", "Background Skills")
    form.box("Skill").setCurrentText(wanted)
    form.box("Level").setCurrentText("Mastery")
    levels = [background_level(wanted, level) for level in range(3)]
    assert form.events_made() == [
        GrantFree(purchase=levels[0], source=FreeSource.BACKGROUND),
        GrantFree(purchase=levels[1], source=FreeSource.BACKGROUND),
        Buy(purchase=levels[2]),
    ]
    assert "<b>Cost: 5 CP</b>" in form.summary.text()
    assert "free, a background level" in form.summary.text()
    assert form.can_buy()
    form.box("Skill").setCurrentText(other)  # its Proficiency is owned
    assert form.events_made() == [
        GrantFree(purchase=background_level(other, 1), source=FreeSource.BACKGROUND),
        GrantFree(purchase=background_level(other, 2), source=FreeSource.BACKGROUND),
    ]
    assert form.free is not None
    form.free.setChecked(False)
    assert form.events_made() == [
        Buy(purchase=background_level(other, 1)),
        Buy(purchase=background_level(other, 2)),
    ]
    assert window.dialog is not None
    window.dialog.button("Buy").click()
    assert [r.cost for r in window.session.replay.results[-2:]] == [5, 5]


def test_the_card_takes_a_guilds_free_background_levels(
    qapp: object, replayer: Replayer
):
    """An Artisan's "Mastery in a single background skill ... for free" is three
    levels of one skill: Mastery on the card takes all three as the guild's free
    skill, saying what it asks (the skill relevant to their trade)."""
    session = Session.new(replayer, "Wren", "Human", ["Warrior"])
    joining = GuildJoining(guild="Artisans", choices={"artisan_trade": ["Bowyer"]})
    session.join_guild(joining, from_creation=True)
    window = MainWindow(session)
    form = open_card(window, "Knowledge", "Background Skills")
    name = form.box("Skill").currentText()
    form.box("Level").setCurrentText("Mastery")
    levels = [background_level(name, level) for level in range(3)]
    assert form.events_made() == [
        GrantFree(purchase=level, source=FreeSource.GUILD) for level in levels
    ]
    text = form.summary.text()
    assert "<b>Free</b>" in text
    for level in ("Proficiency", "Expertise", "Mastery"):  # each named as a level
        assert f"{level}: free from the Artisans" in text

    assert text.count("relevant to the trade") == 1  # said once, not per level
    assert window.dialog is not None
    window.dialog.button("Buy").click()
    results = window.session.replay.results[-3:]
    assert [(r.cost, r.findings) for r in results] == [(0, [])] * 3


def test_free_background_levels_are_checked_as_the_replay_checks_them(
    qapp: object, replayer: Replayer, engine: CostEngine
):
    """A background level taken free is checked as the replay checks a `GrantFree`
    (no price, no access checks: `Taking.GRANTED`), one bought as bought; a bought
    level that can't be priced shows a dash, never "None CP" or "Free"."""
    background = engine.dataset.backgrounds[0]
    chosen = WARRIOR.model_copy(update={"background": background.name, "cp": 20})
    replay = play(replayer, chosen)
    row = row_of(replayer, engine, chosen, "Knowledge", "Background Skills")
    asked: list[Taking] = []

    def price(
        purchase: Purchase,
        siblings: Sequence[Purchase] = (),
        *,
        taking: Taking = Taking.OFFERED,
    ) -> Step:
        """A step for the purchase: no price for a bought Mastery."""
        asked.append(taking)
        unpriced = taking is Taking.BOUGHT and getattr(purchase, "level", 0) == 2
        return Step(
            label="",
            name=purchase_name(purchase),
            purchase=purchase,
            status=StepStatus.LOCKED if unpriced else StepStatus.AVAILABLE,
            cost=None if unpriced else 5,
            blocks=["not on this race's table"] if unpriced else [],
        )

    form = ChoiceForm(row, replay.state, engine, price)
    form.box("Level").setCurrentText("Mastery")
    assert form.free is not None and form.free.isChecked()
    asked.clear()
    form.events_made()
    assert asked == [Taking.GRANTED] * 3  # 4 free levels left
    form.free.setChecked(False)
    asked.clear()
    form.events_made()
    assert asked == [Taking.BOUGHT] * 3
    text = form.summary.text()
    assert text.startswith(f"<b>Cost: {DASH}</b>")
    assert f"Mastery: {DASH}" in text  # by its level ("Background Skills 2 ...")
    assert "None" not in text and "<b>Free</b>" not in text
    assert not form.can_buy()
