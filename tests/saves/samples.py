"""Sample characters for the save tests: one with an event of every type and an
item of every kind (not a legal character: it's for saving, reading back and
fuzzing), and a small one that replays without problems."""

from datetime import date

from tests.helpers import adept, background, piece, ritual, weapon_skill
from tl_character_creator.character import (
    AdeptSkill,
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
    FreeSource,
    GainCreatedCasting,
    GainHeroAbility,
    GainInfluence,
    GiftOfWealth,
    GrantFree,
    GuildJoining,
    HeroAbility,
    HeroAbilityBoon,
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
    RestorationOfTheSpirit,
    SpecialTuition,
    SpendCP,
    SpendFavour,
    SpendMP,
    ThresholdIncrease,
    Tuition,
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
    ArmourDetail,
    ArmourPairDetail,
    CastingPurchase,
    ChoiceValue,
    CombinedPurchase,
    CreatedCasting,
    FavouredDetail,
    SkillPurchase,
    StatPurchase,
    TrapDetail,
)
from tl_character_creator.rules.companions import CompanionAbility
from tl_character_creator.rules.equipment import BodyLocation, ItemUse
from tl_character_creator.rules.favour import TuitionKind
from tl_character_creator.rules.stats import Stat
from tl_character_creator.rules.weapons import WeaponType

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
        path="Justice",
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
    Buy(
        purchase=adept(
            "Magic Adept", "Self to Touch", casting_list="Fire", chain="Fire Dart"
        )
    ),
    Buy(
        purchase=SkillPurchase(
            skill="Chain Proficiency", detail=ArmourDetail(layer=2, label="Helm")
        )
    ),
    Buy(
        purchase=SkillPurchase(
            skill="Enhanced Combination",
            detail=ArmourPairDetail(armours=("Furs/Leather", "Chain")),
        )
    ),
    Buy(
        purchase=SkillPurchase(
            skill="Create Trap", level=2, detail=TrapDetail(trap="Spike Trap 15")
        )
    ),
    ritual("Fire", 1),
    Buy(
        purchase=CastingPurchase(casting_list="Fire", entry="Ignite", order_list="Fire")
    ),
    GrantFree(purchase=background("Climbing"), source=FreeSource.BACKGROUND),
    LeaveGuild(),
    JoinGuild(guild="Towers"),
    MakeChoice(choice="specialised_chain", value=ChoiceValue(skill="Enhance Mana")),
    MakeChoice(choice="pathfinder_weapon_chain", option="Dagger"),
    MakeChoice(
        choice="towers_specialised_chain",
        value=ChoiceValue(casting_list="Fire", chain="Fire Dart"),
    ),
    Promoted(title="Corporal", bought=True),
    Demoted(title="Private"),
    Refocus(old=FAVOURED, new=FAVOURED.model_copy(update={"weapon": "Spare"})),
    ChangePath(path="Justice"),
    ReduceSurcharge(casting_list="Earth"),
    ReduceSurcharge(casting_list="Air", guild_rank=30),
    SpendCP(cp=5, note="Trigger Trap"),
    AdjustFavour(amount=-1),
    SpendFavour(boon=ThresholdIncrease(stat=Stat.MANA)),
    SpendFavour(boon=BackgroundApprenticeship(skill="Cooking")),
    SpendFavour(boon=SpecialTuition(opens=[ChoiceValue(text="Potion")])),
    SpendFavour(boon=GiftOfWealth(item="Sword", favour=2, equipment=True)),
    SpendFavour(boon=RestorationOfTheSpirit(influence="Kiss of Chaos")),
    SpendFavour(
        boon=HeroAbilityBoon(ability=HeroAbility(name="Untold", text="Agreed"))
    ),
    SpendFavour(
        boon=AdeptSkill(
            purchase=adept(
                "Weapon Adept", "Through", type=WeaponType.TWO_HANDED_POLEARM
            )
        )
    ),
    SpendFavour(
        boon=Tuition(
            tuition=TuitionKind.ARCANE,
            purchases=[SkillPurchase(skill="Ambidexterity")],
        )
    ),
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
        casting=CreatedCasting(
            casting_list="Fire", name="Ember 2", level=3, follows="Ember"
        ),
        effect="Sets a target alight",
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
