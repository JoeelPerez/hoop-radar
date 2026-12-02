from dataclasses import dataclass
from datetime import date

from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.position import Position


@dataclass(frozen=True)
class Player:
    player_id: PlayerId
    first_name: str
    last_name: str
    display_name: str
    birth_date: date
    birth_country: str
    snapshot_date: date
    nationality: str | None = None
    legal_first_name: str | None = None
    legal_last_name: str | None = None
    height_centimeters: float | None = None
    weight_kilograms: float | None = None
    position: Position | None = None
    secondary_position: Position | None = None
    current_team_id: TeamId | None = None
    is_active: bool | None = None
    school: str | None = None
    draft_year: int | None = None
    draft_round: int | None = None
    draft_pick: int | None = None
    first_season: int | None = None
    last_season: int | None = None
