from dataclasses import dataclass
from datetime import date, datetime, time

from model.id.match_id import MatchId
from model.id.team_id import TeamId
from model.phase import Phase


@dataclass(frozen=True)
class Match:
    match_id: MatchId
    phase: Phase
    match_date: date
    home_team_id: TeamId
    away_team_id: TeamId
    home_score: int
    away_score: int
    overtimes: int | None = None
    round_label: str | None = None
    matchday: int | None = None
    local_tipoff_time: time | None = None
    utc_tipoff_instant: datetime | None = None
    is_neutral_venue: bool | None = None
    arena_name: str | None = None
    arena_city: str | None = None
