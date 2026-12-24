"""Extract guilds (as text) from the guild pages of the rules snapshot.

Page layouts handled:

- One guild per page: a list of fields (Guildmaster, Joining, Requirements, Tax,
  Advanced Training, Bonuses, ...), then free-form rules sections, which are ignored.
- Several guilds per page (Temples, Defenders): one heading per guild, each followed
  by its fields. The Defenders page also has a "Ranks" section of titles and bonuses
  shared by all four branches.
- Subtypes (Druids): headings after the guild's fields, each with its own tagged
  bonus bullets, and optionally named options (`<cite>Bear</cite>` + bullets).
- OutKingdom class sections (Amazons, Barbarians): a heading per class section with
  Requirements and Bonuses fields. The page's skills section says what each class
  "has access to" (stored as that section's Advanced Training) and what the race
  "does not have access to" (stored as every section's restrictions). One section can
  cover several classes ("Amazon Battlestrider/Outrider/Wildshaper"); it is split into
  one guild per class, each with its own access list.

Bonus bullets start with a tag like "[KEEP BOUGHT]". Italic lines inside a bullet are
the restrictions a `[KEEP RESTRICTED]` bonus depends on; a nested list is a choice;
paragraphs straight after a bullet explain it. Examples (block quotes) are left out.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field

from bs4 import BeautifulSoup, Tag

from tl_character_creator.rules.castings import Availability
from tl_character_creator.rules.guilds import (
    BonusTag,
    Guild,
    GuildBonus,
    GuildGroup,
    GuildKind,
    GuildOption,
    GuildRank,
    GuildSubtype,
    TextItem,
)

from . import pages as html
from .pages import SnapshotPages


def _same_name(heading: str) -> str:
    """Use a guild heading as the guild name."""
    return heading


def _without_the(heading: str) -> str:
    """Drop a leading "The ": "The Guards" -> "Guards"."""
    return re.sub(r"^The\s+", "", heading)


def _temple_of(heading: str) -> str:
    """Temples page headings are Path names: "Justice" -> "Temple of Justice"."""
    return f"Temple of {heading}"


def _spelling_fixed(heading: str) -> str:
    """Correct the site's "Beserker" (user decision) in a section heading."""
    return heading.replace("Beserker", "Berserker")


@dataclass(frozen=True)
class AccessLists:
    """Where an OutKingdom page lists the skills each class may learn.

    Each list is a paragraph ("Amazon Outriders have access to:") followed by bullets.
    Paragraphs are named here without a trailing colon (the site is inconsistent).
    """

    heading: str
    """Heading of the skills section ("Amazon Skills")."""
    no_access: str
    """Paragraph introducing what the race can't learn; becomes every class
    section's restrictions."""
    access: dict[str, str]
    """Paragraph introducing a class's access list -> the guild it belongs to;
    becomes that guild's Advanced Training."""


@dataclass(frozen=True)
class GuildPage:
    """A page holding one or more guilds, and how to name them."""

    page: str
    """Base title of the page."""
    menu: str = "Guilds"
    """Menu heading the page sits under (several pages share titles)."""
    availability: Availability = Availability.PLAYER
    kind: GuildKind = GuildKind.GUILD
    group: str | None = None
    """Group name, for pages with several guilds."""
    name: Callable[[str], str] = field(default=_same_name)
    """Guild name from its heading (pages with several guilds)."""
    split: dict[str, list[str]] = field(default_factory=dict[str, list[str]])
    """Guild name -> the guilds it is split into (one section for several classes)."""
    access: AccessLists | None = None
    """The page's class access lists (OutKingdom pages)."""


_PROSCRIBED = "Proscribed Guilds"

