import unittest
from dataclasses import FrozenInstanceError

from model.id.team_id import TeamId


class TestTeamId(unittest.TestCase):

    def test_ids_with_the_same_values_are_equal_and_share_hash(self):
        first = TeamId("euroleague", "MAD")
        second = TeamId(league="euroleague", team_code="MAD")

        self.assertEqual(first, second)
        self.assertEqual(hash(first), hash(second))
        self.assertEqual(1, len({first, second}))

    def test_ids_differing_in_any_field_are_different(self):
        base = TeamId("euroleague", "MAD")

        for other in (TeamId("nba", "MAD"), TeamId("euroleague", "BAR")):
            with self.subTest(other=other):
                self.assertNotEqual(base, other)

    def test_is_immutable(self):
        with self.assertRaises(FrozenInstanceError):
            TeamId("euroleague", "MAD").team_code = "BAR"

    def test_to_string_joins_the_fields(self):
        self.assertEqual("euroleague_MAD", TeamId("euroleague", "MAD").to_string())


if __name__ == "__main__":
    unittest.main()
