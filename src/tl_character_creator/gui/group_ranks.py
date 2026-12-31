"""A guild group's ranks as Basics shows them (a Defender's title): the title held
now (one at a time, or the untitled Private), the steps it can take (promote,
transfer to the next track, buy a commission, demote), an officer's style, and the
bonus CP the titles have given (R248). A step adds an event at the end of the
timeline, or takes the last one off when it reverses it. No Qt here.
"""

from __future__ import annotations

import re

from ..character import Demoted, Promoted, Replay
from ..character.ranks import RankGroup, current_group
from ..engine import CostEngine
from ..rules.frozen import FrozenModel

_SHORT_TRACK = re.compile(r"\(([^)]+)\)")
"""A track's short name in its full one ("Non Commissioned Officer (NCO) Ranks")."""


class RankStep(FrozenModel):
    """A change of title offered (e.g. "Promote to Corporal")."""

    label: str
    event: Promoted | Demoted
    """The event it adds."""
    undoes: int | None = None
    """The last event of the timeline, if this step reverses it: it's taken off
    instead (e.g. Demote just after a promotion)."""
    tip: str | None = None
    """What else it means (e.g. a commission's terms)."""


class OfficerStyle(FrozenModel):
    """A track's style choice (a Defender officer's Inspire / Self Preservation)."""

    id: str
    options: list[str]
    picked: str | None
    """The option in force (None: not chosen yet)."""


class GroupRanksView(FrozenModel):
    """The current guild's group ranks."""

    group: str
    title: str
    """The title held now, with its track (e.g. "Sergeant (NCO)", "Private")."""
    bonuses: list[str]
    """The titles whose bonuses are in force (e.g. a transferred NCO's Sergeant, and
    the officer title before the one held)."""
    bonus_cp: int
    """The bonus CP the titles have given (they don't count towards Rank)."""
    steps: list[RankStep]
    style: OfficerStyle | None
    """The style choice of the track held, if it has one."""


class _History:
    """The titles held along the timeline, from its promotions and demotions."""

    def __init__(self, replay: Replay, group: RankGroup) -> None:
        """Follow the rank events that took effect (not blocked)."""
        self.track: str | None = None
        """The track of the last title held (a Private stays on it)."""
        self.last: Promoted | Demoted | None = None
        """The timeline's last event, if it's a rank event."""
        self.before_last: str | None = None
        """The title held before that event (None: none)."""
        title: str | None = None
        for result in replay.results:
            event = result.event
            if not isinstance(event, Promoted | Demoted) or result.blocked:
                continue

            before = title
            title = None if event.title == group.untitled else event.title
            if title is not None:
                self.track = group.track(title)

            if result.index == replay.results[-1].index:
                self.last, self.before_last = event, before


def group_ranks(replay: Replay, engine: CostEngine) -> GroupRanksView | None:
    """The ranks of the current guild's group (None: not in a guild with ranks,
    e.g. not a Defender, or a group without ranks, e.g. the Temples)."""
    state = replay.state
    group = current_group(state, engine)
    if group is None or not group.group.ranks:
        return None

    ranks = state.ranks
    held = next(iter(ranks.held.values()), None)
    history = _History(replay, group)
    title = held or group.untitled or "no title"
    if held is not None:
        title += f" ({_short(group.track(held))})"

    bonuses = sorted(
        (b for b in ranks.bonus.values() if group.rank(b) is not None),
        key=group.order,
    )
    return GroupRanksView(
        group=group.group.name,
        title=title,
        bonuses=bonuses,
        bonus_cp=ranks.cp_bonus,
        steps=[
            *_promotions(replay, group, held, history),
            *_demotion(group, held, history, len(replay.results) - 1),
        ],
        style=_style(replay, group, held),
    )


def _promotions(
    replay: Replay, group: RankGroup, held: str | None, history: _History
) -> list[RankStep]:
    """Promotion one title up the track (back onto it for a Private), and transfer
    to the first title of each later track: an NCO can become an officer, not the
    other way (R248). Each is earned, bought, or both, as the track allows."""
    ranks = replay.state.ranks
    tracks = list(dict.fromkeys(r.track for r in group.group.ranks))
    track = history.track if history.track in tracks else tracks[0]
    titles = group.titles_on(track)
    place = titles.index(held) if held in titles else -1
    wanted = titles[place + 1 : place + 2]
    later = tracks[tracks.index(track) + 1 :]
    wanted += [group.titles_on(t)[0] for t in later]
    steps: list[RankStep] = []
    for title in wanted:
        on = group.track(title)
        rules = group.rules(on)
        undoes = _undoes(history, title, Demoted, len(replay.results) - 1)
        verb = "Transfer to" if held is not None and on != track else "Promote to"
        if on not in ranks.bought_tracks:
            tip = "Must be requested from the Character Ref" if rules.request else None
            steps.append(
                RankStep(
                    label=f"{verb} {title}",
                    event=Promoted(title=title),
                    undoes=undoes,
                    tip=tip,
                )
            )

        if rules.purchasable:
            steps.append(
                RankStep(
                    label=f"Buy {title}",
                    event=Promoted(title=title, bought=True),
                    undoes=undoes,
                    tip="A commission bought with Groats: no superior equipment, "
                    "and every later promotion must be bought too",
                )
            )

    return steps


def _demotion(
    group: RankGroup, held: str | None, history: _History, last: int
) -> list[RankStep]:
    """Demotion one title down the track held, or from its first title to no title
    (e.g. Private); none without a title."""
    if held is None:
        return []

    titles = group.titles_on(group.track(held))
    place = titles.index(held)
    below = titles[place - 1] if place > 0 else group.untitled
    if below is None:
        return []

    target = None if below == group.untitled else below
    return [
        RankStep(
            label=f"Demote to {below}",
            event=Demoted(title=below),
            undoes=_undoes(history, target, Promoted, last),
        )
    ]


def _undoes(
    history: _History,
    title: str | None,
    kind: type[Promoted] | type[Demoted],
    last: int,
) -> int | None:
    """The last event's index, if it's of this kind (a demotion for a promotion
    step) and taking it off gives back this title (None: no title)."""
    if isinstance(history.last, kind) and history.before_last == title:
        return last

    return None


def _style(replay: Replay, group: RankGroup, held: str | None) -> OfficerStyle | None:
    """The style choice of the track held (an officer's), if it has one."""
    rules = group.rules(group.track(held)) if held else None
    if rules is None or rules.style_choice is None or group.curation is None:
        return None

    declared = next(c for c in group.curation.choices if c.id == rules.style_choice)
    picked = replay.state.group_choices.get(declared.id)
    return OfficerStyle(
        id=declared.id,
        options=[o.label for o in declared.options],
        picked=picked[0] if picked else None,
    )


def _short(track: str | None) -> str:
    """A track's short name (e.g. "NCO"), or its full one."""
    short = _SHORT_TRACK.search(track or "")
    return short.group(1) if short else (track or "")
