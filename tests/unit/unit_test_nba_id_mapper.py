import unittest

from common.id_mappers.nba_id_mapper import NbaIdMapper
from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId


class TestNbaIdMapper(unittest.TestCase):

    def setUp(self):
        self.mapper = NbaIdMapper()

    def test_generic_id_has_the_nba_as_league(self):
        self.assertEqual("nba", self.mapper.get_generic_match_id("0022400001").league)

    def test_generic_id_uses_the_year_the_season_ends(self):
        self.assertEqual(2025, self.mapper.get_generic_match_id("0022400001").season_end_year)
        self.assertEqual(2022, self.mapper.get_generic_match_id("0022100001").season_end_year)

    def test_season_does_not_depend_on_the_phase_of_the_game(self):
        for league_id in ("0012400001", "0022400001", "0042400407", "0052400101", "0062400001"):
            with self.subTest(league_id=league_id):
                self.assertEqual(2025, self.mapper.get_generic_match_id(league_id).season_end_year)

    def test_generic_id_keeps_the_whole_league_id_as_the_match_number(self):
        self.assertEqual("0022400001", self.mapper.get_generic_match_id("0022400001").match_number)

    def test_generic_id_of_a_whole_match(self):
        self.assertEqual(MatchId("nba", 2025, "0042400407"), self.mapper.get_generic_match_id("0042400407"))

    def test_league_id_is_the_match_number(self):
        self.assertEqual("0022400001", self.mapper.get_league_match_id(MatchId("nba", 2025, "0022400001")))

    def test_both_directions_undo_each_other(self):
        for league_id in ("0022400001", "0042400407", "0062400001", "0022100001"):
            with self.subTest(league_id=league_id):
                self.assertEqual(league_id, self.mapper.get_league_match_id(self.mapper.get_generic_match_id(league_id)))
        generic_id = MatchId("nba", 2025, "0022400001")
        self.assertEqual(generic_id, self.mapper.get_generic_match_id(self.mapper.get_league_match_id(generic_id)))

    def test_rejects_ids_that_are_not_text(self):
        for league_id in (None, 22400001, 22400001.0, b"0022400001", ["0022400001"]):
            with self.subTest(league_id=league_id):
                with self.assertRaisesRegex(ValueError, "Invalid NBA match id"):
                    self.mapper.get_generic_match_id(league_id)

    def test_rejects_malformed_league_ids(self):
        for league_id in ("", "22400001", "00224000011", "002240000a", "a022400001", "00a2400001", "0022a00001", "0022400 01", " 0022400001", "0022400001\n", "E2024_5", "\uff10\uff10\uff12\uff12\uff14\uff10\uff10\uff10\uff10\uff11"):
            with self.subTest(league_id=league_id):
                with self.assertRaisesRegex(ValueError, "Invalid NBA match id"):
                    self.mapper.get_generic_match_id(league_id)

    def test_generic_team_id_has_the_nba_as_league(self):
        self.assertEqual("nba", self.mapper.get_generic_team_id("1610612747").league)

    def test_generic_team_id_keeps_the_team_code_as_text(self):
        self.assertEqual(TeamId("nba", "1610612747"), self.mapper.get_generic_team_id("1610612747"))

    def test_generic_team_id_accepts_the_numeric_id_the_api_returns(self):
        self.assertEqual(TeamId("nba", "1610612747"), self.mapper.get_generic_team_id(1610612747))

    def test_league_team_id_is_the_team_code(self):
        self.assertEqual("1610612747", self.mapper.get_league_team_id(TeamId("nba", "1610612747")))

    def test_team_ids_undo_each_other(self):
        self.assertEqual("1610612738", self.mapper.get_league_team_id(self.mapper.get_generic_team_id(1610612738)))


    def test_generic_player_id_has_the_nba_as_league(self):
        self.assertEqual("nba", self.mapper.get_generic_player_id("2544").league)

    def test_generic_player_id_keeps_the_player_code_as_text(self):
        self.assertEqual(PlayerId("nba", "2544"), self.mapper.get_generic_player_id("2544"))

    def test_generic_player_id_accepts_the_numeric_id_the_api_returns(self):
        self.assertEqual(PlayerId("nba", "2544"), self.mapper.get_generic_player_id(2544))

    def test_league_player_id_is_the_player_code(self):
        self.assertEqual("2544", self.mapper.get_league_player_id(PlayerId("nba", "2544")))

    def test_player_ids_undo_each_other(self):
        self.assertEqual("1629029", self.mapper.get_league_player_id(self.mapper.get_generic_player_id(1629029)))


if __name__ == "__main__":
    unittest.main()
