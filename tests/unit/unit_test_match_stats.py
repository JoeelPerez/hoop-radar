import unittest
from dataclasses import FrozenInstanceError, fields

from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.stats.match_stats import MatchStats
from model.stats.player_match_stats import PlayerMatchStats
from model.stats.stat_line import StatLine
from model.stats.team_match_stats import TeamMatchStats

MATCH_ID = MatchId("nba", 2026, "0022500001")
HOME_TEAM_ID = TeamId("nba", "1610612760")
AWAY_TEAM_ID = TeamId("nba", "1610612745")
HOME_STATS = TeamMatchStats(match_id=MATCH_ID, team_id=HOME_TEAM_ID, is_home=True, stat_line=StatLine(points=125))
AWAY_STATS = TeamMatchStats(match_id=MATCH_ID, team_id=AWAY_TEAM_ID, is_home=False, stat_line=StatLine(points=124))
PLAYER_STATS = PlayerMatchStats(match_id=MATCH_ID, player_id=PlayerId("nba", "1629652"), team_id=HOME_TEAM_ID,
                                played=True, started=True, stat_line=StatLine(points=6))


def build(**overrides):
    values = dict(match_id=MATCH_ID, team_stats=(HOME_STATS, AWAY_STATS), player_stats=(PLAYER_STATS,))
    return MatchStats(**{**values, **overrides})


class TestMatchStats(unittest.TestCase):

    def test_has_exactly_the_agreed_fields_in_order(self):
        self.assertEqual(("match_id", "team_stats", "player_stats"), tuple(field.name for field in fields(MatchStats)))

    def test_keeps_the_match_the_teams_and_the_players(self):
        match_stats = build()

        self.assertEqual(MATCH_ID, match_stats.match_id)
        self.assertEqual((HOME_STATS, AWAY_STATS), match_stats.team_stats)
        self.assertEqual((PLAYER_STATS,), match_stats.player_stats)

    def test_every_value_is_required(self):
        for name in ("match_id", "team_stats", "player_stats"):
            values = dict(match_id=MATCH_ID, team_stats=(), player_stats=())
            del values[name]
            with self.subTest(name=name):
                with self.assertRaises(TypeError):
                    MatchStats(**values)

    def test_match_stats_with_the_same_values_are_equal_and_share_hash(self):
        self.assertEqual(build(), build())
        self.assertEqual(hash(build()), hash(build()))

    def test_match_stats_differing_in_any_field_are_different(self):
        differences = dict(match_id=MatchId("nba", 2026, "0022500002"), team_stats=(HOME_STATS,), player_stats=())
        for name, value in differences.items():
            with self.subTest(name=name):
                self.assertNotEqual(build(), build(**{name: value}))

    def test_is_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            build().team_stats = ()


if __name__ == "__main__":
    unittest.main()
