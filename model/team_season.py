from dataclasses import dataclass

from model.id.team_id import TeamId


@dataclass(frozen=True)
class TeamSeason:
    team_id: TeamId
    season_end_year: int
    name: str
    city: str
