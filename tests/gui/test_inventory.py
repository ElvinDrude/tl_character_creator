"""The inventory edited on the sheet tabs (user, 2026-12-29): the session's item
edits (undone as any change is), the item card, and the Defence and Weapons tabs'
lists, diagram and what-if rows."""

from pathlib import Path

import pytest
from pydantic import ValidationError
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFrame, QLabel, QPushButton, QWidget

from tests.helpers import castings, skill
from tl_character_creator.character import Replayer
from tl_character_creator.character.findings import CharacterCheck
from tl_character_creator.character.inventory import (
    ArmourItem,
    Item,
    ItemCasting,
    ItemKind,
    ShieldItem,
    WeaponFocus,
    WeaponItem,
    WornItem,
)
from tl_character_creator.engine import CostEngine, Severity
from tl_character_creator.gui.defence_page import LocationBox
from tl_character_creator.gui.item_form import ItemForm
from tl_character_creator.gui.session import Session
from tl_character_creator.gui.sheet_page import CaseTable
from tl_character_creator.gui.window import MainWindow
from tl_character_creator.rules.castings import CastingType
from tl_character_creator.rules.equipment import (
    BodyLocation,
    DamageType,
    ItemUse,
    Material,
    Quality,
)

SWORD = WeaponItem(weapon="1H Sword")
CHARGED = ItemCasting(
    casting_list="Fire", entry="Fire Dart 2", use=ItemUse.CHARGED, charges=3
)


def new_session(replayer: Replayer) -> Session:
    """A new Human Warrior."""
    return Session.new(replayer, "Hal", "Human", ["Warrior"])


def test_items_are_added_edited_removed_and_undone(replayer: Replayer):
    """Items are added at the end, edited in place and removed; each is a change
    Undo takes back (the inventory isn't on the timeline)."""
    session = new_session(replayer)
    shield = ShieldItem(area=3)
    session.add_item(SWORD)
    session.add_item(shield)
    named = SWORD.model_copy(update={"name": "Stinger"})
    session.replace_item(0, named)
    assert session.character.inventory == [named, shield]
    session.remove_item(0)
    assert session.character.inventory == [shield]
    assert len(session.character.events) == 1
    session.undo()
    assert session.character.inventory == [named, shield]
    assert session.modified


def test_a_second_dedicated_weapon_is_refused(replayer: Replayer):
    """Only one weapon can be dedicated: the inventory is checked as on loading."""
    session = new_session(replayer)
    dedicated = SWORD.model_copy(update={"dedicated": True})
    session.add_item(dedicated)
    with pytest.raises(ValidationError, match="only one weapon can be dedicated"):
        session.add_item(dedicated)

    assert session.character.inventory == [dedicated]


@pytest.mark.parametrize(
    "item",
    [
        WeaponItem(
            weapon="2H Spear",
            name="Uklor's Revenge",
            quality=Quality.MASTERWORK,
            material=Material.SILVER,
            focus=WeaponFocus.CHOSEN,
            dedicated=True,
            castings=[CHARGED],
        ),
        ArmourItem(
            armour="Chain",
            quality=Quality.LEGENDARY,
            locations=[BodyLocation.CHEST, BodyLocation.LEFT_ARM],
            lower_dexterity_penalty=1,
            lower_casting_penalty=2,
            approved=[CharacterCheck.ARMOUR_QUALITY],
        ),
        ShieldItem(area=5.5, quality=Quality.SUPERIOR),
        WornItem(name="Ring of Strength", castings=[CHARGED]),
    ],
)
def test_an_item_edited_comes_back_the_same(
    qapp: object, engine: CostEngine, item: Item
):
    """The card shows every field of an item being edited: unchanged, it gives the
    same item back (with the warnings approved on it)."""
    form = ItemForm(item.kind, engine.dataset, item)
    assert form.item_made() == item


@pytest.mark.parametrize(
    "item",
    [
        WornItem(
            name="Ring", castings=[CHARGED.model_copy(update={"entry": "Fire Dart 99"})]
        ),
        WornItem(
            name="Ring", castings=[CHARGED.model_copy(update={"casting_list": "Firee"})]
        ),
        WeaponItem(weapon="Claws"),
    ],
)
def test_a_value_the_card_doesnt_offer_is_kept(
    qapp: object, engine: CostEngine, item: Item
):
    """A saved value the card's lists don't offer (a casting or list the rules data
    doesn't have, claws) is shown and kept as it was: Save swapped it for the
    list's first (e.g. Fire Dart 99 became Fire Dart 2, Claws became Fist)."""
    form = ItemForm(item.kind, engine.dataset, item)
    assert form.item_made() == item


