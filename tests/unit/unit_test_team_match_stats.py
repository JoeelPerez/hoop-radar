import unittest
from dataclasses import FrozenInstanceError, fields

from model.id.match_id import MatchId
from model.id.team_id import TeamId
from model.stats.stat_line import StatLine
from model.stats.team_match_stats import TeamMatchStats

MATCH_ID = MatchId("euroleague", 2026, "47")
TEAM_ID = TeamId("euroleague", "BAS")

OPTIONAL_FIELDS = ("seconds_played", "coach_code", "coach_name", "unassigned_offensive_rebounds",
                   "unassigned_defensive_rebounds", "unassigned_rebounds", "unassigned_turnovers")


def build(**overrides):
    values = dict(match_id=MATCH_ID, team_id=TEAM_ID, is_home=True, stat_line=StatLine(points=79))
    return TeamMatchStats(**{**values, **overrides})


class TestTeamMatchStats(unittest.TestCase):

    def test_has_exactly_the_agreed_fields_in_order(self):
        expected = ("match_id", "team_id", "is_home", "stat_line") + OPTIONAL_FIELDS

        self.assertEqual(expected, tuple(field.name for field in fields(TeamMatchStats)))

    def test_keeps_the_typed_ids_the_side_and_the_stat_line(self):
        team_stats = build(is_home=False, stat_line=StatLine(points=91, assists=18))

        self.assertEqual(MATCH_ID, team_stats.match_id)
        self.assertEqual(TEAM_ID, team_stats.team_id)
        self.assertFalse(team_stats.is_home)
        self.assertEqual(StatLine(points=91, assists=18), team_stats.stat_line)

    def test_keeps_every_optional_value_in_its_own_field(self):
        values = {name: index + 1 for index, name in enumerate(OPTIONAL_FIELDS)}
        values["coach_code"] = "001869"
        values["coach_name"] = "BARTZOKAS, GEORGIOS"

        team_stats = build(**values)

        for name, value in values.items():
            with self.subTest(name=name):
                self.assertEqual(value, getattr(team_stats, name))

    def test_the_optional_values_are_unknown_by_default(self):
        team_stats = build()

        for name in OPTIONAL_FIELDS:
            with self.subTest(name=name):
                self.assertIsNone(getattr(team_stats, name))

    def test_a_zero_is_not_an_unknown_value(self):
        team_stats = build(unassigned_rebounds=0, unassigned_turnovers=0)

        self.assertEqual(0, team_stats.unassigned_rebounds)
        self.assertEqual(0, team_stats.unassigned_turnovers)

    def test_the_ids_the_side_and_the_stat_line_are_required(self):
        for name in ("match_id", "team_id", "is_home", "stat_line"):
            values = dict(match_id=MATCH_ID, team_id=TEAM_ID, is_home=True, stat_line=StatLine())
            del values[name]
            with self.subTest(name=name):
                with self.assertRaises(TypeError):
                    TeamMatchStats(**values)

    def test_stats_with_the_same_values_are_equal_and_share_hash(self):
        self.assertEqual(build(coach_code="1"), build(coach_code="1"))
        self.assertEqual(hash(build(coach_code="1")), hash(build(coach_code="1")))

    def test_stats_differing_in_any_field_are_different(self):
        differences = dict(match_id=MatchId("euroleague", 2026, "48"), team_id=TeamId("euroleague", "PAR"),
                           is_home=False, stat_line=StatLine(points=80))
        differences.update({name: "7" if name.startswith("coach") else 7 for name in OPTIONAL_FIELDS})
        for name, value in differences.items():
            with self.subTest(name=name):
                self.assertNotEqual(build(), build(**{name: value}))

    def test_is_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            build().is_home = False


if __name__ == "__main__":
    unittest.main()
