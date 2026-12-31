"""Guild group ranks: a Defender's NCO and officer titles (Defenders page, user rulings
in `docs/RULINGS.md`).

- **Promotion** to a title of the guild's group (a note if it's before the Guild Rank
  it's usually gained at). One title is held at a time: a promotion to another
  track's title is a transfer (Kelvor, a Sergeant, "requests transfer to become a
  CO"), and the old track's title goes (R248). Each track's bonuses come from one
  title on it. A character
  who already has another track's bonuses ("the first they receive") gets a new
  track's bonuses one title late, for good: Kelvor, a Sergeant, becomes a Lieutenant
  and gains nothing; as a Captain he gains the Lieutenant's bonuses, as an Overcaptain
  the Captain's. He keeps the Sergeant's bonuses alongside (user rulings).
- **Bonus CP** come with a title's bonuses, once per title. **Equipment** gifts add up:
  every title whose bonuses were received gives its item (user ruling); none for a
  bought commission.
- **Demotion** to a lower title on a track, or to no title (the group's untitled
  rank, a Defender's Private; R248): that track's bonuses drop to that title's (none
  for no title), and the equipment of the titles above it is taken back (given back
  if promoted again). Bonus CP aren't given again on a re-promotion.
- **Track rules** (curated): officer promotions must be requested from the Character
  Ref (warning); a commission can be bought with Groats (a note of the minimum, no
  superior equipment), and then every later promotion on the track must be bought
  (warning).
- **Officer style** (Inspire / Self Preservation): after a change, the new style's
  abilities restart at the track's first title (Lieutenant) and improve with every
  promotion; after a second or later change, with every other promotion (user
  ruling). They never pass the title whose bonuses are in force.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ..engine import CostEngine
from ..rules.curation import GroupCuration, TrackRules
from ..rules.effects import BonusCp, Effect, Equipment, amount_value
from ..rules.guilds import BonusTag, GuildGroup, GuildRank
from .events import Demoted, Promoted
from .state import (
    CharacterCheck,
    CharacterState,
    EventFinding,
    GroupRanks,
    block,
    note,
    warning,
)

_USUAL_GUILD_RANK = re.compile(r"Guild Rank (\d+)")
"""The Guild Rank in a rank's "gained" text ("Usually gained at Guild Rank 20.")."""


@dataclass(frozen=True)
class RankGroup:
    """The current guild's group, its ranks and its curation."""

    group: GuildGroup
    curation: GroupCuration | None

    @property
    def untitled(self) -> str | None:
        """The rank of a member with no title (e.g. Private; None: not curated)."""
        return self.curation.untitled if self.curation else None

    def rank(self, title: str) -> GuildRank | None:
        """A title of the group."""
        return next((r for r in self.group.ranks if r.title == title), None)

    def order(self, title: str) -> int:
        """A title's place in the group's list (lowest first, track by track)."""
        return next(i for i, r in enumerate(self.group.ranks) if r.title == title)

    def track(self, title: str) -> str | None:
        """The track a title is on."""
        rank = self.rank(title)
        return rank.track if rank else None

    def rules(self, track: str | None) -> TrackRules:
        """A track's promotion rules (none curated: no special rules)."""
        if self.curation is None or track is None:
            return TrackRules()

        return self.curation.tracks.get(track, TrackRules())

    def titles_on(self, track: str | None) -> list[str]:
        """A track's titles, lowest first."""
        return [r.title for r in self.group.ranks if r.track == track]

    def items(self, title: str) -> list[tuple[str, Effect]]:
        """A title's curated effects with their site text, leaving out bonus CP
        (counted when the bonuses are received)."""
        rank = self.rank(title)
        if rank is None or self.curation is None:
            return []

        tags = {b.text: b.tag for b in rank.bonuses}
        return [
            (item.text, effect)
            for item in self.curation.ranks.get(title, [])
            if tags.get(item.text) is not BonusTag.KEEP
            for effect in item.effects
        ]


def current_group(state: CharacterState, engine: CostEngine) -> RankGroup | None:
    """The group of the character's current guild, if it has one."""
    if state.guild is None:
        return None

    name = engine.dataset.guild(state.guild.guild).group
    if name is None:
        return None

    group = engine.dataset.guild_group(name)
    curation = engine.curation.group(name)
    return RankGroup(group=group, curation=curation)


