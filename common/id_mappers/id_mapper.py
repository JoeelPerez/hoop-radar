from abc import ABC, abstractmethod

from model.id.match_id import MatchId
from model.id.team_id import TeamId


class IdMapper(ABC):

    @abstractmethod
    def get_generic_match_id(self, league_match_id) -> MatchId:
        pass

    @abstractmethod
    def get_league_match_id(self, generic_match_id: MatchId):
        pass

    @abstractmethod
    def get_generic_team_id(self, league_team_id) -> TeamId:
        pass

    @abstractmethod
    def get_league_team_id(self, generic_team_id: TeamId):
        pass