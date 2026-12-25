"""Character sheets written by hand: a simple YAML summary of a character.

Club members' characters are transcribed into this format (see
`tests/characters/README.md`) and checked against the cost engine: every line's
recorded cost is compared with the engine's price.

A purchase line reads `<what>: <cost>`:

- `Ambidexterity: 5`, `Recognise Creature Specialisation: 1` - one purchase.
- `Dagger Proficiency to Mastery: 30`, `Dexterity 1 to 4: 60` - every step or level in
  the range, for sheets that record a chain's total.
- `Enhance Life 1 to 33: 45` - points 1 to 33 of a threshold stat.
- `Magic Ritual (Fire) 0 to 2: 27`, `Create Trap 2 (Spike Trap 15): 6` - the list
  for school / Sect skills in brackets, or just a description.
- What exactly is bought, in brackets (purchase identity; parts separated by commas):
  - weapon steps and Subdue: the weapon type, `1H Weapon (Sharp) Proficiency`,
    `Subdue Proficiency (1H Blunt)`;
  - armour steps: an optional label (a note) and the layer, `Plate (layer 2)
    Proficiency` (a second line for the same armour step is its second layer);
  - `Enhanced Combination (Furs/Leather & Chain)`;
  - Adepts: the ability, then a weapon type or one of the character's own chains,
    `Weapon Adept 3 (Through, 2H Polearm)`, `Magic Adept 2 (Self to Touch, Fire Dart)`;
  - `Favoured Weapon (Uklor's Revenge, 1H Blunt)`: the weapon and its type;
  - `Background Skills (Climbing)`.
- `Multicast (Fire Dart 6 + Ignite): 10` - the combined castings, which must be among
  the character's own spells / miracles.

A Barbarian's Fetch / Spirit Guide improvements go under `companion:`, as `<ability>
<n>: <cost>`: the new level (`Toughness 3: 27`), the points bought (`Life Points 5:
10`) or a new spell slot's level (`Spells 0: 2`).

The cost may be `~` (unknown), or a mapping `{cost: 5, note: "...", free: true}`;
`free: true` marks a skill granted for nothing (e.g. by a guild), which isn't priced,
and `differs: <reason>` explains a cost known to differ from the app's.
"""

from __future__ import annotations

import difflib
import re
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..engine import (
    CastingPurchase,
    CombinedPurchase,
    GuildMembership,
    PricingContext,
    Purchase,
    SkillPurchase,
    StatPurchase,
    ThresholdStat,
)
from ..engine.context import THRESHOLD_SKILLS
from ..engine.details import (
    AdeptDetail,
    ArmourDetail,
    ArmourPairDetail,
    BackgroundDetail,
    Detail,
    DetailKind,
    FavouredDetail,
    TrapDetail,
    WeaponDetail,
    chain_and_step,
    detail_kind,
)
from ..rules.companions import CompanionAbility
from ..rules.dataset import DataSet
from ..rules.formulas import Variable
from ..rules.models import Race
from ..rules.names import MASTERY_STEPS, chain_name, skill_base_name
from ..rules.paths import principles
from ..rules.skill_names import SkillName, chain_step
from ..rules.weapons import WeaponType, weapon_types


