from dataclasses import dataclass
from datetime import date

from model.id.team_id import TeamId


@dataclass(frozen=True)
class Team:
    team_id: TeamId
    name: str
    short_name: str
    abbreviation: str
    city: str
    country: str
    snapshot_date: date
    founded_year: int | None = None
    arena_name: str | None = None
    arena_capacity: int | None = None
    arena_address: str | None = None
    website: str | None = None
    owner: str | None = None
    general_manager: str | None = None
    head_coach: str | None = None
    development_league_affiliation: str | None = None
    president: str | None = None
