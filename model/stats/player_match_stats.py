from dataclasses import dataclass

from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.position import Position
from model.stats.stat_line import StatLine


@dataclass(frozen=True)
class PlayerMatchStats:
    match_id: MatchId
    player_id: PlayerId
    team_id: TeamId
    played: bool
    started: bool
    stat_line: StatLine
    seconds_played: int | None = None
    reason: str | None = None
    position: Position | None = None
    jersey_number: str | None = None
    plus_minus: int | None = None