def test_armour_needs_a_location(qapp: object, engine: CostEngine):
    """Armour covering nothing is incomplete; its quality's bonus can be spent on
    lowering its penalties only up to what the quality gives (none for Standard)."""
    form = ItemForm(ItemKind.ARMOUR, engine.dataset)
    assert form.item_made() is None
    form.covers[BodyLocation.HEAD].setChecked(True)
    assert form.item_made() == ArmourItem(armour="Fur", locations=[BodyLocation.HEAD])
    assert form.lower_dexterity is not None and form.quality is not None
    assert not form.lower_dexterity.isEnabled()
    form.quality.setCurrentText(Quality.MASTERWORK)
    assert (form.lower_dexterity.isEnabled(), form.lower_dexterity.maximum()) == (
        True,
        2,
    )


def test_a_worn_item_needs_a_name_and_a_casting(qapp: object, engine: CostEngine):
    """Something worn for its castings needs a name and at least one casting; only
    a Charged casting has charges."""
    form = ItemForm(ItemKind.WORN, engine.dataset)
    form.name.setText("Amulet")
    assert form.item_made() is None
    row = form.castings.add_row()
    row.casting_list.setCurrentText("Fire")
    row.entry.setCurrentText("Fire Dart 2")
    assert not row.charges.isEnabled()
    row.use.setCurrentText(ItemUse.CHARGED)
    row.charges.setValue(3)
    assert form.item_made() == WornItem(name="Amulet", castings=[CHARGED])
    form.name.setText("")
    assert form.item_made() is None


def test_dedicated_only_once(qapp: object, engine: CostEngine):
    """With another weapon dedicated, the box is off and says why."""
    form = ItemForm(ItemKind.WEAPON, engine.dataset, dedicated_elsewhere=True)
    assert form.dedicated is not None
    assert not form.dedicated.isEnabled()
    assert "only one" in form.dedicated.toolTip()


def test_claws_arent_offered(qapp: object, engine: CostEngine):
    """Claws come from Claw Hand, not the inventory."""
    form = ItemForm(ItemKind.WEAPON, engine.dataset)
    assert form.kind_box is not None
    names = [form.kind_box.itemText(i) for i in range(form.kind_box.count())]
    assert "Claws" not in names
    assert "1H Sword" in names


@pytest.fixture
def window(qapp: object, replayer: Replayer) -> MainWindow:
    """A window on a new Warrior, showing the Weapons tab."""
    window = MainWindow(new_session(replayer))
    window.sheet_tabs.setCurrentWidget(window.weapons)
    window.show()  # a sheet page is built once shown
    return window


def test_picked_rows_move_with_their_items(window: MainWindow):
    """A weapon's picked row stays with the weapon when an earlier item is taken
    out (it moved onto the weapon after it), and goes with its own weapon."""
    first, second = WeaponItem(weapon="1H Sword"), WeaponItem(weapon="Dagger")
    for item in (first, second, WeaponItem(weapon="Staff")):
        window.session.add_item(item)

    window.refresh()
    sharp = DamageType.SHARP
    window.weapons.chosen = {(1, sharp): 2, (2, sharp): 1}
    window.weapons.remove_item.emit(0)
    assert window.weapons.chosen == {(0, sharp): 2, (1, sharp): 1}
    window.weapons.remove_item.emit(0)
    assert window.weapons.chosen == {(0, sharp): 1}


def test_another_character_is_shown_afresh(
    window: MainWindow, replayer: Replayer, tmp_path: Path
):
    """Opening another character forgets how the sheet was shown (a filter, the
    armour row, the weapons' rows): they carried over (e.g. "Nothing matches.")."""
    other = tmp_path / "other.yaml"
    new_session(replayer).save(other)
    window.spells.wanted = CastingType.ARMOURING
    window.spells.compact = True
    window.defence.chosen = 1
    window.weapons.chosen = {(0, DamageType.SHARP): 1}
    window.open_file(other)
    assert (window.spells.wanted, window.spells.compact) == (None, False)
    assert window.defence.chosen == 0
    assert window.weapons.chosen == {}


def test_show_scrolls_to_an_item_on_a_tab_rebuilt_when_shown(
    window: MainWindow,
):
    """Show on an item low on the Defence tab, hidden since a change: the tab is
    rebuilt as it's shown, and the item is scrolled to once it's laid out (the old
    scroll position was put back over it)."""
    for number in range(14):
        window.session.add_item(WornItem(name=f"Ring {number}", castings=[CHARGED]))

    window.fit_to(QRect(0, 0, 1700, 800))
    window.refresh()
    window.session.rename("Hal")
    window.refresh()  # Defence (hidden behind Weapons) waits to be rebuilt
    window.show_item(13)
    QApplication.processEvents()
    page = window.defence
    row = next(f for f in page.findChildren(QFrame) if f.property("item") == 13)
    top = row.mapTo(page.viewport(), QPoint(0, 0)).y()
    assert 0 <= top < page.viewport().height()


