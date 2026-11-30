import unittest
from dataclasses import FrozenInstanceError, fields

from model.stats.stat_line import StatLine

ALL_STATISTICS = (
    "points",
    "field_goals_made", "field_goals_attempted", "field_goals_percentage",
    "two_points_made", "two_points_attempted", "two_points_percentage",
    "three_points_made", "three_points_attempted", "three_points_percentage",
    "free_throws_made", "free_throws_attempted", "free_throws_percentage",
    "offensive_rebounds", "defensive_rebounds", "rebounds",
    "assists", "steals", "blocks", "turnovers", "personal_fouls",
    "valuation", "blocks_against", "fouls_received",
)


class TestStatLine(unittest.TestCase):

    def test_has_exactly_the_agreed_statistics_in_order(self):
        self.assertEqual(ALL_STATISTICS, tuple(field.name for field in fields(StatLine)))

    def test_every_statistic_is_unknown_by_default(self):
        stat_line = StatLine()

        for name in ALL_STATISTICS:
            with self.subTest(name=name):
                self.assertIsNone(getattr(stat_line, name))

    def test_keeps_every_value_in_its_own_statistic(self):
        values = {name: index + 1 for index, name in enumerate(ALL_STATISTICS)}

        stat_line = StatLine(**values)

        for name, value in values.items():
            with self.subTest(name=name):
                self.assertEqual(value, getattr(stat_line, name))

    def test_a_zero_is_not_an_unknown_value(self):
        stat_line = StatLine(points=0, field_goals_percentage=0.0)

        self.assertEqual(0, stat_line.points)
        self.assertIsNotNone(stat_line.field_goals_percentage)

    def test_stat_lines_with_the_same_values_are_equal_and_share_hash(self):
        first = StatLine(points=10, assists=3)
        second = StatLine(assists=3, points=10)

        self.assertEqual(first, second)
        self.assertEqual(hash(first), hash(second))

    def test_stat_lines_differing_in_any_statistic_are_different(self):
        base = StatLine(points=10)

        for name in ALL_STATISTICS:
            with self.subTest(name=name):
                self.assertNotEqual(base, StatLine(points=10, **{name: 7}) if name != "points" else StatLine(points=11))

    def test_is_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            StatLine(points=10).points = 12


if __name__ == "__main__":
    unittest.main()
