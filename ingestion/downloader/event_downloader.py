from abc import ABC, abstractmethod

from common.events.event import Event
from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId


class EventDownloader(ABC):

    @abstractmethod
    def download_stats_of_match(self, match_id: MatchId) -> Event:
        pass

    @abstractmethod
    def download_players_in_team(self, team_id: TeamId, season_end_year) -> Event:
        pass

    @abstractmethod
    def download_player_information(self, player_id: PlayerId) -> Event:
        pass

    @abstractmethod
    def download_teams_in_season(self, season_end_year) -> Event:
        pass

    @abstractmethod
    def download_team_information(self, team_id: TeamId) -> Event:
        pass

    @abstractmethod
    def download_league_information(self) -> Event:
        pass

    @abstractmethod
    def download_matches_in_season(self, season_end_year) -> Event:
        pass

    @abstractmethod
    def download_season_information(self, season_end_year) -> Event:
        pass