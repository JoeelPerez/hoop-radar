import unittest

from common.id_mappers.euroleague_id_mapper import EuroleagueIdMapper
from model.id.match_id import MatchId
from model.id.player_id import PlayerId


class TestEuroleagueIdMapper(unittest.TestCase):

    def setUp(self):
        self.mapper = EuroleagueIdMapper()

    def test_generic_id_has_the_euroleague_as_league(self):
        self.assertEqual("euroleague", self.mapper.get_generic_match_id("E2023_97").league)

    def test_generic_id_uses_the_year_the_season_ends(self):
        self.assertEqual(2024, self.mapper.get_generic_match_id("E2023_97").season_end_year)

    def test_generic_id_keeps_the_match_number_as_text(self):
        self.assertEqual("97", self.mapper.get_generic_match_id("E2023_97").match_number)
        self.assertEqual("122", self.mapper.get_generic_match_id("E2023_122").match_number)

    def test_generic_id_of_a_whole_match(self):
        self.assertEqual(MatchId("euroleague", 2025, "5"), self.mapper.get_generic_match_id("E2024_5"))

    def test_league_id_uses_the_year_the_season_starts(self):
        self.assertEqual("E2023_97", self.mapper.get_league_match_id(MatchId("euroleague", 2024, "97")))

    def test_league_id_keeps_matches_numbers_with_several_digits(self):
        self.assertEqual("E2023_122", self.mapper.get_league_match_id(MatchId("euroleague", 2024, "122")))

    def test_both_directions_undo_each_other(self):
        for league_id in ("E2023_97", "E2024_5", "E2000_330"):
            with self.subTest(league_id=league_id):
                self.assertEqual(league_id, self.mapper.get_league_match_id(self.mapper.get_generic_match_id(league_id)))
        generic_id = MatchId("euroleague", 2024, "97")
        self.assertEqual(generic_id, self.mapper.get_generic_match_id(self.mapper.get_league_match_id(generic_id)))

    def test_rejects_malformed_league_ids(self):
        for league_id in ("E2024", "E2024_5_1", "U2024_5", "EABCD_5", ""):
            with self.subTest(league_id=league_id):
                with self.assertRaises(ValueError):
                    self.mapper.get_generic_match_id(league_id)


    def test_generic_player_id_has_the_euroleague_as_league(self):
        self.assertEqual("euroleague", self.mapper.get_generic_player_id("010623").league)

    def test_generic_player_id_keeps_the_player_code_as_it_is(self):
        for player_code in ("010623", "TGB", "000229", "tGb"):
            with self.subTest(player_code=player_code):
                self.assertEqual(PlayerId("euroleague", player_code), self.mapper.get_generic_player_id(player_code))

    def test_league_player_id_is_the_player_code(self):
        self.assertEqual("010623", self.mapper.get_league_player_id(PlayerId("euroleague", "010623")))
        self.assertEqual("TGB", self.mapper.get_league_player_id(PlayerId("euroleague", "TGB")))

    def test_player_ids_undo_each_other(self):
        for player_code in ("010623", "TGB"):
            with self.subTest(player_code=player_code):
                self.assertEqual(player_code, self.mapper.get_league_player_id(self.mapper.get_generic_player_id(player_code)))


if __name__ == "__main__":
    unittest.main()