GUILD_PAGES = [
    *(
        GuildPage(page)
        for page in [
            "Towers",
            "Circle",
            "Gladiators",
            "Paladins",
            "Humacti",
            "Illuminati",
            "Bladesingers",
            "Artificers",
            "Druids",
            "Artisans",
            "Bounty Hunters",
            "Foresters",
            "Demon Hunters",
            "Healers",
        ]
    ),
    GuildPage("Temples", group="Temples", name=_temple_of),
    GuildPage("Defenders", group="Defenders", name=_without_the),
    GuildPage(
        "Amazons",
        menu="OutKingdom",
        kind=GuildKind.OUTKINGDOM_CLASS,
        group="Amazons",
        split={
            "Amazon Battlestrider/Outrider/Wildshaper": [
                "Amazon Battlestrider",
                "Amazon Outrider",
                "Amazon Wildshaper",
            ]
        },
        access=AccessLists(
            heading="Amazon Skills",
            no_access="Amazon characters do not have access to",
            access={
                "Amazon Battlestriders have access to": "Amazon Battlestrider",
                "Amazon Wildshapers have access to": "Amazon Wildshaper",
                "Amazon Outriders have access to": "Amazon Outrider",
            },
        ),
    ),
    GuildPage(
        "Barbarians",
        menu="OutKingdom",
        kind=GuildKind.OUTKINGDOM_CLASS,
        group="Barbarians",
        name=_spelling_fixed,
        access=AccessLists(
            heading="Barbarian Skills",
            no_access="Barbarian characters do not have access to",
            access={
                "Barbarian Berserkers have access to": "Barbarian Berserker",
                "Barbarian Witch Doctors with a Fetch gain access to": (
                    "Barbarian Witch Doctors"
                ),
                "Barbarian Shaman with a Spirit Guide gain access to": (
                    "Barbarian Shamans"
                ),
            },
        ),
    ),
    *(
        GuildPage(page, menu=_PROSCRIBED, availability=Availability.NOT_FOR_PCS)
        for page in ["Shadow Masters", "Brethren", "Dark Blades", "Dark Druids"]
    ),
    GuildPage(
        "Temples",
        menu=_PROSCRIBED,
        availability=Availability.NOT_FOR_PCS,
        group="Proscribed Temples",
        name=_temple_of,
    ),
]

_FIELDS = {
    "Guildmaster": "guildmaster",
    "Joining": "joining",
    "Leaving": "leaving",
    "Requirements": "requirements",
    "Restrictions": "restrictions",
    "Tax": "tax",
    "Advanced Training": "advanced_training",
    "Bonuses": "bonuses",
}
"""Field label on the site -> `Guild` field."""

_TAGS = {
    "KEEP": BonusTag.KEEP,
    "KEEP BOUGHT": BonusTag.KEEP_BOUGHT,
    "KEEP RESTRICTED": BonusTag.KEEP_RESTRICTED,
    "KEEP GAINED": BonusTag.KEEP_GAINED,
    "LOSE": BonusTag.LOSE,
}
_TAG = re.compile(r"^\[([A-Z ]+)\]\s*")
_RANKS_HEADING = "Ranks"


def _own_text(item: Tag) -> str:
    """A bullet's text, without nested lists or italic restriction lines."""
    parts: list[str] = []
    for child in item.children:
        if isinstance(child, Tag) and child.name in ("ul", "ol", "em"):
            continue

        parts.append(child.get_text(" ") if isinstance(child, Tag) else str(child))

    return " ".join("".join(parts).split())


def _text_items(container: Tag) -> list[TextItem]:
    """The bullets of a list, with their nested bullets."""
    items: list[TextItem] = []
    for item in container.find_all("li", recursive=False):
        nested = item.find(["ul", "ol"], recursive=False)
        items.append(
            TextItem(
                text=_own_text(item),
                items=_text_items(nested) if isinstance(nested, Tag) else [],
            )
        )

    return items


def _bonus(item: Tag) -> GuildBonus:
    """A tagged bonus bullet: tag, text, kept-while restrictions and nested points."""
    text = _own_text(item)
    match = _TAG.match(text)
    tag = BonusTag.UNTAGGED
    if match and match.group(1) in _TAGS:
        tag = _TAGS[match.group(1)]
        text = text[match.end() :]

    nested = item.find(["ul", "ol"], recursive=False)
    return GuildBonus(
        tag=tag,
        text=text,
        kept_while=[
            line.strip()
            for em in item.find_all("em", recursive=False)
            for line in em.get_text("\n").splitlines()
            if line.strip()
        ],
        items=_text_items(nested) if isinstance(nested, Tag) else [],
    )


def _bonus_list(elements: list[Tag]) -> tuple[list[str], list[GuildBonus]]:
    """Bonuses from a run of sibling elements (lists, paragraphs, examples).

    Paragraphs before the first bonus are description; paragraphs after a bonus
    explain it. Block quotes (examples) and tables are left out.

    Where the bonuses are tagged, an untagged bullet after a bonus is a nested point
    of that bonus (an option or a note), not a bonus of its own. Pages that tag
    nothing (e.g. Bladesingers) keep every bullet as a bonus.
    """
    bullets = [
        _bonus(li)
        for element in elements
        if element.name in ("ul", "ol")
        for li in element.find_all("li", recursive=False)
    ]
    tagged = any(b.tag is not BonusTag.UNTAGGED for b in bullets)
    description: list[str] = []
    bonuses: list[GuildBonus] = []
    for element in elements:
        if element.name in ("ul", "ol"):
            for li in element.find_all("li", recursive=False):
                bonus = _bonus(li)
                if tagged and bonus.tag is BonusTag.UNTAGGED and bonuses:
                    last = bonuses[-1]
                    point = TextItem(text=bonus.text, items=bonus.items)
                    bonuses[-1] = last.model_copy(
                        update={"items": [*last.items, point]}
                    )
                else:
                    bonuses.append(bonus)
        elif element.name == "p" and html.text(element):
            if bonuses:
                last = bonuses[-1]
                details = [*last.details, html.text(element)]
                bonuses[-1] = last.model_copy(update={"details": details})
            else:
                description.append(html.text(element))

    return description, bonuses


