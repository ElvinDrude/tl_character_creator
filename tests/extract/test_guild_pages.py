"""Extracting OutKingdom class pages: splitting shared sections, and access lists."""

from dataclasses import replace

import pytest
from bs4 import BeautifulSoup

from tl_character_creator.extract.guild_pages import (
    AccessLists,
    GuildPage,
    _extract_page,  # pyright: ignore[reportPrivateUsage]
)
from tl_character_creator.rules import Guild, GuildGroup, GuildKind

PAGE = """
<div id="content-space">
  <h2>Wolf Rider/Bear Rider</h2>
  <dl>
    <dt>Requirements</dt><dd><ul><li>Howl at the moon.</li></ul></dd>
    <dt>Bonuses</dt><dd><ul><li>A free fur cloak.</li></ul></dd>
  </dl>
  <h2>Nomad Skills</h2>
  <p>Some skills are restricted.</p>
  <p>Nomad characters do not have access to:</p>
  <ul><li>Magic.</li><li>Miracles.</li></ul>
  <p>Wolf Riders have access to</p>
  <ul><li>Wolf riding.</li></ul>
  <p>Bear Riders have access to:</p>
  <ul><li>Bear riding.</li></ul>
</div>
"""

ACCESS = AccessLists(
    heading="Nomad Skills",
    no_access="Nomad characters do not have access to",
    access={
        "Wolf Riders have access to": "Wolf Rider",
        "Bear Riders have access to": "Bear Rider",
    },
)

NOMADS = GuildPage(
    "Nomads",
    menu="OutKingdom",
    kind=GuildKind.OUTKINGDOM_CLASS,
    group="Nomads",
    split={"Wolf Rider/Bear Rider": ["Wolf Rider", "Bear Rider"]},
    access=ACCESS,
)


def extract(source: GuildPage) -> tuple[list[Guild], GuildGroup | None]:
    """The guilds and group extracted from the test page with `source`'s settings."""
    return _extract_page(source, BeautifulSoup(PAGE, "html.parser"))


def test_shared_section_is_split_with_access_lists() -> None:
    """A shared section splits into one guild per class, sharing its text and the
    "no access" restrictions, each class with its own access list."""
    guilds, group = extract(NOMADS)
    assert [g.name for g in guilds] == ["Wolf Rider", "Bear Rider"]
    wolf, bear = guilds
    assert wolf.requirements == bear.requirements
    assert wolf.bonuses == bear.bonuses
    assert [t.text for t in wolf.restrictions] == ["Magic.", "Miracles."]
    assert wolf.restrictions == bear.restrictions
    assert [t.text for t in wolf.advanced_training] == ["Wolf riding."]
    assert [t.text for t in bear.advanced_training] == ["Bear riding."]
    assert group is not None
    assert group.name == "Nomads"


def test_page_without_split_or_access_is_unchanged() -> None:
    """Without split or access lists the shared section stays one guild, with no
    restrictions or Advanced Training."""
    guilds, _ = extract(replace(NOMADS, split={}, access=None))
    assert [g.name for g in guilds] == ["Wolf Rider/Bear Rider"]
    assert guilds[0].restrictions == []
    assert guilds[0].advanced_training == []


@pytest.mark.parametrize(
    "source, message",
    [
        (
            replace(NOMADS, split={"Wolf/Bear": ["Wolf Rider", "Bear Rider"]}),
            "Nomads: no section 'Wolf/Bear' to split",
        ),
        (
            replace(NOMADS, access=replace(ACCESS, heading="Nomad Talents")),
            "no section 'Nomad Talents'",
        ),
        (
            replace(NOMADS, access=replace(ACCESS, no_access="Nomads may not learn")),
            "Nomad Skills: no list after 'Nomads may not learn'",
        ),
        (
            replace(
                NOMADS,
                access=replace(
                    ACCESS, access={"Wolf Riders have access to": "Wolf Knight"}
                ),
            ),
            "Nomad Skills: no class section 'Wolf Knight'",
        ),
    ],
)
def test_layout_changes_are_errors(source: GuildPage, message: str) -> None:
    """A section, list or class named in the page settings but missing from the page
    is an error, so layout changes on the site are caught."""
    with pytest.raises(ValueError, match=message):
        extract(source)
