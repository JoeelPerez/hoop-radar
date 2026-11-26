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
from ingestion.ingestion_orchestrator import IngestionOrchestrator
from ingestion.storage.file_system_event_storage import FileSystemEventStorage
from model.match_id import MatchId

GET_REQUESTS = "ingestion.downloader.euroleague_event_downloader.get_requests"
API = "https://api-live.euroleague.net"


def game(code, number):
    return (f"<game><round>RS</round><date>Dec 01, 2023</date><time>20:00</time><gamenumber>{number}</gamenumber>"
            f"<gamecode>{code}</gamecode><homecode>RED</homecode><homescore>97</homescore>"
            f"<awaycode>IST</awaycode><awayscore>83</awayscore><played>true</played></game>")


SEASON_MATCHES = f"<results>{game('E2023_97', 97)}{game('E2023_122', 122)}</results>"


class TestIngestionOrchestrator(unittest.TestCase):

    def setUp(self):
        self.requested_urls = []

        def fake_get_requests(url, params=None):
            self.requested_urls.append(url)
            if "games" in url:
                return Mock(text=json.dumps({"url": url}))
            return Mock(text=SEASON_MATCHES)

        patcher = patch(GET_REQUESTS, side_effect=fake_get_requests)
        patcher.start()
        self.addCleanup(patcher.stop)
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        self.layout = FileSystemEventLayout(Path(tmp_dir.name).resolve())
        self.loader = FileSystemEventLoader(self.layout)
        self.orchestrator = IngestionOrchestrator(
            EuroleagueEventDownloader(), FileSystemEventStorage(self.layout),
            EuroleagueSeasonMatchesParser(), EuroleagueIdMapper())

    def stats_urls(self):
        return [url for url in self.requested_urls if "games" in url]

    def load_stats(self, game_code):
        return self.loader.load_latest_event("euroleague", "match_stats", {"season": 2023, "game_code": game_code})

    def test_ingesting_a_season_stores_the_season_matches_it_downloaded(self):
        self.orchestrator.ingest_full_season(2023)

        event = self.loader.load_latest_event("euroleague", "season_matches", {"season": 2023})
        self.assertEqual(SEASON_MATCHES, event.event_string)

    def test_ingesting_a_season_downloads_the_stats_of_every_match_from_the_api(self):
        self.orchestrator.ingest_full_season(2023)

        self.assertEqual([f"{API}/v3/competitions/E/seasons/E2023/games/97/stats",
                          f"{API}/v3/competitions/E/seasons/E2023/games/122/stats"], self.stats_urls())

    def test_ingesting_a_season_stores_the_stats_of_every_match_under_its_own_identity(self):
        self.orchestrator.ingest_full_season(2023)

        for number in (97, 122):
            with self.subTest(game_code=number):
                self.assertIn(f"games/{number}/stats", json.loads(self.load_stats(number).event_string)["url"])

    def test_ingesting_a_season_stores_nothing_else(self):
        self.orchestrator.ingest_full_season(2023)

        stored = [path for path in self.layout.root.rglob("*") if path.is_file()]
        self.assertEqual(3, len(stored))

    def test_ingest_match_downloads_and_stores_the_stats_of_that_match(self):
        self.orchestrator.ingest_match(MatchId("euroleague", 2024, 97))

        self.assertEqual([f"{API}/v3/competitions/E/seasons/E2023/games/97/stats"], self.requested_urls)
        self.assertIsInstance(self.load_stats(97), Event)


if __name__ == "__main__":
    unittest.main()