class _Model(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Line(_Model):
    """One purchase line as written: its text and recorded cost."""

    text: str
    cost: int | None = None
    """The cost written on the sheet (None: not recorded)."""
    note: str | None = None
    free: bool = False
    """Granted for nothing (e.g. a guild's free skill): not priced."""
    differs: str | None = None
    """Why the recorded cost is known to differ from the app's (a mistake on the
    sheet, an old cost, an off-rules adjustment, ...)."""


def _lines(value: object) -> list[Line]:
    """Read a list of `- <text>: <cost>` entries."""
    if value is None:
        return []

    if not isinstance(value, list):
        raise ValueError("expected a list of '- <purchase>: <cost>' lines")

    lines: list[Line] = []
    for item in value:  # pyright: ignore[reportUnknownVariableType]
        if isinstance(item, str):
            lines.append(Line(text=item))
            continue

        if not isinstance(item, dict) or len(item) != 1:  # pyright: ignore[reportUnknownArgumentType]
            raise ValueError(f"expected '- <purchase>: <cost>', not {item!r}")

        [(text, detail)] = item.items()  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
        if isinstance(detail, dict):
            lines.append(Line(text=str(text), **detail))  # pyright: ignore[reportUnknownArgumentType]
        else:
            lines.append(Line(text=str(text), cost=detail))  # pyright: ignore[reportUnknownArgumentType]

    return lines


class Sheet(_Model):
    """A character sheet file."""

    name: str
    source: str | None = None
    """Where it was transcribed from."""
    race: str
    class_: str = Field(alias="class")
    """One class, or two as "Warrior/Scout"."""
    guild: str | None = None
    guild_rank: int | None = None
    guild_subtype: str | None = None
    guild_choices: dict[str, str | list[str]] = Field(
        default_factory=dict[str, str | list[str]]
    )
    cp: int | None = None
    """Total CP earned (Rank x 10)."""
    bonus_cp: int = 0
    """Extra CP to spend that don't count towards Rank (e.g. Defender ranks)."""
    schools: list[str | list[str]] = Field(default_factory=list[str | list[str]])
    """School order, primary first; schools learnt together share a list
    (`[Fire, [Earth, Air], Light]`)."""
    path: str | None = None
    sects: list[str | list[str]] = Field(default_factory=list[str | list[str]])
    """Sect order, for the Path of Nature."""
    notes: str | None = None
    skills: list[Line] = Field(default_factory=list[Line])
    spells: dict[str, list[Line]] = Field(default_factory=dict[str, list[Line]])
    miracles: dict[str, list[Line]] = Field(default_factory=dict[str, list[Line]])
    companion: list[Line] = Field(default_factory=list[Line])
    """A Witch Doctor's Fetch / Shaman's Spirit Guide improvements."""
    other: list[Line] = Field(default_factory=list[Line])
    """Things the app can't price yet (Hero abilities, wish lists, ...)."""

    model_config = ConfigDict(frozen=True, extra="forbid", populate_by_name=True)

    @field_validator("skills", "companion", "other", mode="before")
    @classmethod
    def _read_lines(cls, value: object) -> list[Line]:
        """Read `- <purchase>: <cost>` lines."""
        return _lines(value)

    @field_validator("spells", "miracles", mode="before")
    @classmethod
    def _read_castings(cls, value: object) -> dict[str, list[Line]]:
        """Read `{list name: [lines]}`."""
        if value is None:
            return {}

        if not isinstance(value, dict):
            raise ValueError("expected '<list name>:' followed by its lines")

        return {str(k): _lines(v) for k, v in value.items()}  # pyright: ignore[reportUnknownVariableType,reportUnknownArgumentType]

    @property
    def classes(self) -> list[str]:
        """The class, or the two classes of a multi-class."""
        return [c.strip() for c in self.class_.split("/")]

    def context(self) -> PricingContext:
        """The engine context for this character."""
        guild = None
        if self.guild is not None:
            guild = GuildMembership(
                guild=self.guild,
                guild_rank=self.guild_rank or 1,
                subtype=self.guild_subtype,
                choices={
                    k: [v] if isinstance(v, str) else v
                    for k, v in self.guild_choices.items()
                },
            )

        cp = self.cp or 20
        return PricingContext(
            race=self.race,
            classes=self.classes,
            rank=cp // 10,
            cp_spent=cp,
            guild=guild,
            casting_order=self.casting_order(),
        )

    def casting_order(self) -> dict[str, int]:
        """List name -> order surcharge, from the schools, Path and Sects."""
        order: dict[str, int] = {}
        for sequence in (self.schools, self.sects):
            for surcharge, step in enumerate(sequence):
                for name in [step] if isinstance(step, str) else step:
                    order[name] = surcharge

        if self.path is not None and self.path != "Nature":
            order[self.path] = 0
            for principle in principles(self.path):
                if principle != self.path:
                    order[principle] = 1

        return order


def load_sheet(path: Path) -> Sheet:
    """Read one character sheet file."""
    with path.open(encoding="utf-8") as f:
        data: Any = yaml.safe_load(f)

    return Sheet.model_validate(data)


# Reading purchase lines ------------------------------------------------------------

_DETAIL = re.compile(r"\s*\(([^()]*)\)")
_LEVELS = re.compile(r"(?P<name>.+?)\s+(?P<first>\d+)(?:\s+to\s+(?P<last>\d+))?")
_STEP_NAMES = sorted(MASTERY_STEPS, key=len, reverse=True)


class SheetError(ValueError):
    """A line that can't be read as purchases."""


_COMPANION_LINE = re.compile(r"(.+?)\s+(\d+)")


def companion_improvement(text: str) -> tuple[CompanionAbility, int]:
    """A `companion:` line's ability and number (level, points or slot level)."""
    match = _COMPANION_LINE.fullmatch(text.strip())
    if match is None:
        raise SheetError(f"{text!r}: expected '<ability> <level or points>'")

    try:
        ability = CompanionAbility(match.group(1))
    except ValueError:
        names = ", ".join(a.value for a in CompanionAbility)
        raise SheetError(f"{text!r}: no companion ability (one of {names})") from None

    return ability, int(match.group(2))


def companion_price(text: str, sheet: Sheet, dataset: DataSet) -> int:
    """The table's price for a `companion:` line."""
    ability, level = companion_improvement(text)
    for class_name in sheet.classes:
        companion = dataset.companion(class_name)
        row = companion.row(ability) if companion is not None else None
        if row is not None:
            return row.price(level)

    raise SheetError(f"{text!r}: a {sheet.class_} has no companion with {ability}")


def skill_purchases(text: str, sheet: Sheet, race: Race) -> list[Purchase]:
    """The purchases one skill line stands for."""
    details = _DETAIL.findall(text)
    bare = " ".join(_DETAIL.sub("", text).split())
    detail = details[0].strip() if details else None

    # A chain: "<chain> <step>" or "<chain> <step> to <step>".
    for last in _STEP_NAMES:
        if not bare.lower().endswith(" " + last.lower()):
            continue

        head = bare[: -len(last) - 1]
        first = last
        for step in _STEP_NAMES:
            if head.lower().endswith(f" {step.lower()} to"):
                first = step
                head = head[: -len(step) - 4]
                break

        chain = _chain_name(head, race)
        if chain is None:
            continue

        steps = MASTERY_STEPS[
            MASTERY_STEPS.index(first) : MASTERY_STEPS.index(last) + 1
        ]
        what = purchase_detail(f"{chain} Proficiency", detail, sheet, race)
        return [SkillPurchase(skill=chain_step(chain, s), detail=what) for s in steps]

    # Levels: "<skill> <n>" or "<skill> <n> to <m>".
    match = _LEVELS.fullmatch(bare)
    if match and _skill_name(match["name"], race) is not None:
        name = _skill_name(match["name"], race)
        assert name is not None
        first = int(match["first"])
        last = int(match["last"] or first)
        if last < first:
            raise SheetError(f"{text!r}: the range goes down")

        return [
            _level_purchase(name, n, detail, sheet, race)
            for n in range(first, last + 1)
        ]

    name = _skill_name(bare, race)
    if name is None:
        raise SheetError(f"{text!r}: unknown skill{_suggest(bare, race)}")

    row = race.skill(name)
    if any(isinstance(f, Variable) for f in row.costs.values()):
        return [_combined(name, detail, sheet, text)]

    runes = skill_base_name(name).startswith("Read/Write")
    return [
        SkillPurchase(
            skill=name,
            detail=purchase_detail(name, detail, sheet, race),
            casting_list=detail if runes else None,
        )
    ]


def _level_purchase(
    name: str, level: int, detail: str | None, sheet: Sheet, race: Race
) -> Purchase:
    """One level (or threshold point) of a skill."""
    for stat, skill in THRESHOLD_SKILLS.items():
        if skill_base_name(name) == skill:
            return StatPurchase(stat=ThresholdStat(stat), bought_before=level - 1)

    base = skill_base_name(name)
    casting_list = None
    count = None
    if base in (
        SkillName.MAGIC_RITUAL,
        SkillName.ENCHANT_ITEM,
        SkillName.RELIGIOUS_CEREMONY,
        SkillName.CONSECRATE_ITEM,
    ):
        if detail is None:
            raise SheetError(
                f"{name} {level}: say which list, e.g. '{base} (Fire) {level}'"
            )

        casting_list = detail
        if base in (SkillName.RELIGIOUS_CEREMONY, SkillName.CONSECRATE_ITEM):
            count = len(principles(detail))

    return SkillPurchase(
        skill=name,
        level=level,
        casting_list=casting_list,
        principles=count,
        detail=purchase_detail(name, detail, sheet, race),
    )


def _combined(name: str, detail: str | None, sheet: Sheet, text: str) -> Purchase:
    """Multicast / Combined Prayer: parts found among the character's castings."""
    if detail is None:
        raise SheetError(f"{text!r}: list the combined castings, e.g. '{name} (A + B)'")

    parts: list[CastingPurchase | SkillPurchase] = []
    for part in (p.strip() for p in detail.split("+")):
        found = [
            CastingPurchase(casting_list=list_name, entry=line.text)
            for lists in (sheet.spells, sheet.miracles)
            for list_name, lines in lists.items()
            for line in lines
            if line.text.lower() == part.lower()
        ]
        if not found:
            raise SheetError(f"{text!r}: {part!r} isn't among the character's castings")

        parts.append(found[0])

    return CombinedPurchase(skill=name, parts=parts)


def casting_purchase(list_name: str, text: str, dataset: DataSet) -> CastingPurchase:
    """A spell / miracle line (case-insensitive entry name)."""
    casting_list = dataset.casting_list(list_name)
    names = [e.name for line in casting_list.lines for e in line.entries]
    for name in names:
        if name.lower() == text.strip().lower():
            return CastingPurchase(casting_list=list_name, entry=name)

    close = difflib.get_close_matches(text, names, n=3, cutoff=0.6)
    hint = f" (did you mean {', '.join(close)}?)" if close else ""
    raise SheetError(f"{list_name}: unknown casting {text!r}{hint}")


# Details in brackets --------------------------------------------------------------


def purchase_detail(
    name: str, text: str | None, sheet: Sheet, race: Race
) -> Detail | None:
    """The detail a bracket gives a skill line (None: none, or it says nothing the
    row needs, so the replay warns). See the module docstring for the forms."""
    kind = detail_kind(name)
    if kind is None or text is None:
        return None

    parts = [p.strip() for p in text.split(",") if p.strip()]
    if kind is DetailKind.ARMOUR:
        layer = next((p for p in parts if re.fullmatch(r"layer [12]", p.lower())), None)
        label = ", ".join(p for p in parts if p != layer) or None
        return ArmourDetail(layer=int(layer[-1]) if layer else 1, label=label)

    if kind is DetailKind.ARMOUR_PAIR:
        armours = [a.strip() for a in re.split(r"&| and ", text)]
        return ArmourPairDetail(armours=(armours[0], armours[-1]))

    if kind is DetailKind.BACKGROUND:
        return BackgroundDetail(name=text)

    if kind is DetailKind.TRAP:
        return TrapDetail(trap=text)

    base = skill_base_name(name)
    if kind is DetailKind.ADEPT:
        return _adept_detail(base, parts, sheet, race)

    step = chain_and_step(base)
    chain = step[0] if step else None
    weapon_type = _weapon_type(chain, parts, race)
    if kind is DetailKind.WEAPON:
        return WeaponDetail(type=weapon_type) if weapon_type else None

    if weapon_type is None:
        raise SheetError(
            f"{name} ({text}): say the weapon type, e.g. "
            f"'{base} (Masterwork Sword, 1H Sharp)'"
        )

    rest = [p for p in parts if _weapon_type(None, [p], race) is None]
    return FavouredDetail(type=weapon_type, weapon=", ".join(rest) or None)


def _weapon_type(chain: str | None, parts: list[str], race: Race) -> WeaponType | None:
    """The weapon type named in a bracket's parts: a type ("1H Sharp"), a chain with
    one type ("Dagger"), or a chain (given or named) plus "Sharp", "Blunt" or
    "Polearm" ("1H Weapon (Sharp) Proficiency")."""
    for part in parts:
        for weapon_type in WeaponType:
            if part.lower() == weapon_type.value.lower():
                return weapon_type

    named = [c for p in parts if (c := _chain_name(p, race)) is not None]
    chain = chain or (named[0] if named else None)
    types = weapon_types(chain) if chain else []
    if len(types) == 1:
        return types[0]

    words = {w.lower() for p in parts for w in p.split()}
    return next((t for t in types if t.value.split()[-1].lower() in words), None)


def _adept_detail(
    base: str, parts: list[str], sheet: Sheet, race: Race
) -> AdeptDetail | None:
    """An Adept line's ability, plus a weapon type (Weapon Adept) or a chain of the
    character's own castings (Magic / Miracle Adept)."""
    if not parts:
        return None

    ability, rest = parts[0], parts[1:]
    if base == SkillName.WEAPON_ADEPT:
        return AdeptDetail(ability=ability, type=_weapon_type(None, rest, race))

    if base in (SkillName.MAGIC_ADEPT, SkillName.MIRACLE_ADEPT) and rest:
        chain = chain_name(rest[0])
        lists = sheet.spells if base == SkillName.MAGIC_ADEPT else sheet.miracles
        for list_name, lines in lists.items():
            if any(chain_name(line.text) == chain for line in lines):
                return AdeptDetail(
                    ability=ability, casting_list=list_name, chain=rest[0]
                )

        raise SheetError(
            f"{base} ({', '.join(parts)}): no {rest[0]!r} among the castings"
        )

    return AdeptDetail(ability=ability)


def _skill_name(text: str, race: Race) -> str | None:
    """The race-table name for a skill (case-insensitive, "(per level)" optional)."""
    wanted = skill_base_name(text.strip()).lower()
    for row in race.skills:
        if skill_base_name(row.skill).lower() == wanted:
            return row.skill

    return None


def _chain_name(text: str, race: Race) -> str | None:
    """The chain name (as in "<chain> Proficiency") for some text, if it is one."""
    wanted = text.strip().lower()
    for row in race.skills:
        if row.skill.endswith(" Proficiency"):
            chain = row.skill.removesuffix(" Proficiency")
            if chain.lower() == wanted:
                return chain

    return None


def _suggest(text: str, race: Race) -> str:
    """ " (did you mean ...?)" for a misspelt skill, or nothing."""
    names = [skill_base_name(row.skill) for row in race.skills]
    close = difflib.get_close_matches(text, names, n=3, cutoff=0.5)
    return f" (did you mean {', '.join(close)}?)" if close else ""
