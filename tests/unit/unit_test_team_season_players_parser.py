import unittest
from datetime import date

from silver.parser.interfaces.team_season_players_parser import TeamSeasonPlayersParser
from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.membership_basis import MembershipBasis
from model.team_season_player import TeamSeasonPlayer

TEAM_ID = TeamId("euroleague", "MAD")
PLAYER_ID = PlayerId("euroleague", "010623")


class ParserBuildingTeamSeasonPlayers(TeamSeasonPlayersParser):

    def parse_event(self, event):
        return [self._build_team_season_player(**event)]


class TestTeamSeasonPlayersParser(unittest.TestCase):

    def setUp(self):
        self.parser = ParserBuildingTeamSeasonPlayers()

    def required_values(self):
        return dict(team_id=TEAM_ID, player_id=PLAYER_ID, season_end_year=2026, membership_basis=MembershipBasis.ROSTER)

    def test_builds_a_membership_with_every_value_in_its_own_field(self):
        optional_values = dict(start_date=date(2025, 9, 1), end_date=date(2026, 6, 30), is_active=False)

        memberships = self.parser.parse_event({**self.required_values(), **optional_values})

        self.assertEqual([TeamSeasonPlayer(**self.required_values(), **optional_values)], memberships)

    def test_the_optional_values_are_unknown_by_default(self):
        memberships = self.parser.parse_event(self.required_values())

        self.assertEqual([TeamSeasonPlayer(**self.required_values())], memberships)

    def test_the_required_values_are_required(self):
        for name in self.required_values():
            values = self.required_values()
            del values[name]
            with self.subTest(name=name):
                with self.assertRaises(TypeError):
                    self.parser.parse_event(values)


if __name__ == "__main__":
    unittest.main()