def click(page: QWidget, name: str) -> None:
    """Click a button on a page (or panel) by its accessible name."""
    buttons = page.findChildren(QPushButton)
    next(b for b in buttons if b.accessibleName() == name).click()


def test_a_weapon_is_added_edited_and_removed(window: MainWindow):
    """Add weapon... opens the card, and Add puts the weapon in the inventory, with a
    card of its own; Edit... saves the changes in its place; Remove takes it out."""
    click(window.weapons, "Add weapon")
    sheet = window.dialog
    assert sheet is not None
    form = sheet.findChild(ItemForm)
    assert form is not None and form.kind_box is not None
    form.kind_box.setCurrentText("1H Sword")
    sheet.button("Add").click()
    assert window.session.character.inventory == [SWORD]
    names = [f.accessibleName() for f in window.weapons.findChildren(QFrame)]
    assert "1H Sword" in names
    click(window.weapons, "Edit 1H Sword")
    sheet = window.dialog
    assert sheet is not None
    form = sheet.findChild(ItemForm)
    assert form is not None
    form.name.setText("Stinger")
    sheet.button("Save").click()
    assert window.session.character.inventory == [
        SWORD.model_copy(update={"name": "Stinger"})
    ]
    click(window.weapons, "Remove Stinger (1H Sword)")
    assert window.session.character.inventory == []


def test_add_waits_for_a_complete_item(window: MainWindow):
    """Armour covering nothing can't be added."""
    window.sheet_tabs.setCurrentWidget(window.defence)
    click(window.defence, "Add armour")
    sheet = window.dialog
    assert sheet is not None
    form = sheet.findChild(ItemForm)
    assert form is not None
    assert not sheet.button("Add").isEnabled()
    form.covers[BodyLocation.CHEST].setChecked(True)
    assert sheet.button("Add").isEnabled()


def location(window: MainWindow, where: BodyLocation) -> LocationBox:
    """A location's box on the Defence tab's diagram."""
    return window.defence.diagram[where]


def test_a_location_opens_to_show_its_make_up(window: MainWindow):
    """Clicking a location shows how its protection is made up; again hides it."""
    window.session.add_item(
        ArmourItem(armour="Leather", locations=[BodyLocation.CHEST])
    )
    window.refresh()
    window.sheet_tabs.setCurrentWidget(window.defence)

    def details() -> list[str]:
        """The make-up cards shown."""
        frames = window.defence.findChildren(QFrame)
        return [f.objectName() for f in frames if f.objectName() == "detail"]

    assert details() == []
    QTest.mouseClick(location(window, BodyLocation.CHEST), Qt.MouseButton.LeftButton)
    assert details() == ["detail"]
    assert "make-up shown" in location(window, BodyLocation.CHEST).accessibleName()
    QTest.keyClick(location(window, BodyLocation.CHEST), Qt.Key.Key_Space)
    assert details() == []


def test_a_what_if_row_is_shown_on_the_diagram(qapp: object, replayer: Replayer):
    """Picking an Earth Mage's Iron Skin 4 row shows its protection on the diagram,
    in place of the armour as worn."""
    session = Session.new(replayer, "Wren", "Human", ["Mage"])
    session.set_cp_earned(2000)
    session.add(*castings("Earth", "Mend (T)", "Iron Skin 2", "Iron Skin 4"))
    window = MainWindow(session)
    window.show()
    chest = location(window, BodyLocation.CHEST).accessibleName()
    assert chest.startswith("Chest: 0 Normal")
    table = window.defence.findChild(CaseTable)
    assert table is not None
    table.selectRow(1)
    chest = location(window, BodyLocation.CHEST).accessibleName()
    assert chest.startswith("Chest: 4 Normal")


def test_a_what_if_table_keeps_the_focus_as_rows_are_picked(
    qapp: object, replayer: Replayer
):
    """Down in a what-if table picks the next row, and the table (built again)
    keeps the focus, so Down goes on to the row after (the focus went to a tab)."""
    session = Session.new(replayer, "Wren", "Human", ["Mage"])
    session.set_cp_earned(2000)
    session.add(*castings("Earth", "Mend (T)", "Iron Skin 2", "Iron Skin 4"))
    window = MainWindow(session)
    window.show()
    assert QTest.qWaitForWindowActive(window)
    table = window.defence.findChild(CaseTable)
    assert table is not None
    table.setFocus()
    QTest.keyClick(table, Qt.Key.Key_Down)
    again = window.defence.findChild(CaseTable)
    assert again is not None and QApplication.focusWidget() is again
    QTest.keyClick(again, Qt.Key.Key_Down)
    picked = window.defence.findChild(CaseTable)
    assert picked is not None
    assert picked.selectionModel().selectedRows()[0].row() == 2


