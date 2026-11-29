import unittest

from common.id_mappers.euroleague_id_mapper import EuroleagueIdMapper
from model.id.match_id import MatchId


class TestEuroleagueIdMapper(unittest.TestCase):

    def setUp(self):
        self.mapper = EuroleagueIdMapper()

    def test_generic_id_has_the_euroleague_as_league(self):
        self.assertEqual("euroleague", self.mapper.get_generic_match_id("E2023_97").league)

    def test_generic_id_uses_the_year_the_season_ends(self):
        self.assertEqual(2024, self.mapper.get_generic_match_id("E2023_97").season_end_year)

    def test_generic_id_takes_the_match_number_as_an_integer(self):
        self.assertEqual(97, self.mapper.get_generic_match_id("E2023_97").match_number)
        self.assertEqual(122, self.mapper.get_generic_match_id("E2023_122").match_number)

    def test_generic_id_of_a_whole_match(self):
        self.assertEqual(MatchId("euroleague", 2025, 5), self.mapper.get_generic_match_id("E2024_5"))

    def test_league_id_uses_the_year_the_season_starts(self):
        self.assertEqual("E2023_97", self.mapper.get_league_match_id(MatchId("euroleague", 2024, 97)))

    def test_league_id_keeps_matches_numbers_with_several_digits(self):
        self.assertEqual("E2023_122", self.mapper.get_league_match_id(MatchId("euroleague", 2024, 122)))

    def test_both_directions_undo_each_other(self):
        for league_id in ("E2023_97", "E2024_5", "E2000_330"):
            with self.subTest(league_id=league_id):
                self.assertEqual(league_id, self.mapper.get_league_match_id(self.mapper.get_generic_match_id(league_id)))
        generic_id = MatchId("euroleague", 2024, 97)
        self.assertEqual(generic_id, self.mapper.get_generic_match_id(self.mapper.get_league_match_id(generic_id)))

    def test_rejects_malformed_league_ids(self):
        for league_id in ("E2024", "E2024_5_1", "U2024_5", "E2024_x", "EABCD_5", ""):
            with self.subTest(league_id=league_id):
                with self.assertRaises(ValueError):
                    self.mapper.get_generic_match_id(league_id)


if __name__ == "__main__":
    unittest.main()
