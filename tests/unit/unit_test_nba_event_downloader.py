import unittest
from unittest.mock import Mock, patch

from common.config import (MATCH_STATS_EVENT_NAME, PLAYERS_INFORMATION_EVENT_NAME, SEASON_MATCHES_EVENT_NAME,
                           SEASON_TEAMS_EVENT_NAME, TEAM_INFORMATION_EVENT_NAME, TEAM_PLAYERS_EVENT_NAME)
from common.events.event import Event
from ingestion.downloader.nba_event_donwloader import NbaEventDownloader
from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId


SCHEDULE_ENDPOINT = "ingestion.downloader.nba_event_donwloader.ScheduleLeagueV2"
BOX_SCORE_ENDPOINT = "ingestion.downloader.nba_event_donwloader.BoxScoreTraditionalV3"
STANDINGS_ENDPOINT = "ingestion.downloader.nba_event_donwloader.LeagueStandingsV3"
TEAM_DETAILS_ENDPOINT = "ingestion.downloader.nba_event_donwloader.TeamDetails"
PLAYER_INFORMATION_ENDPOINT = "ingestion.downloader.nba_event_donwloader.CommonPlayerInfo"
PLAYER_GAME_LOGS_ENDPOINT = "ingestion.downloader.nba_event_donwloader.PlayerGameLogs"
RESPONSE_TEXT = "raw response body"


