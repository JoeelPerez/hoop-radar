import unittest

from deserialization.parser.nba.nba_official_matches import is_official_match
from model.id.match_id import MatchId


def match(match_number):
    return MatchId("nba", 2025, match_number)


class TestNbaOfficialMatches(unittest.TestCase):

    def test_regular_season_playoffs_play_in_and_the_cup_final_are_official(self):
        for name, match_number in (("regular season", "0022400001"), ("playoffs", "0042400407"),
                                   ("play-in", "0052400101"), ("cup final", "0062400001")):
            with self.subTest(name=name):
                self.assertTrue(is_official_match(match(match_number)))

    def test_preseason_and_all_star_games_are_not_official(self):
        for name, match_number in (("preseason", "0012400001"), ("all-star weekend", "0032400003")):
            with self.subTest(name=name):
                self.assertFalse(is_official_match(match(match_number)))

    def test_unknown_game_types_are_not_official(self):
        for match_number in ("0002400001", "0072400001", "0102400001", "9992400001"):
            with self.subTest(match_number=match_number):
                self.assertFalse(is_official_match(match(match_number)))

    def test_only_the_game_type_decides(self):
        self.assertTrue(is_official_match(match("0022100001")))
        self.assertTrue(is_official_match(match("0022499999")))
        self.assertFalse(is_official_match(match("0012499999")))


if __name__ == "__main__":
    unittest.main()