import unittest

from common.names.euroleague_city_name_formatter import EuroleagueCityNameFormatter


class TestEuroleagueCityNameFormatter(unittest.TestCase):

    def setUp(self):
        self.formatter = EuroleagueCityNameFormatter()

    def test_capitalizes_a_city_written_in_capitals(self):
        for name, expected in (("ISTANBUL", "Istanbul"), ("BELGRADE", "Belgrade"), ("PIRAEUS", "Piraeus")):
            with self.subTest(name=name):
                self.assertEqual(expected, self.formatter.capitalize_city_name(name))

    def test_keeps_a_city_that_is_already_capitalized(self):
        for name in ("Dubai", "Kaunas", "Tel Aviv", "Madrid"):
            with self.subTest(name=name):
                self.assertEqual(name, self.formatter.capitalize_city_name(name))

    def test_capitalizes_every_word_of_a_city(self):
        self.assertEqual("Tel Aviv", self.formatter.capitalize_city_name("TEL AVIV"))

    def test_capitalizes_the_parts_joined_by_hyphens_and_apostrophes(self):
        for name, expected in (("VITORIA-GASTEIZ", "Vitoria-Gasteiz"), ("L'HOSPITALET", "L'Hospitalet")):
            with self.subTest(name=name):
                self.assertEqual(expected, self.formatter.capitalize_city_name(name))


if __name__ == "__main__":
    unittest.main()
