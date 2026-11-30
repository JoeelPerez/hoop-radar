from dataclasses import dataclass

from model.id.match_id import MatchId
from model.id.team_id import TeamId
from model.stats.stat_line import StatLine


@dataclass(frozen=True)
class TeamMatchStats:
    match_id: MatchId
    team_id: TeamId
    is_home: bool
    stat_line: StatLine
    seconds_played: int | None = None
    coach_code: str | None = None
    coach_name: str | None = None
    unassigned_offensive_rebounds: int | None = None
    unassigned_defensive_rebounds: int | None = None
    unassigned_rebounds: int | None = None
    unassigned_turnovers: int | None = None
