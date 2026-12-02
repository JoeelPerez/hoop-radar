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
from ingestion.parser.euroleague.euroleague_ingestion_event_parser_dispatcher import EuroleagueIngestionEventParserDispatcher
from ingestion.downloader.euroleague_event_downloader import EuroleagueEventDownloader
from ingestion.ingestion_orchestrator import IngestionOrchestrator
from ingestion.inventory.file_system_event_inventory import FileSystemEventInventory
from ingestion.storage.file_system_event_storage import FileSystemEventStorage
from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId

GET_REQUESTS = "ingestion.downloader.euroleague_event_downloader.get_requests"
EVENT_CLOCK = "common.events.event.time"
API = "https://api-live.euroleague.net"


def match_id(number):
    return MatchId("euroleague", 2024, str(number))


def game(code, number):
    return (f"<game><round>RS</round><date>Dec 01, 2023</date><time>20:00</time><gamenumber>{number}</gamenumber>"
            f"<gamecode>{code}</gamecode><homecode>RED</homecode><homescore>97</homescore>"
            f"<awaycode>IST</awaycode><awayscore>83</awayscore><played>true</played></game>")


def team_id(code):
    return TeamId("euroleague", code)


def player_id(code):
    return PlayerId("euroleague", code)


def season_teams(*codes):
    return json.dumps({"data": [{"code": code, "name": f"Team {code}"} for code in codes], "total": len(codes)})


def season_matches(*numbers):
    return "<results>" + "".join(game(f"E2023_{number}", number) for number in numbers) + "</results>"


