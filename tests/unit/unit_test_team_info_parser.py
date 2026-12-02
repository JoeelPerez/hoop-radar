import unittest
from datetime import date

from deserialization.parser.interfaces.team_info_parser import TeamInfoParser
from model.id.team_id import TeamId
from model.team import Team

TEAM_ID = TeamId("euroleague", "ASV")
SNAPSHOT_DATE = date(2026, 11, 29)


class ParserBuildingTeams(TeamInfoParser):

    def parse_event(self, event):
        return self._build_team(**event)


class TestTeamInfoParser(unittest.TestCase):

    def setUp(self):
        self.parser = ParserBuildingTeams()

    def required_values(self):
        return dict(team_id=TEAM_ID, name="LDLC ASVEL Villeurbanne", short_name="ASVEL", abbreviation="ASV",
                    city="Lyon", country="FRA", snapshot_date=SNAPSHOT_DATE)

    def test_builds_a_team_with_every_value_in_its_own_field(self):
        optional_values = dict(founded_year=1948, arena_name="LDLC ARENA", arena_capacity=12523,
                               arena_address="Avenue Simone Veil 5", website="https://ldlcasvel.com/",
                               owner="Owner", general_manager="Manager", head_coach="Coach",
                               development_league_affiliation="Affiliate", president="Tony Parker")

        team = self.parser.parse_event({**self.required_values(), **optional_values})

        self.assertEqual(Team(**self.required_values(), **optional_values), team)

    def test_the_optional_values_are_unknown_by_default(self):
        team = self.parser.parse_event(self.required_values())

        self.assertEqual(Team(**self.required_values()), team)

    def test_the_required_values_are_required(self):
        for name in self.required_values():
            values = self.required_values()
            del values[name]
            with self.subTest(name=name):
                with self.assertRaises(TypeError):
                    self.parser.parse_event(values)


if __name__ == "__main__":
    unittest.main()
