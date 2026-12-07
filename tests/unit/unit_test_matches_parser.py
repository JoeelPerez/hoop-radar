import unittest
from datetime import date, datetime, time, timezone

from model.id.match_id import MatchId
from model.id.team_id import TeamId
from model.match import Match
from model.phase import Phase
from silver.parser.interfaces.matches_parser import MatchesParser

MATCH_ID = MatchId("nba", 2025, "0022400001")


class ParserBuildingMatches(MatchesParser):

    def parse_event(self, event):
        return [self._build_match(**event)]


class TestMatchesParser(unittest.TestCase):

    def setUp(self):
        self.parser = ParserBuildingMatches()

    def required_values(self):
        return dict(match_id=MATCH_ID, phase=Phase.REGULAR_SEASON, match_date=date(2024, 10, 22),
                    home_team_id=TeamId("nba", "1610612738"), away_team_id=TeamId("nba", "1610612752"),
                    home_score=107, away_score=109)

    def test_builds_a_match_with_every_value_in_its_own_field(self):
        optional_values = dict(overtimes=1, round_label="East First Round", matchday=5, local_tipoff_time=time(20, 45),
                               utc_tipoff_instant=datetime(2024, 10, 23, 23, 30, tzinfo=timezone.utc),
                               is_neutral_venue=False, arena_name="TD Garden", arena_city="Boston")

        matches = self.parser.parse_event({**self.required_values(), **optional_values})

        self.assertEqual([Match(**self.required_values(), **optional_values)], matches)

    def test_the_optional_values_are_unknown_by_default(self):
        self.assertEqual([Match(**self.required_values())], self.parser.parse_event(self.required_values()))

    def test_the_required_values_are_required(self):
        for name in self.required_values():
            values = self.required_values()
            del values[name]
            with self.subTest(name=name):
                with self.assertRaises(TypeError):
                    self.parser.parse_event(values)


if __name__ == "__main__":
    unittest.main()