def promote(
    event: Promoted, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Gain a guild group title: its bonuses (maybe one title late), bonus CP,
    equipment, and the track's rules."""
    group = current_group(state, engine)
    if group is None:
        return [block(CharacterCheck.GUILD, "not in a guild with ranks")]

    rank = group.rank(event.title)
    if rank is None:
        return [
            block(
                CharacterCheck.GUILD,
                f"{state.guild.guild if state.guild else ''} has no rank "
                f"{event.title!r}",
            )
        ]

    findings: list[EventFinding] = []
    ranks = state.ranks
    track = rank.track
    held = ranks.held.get(track)
    if held is not None and group.order(event.title) <= group.order(held):
        return [
            block(
                CharacterCheck.GUILD,
                f"{event.title} isn't above the title held ({held})",
            )
        ]

    rules = group.rules(track)
    usual = _USUAL_GUILD_RANK.search(rank.gained or "")
    guild_rank = state.guild_rank or 1
    if event.bought:
        if not rules.purchasable:
            findings.append(
                block(CharacterCheck.GUILD, f"{event.title} can't be bought")
            )
        elif usual:
            findings.append(
                note(
                    CharacterCheck.RANK_DUE,
                    f"a bought {event.title} commission costs at least "
                    f"{usual.group(1)} Groats",
                )
            )

        ranks.bought_tracks.add(track)
    else:
        if track in ranks.bought_tracks:
            findings.append(
                warning(
                    CharacterCheck.BOUGHT_RANK,
                    f"after a bought commission, {event.title} must be bought too",
                )
            )

        if usual and guild_rank < int(usual.group(1)):
            findings.append(
                note(
                    CharacterCheck.RANK_DUE,
                    f"{event.title} is usually gained at Guild Rank {usual.group(1)} "
                    f"(Guild Rank {guild_rank})",
                )
            )

    if rules.request:
        findings.append(
            warning(
                CharacterCheck.RANK_REQUEST,
                f"promotion to {event.title} must be requested from the Character Ref",
            )
        )

    ranks.gained.append(event.title)
    ranks.held = {track: event.title}  # one title at a time: a transfer ends the old
    if rules.style_choice is not None and ranks.style_changes:
        ranks.style_steps += 1

    received = _advance_bonus(ranks, track, event.title)
    if received is not None:
        _receive(state, group, received, guild_rank, bought=event.bought)

    return findings


def _advance_bonus(ranks: GroupRanks, track: str | None, title: str) -> str | None:
    """Move a track's bonuses on for a promotion to `title`; return the title whose
    bonuses are received now (None: nothing yet, one title late)."""
    if track in ranks.lagging:
        received = ranks.pending.get(track)
        ranks.pending[track] = title
    elif track not in ranks.bonus and ranks.bonus:
        ranks.lagging.add(track)  # another track's bonuses came first
        ranks.pending[track] = title
        received = None
    else:
        received = title

    if received is not None:
        ranks.bonus[track] = received

    return received


def _receive(
    state: CharacterState,
    group: RankGroup,
    title: str,
    guild_rank: int,
    *,
    bought: bool,
) -> None:
    """Receive a title's bonuses: its bonus CP (once per title) and its equipment
    (not for a bought commission)."""
    ranks = state.ranks
    if not bought and any(isinstance(e, Equipment) for _, e in group.items(title)):
        if title not in ranks.equipment:
            ranks.equipment.append(title)

    if title in ranks.cp_given or group.curation is None:
        return

    ranks.cp_given.add(title)
    for item in group.curation.ranks.get(title, []):
        for effect in item.effects:
            if isinstance(effect, BonusCp):
                cp = amount_value(effect.amount, guild_rank, state.rank)
                state.cp_bonus += cp
                ranks.cp_bonus += cp


def demote(
    event: Demoted, state: CharacterState, engine: CostEngine
) -> list[EventFinding]:
    """Drop to a lower title on a track, or to no title (e.g. a Private): its
    bonuses drop to it too, and the equipment of the titles above is taken back."""
    group = current_group(state, engine)
    if group is not None and event.title == group.untitled:
        return _demote_to_untitled(state, group)

    rank = group.rank(event.title) if group else None
    if group is None or rank is None:
        return [block(CharacterCheck.GUILD, f"no rank {event.title!r} to drop to")]

    ranks = state.ranks
    track = rank.track
    held = ranks.held.get(track)
    if held is None or group.order(event.title) >= group.order(held):
        return [
            block(
                CharacterCheck.GUILD,
                f"{event.title} isn't below the title held ({held or 'none'})",
            )
        ]

    ranks.held[track] = event.title
    if track in ranks.pending:
        ranks.pending[track] = event.title

    bonus = ranks.bonus.get(track)
    if bonus is not None and group.order(bonus) > group.order(event.title):
        ranks.bonus[track] = bonus = event.title

    _take_back_equipment(ranks, group, track, bonus)
    return []


def _demote_to_untitled(state: CharacterState, group: RankGroup) -> list[EventFinding]:
    """Drop to no title (e.g. a Private): the track's bonuses and equipment go; the
    bonuses of a track left earlier stay (e.g. a transferred NCO's)."""
    ranks = state.ranks
    if not ranks.held:
        return [block(CharacterCheck.GUILD, f"already a {group.untitled}")]

    track = next(iter(ranks.held))
    del ranks.held[track]
    ranks.pending.pop(track, None)
    ranks.bonus.pop(track, None)
    _take_back_equipment(ranks, group, track, None)
    return []


def _take_back_equipment(
    ranks: GroupRanks, group: RankGroup, track: str | None, bonus: str | None
) -> None:
    """Take back the equipment of a track's titles above the one whose bonuses are
    in force (all of them for none)."""
    ranks.equipment = [
        t
        for t in ranks.equipment
        if group.track(t) != track
        or (bonus is not None and group.order(t) <= group.order(bonus))
    ]


def change_style(
    choice: str, option: str, state: CharacterState, engine: CostEngine
) -> None:
    """Record a group choice; changing an officer's style restarts its abilities."""
    group = current_group(state, engine)
    before = state.group_choices.get(choice)
    state.group_choices[choice] = [option]
    is_style = group is not None and any(
        group.rules(track).style_choice == choice
        for track in {r.track for r in group.group.ranks}
    )
    if is_style and before and before != [option]:
        state.ranks.style_changes += 1
        state.ranks.style_steps = 0


# The character sheet ------------------------------------------------------------------


def display_title(state: CharacterState, engine: CostEngine) -> str | None:
    """The highest title held in the current guild's group, e.g. "Lieutenant" (None
    if none: titles from another group's guild don't count)."""
    group = current_group(state, engine)
    if group is None:
        return None

    titles = [t for t in state.ranks.held.values() if group.rank(t) is not None]
    return max(titles, key=group.order, default=None)


def rank_items(
    state: CharacterState, engine: CostEngine
) -> list[tuple[str, list[tuple[str, Effect]]]]:
    """The rank effects in force (while in a guild of the group: rank abilities are
    [LOSE]), with their site text, grouped by the title they come from: each track's
    bonus title, every equipment gift received, and the officer style's abilities
    (from the style's own title after a change)."""
    group = current_group(state, engine)
    ranks = state.ranks
    if group is None:
        return []

    bonuses = [(t, b) for t, b in ranks.bonus.items() if group.rank(b) is not None]
    found: list[tuple[str, list[tuple[str, Effect]]]] = []
    for track, bonus in sorted(bonuses, key=lambda b: group.order(b[1])):
        style_choice = group.rules(track).style_choice
        style_title = _style_title(ranks, group, bonus)
        for title, styled in ((bonus, False), (style_title, True)):
            items: list[tuple[str, Effect]] = [
                (text, effect)
                for text, effect in group.items(title)
                if not isinstance(effect, Equipment)
                and _style_matches(effect, style_choice, styled, state)
            ]
            if items:
                found.append((f"{title} ({track})", items))

    for title in (t for t in ranks.equipment if group.rank(t) is not None):
        gifts: list[tuple[str, Effect]] = [
            (t, e) for t, e in group.items(title) if isinstance(e, Equipment)
        ]
        found.append((f"{title} ({group.track(title)})", gifts))

    return found


def _style_matches(
    effect: Effect, style_choice: str | None, styled: bool, state: CharacterState
) -> bool:
    """Whether an effect belongs in this pass (style abilities only in the style pass)
    and its required choice, if any, was made."""
    required = effect.requires_choice
    is_style = required is not None and required.id == style_choice
    if is_style != styled:
        return False

    return required is None or required.met_by(state.group_choices)


def _style_title(ranks: GroupRanks, group: RankGroup, bonus: str) -> str:
    """The title whose style abilities are in force: the bonus title, or after a
    change, the track's first title moved up by the promotions since (every other
    one after a second change), never past the bonus title."""
    if not ranks.style_changes:
        return bonus

    titles = group.titles_on(group.track(bonus))
    every = 1 if ranks.style_changes == 1 else 2
    return titles[min(ranks.style_steps // every, titles.index(bonus))]