def _paragraphs(dd: Tag) -> list[str]:
    """A field's paragraphs as text (or its whole text if it has none)."""
    paragraphs = [html.text(p) for p in dd.find_all("p", recursive=False)]
    return [p for p in paragraphs if p] or ([html.text(dd)] if html.text(dd) else [])


def _field_value(name: str, dd: Tag) -> object:
    """Convert a field's `<dd>` to the value for that `Guild` field."""
    if name in ("requirements", "restrictions", "advanced_training"):
        lists = dd.find_all(["ul", "ol"], recursive=False)
        if lists:
            return [item for ul in lists for item in _text_items(ul)]

        return [TextItem(text=p) for p in _paragraphs(dd)]

    if name == "bonuses":
        return _bonus_list([c for c in dd.children if isinstance(c, Tag)])[1]

    if name == "tax":
        return html.text(dd)

    return _paragraphs(dd)


def _rank(dt: Tag, dd: Tag, track: str | None) -> GuildRank | None:
    """A rank title from the Ranks section, or None for other entries.

    A rank has bonuses or says when it's gained ("... at Guild Rank 10"); entries
    like "Inspire" are descriptions of abilities, not ranks.
    """
    lists = dd.find_all(["ul", "ol"], recursive=False)
    first = dd.find("p", recursive=False)
    gained = html.text(first if isinstance(first, Tag) else dd) or None
    if not lists and not (gained and "Guild Rank" in gained):
        return None

    return GuildRank(
        title=html.text(dt),
        track=track,
        gained=gained,
        bonuses=[
            _bonus(li) for ul in lists for li in ul.find_all("li", recursive=False)
        ],
    )


def _options(elements: list[Tag]) -> list[GuildOption]:
    """Named options, in either of the site's two layouts:

    - `<p><cite>Bear</cite></p>` followed by a list of bonuses (Animal Druids);
    - `<p><cite>Spring</cite><br/> bonus text</p>` in one paragraph (Seasonal Druids).
    """
    options: list[GuildOption] = []
    name: str | None = None
    for element in elements:
        cite = element.find("cite") if element.name == "p" else None
        if isinstance(cite, Tag) and html.text(cite) == html.text(element):
            name = html.text(cite)
        elif isinstance(cite, Tag):
            rest = html.text(element).removeprefix(html.text(cite)).strip()
            options.append(GuildOption(name=html.text(cite), bonuses=[rest]))
        elif element.name in ("ul", "ol") and name is not None:
            lines = [html.text(li) for li in element.find_all("li", recursive=False)]
            options.append(GuildOption(name=name, bonuses=lines))
            name = None

    return options


@dataclass
class _Section:
    """Everything under one `<h2>` heading (or before the first one)."""

    heading: str | None
    fields: dict[str, object] = field(default_factory=dict[str, object])
    body: list[Tag] = field(default_factory=list[Tag])
    """Elements directly under the heading, before any `<h3>`."""
    options_body: list[Tag] = field(default_factory=list[Tag])
    """Elements under `<h3>` sub-headings (named options)."""
    ranks: list[GuildRank] = field(default_factory=list[GuildRank])


def _sections(soup: BeautifulSoup) -> list[_Section]:
    """Split a page's content into `<h2>` sections, reading field lists and ranks."""
    root = soup.find(id="content-space")
    if not isinstance(root, Tag):
        raise ValueError("page has no content")

    container = root.find("div", class_="container", recursive=False)
    if isinstance(container, Tag):  # the site wraps page content in a container
        root = container

    sections = [_Section(heading=None)]
    track: str | None = None
    for element in root.find_all(recursive=False):
        if element.name == "h2":
            sections.append(_Section(heading=html.text(element)))
            track = None
        elif element.name == "h3":
            track = html.text(element)
        elif element.name == "dl":
            for dt in element.find_all("dt", recursive=False):
                dd = dt.find_next_sibling("dd")
                if not isinstance(dd, Tag):
                    continue

                label = html.text(dt)
                if sections[-1].heading == _RANKS_HEADING:
                    rank = _rank(dt, dd, track)
                    if rank is not None:
                        sections[-1].ranks.append(rank)
                elif label in _FIELDS:
                    name = _FIELDS[label]
                    sections[-1].fields[name] = _field_value(name, dd)
        elif track is None:
            sections[-1].body.append(element)
        else:
            sections[-1].options_body.append(element)

    return sections


