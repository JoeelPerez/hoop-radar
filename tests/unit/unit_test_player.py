import unittest
from dataclasses import FrozenInstanceError, fields
from datetime import date

from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.player import Player
from model.position import Position

PLAYER_ID = PlayerId("nba", "101108")
REQUIRED_FIELDS = ("player_id", "first_name", "last_name", "display_name", "birth_date", "birth_country",
                   "snapshot_date")
OPTIONAL_FIELDS = ("nationality", "legal_first_name", "legal_last_name", "height_centimeters", "weight_kilograms", "position", "secondary_position",
                   "current_team_id", "is_active", "school", "draft_year", "draft_round", "draft_pick",
                   "first_season", "last_season")
SAMPLE_OPTIONAL_VALUES = dict(nationality="USA", legal_first_name="Christopher Emmanuel", legal_last_name="Paul",
                              height_centimeters=182.88, weight_kilograms=79.38,
                              position=Position.GUARD, secondary_position=Position.FORWARD,
                              current_team_id=TeamId("nba", "1610612747"), is_active=True, school="Wake Forest",
                              draft_year=2005, draft_round=1, draft_pick=4, first_season=2006, last_season=2026)


def build(**overrides):
    values = dict(player_id=PLAYER_ID, first_name="Chris", last_name="Paul", display_name="Chris Paul",
                  birth_date=date(1985, 5, 6), birth_country="USA", snapshot_date=date(2026, 11, 29))
    return Player(**{**values, **overrides})


class TestPlayer(unittest.TestCase):

    def test_has_exactly_the_agreed_fields_in_order(self):
        self.assertEqual(REQUIRED_FIELDS + OPTIONAL_FIELDS, tuple(field.name for field in fields(Player)))

    def test_the_sample_values_cover_every_optional_field(self):
        self.assertEqual(set(OPTIONAL_FIELDS), set(SAMPLE_OPTIONAL_VALUES))

    def test_keeps_the_required_values(self):
        player = build()

        self.assertEqual(PLAYER_ID, player.player_id)
        self.assertEqual("Chris", player.first_name)
        self.assertEqual("Paul", player.last_name)
        self.assertEqual("Chris Paul", player.display_name)
        self.assertEqual(date(1985, 5, 6), player.birth_date)
        self.assertEqual("USA", player.birth_country)
        self.assertEqual(date(2026, 11, 29), player.snapshot_date)

    def test_keeps_every_optional_value_in_its_own_field(self):
        player = build(**SAMPLE_OPTIONAL_VALUES)

        for name, value in SAMPLE_OPTIONAL_VALUES.items():
            with self.subTest(name=name):
                self.assertEqual(value, getattr(player, name))

    def test_the_optional_values_are_unknown_by_default(self):
        player = build()

        for name in OPTIONAL_FIELDS:
            with self.subTest(name=name):
                self.assertIsNone(getattr(player, name))

    def test_a_zero_or_a_false_is_not_an_unknown_value(self):
        player = build(is_active=False, draft_pick=0)

        self.assertIsNotNone(player.is_active)
        self.assertEqual(0, player.draft_pick)

    def test_every_required_value_is_required(self):
        for name in REQUIRED_FIELDS:
            values = dict(player_id=PLAYER_ID, first_name="a", last_name="b", display_name="a b",
                          birth_date=date(1990, 1, 1), birth_country="USA", snapshot_date=date(2026, 1, 1))
            del values[name]
            with self.subTest(name=name):
                with self.assertRaises(TypeError):
                    Player(**values)

    def test_players_with_the_same_values_are_equal_and_share_hash(self):
        self.assertEqual(build(school="A"), build(school="A"))
        self.assertEqual(hash(build(school="A")), hash(build(school="A")))

    def test_players_differing_in_any_field_are_different(self):
        differences = dict(player_id=PlayerId("nba", "1"), first_name="x", last_name="x", display_name="x",
                           birth_date=date(1990, 1, 1), birth_country="CAN", snapshot_date=date(2026, 1, 1))
        differences.update({name: Position.CENTER if name in ("position", "secondary_position")
                            else TeamId("nba", "9") if name == "current_team_id"
                            else False if name == "is_active"
                            else 1 if name in OPTIONAL_FIELDS[3:] and isinstance(SAMPLE_OPTIONAL_VALUES[name], int)
                            else "other" if isinstance(SAMPLE_OPTIONAL_VALUES[name], str)
                            else 1.5
                            for name in OPTIONAL_FIELDS})
        for name, value in differences.items():
            with self.subTest(name=name):
                self.assertNotEqual(build(), build(**{name: value}))

    def test_is_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            build().school = "Other"


if __name__ == "__main__":
    unittest.main()
