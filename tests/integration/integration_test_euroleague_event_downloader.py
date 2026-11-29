import json
import os
import unittest
import xml.etree.ElementTree as ElementTree

from ingestion.downloader.euroleague_event_downloader import EuroleagueEventDownloader
from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId

CLOSED_SEASON = 2024


@unittest.skipUnless(os.environ.get("RUN_INTEGRATION") == "1",
                     "Integration tests call the real API; set RUN_INTEGRATION=1 to run them")
class TestEuroleagueEventDownloaderIntegration(unittest.TestCase):

    def setUp(self):
        self.downloader = EuroleagueEventDownloader()

    def test_download_stats_of_match(self):
        event = self.downloader.download_stats_of_match(MatchId("euroleague", CLOSED_SEASON, "1"))
        data = json.loads(event.event_string)
        self.assertTrue(data)

    def test_download_team_players(self):
        event = self.downloader.download_players_in_team(team_id=TeamId("euroleague", "MAD"), season_end_year=CLOSED_SEASON)

        entries = json.loads(event.event_string)
        players = [entry for entry in entries if entry["type"] == "J"]
        self.assertTrue(players)
        for player in players:
            self.assertEqual("MAD", player["club"]["code"])
            self.assertEqual(f"E{CLOSED_SEASON - 1}", player["season"]["code"])
            self.assertIn("birthDate", player["person"])

    def test_download_player_information(self):
        event = self.downloader.download_player_information(player_id=PlayerId("euroleague", "012656"))

        person = json.loads(event.event_string)
        self.assertEqual("012656", person["code"])
        self.assertIn("birthDate", person)

    def test_download_team_information(self):
        event = self.downloader.download_team_information(team_id=TeamId("euroleague", "MAD"))

        team = json.loads(event.event_string)
        self.assertEqual("MAD", team["code"])
        self.assertIn("name", team)

    def test_download_league_information(self):
        event = self.downloader.download_league_information()

        league = json.loads(event.event_string)
        self.assertEqual("E", league["code"])

    def test_download_season_matches(self):
        event = self.downloader.download_matches_in_season(season_end_year=CLOSED_SEASON)

        root = ElementTree.fromstring(event.event_string)
        self.assertEqual("results", root.tag)
        self.assertTrue(root.findall("game"))

    def test_download_teams_in_season(self):
        event = self.downloader.download_teams_in_season(season_end_year=CLOSED_SEASON)
        self.assertTrue(json.loads(event.event_string))


if __name__ == "__main__":
    unittest.main()