def test_a_hidden_tab_is_built_when_shown(window: MainWindow):
    """After a change, the tab in view is rebuilt; another waits until it's shown."""
    window.session.add_item(SWORD)
    window.refresh()
    assert window.defence.stale
    assert not window.weapons.stale
    window.sheet_tabs.setCurrentWidget(window.defence)
    assert not window.defence.stale


GREEDY = ArmourItem(
    armour="Chain",
    quality=Quality.SUPERIOR,
    locations=[BodyLocation.CHEST],
    lower_dexterity_penalty=1,
    lower_casting_penalty=1,
)
"""Superior armour spending 2 of its quality's 1."""


def test_an_items_warning_is_approved_on_it(replayer: Replayer):
    """Approving a warning about an item saves it on the item (one change, undone
    as any); withdrawing takes it off."""
    session = new_session(replayer)
    session.add_item(GREEDY)
    session.approve_item(0, "armour_quality")
    assert session.character.inventory[0].approved == [CharacterCheck.ARMOUR_QUALITY]
    session.withdraw_item(0, "armour_quality")
    assert session.character.inventory[0].approved == []
    session.undo()
    assert session.character.inventory[0].approved == [CharacterCheck.ARMOUR_QUALITY]


def test_item_warnings_are_findings_to_approve(window: MainWindow):
    """An item's warning is in the findings with the item as its title (user,
    2026-12-29): Approve saves it on the item and lists it as approved, Withdraw
    takes it back; Show shows the item's row on its sheet tab."""
    window.session.add_item(GREEDY)
    window.refresh()
    panel = window.findings_panel
    message = f"{GREEDY.label()}: spends 2 of its quality's 1"
    assert panel.severities() == [Severity.WARNING]
    click(panel, f"Show: {message}")
    assert window.sheet_tabs.currentWidget() is window.defence
    click(panel, f"Approve: {message}")
    assert window.session.character.inventory[0].approved == [
        CharacterCheck.ARMOUR_QUALITY
    ]
    assert panel.severities() == []
    assert "1 approved" in panel.bar_text()
    click(panel, f"Withdraw: {message}")
    assert panel.severities() == [Severity.WARNING]


def test_a_third_layer_is_refused_on_the_card(window: MainWindow):
    """Two pieces already on the chest: a third there can't be added (at most two
    layers a location), so Add is off and the card says why (it raised an error,
    user, 2026-12-29); one on the arms can."""
    chest = [BodyLocation.CHEST]
    window.session.add_item(ArmourItem(armour="Leather", locations=chest))
    window.session.add_item(ArmourItem(armour="Banded", locations=chest))
    window.refresh()
    window.sheet_tabs.setCurrentWidget(window.defence)
    click(window.defence, "Add armour")
    sheet = window.dialog
    assert sheet is not None
    form = sheet.findChild(ItemForm)
    assert form is not None and form.kind_box is not None
    form.kind_box.setCurrentText("Plate")
    form.covers[BodyLocation.CHEST].setChecked(True)
    assert not sheet.button("Add").isEnabled()
    assert form.problem.isVisibleTo(form)
    assert form.problem.text().startswith("more than 2 layers on the Chest")
    form.covers[BodyLocation.CHEST].setChecked(False)
    form.covers[BodyLocation.LEFT_ARM].setChecked(True)
    assert sheet.button("Add").isEnabled()
    assert not form.problem.isVisibleTo(form)
    sheet.button("Add").click()
    assert len(window.session.character.inventory) == 3


def test_a_location_shows_effective_dexterity(qapp: object, replayer: Replayer):
    """Each location shows its Normal protection, then effective Dexterity and Power
    ("10", "+2 Dex +3 Power": user, 2026-12-29): unskilled Leather gives 1, and
    Dexterity 4, less its Dexterity Penalty (4) after Manoeuvre in Armour 1, leaves
    1."""
    session = new_session(replayer)
    session.set_cp_earned(800)
    session.add(*(skill("Dexterity (per level)", n) for n in range(1, 5)))
    session.add(skill("Manoeuvre in Armour (per level)", 1))
    session.add_item(ArmourItem(armour="Leather", locations=list(BodyLocation)))
    window = MainWindow(session)
    window.show()
    chest = location(window, BodyLocation.CHEST)
    assert chest.accessibleName().startswith("Chest: 1 Normal, 1 Dexterity,")
    texts = [label.text() for label in chest.findChildren(QLabel)]
    assert texts == ["Chest", "1", "+1 Dex"]
