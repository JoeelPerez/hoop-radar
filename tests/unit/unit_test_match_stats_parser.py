import unittest

from deserialization.parser.interfaces.match_stats_parser import MatchStatsParser
from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.position import Position
from model.stats.match_stats import MatchStats
from model.stats.player_match_stats import PlayerMatchStats
from model.stats.stat_line import StatLine
from model.stats.team_match_stats import TeamMatchStats

MATCH_ID = MatchId("euroleague", 2026, "47")
TEAM_ID = TeamId("euroleague", "BAS")
PLAYER_ID = PlayerId("euroleague", "P011987")
STAT_LINE = StatLine(points=79, assists=18)


class ParserBuildingMatchStats(MatchStatsParser):

    def parse_event(self, event):
        return self._build_match_stats(**event)


class TestMatchStatsParser(unittest.TestCase):

    def setUp(self):
        self.parser = ParserBuildingMatchStats()

    def required_team_values(self):
        return dict(match_id=MATCH_ID, team_id=TEAM_ID, is_home=True, stat_line=STAT_LINE)

    def required_player_values(self):
        return dict(match_id=MATCH_ID, player_id=PLAYER_ID, team_id=TEAM_ID, played=True, started=False,
                    stat_line=STAT_LINE)

    def test_builds_match_statistics_with_the_teams_and_the_players(self):
        team_stats = (TeamMatchStats(**self.required_team_values()),)
        player_stats = (PlayerMatchStats(**self.required_player_values()),)

        match_stats = self.parser.parse_event(dict(match_id=MATCH_ID, team_stats=team_stats, player_stats=player_stats))

        self.assertEqual(MatchStats(MATCH_ID, team_stats, player_stats), match_stats)

    def test_builds_team_statistics_with_every_value_in_its_own_field(self):
        optional_values = dict(seconds_played=14400, coach_code="001869", coach_name="BARTZOKAS, GEORGIOS",
                               unassigned_offensive_rebounds=1, unassigned_defensive_rebounds=2,
                               unassigned_rebounds=3, unassigned_turnovers=4)

        team_stats = self.parser._build_team_match_stats(**self.required_team_values(), **optional_values)

        self.assertEqual(TeamMatchStats(**self.required_team_values(), **optional_values), team_stats)

    def test_the_optional_values_of_a_team_are_unknown_by_default(self):
        team_stats = self.parser._build_team_match_stats(**self.required_team_values())

        self.assertEqual(TeamMatchStats(**self.required_team_values()), team_stats)

    def test_the_required_values_of_a_team_are_required(self):
        for name in self.required_team_values():
            values = self.required_team_values()
            del values[name]
            with self.subTest(name=name):
                with self.assertRaises(TypeError):
                    self.parser._build_team_match_stats(**values)

    def test_builds_player_statistics_with_every_value_in_its_own_field(self):
        optional_values = dict(seconds_played=2715, reason="DNP", position=Position.GUARD, jersey_number="00",
                               plus_minus=-3)

        player_stats = self.parser._build_player_match_stats(**self.required_player_values(), **optional_values)

        self.assertEqual(PlayerMatchStats(**self.required_player_values(), **optional_values), player_stats)

    def test_the_optional_values_of_a_player_are_unknown_by_default(self):
        player_stats = self.parser._build_player_match_stats(**self.required_player_values())

        self.assertEqual(PlayerMatchStats(**self.required_player_values()), player_stats)

    def test_the_required_values_of_a_player_are_required(self):
        for name in self.required_player_values():
            values = self.required_player_values()
            del values[name]
            with self.subTest(name=name):
                with self.assertRaises(TypeError):
                    self.parser._build_player_match_stats(**values)

    def test_accepts_statistics_of_the_same_match(self):
        self.parser._ensure_statistics_belong_to_match("0022500001", "0022500001")

    def test_rejects_statistics_of_another_match(self):
        with self.assertRaisesRegex(ValueError, "belongs to the match '0022500001', not to '0022500002'"):
            self.parser._ensure_statistics_belong_to_match("0022500001", "0022500002")

    def test_a_calculated_percentage_has_three_decimals(self):
        for made, attempted, expected in ((2, 3, 0.667), (1, 3, 0.333), (3, 5, 0.6), (0, 4, 0.0), (7, 7, 1.0)):
            with self.subTest(made=made, attempted=attempted):
                self.assertEqual(expected, self.parser._calculate_percentage_or_none(made, attempted))

    def test_a_percentage_without_attempts_is_unknown(self):
        self.assertIsNone(self.parser._calculate_percentage_or_none(0, 0))

    def test_a_whole_number_in_decimals_becomes_an_integer(self):
        for number, expected in ((26.0, 26), (-13.0, -13), (0.0, 0), (5, 5)):
            with self.subTest(number=number):
                result = self.parser._to_whole_number(number)
                self.assertEqual(expected, result)
                self.assertIsInstance(result, int)

    def test_rejects_a_number_with_decimals(self):
        with self.assertRaisesRegex(ValueError, "2.5 is not a whole number"):
            self.parser._to_whole_number(2.5)

    def test_an_empty_text_is_an_unknown_value(self):
        self.assertIsNone(self.parser._text_or_none(""))
        self.assertIsNone(self.parser._text_or_none(None))
        self.assertEqual("00", self.parser._text_or_none("00"))


if __name__ == "__main__":
    unittest.main()
