from nba_api.stats.endpoints.scheduleleaguev2 import ScheduleLeagueV2

from common.config import NBA_SOURCE_IDENTIFIER, SEASON_MATCHES_EVENT_NAME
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
        pass

    def download_players_in_team(self, team_id: TeamId, season_end_year) -> Event:
        pass

    def download_player_information(self, player_id: PlayerId) -> Event:
        pass

    def download_teams_in_season(self, season_end_year) -> Event:
        pass

    def download_team_information(self, team_id: TeamId) -> Event:
        pass

    def download_league_information(self) -> Event:
        pass

    def download_matches_in_season(self, season_end_year) -> Event:
        schedule = ScheduleLeagueV2(league_id=self._NBA_LEAGUE_ID, season=self._get_season_name(season_end_year),
                                    timeout=self._REQUEST_TIMEOUT_SECONDS)
        return self._create_nba_event(
            schedule.get_response(), SEASON_MATCHES_EVENT_NAME, "json", {"season": season_end_year})

    def download_season_information(self, season_end_year) -> Event:
        pass

    def _create_nba_event(self, string_event, event_type, data_format, event_params):
        metadata = EventMetadata(
            source_league=self.SOURCE,
            event_type=event_type,
            data_format=data_format,
            event_params={**event_params})
        return Event(string_event, metadata)

    def _get_season_name(self, season_end_year):
        return f"{season_end_year - 1}-{season_end_year % 100:02d}"
