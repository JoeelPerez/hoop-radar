import unittest
from dataclasses import FrozenInstanceError, fields
from datetime import date, datetime, time, timezone

from model.id.match_id import MatchId
from model.id.team_id import TeamId
from model.match import Match
from model.phase import Phase

MATCH_ID = MatchId("nba", 2026, "0022500001")
HOME_TEAM_ID = TeamId("nba", "1610612760")
AWAY_TEAM_ID = TeamId("nba", "1610612745")

REQUIRED_FIELDS = ("match_id", "phase", "match_date", "home_team_id", "away_team_id", "home_score", "away_score",
                   "overtimes")
OPTIONAL_FIELDS = ("round_label", "matchday", "local_tipoff_time", "utc_tipoff_instant", "is_neutral_venue",
                   "arena_name", "arena_city")


def build(**overrides):
    values = dict(match_id=MATCH_ID, phase=Phase.REGULAR_SEASON, match_date=date(2025, 10, 21),
                  home_team_id=HOME_TEAM_ID, away_team_id=AWAY_TEAM_ID, home_score=125, away_score=124, overtimes=2)
    return Match(**{**values, **overrides})


class TestMatch(unittest.TestCase):

    def test_has_exactly_the_agreed_fields_in_order(self):
        self.assertEqual(REQUIRED_FIELDS + OPTIONAL_FIELDS, tuple(field.name for field in fields(Match)))

    def test_keeps_the_required_values(self):
        match = build()

        self.assertEqual(MATCH_ID, match.match_id)
        self.assertIs(Phase.REGULAR_SEASON, match.phase)
        self.assertEqual(date(2025, 10, 21), match.match_date)
        self.assertEqual(HOME_TEAM_ID, match.home_team_id)
        self.assertEqual(AWAY_TEAM_ID, match.away_team_id)
        self.assertEqual(125, match.home_score)
        self.assertEqual(124, match.away_score)
        self.assertEqual(2, match.overtimes)

    def test_keeps_the_optional_values(self):
        utc_instant = datetime(2025, 10, 21, 23, 30, tzinfo=timezone.utc)

        match = build(round_label="East First Round", matchday=5, local_tipoff_time=time(20, 45),
                      utc_tipoff_instant=utc_instant, is_neutral_venue=True, arena_name="Paycom Center",
                      arena_city="Oklahoma City")

        self.assertEqual("East First Round", match.round_label)
        self.assertEqual(5, match.matchday)
        self.assertEqual(time(20, 45), match.local_tipoff_time)
        self.assertEqual(utc_instant, match.utc_tipoff_instant)
        self.assertTrue(match.is_neutral_venue)
        self.assertEqual("Paycom Center", match.arena_name)
        self.assertEqual("Oklahoma City", match.arena_city)

    def test_the_optional_values_are_unknown_by_default(self):
        match = build()

        for name in OPTIONAL_FIELDS:
            with self.subTest(name=name):
                self.assertIsNone(getattr(match, name))

    def test_a_zero_or_a_false_is_not_an_unknown_value(self):
        match = build(home_score=0, overtimes=0, is_neutral_venue=False)

        self.assertEqual(0, match.home_score)
        self.assertEqual(0, match.overtimes)
        self.assertIsNotNone(match.is_neutral_venue)

    def test_every_required_value_is_required(self):
        for name in REQUIRED_FIELDS:
            values = dict(match_id=MATCH_ID, phase=Phase.PLAYOFFS, match_date=date(2026, 4, 18),
                          home_team_id=HOME_TEAM_ID, away_team_id=AWAY_TEAM_ID, home_score=1, away_score=0,
                          overtimes=0)
            del values[name]
            with self.subTest(name=name):
                with self.assertRaises(TypeError):
                    Match(**values)

    def test_matches_with_the_same_values_are_equal_and_share_hash(self):
        self.assertEqual(build(arena_name="A"), build(arena_name="A"))
        self.assertEqual(hash(build(arena_name="A")), hash(build(arena_name="A")))

    def test_matches_differing_in_any_field_are_different(self):
        differences = dict(match_id=MatchId("nba", 2026, "0022500002"), phase=Phase.PLAYOFFS,
                           match_date=date(2025, 10, 22), home_team_id=TeamId("nba", "1"),
                           away_team_id=TeamId("nba", "2"), home_score=1, away_score=1, overtimes=0,
                           round_label="x", matchday=1, local_tipoff_time=time(1, 0),
                           utc_tipoff_instant=datetime(2025, 1, 1), is_neutral_venue=True, arena_name="x",
                           arena_city="x")
        for name, value in differences.items():
            with self.subTest(name=name):
                self.assertNotEqual(build(), build(**{name: value}))

    def test_is_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            build().home_score = 0


if __name__ == "__main__":
    unittest.main()