class TestIngestionOrchestrator(unittest.TestCase):

    def setUp(self):
        self.requests = []
        self.failing_urls = set()
        self.season_matches_body = season_matches(97, 122)
        self.season_teams_body = season_teams("RED", "IST", "MAD")

        def fake_get_requests(url, params=None):
            self.requests.append((url, params))
            if url in self.failing_urls:
                raise RuntimeError("API down")
            if "games" in url:
                return Mock(text=json.dumps({"url": url}))
            if url.endswith("/clubs"):
                return Mock(text=self.season_teams_body)
            if "/clubs/" in url or "/people/" in url:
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
            EuroleagueEventDownloader(), FileSystemEventStorage(self.layout), EuroleagueIngestionEventParserDispatcher(),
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

    def team_url(self, code):
        return f"{API}/v2/clubs/{code}"

    def team_urls(self):
        return [url for url, _ in self.requests if "/clubs/" in url]

    def player_url(self, code):
        return f"{API}/v2/people/{code}"

    def player_urls(self):
        return [url for url, _ in self.requests if "/people/" in url]

    def load_player(self, code):
        return self.loader.load_latest_event("euroleague", "player_info", {"player_id": code})

    def load_team(self, code):
        return self.loader.load_latest_event("euroleague", "team_info", {"team_id": code})

    def test_ingest_season_matches_returns_the_ids_of_the_matches_of_the_season(self):
        ids = self.orchestrator.ingest_matches_in_season(2024)

        self.assertEqual([match_id(97), match_id(122)], ids)

    def test_ingest_season_matches_returns_no_ids_for_a_season_without_matches(self):
        self.season_matches_body = season_matches()

        self.assertEqual([], self.orchestrator.ingest_matches_in_season(2024))

    def test_ingest_season_matches_stores_the_event_it_downloaded(self):
        self.orchestrator.ingest_matches_in_season(2024)

        event = self.loader.load_latest_event("euroleague", "season_matches", {"season": 2024})
        self.assertEqual(self.season_matches_body, event.event_string)

    def test_ingest_season_matches_asks_the_api_for_the_year_the_season_starts(self):
        self.orchestrator.ingest_matches_in_season(2024)

        self.assertEqual({"seasonCode": "E2023"}, self.requests[0][1])

    def test_ingest_season_matches_downloads_and_stores_nothing_else(self):
        self.orchestrator.ingest_matches_in_season(2024)

        self.assertEqual(1, len(self.requests))
        self.assertEqual(1, len(self.stored_files()))

    def test_ingest_teams_in_season_returns_the_ids_of_the_teams_of_the_season(self):
        ids = self.orchestrator.ingest_teams_in_season(2024)

        self.assertEqual([TeamId("euroleague", "RED"), TeamId("euroleague", "IST"), TeamId("euroleague", "MAD")], ids)

    def test_ingest_teams_in_season_returns_no_ids_for_a_season_without_teams(self):
        self.season_teams_body = season_teams()

        self.assertEqual([], self.orchestrator.ingest_teams_in_season(2024))

    def test_ingest_teams_in_season_stores_the_event_it_downloaded(self):
        self.orchestrator.ingest_teams_in_season(2024)

        event = self.loader.load_latest_event("euroleague", "season_teams", {"season": 2024})
        self.assertEqual(self.season_teams_body, event.event_string)

    def test_ingest_teams_in_season_asks_the_api_for_the_year_the_season_starts(self):
        self.orchestrator.ingest_teams_in_season(2024)

        self.assertEqual([(f"{API}/v2/competitions/E/seasons/E2023/clubs", None)], self.requests)

    def test_ingest_teams_in_season_stores_nothing_else(self):
        self.orchestrator.ingest_teams_in_season(2024)

        self.assertEqual(1, len(self.stored_files()))

    def test_ingest_teams_in_season_lets_the_failure_through_and_stores_nothing(self):
        self.failing_urls = {f"{API}/v2/competitions/E/seasons/E2023/clubs"}

        with self.assertRaisesRegex(RuntimeError, "API down"):
            self.orchestrator.ingest_teams_in_season(2024)

        self.assertEqual([], self.stored_files())

    def test_ingest_teams_in_season_rejects_a_truncated_payload_but_keeps_the_event(self):
        self.season_teams_body = json.dumps({"data": [{"code": "RED"}], "total": 18})

        with self.assertRaisesRegex(Exception, "announces 18 teams"):
            self.orchestrator.ingest_teams_in_season(2024)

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

        self.assertIn("Error while ingesting euroleague_2024_97 (matches): API down", output)

    def test_ingest_matches_without_matches_prints_nothing(self):
        _, output = self.run_quietly(self.orchestrator.ingest_matches, [])

        self.assertEqual("", output)

    def test_ingest_matches_prints_how_many_matches_were_downloaded_and_failed(self):
        self.failing_urls = {self.stats_url(130), self.stats_url(131)}

        _, output = self.run_quietly(self.orchestrator.ingest_matches,
                                     [match_id(130), match_id(131), match_id(132)])

        self.assertIn("matches: 1 downloaded, 2 failed", output)

    def test_ingest_match_downloads_and_stores_the_stats_of_that_match(self):
        self.orchestrator.ingest_match(match_id(97))

        self.assertEqual([(self.stats_url(97), None)], self.requests)
        self.assertIsInstance(self.load_stats(97), Event)

    def test_ingest_match_lets_the_failure_through(self):
        self.failing_urls = {self.stats_url(97)}

        with self.assertRaisesRegex(RuntimeError, "API down"):
            self.orchestrator.ingest_match(match_id(97))

    def test_ingest_teams_downloads_and_stores_the_information_of_the_given_teams(self):
        result, _ = self.run_quietly(self.orchestrator.ingest_teams, [team_id("MAD"), team_id("RED")])

        self.assertEqual([self.team_url("MAD"), self.team_url("RED")], self.team_urls())
        self.assertEqual(([team_id("MAD"), team_id("RED")], []), result)
        self.assertIsInstance(self.load_team("MAD"), Event)

    def test_ingest_teams_stores_the_information_of_every_team_under_its_own_identity(self):
        self.run_quietly(self.orchestrator.ingest_teams, [team_id("MAD"), team_id("RED")])

        for code in ("MAD", "RED"):
            with self.subTest(team_code=code):
                self.assertEqual(self.team_url(code), json.loads(self.load_team(code).event_string)["url"])

    def test_ingest_teams_stores_nothing_else(self):
        self.run_quietly(self.orchestrator.ingest_teams, [team_id("MAD"), team_id("RED")])

        self.assertEqual(2, len(self.stored_files()))

    def test_ingest_teams_downloads_the_teams_even_if_they_were_already_downloaded(self):
        self.run_quietly(self.orchestrator.ingest_teams, [team_id("MAD")])

        result, _ = self.run_quietly(self.orchestrator.ingest_teams, [team_id("MAD")])

        self.assertEqual(([team_id("MAD")], []), result)
        self.assertEqual(2, len(self.loader.load_all_events("euroleague", "team_info", {"team_id": "MAD"})))

    def test_ingest_teams_without_teams_does_nothing(self):
        result, _ = self.run_quietly(self.orchestrator.ingest_teams, [])

        self.assertEqual(([], []), result)
        self.assertEqual([], self.requests)

    def test_a_team_that_fails_does_not_stop_the_rest(self):
        self.failing_urls = {self.team_url("MAD")}

        result, _ = self.run_quietly(self.orchestrator.ingest_teams, [team_id("MAD"), team_id("RED")])

        self.assertEqual(([team_id("RED")], [team_id("MAD")]), result)
        self.assertIsInstance(self.load_team("RED"), Event)

    def test_a_team_that_fails_is_not_stored(self):
        self.failing_urls = {self.team_url("MAD")}

        self.run_quietly(self.orchestrator.ingest_teams, [team_id("MAD"), team_id("RED")])

        team_folder = self.layout.root / "euroleague" / "team_info"
        self.assertEqual(["RED"], [path.name.split("_")[0] for path in team_folder.iterdir()])

    def test_a_team_that_failed_can_be_ingested_later(self):
        self.failing_urls = {self.team_url("MAD")}
        self.run_quietly(self.orchestrator.ingest_teams, [team_id("MAD")])
        self.failing_urls = set()

        result, _ = self.run_quietly(self.orchestrator.ingest_teams, [team_id("MAD")])

        self.assertEqual(([team_id("MAD")], []), result)
        self.assertIsInstance(self.load_team("MAD"), Event)

    def test_a_team_failure_reports_the_team_and_the_cause(self):
        self.failing_urls = {self.team_url("MAD")}

        _, output = self.run_quietly(self.orchestrator.ingest_teams, [team_id("MAD")])

        self.assertIn("Error while ingesting euroleague_MAD (teams): API down", output)

    def test_ingest_teams_prints_how_many_teams_were_downloaded_and_failed(self):
        self.failing_urls = {self.team_url("MAD"), self.team_url("RED")}

        _, output = self.run_quietly(self.orchestrator.ingest_teams,
                                     [team_id("MAD"), team_id("RED"), team_id("IST")])

        self.assertIn("teams: 1 downloaded, 2 failed", output)

    def test_ingest_team_downloads_and_stores_the_information_of_that_team(self):
        self.orchestrator.ingest_team(team_id("MAD"))

        self.assertEqual([(self.team_url("MAD"), None)], self.requests)
        self.assertIsInstance(self.load_team("MAD"), Event)

    def test_ingest_team_lets_the_failure_through(self):
        self.failing_urls = {self.team_url("MAD")}

        with self.assertRaisesRegex(RuntimeError, "API down"):
            self.orchestrator.ingest_team(team_id("MAD"))

    def test_ingest_players_downloads_and_stores_the_information_of_the_given_players(self):
        result, _ = self.run_quietly(self.orchestrator.ingest_players, [player_id("010623"), player_id("TGB")])

        self.assertEqual([self.player_url("010623"), self.player_url("TGB")], self.player_urls())
        self.assertEqual(([player_id("010623"), player_id("TGB")], []), result)
        self.assertIsInstance(self.load_player("010623"), Event)

    def test_ingest_players_stores_the_information_of_every_player_under_its_own_identity(self):
        self.run_quietly(self.orchestrator.ingest_players, [player_id("010623"), player_id("TGB")])

        for code in ("010623", "TGB"):
            with self.subTest(player_code=code):
                self.assertEqual(self.player_url(code), json.loads(self.load_player(code).event_string)["url"])

    def test_ingest_players_stores_nothing_else(self):
        self.run_quietly(self.orchestrator.ingest_players, [player_id("010623"), player_id("TGB")])

        self.assertEqual(2, len(self.stored_files()))

    def test_ingest_players_downloads_the_players_even_if_they_were_already_downloaded(self):
        self.run_quietly(self.orchestrator.ingest_players, [player_id("TGB")])

        result, _ = self.run_quietly(self.orchestrator.ingest_players, [player_id("TGB")])

        self.assertEqual(([player_id("TGB")], []), result)
        self.assertEqual(2, len(self.loader.load_all_events("euroleague", "player_info", {"player_id": "TGB"})))

    def test_ingest_players_without_players_does_nothing(self):
        result, _ = self.run_quietly(self.orchestrator.ingest_players, [])

        self.assertEqual(([], []), result)
        self.assertEqual([], self.requests)

    def test_a_player_that_fails_does_not_stop_the_rest(self):
        self.failing_urls = {self.player_url("010623")}

        result, _ = self.run_quietly(self.orchestrator.ingest_players, [player_id("010623"), player_id("TGB")])

        self.assertEqual(([player_id("TGB")], [player_id("010623")]), result)
        self.assertIsInstance(self.load_player("TGB"), Event)

    def test_a_player_that_fails_is_not_stored(self):
        self.failing_urls = {self.player_url("010623")}

        self.run_quietly(self.orchestrator.ingest_players, [player_id("010623"), player_id("TGB")])

        player_folder = self.layout.root / "euroleague" / "player_info"
        self.assertEqual(["TGB"], [path.name.split("_")[0] for path in player_folder.iterdir()])

    def test_a_player_that_failed_can_be_ingested_later(self):
        self.failing_urls = {self.player_url("TGB")}
        self.run_quietly(self.orchestrator.ingest_players, [player_id("TGB")])
        self.failing_urls = set()

        result, _ = self.run_quietly(self.orchestrator.ingest_players, [player_id("TGB")])

        self.assertEqual(([player_id("TGB")], []), result)
        self.assertIsInstance(self.load_player("TGB"), Event)

    def test_a_player_failure_reports_the_player_and_the_cause(self):
        self.failing_urls = {self.player_url("TGB")}

        _, output = self.run_quietly(self.orchestrator.ingest_players, [player_id("TGB")])

        self.assertIn("Error while ingesting euroleague_TGB (players): API down", output)

    def test_ingest_players_prints_how_many_players_were_downloaded_and_failed(self):
        self.failing_urls = {self.player_url("010623"), self.player_url("006540")}

        _, output = self.run_quietly(self.orchestrator.ingest_players,
                                     [player_id("010623"), player_id("006540"), player_id("TGB")])

        self.assertIn("players: 1 downloaded, 2 failed", output)

    def test_ingest_players_can_be_labelled_in_its_summary(self):
        _, output = self.run_quietly(self.orchestrator.ingest_players, [player_id("TGB")], "players of euroleague_MAD")

        self.assertIn("players of euroleague_MAD: 1 downloaded, 0 failed", output)

    def test_ingest_player_downloads_and_stores_the_information_of_that_player(self):
        self.orchestrator.ingest_player(player_id("010623"))

        self.assertEqual([(self.player_url("010623"), None)], self.requests)
        self.assertIsInstance(self.load_player("010623"), Event)

    def test_ingest_player_lets_the_failure_through(self):
        self.failing_urls = {self.player_url("010623")}

        with self.assertRaisesRegex(RuntimeError, "API down"):
            self.orchestrator.ingest_player(player_id("010623"))


if __name__ == "__main__":
    unittest.main()