def _has_bonuses(section: _Section) -> bool:
    """Whether a section without fields lists tagged bonuses (a guild subtype)."""
    _, bonuses = _bonus_list(section.body)
    return any(b.tag is not BonusTag.UNTAGGED for b in bonuses)


def _subtype(section: _Section) -> GuildSubtype:
    """Build a guild subtype (e.g. Tree Druids) from its section."""
    description, bonuses = _bonus_list(section.body)
    return GuildSubtype(
        name=section.heading or "",
        description=description,
        bonuses=bonuses,
        options=_options(section.options_body),
    )


def _split(source: GuildPage, guilds: list[Guild]) -> list[Guild]:
    """Split sections that cover several classes into one guild per class.

    Raises `ValueError` if a section named in `source.split` is missing.
    """
    missing = set(source.split) - {g.name for g in guilds}
    if missing:
        raise ValueError(f"{source.page}: no section {sorted(missing)[0]!r} to split")

    return [
        g.model_copy(update={"name": name}) if g.name in source.split else g
        for g in guilds
        for name in source.split.get(g.name, [g.name])
    ]


def _access_lists(access: AccessLists, section: _Section) -> dict[str, list[TextItem]]:
    """Each access list in a skills section, by its introducing paragraph.

    Raises `ValueError` if a paragraph named in `access` is missing or has no list.
    """
    found: dict[str, list[TextItem]] = {}
    intro: str | None = None
    for element in section.body:
        if element.name == "p":
            intro = html.text(element).removesuffix(":").strip()
        elif element.name in ("ul", "ol") and intro is not None:
            found[intro] = _text_items(element)
            intro = None

    for wanted in [access.no_access, *access.access]:
        if wanted not in found:
            raise ValueError(f"{access.heading}: no list after {wanted!r}")

    return found


def _with_access(
    access: AccessLists, sections: list[_Section], guilds: list[Guild]
) -> list[Guild]:
    """Add the access lists of an OutKingdom page to its class guilds.

    Raises `ValueError` if the skills section is missing, or names a guild that
    isn't on the page.
    """
    section = next((s for s in sections if s.heading == access.heading), None)
    if section is None:
        raise ValueError(f"no section {access.heading!r}")

    lists = _access_lists(access, section)
    unknown = set(access.access.values()) - {g.name for g in guilds}
    if unknown:
        raise ValueError(f"{access.heading}: no class section {sorted(unknown)[0]!r}")

    by_guild = {name: lists[intro] for intro, name in access.access.items()}
    return [
        g.model_copy(
            update={
                "restrictions": [*g.restrictions, *lists[access.no_access]],
                "advanced_training": [
                    *g.advanced_training,
                    *by_guild.get(g.name, []),
                ],
            }
        )
        for g in guilds
    ]


def _extract_page(
    source: GuildPage, soup: BeautifulSoup
) -> tuple[list[Guild], GuildGroup | None]:
    """The guilds on one page, plus its guild group if it has one."""
    sections = _sections(soup)
    guild_sections = [s for s in sections if s.fields]
    if not guild_sections:
        raise ValueError(f"{source.page}: no guild fields found")

    single = len(guild_sections) == 1 and guild_sections[0].heading is None
    subtypes = [
        _subtype(s)
        for s in sections
        if single and not s.fields and s.heading and _has_bonuses(s)
    ]
    guilds = [
        Guild.model_validate(
            {
                "name": source.page if single else source.name(s.heading or ""),
                "kind": source.kind,
                "availability": source.availability,
                "group": source.group,
                **s.fields,
                "subtypes": subtypes if single else [],
            }
        )
        for s in guild_sections
    ]
    guilds = _split(source, guilds)
    if source.access is not None:
        guilds = _with_access(source.access, sections, guilds)

    ranks = [rank for s in sections for rank in s.ranks]
    group = GuildGroup(name=source.group, ranks=ranks) if source.group else None
    return guilds, group


def extract_guilds(pages: SnapshotPages) -> tuple[list[Guild], list[GuildGroup]]:
    """Build every guild in `GUILD_PAGES` (as text) from the snapshot pages.

    Raises `ValueError` if a page no longer has the expected layout, so a website
    change is noticed rather than producing wrong data.
    """
    guilds: list[Guild] = []
    groups: list[GuildGroup] = []
    for source in GUILD_PAGES:
        page_guilds, group = _extract_page(source, pages.soup(source.page, source.menu))
        guilds += page_guilds
        if group is not None:
            groups.append(group)

    return guilds, groups
