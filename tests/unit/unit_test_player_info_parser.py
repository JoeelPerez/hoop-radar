import unittest
from datetime import date

from deserialization.parser.interfaces.player_info_parser import PlayerInfoParser
from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.player import Player
from model.position import Position

PLAYER_ID = PlayerId("nba", "101108")
SNAPSHOT_DATE = date(2026, 11, 29)


class ParserBuildingPlayers(PlayerInfoParser):

    def parse_event(self, event):
        return self._build_player(**event)


class TestPlayerInfoParser(unittest.TestCase):

    def setUp(self):
        self.parser = ParserBuildingPlayers()

    def required_values(self):
        return dict(player_id=PLAYER_ID, first_name="Chris", last_name="Paul", display_name="Chris Paul",
                    birth_date=date(1985, 5, 6), birth_country="USA", snapshot_date=SNAPSHOT_DATE)

    def test_builds_a_player_with_every_value_in_its_own_field(self):
        optional_values = dict(nationality="USA", legal_first_name="Christopher Emmanuel", legal_last_name="Paul",
                               height_centimeters=182.88, weight_kilograms=79.38,
                               position=Position.GUARD, secondary_position=Position.FORWARD,
                               current_team_id=TeamId("nba", "1610612746"), is_active=True, school="Wake Forest",
                               draft_year=2005, draft_round=1, draft_pick=4, first_season=2006, last_season=2026)

        player = self.parser.parse_event({**self.required_values(), **optional_values})

        self.assertEqual(Player(**self.required_values(), **optional_values), player)

    def test_the_optional_values_are_unknown_by_default(self):
        player = self.parser.parse_event(self.required_values())

        self.assertEqual(Player(**self.required_values()), player)

    def test_the_required_values_are_required(self):
        for name in self.required_values():
            values = self.required_values()
            del values[name]
            with self.subTest(name=name):
                with self.assertRaises(TypeError):
                    self.parser.parse_event(values)


if __name__ == "__main__":
    unittest.main()
