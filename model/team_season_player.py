from dataclasses import dataclass
from datetime import date

from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.membership_basis import MembershipBasis


@dataclass(frozen=True)
class TeamSeasonPlayer:
    team_id: TeamId
    player_id: PlayerId
    season_end_year: int
    membership_basis: MembershipBasis
    start_date: date | None = None
    end_date: date | None = None
    is_active: bool | None = None
