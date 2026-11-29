from nba_api.stats.endpoints.boxscoretraditionalv3 import BoxScoreTraditionalV3
from nba_api.stats.endpoints.commonplayerinfo import CommonPlayerInfo
from nba_api.stats.endpoints.leaguestandingsv3 import LeagueStandingsV3
from nba_api.stats.endpoints.playergamelogs import PlayerGameLogs
from nba_api.stats.endpoints.scheduleleaguev2 import ScheduleLeagueV2
from nba_api.stats.endpoints.teamdetails import TeamDetails

from common.config import (MATCH_STATS_EVENT_NAME, NBA_SOURCE_IDENTIFIER, PLAYERS_INFORMATION_EVENT_NAME,
                           SEASON_MATCHES_EVENT_NAME, SEASON_TEAMS_EVENT_NAME, TEAM_INFORMATION_EVENT_NAME,
                           TEAM_PLAYERS_EVENT_NAME)
from common.events.event import Event, EventMetadata
from ingestion.downloader.event_downloader import EventDownloader
from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId


class NbaEventDownloader(EventDownloader):

    SOURCE = NBA_SOURCE_IDENTIFIER
    _NBA_LEAGUE_ID = "00"
    _REQUEST_TIMEOUT_SECONDS = 60

    def download_stats_of_match(self, match_id: MatchId) -> Event:
        box_score = BoxScoreTraditionalV3(game_id=match_id.match_number, timeout=self._REQUEST_TIMEOUT_SECONDS)
        return self._create_nba_event(
            box_score.get_response(), MATCH_STATS_EVENT_NAME, "json",
            {"season": match_id.season_end_year, "game_code": match_id.match_number})

    def download_players_in_team(self, team_id: TeamId, season_end_year) -> Event:
        player_game_logs = PlayerGameLogs(season_nullable=self._get_season_name(season_end_year),
                                          team_id_nullable=team_id.team_code,
                                          timeout=self._REQUEST_TIMEOUT_SECONDS)
        return self._create_nba_event(
            player_game_logs.get_response(), TEAM_PLAYERS_EVENT_NAME, "json",
            {"season": season_end_year, "team_id": team_id.team_code})

    def download_player_information(self, player_id: PlayerId) -> Event:
        player_information = CommonPlayerInfo(player_id=player_id.player_code, timeout=self._REQUEST_TIMEOUT_SECONDS)
        return self._create_nba_event(
            player_information.get_response(), PLAYERS_INFORMATION_EVENT_NAME, "json", {"player_id": player_id.player_code})

    def download_teams_in_season(self, season_end_year) -> Event:
        standings = LeagueStandingsV3(league_id=self._NBA_LEAGUE_ID, season=self._get_season_name(season_end_year),
                                      timeout=self._REQUEST_TIMEOUT_SECONDS)
        return self._create_nba_event(
            standings.get_response(), SEASON_TEAMS_EVENT_NAME, "json", {"season": season_end_year})

    def download_team_information(self, team_id: TeamId) -> Event:
        team_details = TeamDetails(team_id=team_id.team_code, timeout=self._REQUEST_TIMEOUT_SECONDS)
        return self._create_nba_event(
            team_details.get_response(), TEAM_INFORMATION_EVENT_NAME, "json", {"team_id": team_id.team_code})

    def download_league_information(self) -> Event:

        # TODO Find the source of the information of the league (founding year, commissioner, champions...), which the NBA stats API does not provide

        raise NotImplementedError("The source of the league information is not defined yet.")

    def download_matches_in_season(self, season_end_year) -> Event:
        schedule = ScheduleLeagueV2(league_id=self._NBA_LEAGUE_ID, season=self._get_season_name(season_end_year),
                                    timeout=self._REQUEST_TIMEOUT_SECONDS)
        return self._create_nba_event(
            schedule.get_response(), SEASON_MATCHES_EVENT_NAME, "json", {"season": season_end_year})

    def download_season_information(self, season_end_year) -> Event:

        # TODO Find the source of the information of a season (name, dates...), which is not in the matches list

        raise NotImplementedError("The source of the season information is not defined yet.")

    def _create_nba_event(self, string_event, event_type, data_format, event_params):
        metadata = EventMetadata(
            source_league=self.SOURCE,
            event_type=event_type,
            data_format=data_format,
            event_params={**event_params})
        return Event(string_event, metadata)

    def _get_season_name(self, season_end_year):
        return f"{season_end_year - 1}-{season_end_year % 100:02d}"
