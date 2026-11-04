from abc import ABC, abstractmethod


class EventInventory(ABC):

    @abstractmethod
    def players_in_inventory(self):
        pass

    @abstractmethod
    def teams_in_inventory(self):
        pass

    @abstractmethod
    def match_stats_in_inventory(self, league, season_start_year) -> set[str]:
        pass


