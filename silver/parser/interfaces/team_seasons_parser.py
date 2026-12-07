from abc import ABC, abstractmethod

from common.config import SEASON_TEAMS_EVENT_NAME
from common.events.event import Event
from deserialization.parser.event_parser import EventParser
from model.id.team_id import TeamId
from model.team_season import TeamSeason


class TeamSeasonsParser(EventParser, ABC):

    event_type = SEASON_TEAMS_EVENT_NAME

    @abstractmethod
    def parse_event(self, event: Event) -> list[TeamSeason]:
        pass

    def _build_team_season(self, team_id: TeamId, season_end_year: int, name: str, city: str) -> TeamSeason:
        return TeamSeason(team_id=team_id, season_end_year=season_end_year, name=name, city=city)
