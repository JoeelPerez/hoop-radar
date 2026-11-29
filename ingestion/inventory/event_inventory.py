from abc import ABC, abstractmethod

from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId


class EventInventory(ABC):

    def __init__(self, league):
        self.league = league

    @abstractmethod
    def players_in_inventory(self) -> set[PlayerId]:
        pass

    @abstractmethod
    def teams_in_inventory(self) -> set[TeamId]:
        pass

    @abstractmethod
    def match_stats_in_inventory(self, season_end_year) -> set[MatchId]:
        pass


