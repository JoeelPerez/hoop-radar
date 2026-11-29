from euroleague_api.EuroLeagueData import EuroLeagueData
from euroleague_api.utils import get_requests

from common.config import *
from common.events.event import Event, EventMetadata
from common.id_mappers.euroleague_id_mapper import EuroleagueIdMapper
from ingestion.downloader.event_downloader import EventDownloader


class EuroleagueEventDownloader(EventDownloader):

    SOURCE = EUROLEAGUE_SOURCE_IDENTIFIER

    def __init__(self):
        self.__api = EuroLeagueData("E")
        self.id_mapper = EuroleagueIdMapper()

    def download_stats_of_match(self, match_id) -> Event:
        url = self.__api.make_season_game_url(self._get_season_start_year(match_id.season_end_year),
                                              match_id.match_number,"stats")
        response = get_requests(url)
        return self.__create_euroleague_event(
            response.text, MATCH_STATS_EVENT_NAME, "json",
            {"season": match_id.season_end_year, "game_code": match_id.match_number})

    def download_players_in_team(self, team_id, season_end_year) -> Event:
        url = (f"{self.__api.url_v2}/seasons/{self.__api.competition}{self._get_season_start_year(season_end_year)}"
               f"/clubs/{team_id.team_code}/people")
        response = get_requests(url)
        return self.__create_euroleague_event(
            response.text, TEAM_PLAYERS_EVENT_NAME, "json",
            {"season": season_end_year, "team_id": team_id.team_code})

    def download_player_information(self, player_id) -> Event:
        url = f"{self.__api.BASE_URL}/{self.__api.V2}/people/{player_id.player_code}"
        response = get_requests(url)
        return self.__create_euroleague_event(
            response.text, PLAYERS_INFORMATION_EVENT_NAME, "json", {"player_id": player_id.player_code})

    def download_team_information(self, team_id) -> Event:
        url = f"{self.__api.BASE_URL}/{self.__api.V2}/clubs/{team_id.team_code}"
        response = get_requests(url)
        return self.__create_euroleague_event(
            response.text, TEAM_INFORMATION_EVENT_NAME, "json", {"team_id": team_id.team_code})

    def download_league_information(self) -> Event:
        response = get_requests(self.__api.url_v2)
        return self.__create_euroleague_event(
            response.text, LEAGUE_INFORMATION_EVENT_NAME, "json", {})

    def download_matches_in_season(self, season_end_year) -> Event:
        response = get_requests(
            self.__api.url_v1,
            params={"seasonCode": f"{self.__api.competition}{self._get_season_start_year(season_end_year)}"})
        return self.__create_euroleague_event(
            response.text, SEASON_MATCHES_EVENT_NAME, "xml", {"season": season_end_year})

    def download_season_information(self, season_end_year) -> Event:

        # TODO Find the source of the information of a season (name, dates...), which is not in the matches list

        raise NotImplementedError("The source of the season information is not defined yet.")

    def download_teams_in_season(self, season_end_year) -> Event:
        url = f"{self.__api.url_v2}/seasons/{self.__api.competition}{self._get_season_start_year(season_end_year)}/clubs"
        response = get_requests(url)
        return self.__create_euroleague_event(
            response.text, SEASON_TEAMS_EVENT_NAME, "json", {"season": season_end_year})

    def __create_euroleague_event(self, string_event, event_type, data_format,
                                  event_params):
        metadata = EventMetadata(
            source_league=self.SOURCE,
            event_type=event_type,
            data_format=data_format,
            event_params={**event_params})
        return Event(string_event, metadata)

    def _get_season_start_year(self, season_end_year):
        return season_end_year - 1
