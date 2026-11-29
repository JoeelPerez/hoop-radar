import unittest
from dataclasses import FrozenInstanceError

from model.id.match_id import MatchId


class TestMatchId(unittest.TestCase):

    def test_ids_with_the_same_values_are_equal_and_share_hash(self):
        first = MatchId("euroleague", 2024, "97")
        second = MatchId(league="euroleague", season_end_year=2024, match_number="97")

        self.assertEqual(first, second)
        self.assertEqual(hash(first), hash(second))
        self.assertEqual(1, len({first, second}))

    def test_ids_differing_in_any_field_are_different(self):
        base = MatchId("euroleague", 2024, "97")

        for other in (MatchId("nba", 2024, "97"), MatchId("euroleague", 2023, "97"), MatchId("euroleague", 2024, "98")):
            with self.subTest(other=other):
                self.assertNotEqual(base, other)

    def test_is_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            MatchId("euroleague", 2024, "97").season_end_year = 2025

    def test_to_string_joins_the_fields(self):
        self.assertEqual("euroleague_2024_97", MatchId("euroleague", 2024, "97").to_string())


if __name__ == "__main__":
    unittest.main()
