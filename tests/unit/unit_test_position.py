import unittest

from model.position import Position


class TestPosition(unittest.TestCase):

    def test_has_exactly_the_three_positions(self):
        self.assertEqual(["GUARD", "FORWARD", "CENTER"], [position.name for position in Position])

    def test_the_value_of_each_position_is_its_name(self):
        for position in Position:
            with self.subTest(position=position):
                self.assertEqual(position.name, position.value)

    def test_can_be_built_from_its_stored_value(self):
        for position in Position:
            with self.subTest(position=position):
                self.assertIs(position, Position(position.value))


if __name__ == "__main__":
    unittest.main()
