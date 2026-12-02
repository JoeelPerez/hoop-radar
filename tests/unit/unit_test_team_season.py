import unittest
from dataclasses import FrozenInstanceError, fields

from model.id.team_id import TeamId
from model.team_season import TeamSeason

TEAM_ID = TeamId("euroleague", "BAS")
FIELD_NAMES = ("team_id", "season_end_year", "name", "city")


def build(**overrides):
    values = dict(team_id=TEAM_ID, season_end_year=2026, name="KOSNER BASKONIA VITORIA-GASTEIZ", city="Vitoria")
    return TeamSeason(**{**values, **overrides})


class TestTeamSeason(unittest.TestCase):

    def test_has_exactly_the_agreed_fields_in_order(self):
        self.assertEqual(FIELD_NAMES, tuple(field.name for field in fields(TeamSeason)))

    def test_keeps_every_value(self):
        team_season = build()

        self.assertEqual(TEAM_ID, team_season.team_id)
        self.assertEqual(2026, team_season.season_end_year)
        self.assertEqual("KOSNER BASKONIA VITORIA-GASTEIZ", team_season.name)
        self.assertEqual("Vitoria", team_season.city)

    def test_every_value_is_required(self):
        for name in FIELD_NAMES:
            values = dict(team_id=TEAM_ID, season_end_year=2026, name="n", city="c")
            del values[name]
            with self.subTest(name=name):
                with self.assertRaises(TypeError):
                    TeamSeason(**values)

    def test_seasons_with_the_same_values_are_equal_and_share_hash(self):
        self.assertEqual(build(), build())
        self.assertEqual(hash(build()), hash(build()))

    def test_seasons_differing_in_any_field_are_different(self):
        differences = dict(team_id=TeamId("euroleague", "PAR"), season_end_year=2025, name="x", city="x")
        for name, value in differences.items():
            with self.subTest(name=name):
                self.assertNotEqual(build(), build(**{name: value}))

    def test_is_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            build().name = "Other"


if __name__ == "__main__":
    unittest.main()
