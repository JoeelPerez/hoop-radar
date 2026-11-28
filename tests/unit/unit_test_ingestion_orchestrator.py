import contextlib
import io
import itertools
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from common.events.event import Event
from common.file_system_event_layout import FileSystemEventLayout
from deserialization.loader.file_system_event_loader import FileSystemEventLoader
from deserialization.parser.euroleague.euroleague_season_matches_paser import EuroleagueSeasonMatchesParser
from ingestion.downloader.euroleague_event_downloader import EuroleagueEventDownloader
from ingestion.ingestion_orchestrator import IngestionOrchestrator
from ingestion.inventory.file_system_event_inventory import FileSystemEventInventory
from ingestion.storage.file_system_event_storage import FileSystemEventStorage
from model.match_id import MatchId

GET_REQUESTS = "ingestion.downloader.euroleague_event_downloader.get_requests"
EVENT_CLOCK = "common.events.event.time"
API = "https://api-live.euroleague.net"


def match_id(number):
    return MatchId("euroleague", 2024, number)


def game(code, number):
    return (f"<game><round>RS</round><date>Dec 01, 2023</date><time>20:00</time><gamenumber>{number}</gamenumber>"
            f"<gamecode>{code}</gamecode><homecode>RED</homecode><homescore>97</homescore>"
            f"<awaycode>IST</awaycode><awayscore>83</awayscore><played>true</played></game>")


def season_matches(*numbers):
    return "<results>" + "".join(game(f"E2023_{number}", number) for number in numbers) + "</results>"


