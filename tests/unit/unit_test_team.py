import unittest
from dataclasses import FrozenInstanceError, fields
from datetime import date

from model.id.team_id import TeamId
from model.team import Team

TEAM_ID = TeamId("nba", "1610612737")
REQUIRED_FIELDS = ("team_id", "name", "short_name", "abbreviation", "city", "country", "snapshot_date")
OPTIONAL_FIELDS = ("founded_year", "arena_name", "arena_capacity", "arena_address", "website", "owner",
                   "general_manager", "head_coach", "development_league_affiliation", "president")


def build(**overrides):
    values = dict(team_id=TEAM_ID, name="Atlanta Hawks", short_name="Hawks", abbreviation="ATL", city="Atlanta",
                  country="USA", snapshot_date=date(2026, 11, 29))
    return Team(**{**values, **overrides})


class TestTeam(unittest.TestCase):

    def test_has_exactly_the_agreed_fields_in_order(self):
        self.assertEqual(REQUIRED_FIELDS + OPTIONAL_FIELDS, tuple(field.name for field in fields(Team)))

    def test_keeps_the_required_values(self):
        team = build()

        self.assertEqual(TEAM_ID, team.team_id)
        self.assertEqual("Atlanta Hawks", team.name)
        self.assertEqual("Hawks", team.short_name)
        self.assertEqual("ATL", team.abbreviation)
        self.assertEqual("Atlanta", team.city)
        self.assertEqual("USA", team.country)
        self.assertEqual(date(2026, 11, 29), team.snapshot_date)

    def test_keeps_every_optional_value_in_its_own_field(self):
        values = {name: f"text {name}" for name in OPTIONAL_FIELDS}
        values["founded_year"] = 1949
        values["arena_capacity"] = 18729

        team = build(**values)

        for name, value in values.items():
            with self.subTest(name=name):
                self.assertEqual(value, getattr(team, name))

    def test_the_optional_values_are_unknown_by_default(self):
        team = build()

        for name in OPTIONAL_FIELDS:
            with self.subTest(name=name):
                self.assertIsNone(getattr(team, name))

    def test_every_required_value_is_required(self):
        for name in REQUIRED_FIELDS:
            values = dict(team_id=TEAM_ID, name="n", short_name="s", abbreviation="a", city="c", country="USA",
                          snapshot_date=date(2026, 1, 1))
            del values[name]
            with self.subTest(name=name):
                with self.assertRaises(TypeError):
                    Team(**values)

    def test_teams_with_the_same_values_are_equal_and_share_hash(self):
        self.assertEqual(build(head_coach="A"), build(head_coach="A"))
        self.assertEqual(hash(build(head_coach="A")), hash(build(head_coach="A")))

    def test_teams_differing_in_any_field_are_different(self):
        differences = dict(team_id=TeamId("nba", "2"), name="x", short_name="x", abbreviation="x", city="x",
                           country="CAN", snapshot_date=date(2026, 1, 1))
        differences.update({name: 7 if name in ("founded_year", "arena_capacity") else "x"
                            for name in OPTIONAL_FIELDS})
        for name, value in differences.items():
            with self.subTest(name=name):
                self.assertNotEqual(build(), build(**{name: value}))

    def test_is_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            build().head_coach = "Other"


if __name__ == "__main__":
    unittest.main()
