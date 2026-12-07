from abc import ABC, abstractmethod
from datetime import date

from common.config import TEAM_PLAYERS_EVENT_NAME
from common.events.event import Event
from deserialization.parser.event_parser import EventParser
from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.membership_basis import MembershipBasis
from model.team_season_player import TeamSeasonPlayer


class TeamSeasonPlayersParser(EventParser, ABC):

    event_type = TEAM_PLAYERS_EVENT_NAME

    @abstractmethod
    def parse_event(self, event: Event) -> list[TeamSeasonPlayer]:
        pass

    def _build_team_season_player(self, team_id: TeamId, player_id: PlayerId, season_end_year: int,
                                  membership_basis: MembershipBasis, start_date: date | None = None,
                                  end_date: date | None = None, is_active: bool | None = None) -> TeamSeasonPlayer:
        return TeamSeasonPlayer(
            team_id=team_id,
            player_id=player_id,
            season_end_year=season_end_year,
            membership_basis=membership_basis,
            start_date=start_date,
            end_date=end_date,
            is_active=is_active)
