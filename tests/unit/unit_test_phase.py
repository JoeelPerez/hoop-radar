import unittest

from model.phase import Phase


class TestPhase(unittest.TestCase):

    def test_has_exactly_the_agreed_phases(self):
        self.assertEqual(["REGULAR_SEASON", "PLAY_IN", "PLAYOFFS", "FINAL_FOUR", "CUP_FINAL"],
                         [phase.name for phase in Phase])

    def test_the_value_of_each_phase_is_its_name(self):
        for phase in Phase:
            with self.subTest(phase=phase):
                self.assertEqual(phase.name, phase.value)

    def test_can_be_built_from_its_stored_value(self):
        for phase in Phase:
            with self.subTest(phase=phase):
                self.assertIs(phase, Phase(phase.value))


if __name__ == "__main__":
    unittest.main()
