import unittest
from dataclasses import FrozenInstanceError, fields

from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.stats.player_match_stats import PlayerMatchStats
from model.position import Position
from model.stats.stat_line import StatLine

MATCH_ID = MatchId("nba", 2026, "0022500001")
PLAYER_ID = PlayerId("nba", "2544")
TEAM_ID = TeamId("nba", "1610612747")


def build(**overrides):
    values = dict(match_id=MATCH_ID, player_id=PLAYER_ID, team_id=TEAM_ID, played=True, started=False,
                  stat_line=StatLine(points=10))
    return PlayerMatchStats(**{**values, **overrides})


class TestPlayerMatchStats(unittest.TestCase):

    def test_has_exactly_the_agreed_fields_in_order(self):
        expected = ("match_id", "player_id", "team_id", "played", "started", "stat_line", "seconds_played", "reason",
                    "position", "jersey_number", "plus_minus")

        self.assertEqual(expected, tuple(field.name for field in fields(PlayerMatchStats)))

    def test_keeps_the_typed_ids_the_participation_and_the_stat_line(self):
        player_stats = build(played=True, started=True, stat_line=StatLine(points=30, assists=7))

        self.assertEqual(MATCH_ID, player_stats.match_id)
        self.assertEqual(PLAYER_ID, player_stats.player_id)
        self.assertEqual(TEAM_ID, player_stats.team_id)
        self.assertTrue(player_stats.played)
        self.assertTrue(player_stats.started)
        self.assertEqual(StatLine(points=30, assists=7), player_stats.stat_line)

    def test_keeps_the_optional_values(self):
        player_stats = build(seconds_played=2715, reason="DNP - Coach's Decision", position=Position.GUARD,
                             jersey_number="00", plus_minus=-4)

        self.assertEqual(2715, player_stats.seconds_played)
        self.assertEqual("DNP - Coach's Decision", player_stats.reason)
        self.assertIs(Position.GUARD, player_stats.position)
        self.assertEqual("00", player_stats.jersey_number)
        self.assertEqual(-4, player_stats.plus_minus)

    def test_the_optional_values_are_unknown_by_default(self):
        player_stats = build()

        for name in ("seconds_played", "reason", "position", "jersey_number", "plus_minus"):
            with self.subTest(name=name):
                self.assertIsNone(getattr(player_stats, name))

    def test_a_zero_is_not_an_unknown_value(self):
        player_stats = build(seconds_played=0, plus_minus=0)

        self.assertEqual(0, player_stats.seconds_played)
        self.assertEqual(0, player_stats.plus_minus)

    def test_the_ids_participation_and_stat_line_are_required(self):
        for name in ("match_id", "player_id", "team_id", "played", "started", "stat_line"):
            values = dict(match_id=MATCH_ID, player_id=PLAYER_ID, team_id=TEAM_ID, played=True, started=False,
                          stat_line=StatLine())
            del values[name]
            with self.subTest(name=name):
                with self.assertRaises(TypeError):
                    PlayerMatchStats(**values)

    def test_lines_with_the_same_values_are_equal_and_share_hash(self):
        self.assertEqual(build(position=Position.CENTER), build(position=Position.CENTER))
        self.assertEqual(hash(build(position=Position.CENTER)), hash(build(position=Position.CENTER)))

    def test_lines_differing_in_any_field_are_different(self):
        differences = dict(match_id=MatchId("nba", 2026, "0022500002"), player_id=PlayerId("nba", "1"),
                           team_id=TeamId("nba", "1"), played=False, started=True, stat_line=StatLine(points=11),
                           seconds_played=60, reason="x", position=Position.FORWARD, jersey_number="1", plus_minus=1)
        for name, value in differences.items():
            with self.subTest(name=name):
                self.assertNotEqual(build(), build(**{name: value}))

    def test_is_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            build().played = False


if __name__ == "__main__":
    unittest.main()
