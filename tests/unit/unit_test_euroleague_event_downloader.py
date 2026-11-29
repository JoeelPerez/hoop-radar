import unittest
from unittest.mock import Mock, patch

from common.config import (
    LEAGUE_INFORMATION_EVENT_NAME,
    MATCH_STATS_EVENT_NAME,
    PLAYERS_INFORMATION_EVENT_NAME,
    SEASON_MATCHES_EVENT_NAME,
    SEASON_TEAMS_EVENT_NAME,
    TEAM_INFORMATION_EVENT_NAME,
    TEAM_PLAYERS_EVENT_NAME,
)
from common.events.event import Event
from ingestion.downloader.euroleague_event_downloader import EuroleagueEventDownloader
from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId


GET_REQUESTS = "ingestion.downloader.euroleague_event_downloader.get_requests"
RESPONSE_TEXT = "raw response body"
API = "https://api-live.euroleague.net"


class TestEuroleagueEventDownloader(unittest.TestCase):

    def setUp(self):
        patcher = patch(GET_REQUESTS, return_value=Mock(text=RESPONSE_TEXT))
        self.get_requests = patcher.start()
        self.addCleanup(patcher.stop)
        self.downloader = EuroleagueEventDownloader()

    def assert_event(self, event, event_type, data_format, event_params):
        self.assertIsInstance(event, Event)
        self.assertEqual(RESPONSE_TEXT, event.event_string)
        self.assertEqual("euroleague", event.metadata.source_league)
        self.assertEqual(event_type, event.metadata.event_type)
        self.assertEqual(data_format, event.metadata.data_format)
        self.assertEqual(event_params, event.metadata.event_params)

    def test_download_stats_of_match(self):
        event = self.downloader.download_stats_of_match(MatchId("euroleague", 2025, "5"))

        self.get_requests.assert_called_once_with(
            f"{API}/v3/competitions/E/seasons/E2024/games/5/stats")
        self.assert_event(event, MATCH_STATS_EVENT_NAME, "json",
                          {"season": 2025, "game_code": "5"})

    def test_download_stats_of_match_asks_the_api_for_the_year_the_season_starts(self):
        self.downloader.download_stats_of_match(MatchId("euroleague", 2024, "122"))

        self.get_requests.assert_called_once_with(
            f"{API}/v3/competitions/E/seasons/E2023/games/122/stats")

    def test_download_team_players(self):
        event = self.downloader.download_players_in_team(
            team_id=TeamId("euroleague", "MAD"), season_end_year=2025)

        self.get_requests.assert_called_once_with(
            f"{API}/v2/competitions/E/seasons/E2024/clubs/MAD/people")
        self.assert_event(event, TEAM_PLAYERS_EVENT_NAME, "json",
                          {"season": 2025, "team_id": "MAD"})

    def test_download_player_information(self):
        event = self.downloader.download_player_information(
            player_id=PlayerId("euroleague", "012656"))

        self.get_requests.assert_called_once_with(
            f"{API}/v2/people/012656")
        self.assert_event(event, PLAYERS_INFORMATION_EVENT_NAME, "json",
                          {"player_id": "012656"})

    def test_download_player_information_accepts_codes_made_of_letters(self):
        event = self.downloader.download_player_information(PlayerId("euroleague", "TGB"))

        self.get_requests.assert_called_once_with(f"{API}/v2/people/TGB")
        self.assert_event(event, PLAYERS_INFORMATION_EVENT_NAME, "json", {"player_id": "TGB"})

    def test_download_team_information(self):
        event = self.downloader.download_team_information(team_id=TeamId("euroleague", "MAD"))

        self.get_requests.assert_called_once_with(
            f"{API}/v2/clubs/MAD")
        self.assert_event(event, TEAM_INFORMATION_EVENT_NAME, "json",
                          {"team_id": "MAD"})

    def test_download_league_information(self):
        event = self.downloader.download_league_information()

        self.get_requests.assert_called_once_with(
            f"{API}/v2/competitions/E")
        self.assert_event(event, LEAGUE_INFORMATION_EVENT_NAME, "json", {})

    def test_download_season_matches(self):
        event = self.downloader.download_matches_in_season(season_end_year=2025)

        self.get_requests.assert_called_once_with(
            f"{API}/v1/results/", params={"seasonCode": "E2024"})
        self.assert_event(event, SEASON_MATCHES_EVENT_NAME, "xml",
                          {"season": 2025})

    def test_download_teams_in_season(self):
        event = self.downloader.download_teams_in_season(season_end_year=2025)

        self.get_requests.assert_called_once_with(
            f"{API}/v2/competitions/E/seasons/E2024/clubs")
        self.assert_event(event, SEASON_TEAMS_EVENT_NAME, "json", {"season": 2025})

    def test_download_season_information_is_not_implemented_yet(self):
        with self.assertRaisesRegex(NotImplementedError, "season information is not defined"):
            self.downloader.download_season_information(season_end_year=2025)

        self.get_requests.assert_not_called()


if __name__ == "__main__":
    unittest.main()