class TestNbaEventDownloader(unittest.TestCase):

    def setUp(self):
        self.schedule_endpoint = self.patch_endpoint(SCHEDULE_ENDPOINT)
        self.box_score_endpoint = self.patch_endpoint(BOX_SCORE_ENDPOINT)
        self.standings_endpoint = self.patch_endpoint(STANDINGS_ENDPOINT)
        self.team_details_endpoint = self.patch_endpoint(TEAM_DETAILS_ENDPOINT)
        self.player_information_endpoint = self.patch_endpoint(PLAYER_INFORMATION_ENDPOINT)
        self.player_game_logs_endpoint = self.patch_endpoint(PLAYER_GAME_LOGS_ENDPOINT)
        self.downloader = NbaEventDownloader()

    def patch_endpoint(self, endpoint_path):
        patcher = patch(endpoint_path, return_value=Mock(get_response=Mock(return_value=RESPONSE_TEXT)))
        endpoint = patcher.start()
        self.addCleanup(patcher.stop)
        return endpoint

    def test_download_matches_in_season_asks_for_the_schedule_of_the_nba_season(self):
        self.downloader.download_matches_in_season(season_end_year=2025)

        self.schedule_endpoint.assert_called_once_with(league_id="00", season="2024-25", timeout=60)

    def test_season_is_named_with_the_year_it_starts_and_the_last_two_digits_of_the_year_it_ends(self):
        for season_end_year, season_name in ((2025, "2024-25"), (2010, "2009-10"), (2000, "1999-00")):
            with self.subTest(season_end_year=season_end_year):
                self.schedule_endpoint.reset_mock()

                self.downloader.download_matches_in_season(season_end_year)

                self.assertEqual(season_name, self.schedule_endpoint.call_args.kwargs["season"])

    def test_download_matches_in_season_creates_the_season_matches_event(self):
        event = self.downloader.download_matches_in_season(season_end_year=2025)

        self.assertIsInstance(event, Event)
        self.assertEqual("nba", event.metadata.source_league)
        self.assertEqual(SEASON_MATCHES_EVENT_NAME, event.metadata.event_type)
        self.assertEqual("json", event.metadata.data_format)
        self.assertEqual({"season": 2025}, event.metadata.event_params)

    def test_download_matches_in_season_keeps_the_response_as_it_comes(self):
        event = self.downloader.download_matches_in_season(season_end_year=2025)

        self.assertEqual(RESPONSE_TEXT, event.event_string)

    def test_download_matches_in_season_lets_the_failure_through(self):
        self.schedule_endpoint.side_effect = RuntimeError("API down")

        with self.assertRaisesRegex(RuntimeError, "API down"):
            self.downloader.download_matches_in_season(season_end_year=2025)


    def test_download_stats_of_match_asks_for_the_box_score_of_that_game(self):
        self.downloader.download_stats_of_match(MatchId("nba", 2025, "0022400001"))

        self.box_score_endpoint.assert_called_once_with(game_id="0022400001", timeout=60)
        self.schedule_endpoint.assert_not_called()

    def test_download_stats_of_match_creates_the_match_stats_event(self):
        event = self.downloader.download_stats_of_match(MatchId("nba", 2025, "0022400001"))

        self.assertIsInstance(event, Event)
        self.assertEqual("nba", event.metadata.source_league)
        self.assertEqual(MATCH_STATS_EVENT_NAME, event.metadata.event_type)
        self.assertEqual("json", event.metadata.data_format)
        self.assertEqual({"season": 2025, "game_code": "0022400001"}, event.metadata.event_params)

    def test_download_stats_of_match_keeps_the_response_as_it_comes(self):
        event = self.downloader.download_stats_of_match(MatchId("nba", 2025, "0022400001"))

        self.assertEqual(RESPONSE_TEXT, event.event_string)

    def test_download_stats_of_match_lets_the_failure_through(self):
        self.box_score_endpoint.side_effect = RuntimeError("API down")

        with self.assertRaisesRegex(RuntimeError, "API down"):
            self.downloader.download_stats_of_match(MatchId("nba", 2025, "0022400001"))


    def assert_event(self, event, event_type, event_params):
        self.assertIsInstance(event, Event)
        self.assertEqual(RESPONSE_TEXT, event.event_string)
        self.assertEqual("nba", event.metadata.source_league)
        self.assertEqual(event_type, event.metadata.event_type)
        self.assertEqual("json", event.metadata.data_format)
        self.assertEqual(event_params, event.metadata.event_params)

    def test_download_teams_in_season_asks_for_the_standings_of_the_nba_season(self):
        self.downloader.download_teams_in_season(season_end_year=2025)

        self.standings_endpoint.assert_called_once_with(league_id="00", season="2024-25", timeout=60)

    def test_download_teams_in_season_creates_the_season_teams_event(self):
        event = self.downloader.download_teams_in_season(season_end_year=2025)

        self.assert_event(event, SEASON_TEAMS_EVENT_NAME, {"season": 2025})

    def test_download_teams_in_season_lets_the_failure_through(self):
        self.standings_endpoint.side_effect = RuntimeError("API down")

        with self.assertRaisesRegex(RuntimeError, "API down"):
            self.downloader.download_teams_in_season(season_end_year=2025)

    def test_download_team_information_asks_for_the_details_of_that_team(self):
        self.downloader.download_team_information(TeamId("nba", "1610612747"))

        self.team_details_endpoint.assert_called_once_with(team_id="1610612747", timeout=60)

    def test_download_team_information_creates_the_team_info_event(self):
        event = self.downloader.download_team_information(TeamId("nba", "1610612747"))

        self.assert_event(event, TEAM_INFORMATION_EVENT_NAME, {"team_id": "1610612747"})

    def test_download_team_information_lets_the_failure_through(self):
        self.team_details_endpoint.side_effect = RuntimeError("API down")

        with self.assertRaisesRegex(RuntimeError, "API down"):
            self.downloader.download_team_information(TeamId("nba", "1610612747"))

    def test_download_player_information_asks_for_the_information_of_that_player(self):
        self.downloader.download_player_information(PlayerId("nba", "2544"))

        self.player_information_endpoint.assert_called_once_with(player_id="2544", timeout=60)

    def test_download_player_information_creates_the_player_info_event(self):
        event = self.downloader.download_player_information(PlayerId("nba", "2544"))

        self.assert_event(event, PLAYERS_INFORMATION_EVENT_NAME, {"player_id": "2544"})

    def test_download_player_information_lets_the_failure_through(self):
        self.player_information_endpoint.side_effect = RuntimeError("API down")

        with self.assertRaisesRegex(RuntimeError, "API down"):
            self.downloader.download_player_information(PlayerId("nba", "2544"))


    def test_download_players_in_team_asks_for_the_game_logs_of_the_team_in_the_nba_season(self):
        self.downloader.download_players_in_team(TeamId("nba", "1610612742"), season_end_year=2025)

        self.player_game_logs_endpoint.assert_called_once_with(
            season_nullable="2024-25", team_id_nullable="1610612742", timeout=60)

    def test_download_players_in_team_creates_the_team_players_event(self):
        event = self.downloader.download_players_in_team(TeamId("nba", "1610612742"), season_end_year=2025)

        self.assert_event(event, TEAM_PLAYERS_EVENT_NAME, {"season": 2025, "team_id": "1610612742"})

    def test_download_players_in_team_lets_the_failure_through(self):
        self.player_game_logs_endpoint.side_effect = RuntimeError("API down")

        with self.assertRaisesRegex(RuntimeError, "API down"):
            self.downloader.download_players_in_team(TeamId("nba", "1610612742"), season_end_year=2025)


    def assert_no_request_was_made(self):
        for endpoint in (self.schedule_endpoint, self.box_score_endpoint, self.standings_endpoint,
                         self.team_details_endpoint, self.player_information_endpoint, self.player_game_logs_endpoint):
            endpoint.assert_not_called()

    def test_download_league_information_is_not_implemented_yet(self):
        with self.assertRaisesRegex(NotImplementedError, "league information is not defined"):
            self.downloader.download_league_information()

        self.assert_no_request_was_made()

    def test_download_season_information_is_not_implemented_yet(self):
        with self.assertRaisesRegex(NotImplementedError, "season information is not defined"):
            self.downloader.download_season_information(season_end_year=2025)

        self.assert_no_request_was_made()


if __name__ == "__main__":
    unittest.main()
