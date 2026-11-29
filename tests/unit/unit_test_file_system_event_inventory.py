import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from common.config import (MATCH_STATS_EVENT_NAME, PLAYERS_INFORMATION_EVENT_NAME, SEASON_MATCHES_EVENT_NAME,
                           TEAM_INFORMATION_EVENT_NAME, TEAM_PLAYERS_EVENT_NAME)
from common.events.event import Event, EventMetadata
from common.file_system_event_layout import FileSystemEventLayout
from common.id_mappers.euroleague_id_mapper import EuroleagueIdMapper
from ingestion.downloader.euroleague_event_downloader import EuroleagueEventDownloader
from ingestion.inventory.file_system_event_inventory import FileSystemEventInventory
from ingestion.storage.file_system_event_storage import FileSystemEventStorage
from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId

GET_REQUESTS = "ingestion.downloader.euroleague_event_downloader.get_requests"


class TestFileSystemEventInventory(unittest.TestCase):

    def setUp(self):
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        self.layout = FileSystemEventLayout(Path(tmp_dir.name).resolve())
        self.storage = FileSystemEventStorage(self.layout)
        self.inventory = FileSystemEventInventory(self.layout, "euroleague")

    def store(self, league="euroleague", event_type=MATCH_STATS_EVENT_NAME, event_date=None, **event_params):
        metadata = EventMetadata(league, event_type, "json", event_params)
        self.storage.store_event(Event("{}", metadata, event_date))

    def test_is_empty_when_nothing_was_stored(self):
        self.assertEqual(set(), self.inventory.match_stats_in_inventory(2024))

    def test_returns_the_match_ids_stored_for_the_season(self):
        self.store(season=2024, game_code=5)
        self.store(season=2024, game_code=97)

        self.assertEqual({MatchId("euroleague", 2024, "5"), MatchId("euroleague", 2024, "97")},
                         self.inventory.match_stats_in_inventory(2024))

    def test_match_numbers_are_text(self):
        self.store(season=2024, game_code=97)

        (match_id,) = self.inventory.match_stats_in_inventory(2024)

        self.assertIsInstance(match_id.match_number, str)
        self.assertIsInstance(match_id.season_end_year, int)

    def test_a_match_downloaded_several_times_appears_once(self):
        self.store(season=2024, game_code=5, event_date=1000.0)
        self.store(season=2024, game_code=5, event_date=2000.0)

        self.assertEqual({MatchId("euroleague", 2024, "5")}, self.inventory.match_stats_in_inventory(2024))

    def test_ignores_other_seasons(self):
        self.store(season=2023, game_code=5)
        self.store(season=2024, game_code=6)

        self.assertEqual({MatchId("euroleague", 2024, "6")}, self.inventory.match_stats_in_inventory(2024))
        self.assertEqual({MatchId("euroleague", 2023, "5")}, self.inventory.match_stats_in_inventory(2023))

    def test_ignores_other_leagues(self):
        self.store(league="nba", season=2024, game_code=5)
        self.store(league="euroleague", season=2024, game_code=6)

        self.assertEqual({MatchId("euroleague", 2024, "6")}, self.inventory.match_stats_in_inventory(2024))
        self.assertEqual({MatchId("nba", 2024, "5")},
                         FileSystemEventInventory(self.layout, "nba").match_stats_in_inventory(2024))

    def test_ignores_other_event_types(self):
        self.store(event_type=SEASON_MATCHES_EVENT_NAME, season=2024)
        self.store(season=2024, game_code=6)

        self.assertEqual({MatchId("euroleague", 2024, "6")}, self.inventory.match_stats_in_inventory(2024))

    def test_ignores_files_that_are_not_events(self):
        self.store(season=2024, game_code=6)
        season_folder = self.layout.root / "euroleague" / MATCH_STATS_EVENT_NAME / "2024"
        (season_folder / "notes.txt").write_text("x")
        (season_folder / "7.json").write_text("{}")
        (season_folder / "8_123.json").mkdir()

        self.assertEqual({MatchId("euroleague", 2024, "6")}, self.inventory.match_stats_in_inventory(2024))

    def test_recognizes_the_matches_stored_by_the_downloader_with_the_ids_the_mapper_creates(self):
        mapper = EuroleagueIdMapper()
        match_id = mapper.get_generic_match_id("E2023_97")
        with patch(GET_REQUESTS, return_value=Mock(text="{}")):
            self.storage.store_event(EuroleagueEventDownloader().download_stats_of_match(match_id))

        self.assertIn(match_id, self.inventory.match_stats_in_inventory(match_id.season_end_year))
        self.assertNotIn(mapper.get_generic_match_id("E2023_98"), self.inventory.match_stats_in_inventory(2024))

    def store_team(self, league="euroleague", event_type=TEAM_INFORMATION_EVENT_NAME, event_date=None, **event_params):
        self.store(league=league, event_type=event_type, event_date=event_date, **event_params)

    def test_teams_are_empty_when_nothing_was_stored(self):
        self.assertEqual(set(), self.inventory.teams_in_inventory())

    def test_returns_the_team_ids_stored(self):
        self.store_team(team_id="MAD")
        self.store_team(team_id="RED")

        self.assertEqual({TeamId("euroleague", "MAD"), TeamId("euroleague", "RED")},
                         self.inventory.teams_in_inventory())

    def test_a_team_downloaded_several_times_appears_once(self):
        self.store_team(team_id="MAD", event_date=1000.0)
        self.store_team(team_id="MAD", event_date=2000.0)

        self.assertEqual({TeamId("euroleague", "MAD")}, self.inventory.teams_in_inventory())

    def test_teams_ignore_other_leagues(self):
        self.store_team(league="nba", team_id="LAL")
        self.store_team(league="euroleague", team_id="MAD")

        self.assertEqual({TeamId("euroleague", "MAD")}, self.inventory.teams_in_inventory())
        self.assertEqual({TeamId("nba", "LAL")}, FileSystemEventInventory(self.layout, "nba").teams_in_inventory())

    def test_teams_ignore_other_event_types(self):
        self.store_team(event_type=TEAM_PLAYERS_EVENT_NAME, season=2024, team_id="BAR")
        self.store_team(event_type=MATCH_STATS_EVENT_NAME, season=2024, game_code=5)
        self.store_team(team_id="MAD")

        self.assertEqual({TeamId("euroleague", "MAD")}, self.inventory.teams_in_inventory())

    def test_teams_ignore_files_that_are_not_events(self):
        self.store_team(team_id="MAD")
        team_folder = self.layout.root / "euroleague" / TEAM_INFORMATION_EVENT_NAME
        (team_folder / "notes.txt").write_text("x")
        (team_folder / "RED.json").write_text("{}")
        (team_folder / "BAR_123.json").mkdir()

        self.assertEqual({TeamId("euroleague", "MAD")}, self.inventory.teams_in_inventory())

    def test_recognizes_the_teams_stored_by_the_downloader(self):
        team_id = TeamId("euroleague", "MAD")
        with patch(GET_REQUESTS, return_value=Mock(text="{}")):
            self.storage.store_event(EuroleagueEventDownloader().download_team_information(team_id))

        self.assertIn(team_id, self.inventory.teams_in_inventory())
        self.assertNotIn(TeamId("euroleague", "RED"), self.inventory.teams_in_inventory())

    def store_player(self, league="euroleague", event_type=PLAYERS_INFORMATION_EVENT_NAME, event_date=None, **event_params):
        self.store(league=league, event_type=event_type, event_date=event_date, **event_params)

    def test_players_are_empty_when_nothing_was_stored(self):
        self.assertEqual(set(), self.inventory.players_in_inventory())

    def test_returns_the_player_ids_stored(self):
        self.store_player(player_id="010623")
        self.store_player(player_id="006540")

        self.assertEqual({PlayerId("euroleague", "010623"), PlayerId("euroleague", "006540")},
                         self.inventory.players_in_inventory())

    def test_player_codes_keep_their_leading_zeros_and_letters(self):
        self.store_player(player_id="010623")
        self.store_player(player_id="TGB")

        codes = {player_id.player_code for player_id in self.inventory.players_in_inventory()}

        self.assertEqual({"010623", "TGB"}, codes)

    def test_a_player_downloaded_several_times_appears_once(self):
        self.store_player(player_id="TGB", event_date=1000.0)
        self.store_player(player_id="TGB", event_date=2000.0)

        self.assertEqual({PlayerId("euroleague", "TGB")}, self.inventory.players_in_inventory())

    def test_players_ignore_other_leagues(self):
        self.store_player(league="nba", player_id="203999")
        self.store_player(league="euroleague", player_id="TGB")

        self.assertEqual({PlayerId("euroleague", "TGB")}, self.inventory.players_in_inventory())
        self.assertEqual({PlayerId("nba", "203999")},
                         FileSystemEventInventory(self.layout, "nba").players_in_inventory())

    def test_players_ignore_other_event_types(self):
        self.store_player(event_type=TEAM_PLAYERS_EVENT_NAME, season=2024, team_id="MAD")
        self.store_player(event_type=TEAM_INFORMATION_EVENT_NAME, team_id="RED")
        self.store_player(player_id="TGB")

        self.assertEqual({PlayerId("euroleague", "TGB")}, self.inventory.players_in_inventory())

    def test_players_ignore_files_that_are_not_events(self):
        self.store_player(player_id="TGB")
        player_folder = self.layout.root / "euroleague" / PLAYERS_INFORMATION_EVENT_NAME
        (player_folder / "notes.txt").write_text("x")
        (player_folder / "CVM.json").write_text("{}")
        (player_folder / "BMT_123.json").mkdir()

        self.assertEqual({PlayerId("euroleague", "TGB")}, self.inventory.players_in_inventory())

    def test_recognizes_the_players_stored_by_the_downloader(self):
        player_id = PlayerId("euroleague", "010623")
        with patch(GET_REQUESTS, return_value=Mock(text="{}")):
            self.storage.store_event(EuroleagueEventDownloader().download_player_information(player_id))

        self.assertIn(player_id, self.inventory.players_in_inventory())
        self.assertNotIn(PlayerId("euroleague", "TGB"), self.inventory.players_in_inventory())


if __name__ == "__main__":
    unittest.main()
