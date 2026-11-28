import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from common.events.event import Event
from common.file_system_event_layout import FileSystemEventLayout
from common.id_mappers.euroleague_id_mapper import EuroleagueIdMapper
from deserialization.loader.file_system_event_loader import FileSystemEventLoader
from deserialization.parser.euroleague.euroleague_season_matches_paser import EuroleagueSeasonMatchesParser
from ingestion.downloader.euroleague_event_downloader import EuroleagueEventDownloader
from ingestion.inventory.file_system_event_inventory import FileSystemEventInventory
from ingestion.ingestion_orchestrator import IngestionOrchestrator
from ingestion.storage.file_system_event_storage import FileSystemEventStorage
from model.match_id import MatchId

GET_REQUESTS = "ingestion.downloader.euroleague_event_downloader.get_requests"
API = "https://api-live.euroleague.net"


def game(code, number):
    return (f"<game><round>RS</round><date>Dec 01, 2023</date><time>20:00</time><gamenumber>{number}</gamenumber>"
            f"<gamecode>{code}</gamecode><homecode>RED</homecode><homescore>97</homescore>"
            f"<awaycode>IST</awaycode><awayscore>83</awayscore><played>true</played></game>")


def season_matches(*numbers):
    return "<results>" + "".join(game(f"E2023_{number}", number) for number in numbers) + "</results>"


class TestIngestionOrchestrator(unittest.TestCase):

    def setUp(self):
        self.requests = []
        self.season_matches_body = season_matches(97, 122)

        def fake_get_requests(url, params=None):
            self.requests.append((url, params))
            if "games" in url:
                return Mock(text=json.dumps({"url": url}))
            return Mock(text=self.season_matches_body)

        patcher = patch(GET_REQUESTS, side_effect=fake_get_requests)
        patcher.start()
        self.addCleanup(patcher.stop)
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        self.layout = FileSystemEventLayout(Path(tmp_dir.name).resolve())
        self.loader = FileSystemEventLoader(self.layout)
        self.orchestrator = IngestionOrchestrator(
            EuroleagueEventDownloader(), FileSystemEventStorage(self.layout), EuroleagueSeasonMatchesParser(),
            EuroleagueIdMapper(), FileSystemEventInventory(self.layout, "euroleague"))

    def stats_urls(self):
        return [url for url, _ in self.requests if "games" in url]

    def stored_files(self):
        return [path for path in self.layout.root.rglob("*") if path.is_file()]

    def load_stats(self, game_code):
        return self.loader.load_latest_event("euroleague", "match_stats", {"season": 2024, "game_code": game_code})

    def stats_url(self, number):
        return f"{API}/v3/competitions/E/seasons/E2023/games/{number}/stats"

    def test_ingesting_a_season_stores_the_season_matches_it_downloaded(self):
        self.orchestrator.ingest_full_season(2024)

        event = self.loader.load_latest_event("euroleague", "season_matches", {"season": 2024})
        self.assertEqual(self.season_matches_body, event.event_string)

    def test_ingesting_a_season_asks_the_api_for_the_year_the_season_starts(self):
        self.orchestrator.ingest_full_season(2024)

        self.assertEqual({"seasonCode": "E2023"}, self.requests[0][1])

    def test_ingesting_a_season_downloads_the_stats_of_every_match_from_the_api(self):
        self.orchestrator.ingest_full_season(2024)

        self.assertEqual([self.stats_url(97), self.stats_url(122)], self.stats_urls())

    def test_ingesting_a_season_stores_the_stats_of_every_match_under_its_own_identity(self):
        self.orchestrator.ingest_full_season(2024)

        for number in (97, 122):
            with self.subTest(game_code=number):
                self.assertEqual(self.stats_url(number), json.loads(self.load_stats(number).event_string)["url"])

    def test_ingesting_a_season_stores_nothing_else(self):
        self.orchestrator.ingest_full_season(2024)

        self.assertEqual(3, len(self.stored_files()))

    def test_ingesting_the_same_season_again_downloads_no_stats_again(self):
        self.orchestrator.ingest_full_season(2024)
        self.requests.clear()

        self.orchestrator.ingest_full_season(2024)

        self.assertEqual([], self.stats_urls())
        self.assertEqual(1, len(self.requests))

    def test_ingesting_the_same_season_again_keeps_one_stats_file_per_match(self):
        self.orchestrator.ingest_full_season(2024)
        self.orchestrator.ingest_full_season(2024)

        self.assertEqual(1, len(self.loader.load_all_events("euroleague", "match_stats", {"season": 2024, "game_code": 97})))
        self.assertEqual(2, len(self.loader.load_all_events("euroleague", "season_matches", {"season": 2024})))

    def test_ingesting_a_season_again_downloads_only_the_new_matches(self):
        self.season_matches_body = season_matches(97)
        self.orchestrator.ingest_full_season(2024)
        self.requests.clear()
        self.season_matches_body = season_matches(97, 122)

        self.orchestrator.ingest_full_season(2024)

        self.assertEqual([self.stats_url(122)], self.stats_urls())

    def test_a_season_without_matches_downloads_no_stats(self):
        self.season_matches_body = season_matches()

        self.orchestrator.ingest_full_season(2024)

        self.assertEqual([], self.stats_urls())
        self.assertEqual(1, len(self.stored_files()))

    def test_ingest_match_downloads_and_stores_the_stats_of_that_match(self):
        self.orchestrator.ingest_match(MatchId("euroleague", 2024, 97))

        self.assertEqual([(self.stats_url(97), None)], self.requests)
        self.assertIsInstance(self.load_stats(97), Event)

    def test_ingest_match_downloads_the_match_even_if_it_was_already_downloaded(self):
        self.orchestrator.ingest_match(MatchId("euroleague", 2024, 97))
        self.orchestrator.ingest_match(MatchId("euroleague", 2024, 97))

        self.assertEqual(2, len(self.loader.load_all_events("euroleague", "match_stats", {"season": 2024, "game_code": 97})))


if __name__ == "__main__":
    unittest.main()
