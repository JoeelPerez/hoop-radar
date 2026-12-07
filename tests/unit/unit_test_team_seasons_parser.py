import unittest

from model.id.team_id import TeamId
from model.team_season import TeamSeason
from silver.parser.interfaces.team_seasons_parser import TeamSeasonsParser

TEAM_ID = TeamId("nba", "1610612760")


class ParserBuildingTeamSeasons(TeamSeasonsParser):

    def parse_event(self, event):
        return [self._build_team_season(**event)]


class TestTeamSeasonsParser(unittest.TestCase):

    def setUp(self):
        self.parser = ParserBuildingTeamSeasons()

    def values(self):
        return dict(team_id=TEAM_ID, season_end_year=2026, name="Oklahoma City Thunder", city="Oklahoma City")

    def test_builds_a_team_season_with_every_value_in_its_own_field(self):
        self.assertEqual([TeamSeason(**self.values())], self.parser.parse_event(self.values()))

    def test_every_value_is_required(self):
        for name in self.values():
            values = self.values()
            del values[name]
            with self.subTest(name=name):
                with self.assertRaises(TypeError):
                    self.parser.parse_event(values)


if __name__ == "__main__":
    unittest.main()
