import tempfile
import unittest
from pathlib import Path

from common.config import MATCH_STATS_EVENT_NAME, SEASON_MATCHES_EVENT_NAME
from common.events.event import Event, EventMetadata
from common.file_system_event_layout import FileSystemEventLayout
from ingestion.inventory.file_system_event_inventory import FileSystemEventInventory
from ingestion.storage.file_system_event_storage import FileSystemEventStorage


class TestFileSystemEventInventory(unittest.TestCase):

    def setUp(self):
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        self.layout = FileSystemEventLayout(Path(tmp_dir.name).resolve())
        self.storage = FileSystemEventStorage(self.layout)
        self.inventory = FileSystemEventInventory(self.layout)

    def store(self, league="euroleague", event_type=MATCH_STATS_EVENT_NAME, event_date=None, **event_params):
        metadata = EventMetadata(league, event_type, "json", event_params)
        self.storage.store_event(Event("{}", metadata, event_date))

    def test_is_empty_when_nothing_was_stored(self):
        self.assertEqual(set(), self.inventory.match_stats_in_inventory("euroleague", 2023))

    def test_returns_the_game_codes_stored_for_the_season(self):
        self.store(season=2023, game_code=5)
        self.store(season=2023, game_code=97)

        self.assertEqual({"5", "97"}, self.inventory.match_stats_in_inventory("euroleague", 2023))

    def test_a_match_downloaded_several_times_appears_once(self):
        self.store(season=2023, game_code=5, event_date=1000.0)
        self.store(season=2023, game_code=5, event_date=2000.0)

        self.assertEqual({"5"}, self.inventory.match_stats_in_inventory("euroleague", 2023))

    def test_ignores_other_seasons(self):
        self.store(season=2022, game_code=5)
        self.store(season=2023, game_code=6)

        self.assertEqual({"6"}, self.inventory.match_stats_in_inventory("euroleague", 2023))
        self.assertEqual({"5"}, self.inventory.match_stats_in_inventory("euroleague", 2022))

    def test_ignores_other_leagues(self):
        self.store(league="nba", season=2023, game_code=5)
        self.store(league="euroleague", season=2023, game_code=6)

        self.assertEqual({"6"}, self.inventory.match_stats_in_inventory("euroleague", 2023))
        self.assertEqual({"5"}, self.inventory.match_stats_in_inventory("nba", 2023))

    def test_ignores_other_event_types(self):
        self.store(event_type=SEASON_MATCHES_EVENT_NAME, season=2023)
        self.store(season=2023, game_code=6)

        self.assertEqual({"6"}, self.inventory.match_stats_in_inventory("euroleague", 2023))

    def test_ignores_files_that_are_not_events(self):
        self.store(season=2023, game_code=6)
        season_folder = self.layout.root / "euroleague" / MATCH_STATS_EVENT_NAME / "2023"
        (season_folder / "notes.txt").write_text("x")
        (season_folder / "7.json").write_text("{}")
        (season_folder / "subfolder_123.json").mkdir()

        self.assertEqual({"6"}, self.inventory.match_stats_in_inventory("euroleague", 2023))


if __name__ == "__main__":
    unittest.main()