class TestIngestionOrchestrator(unittest.TestCase):

    def setUp(self):
        self.requests = []
        self.failing_urls = set()
        self.season_matches_body = season_matches(97, 122)

        def fake_get_requests(url, params=None):
            self.requests.append((url, params))
            if url in self.failing_urls:
                raise RuntimeError("API down")
            if "games" in url:
                return Mock(text=json.dumps({"url": url}))
            return Mock(text=self.season_matches_body)

        for patcher in (patch(GET_REQUESTS, side_effect=fake_get_requests),
                        patch(EVENT_CLOCK, Mock(time=Mock(side_effect=itertools.count(1700000000.0, 1.0))))):
            patcher.start()
            self.addCleanup(patcher.stop)
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        self.layout = FileSystemEventLayout(Path(tmp_dir.name).resolve())
        self.loader = FileSystemEventLoader(self.layout)
        self.orchestrator = IngestionOrchestrator(
            EuroleagueEventDownloader(), FileSystemEventStorage(self.layout), EuroleagueSeasonMatchesParser(),
            FileSystemEventInventory(self.layout, "euroleague"))

    def run_quietly(self, action, *arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = action(*arguments)
        return result, output.getvalue()

    def stats_urls(self):
        return [url for url, _ in self.requests if "games" in url]

    def stored_files(self):
        return [path for path in self.layout.root.rglob("*") if path.is_file()]

    def load_stats(self, game_code):
        return self.loader.load_latest_event("euroleague", "match_stats", {"season": 2024, "game_code": game_code})

    def stats_url(self, number):
        return f"{API}/v3/competitions/E/seasons/E2023/games/{number}/stats"

    def test_ingest_season_matches_returns_the_ids_of_the_matches_of_the_season(self):
        ids = self.orchestrator.ingest_season_matches(2024)

        self.assertEqual([match_id(97), match_id(122)], ids)

    def test_ingest_season_matches_returns_no_ids_for_a_season_without_matches(self):
        self.season_matches_body = season_matches()

        self.assertEqual([], self.orchestrator.ingest_season_matches(2024))

    def test_ingest_season_matches_stores_the_event_it_downloaded(self):
        self.orchestrator.ingest_season_matches(2024)

        event = self.loader.load_latest_event("euroleague", "season_matches", {"season": 2024})
        self.assertEqual(self.season_matches_body, event.event_string)

    def test_ingest_season_matches_asks_the_api_for_the_year_the_season_starts(self):
        self.orchestrator.ingest_season_matches(2024)

        self.assertEqual({"seasonCode": "E2023"}, self.requests[0][1])

    def test_ingest_season_matches_downloads_and_stores_nothing_else(self):
        self.orchestrator.ingest_season_matches(2024)

        self.assertEqual(1, len(self.requests))
        self.assertEqual(1, len(self.stored_files()))

    def test_ingest_matches_downloads_and_stores_the_stats_of_the_given_matches(self):
        result, _ = self.run_quietly(self.orchestrator.ingest_matches, [match_id(122), match_id(97)])

        self.assertEqual([self.stats_url(122), self.stats_url(97)], self.stats_urls())
        self.assertEqual(([match_id(122), match_id(97)], []), result)
        self.assertIsInstance(self.load_stats(97), Event)

    def test_ingest_matches_stores_the_stats_of_every_match_under_its_own_identity(self):
        self.run_quietly(self.orchestrator.ingest_matches, [match_id(97), match_id(122)])

        for number in (97, 122):
            with self.subTest(game_code=number):
                self.assertEqual(self.stats_url(number), json.loads(self.load_stats(number).event_string)["url"])

    def test_ingest_matches_stores_nothing_else(self):
        self.run_quietly(self.orchestrator.ingest_matches, [match_id(97), match_id(122)])

        self.assertEqual(2, len(self.stored_files()))

    def test_ingest_matches_downloads_the_matches_even_if_they_were_already_downloaded(self):
        self.run_quietly(self.orchestrator.ingest_matches, [match_id(97)])

        result, _ = self.run_quietly(self.orchestrator.ingest_matches, [match_id(97)])

        self.assertEqual(([match_id(97)], []), result)
        self.assertEqual(2, len(self.loader.load_all_events("euroleague", "match_stats", {"season": 2024, "game_code": 97})))

    def test_ingest_matches_without_matches_does_nothing(self):
        result, _ = self.run_quietly(self.orchestrator.ingest_matches, [])

        self.assertEqual(([], []), result)
        self.assertEqual([], self.requests)

    def test_a_match_that_fails_does_not_stop_the_rest(self):
        self.failing_urls = {self.stats_url(97)}

        result, _ = self.run_quietly(self.orchestrator.ingest_matches, [match_id(97), match_id(122)])

        self.assertEqual(([match_id(122)], [match_id(97)]), result)
        self.assertIsInstance(self.load_stats(122), Event)

    def test_a_match_that_fails_is_not_stored(self):
        self.failing_urls = {self.stats_url(97)}

        self.run_quietly(self.orchestrator.ingest_matches, [match_id(97), match_id(122)])

        stats_folder = self.layout.root / "euroleague" / "match_stats" / "2024"
        self.assertEqual(["122"], [path.name.split("_")[0] for path in stats_folder.iterdir()])

    def test_a_match_that_failed_can_be_ingested_later(self):
        self.failing_urls = {self.stats_url(97)}
        self.run_quietly(self.orchestrator.ingest_matches, [match_id(97)])
        self.failing_urls = set()

        result, _ = self.run_quietly(self.orchestrator.ingest_matches, [match_id(97)])

        self.assertEqual(([match_id(97)], []), result)
        self.assertIsInstance(self.load_stats(97), Event)

    def test_a_failure_reports_the_match_and_the_cause(self):
        self.failing_urls = {self.stats_url(97)}

        _, output = self.run_quietly(self.orchestrator.ingest_matches, [match_id(97)])

        self.assertIn("euroleague_2024_97", output)
        self.assertIn("API down", output)

    def test_ingest_matches_prints_how_many_matches_were_downloaded_and_failed(self):
        self.failing_urls = {self.stats_url(130), self.stats_url(131)}

        _, output = self.run_quietly(self.orchestrator.ingest_matches,
                                     [match_id(130), match_id(131), match_id(132)])

        self.assertIn("Downloaded matches: 1", output)
        self.assertIn("Failed matches: 2", output)

    def test_ingest_match_downloads_and_stores_the_stats_of_that_match(self):
        self.orchestrator.ingest_match(match_id(97))

        self.assertEqual([(self.stats_url(97), None)], self.requests)
        self.assertIsInstance(self.load_stats(97), Event)

    def test_ingest_match_lets_the_failure_through(self):
        self.failing_urls = {self.stats_url(97)}

        with self.assertRaisesRegex(RuntimeError, "API down"):
            self.orchestrator.ingest_match(match_id(97))


if __name__ == "__main__":
    unittest.main()
