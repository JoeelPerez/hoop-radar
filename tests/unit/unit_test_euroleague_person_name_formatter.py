import unittest

from common.names.euroleague_person_name_formatter import EuroleaguePersonNameFormatter


class TestEuroleaguePersonNameFormatter(unittest.TestCase):

    def setUp(self):
        self.formatter = EuroleaguePersonNameFormatter()

    def test_capitalizes_every_word_of_a_name(self):
        for name, expected in (("EDWIN PIERRE", "Edwin Pierre"), ("de colo", "De Colo"), ("Nando", "Nando"),
                               ("NANDO BRUNO ALFRED ANDRE", "Nando Bruno Alfred Andre")):
            with self.subTest(name=name):
                self.assertEqual(expected, self.formatter.capitalize_name(name))

    def test_capitalizes_the_parts_joined_by_hyphens_and_apostrophes(self):
        for name, expected in (("LOPEZ-AROSTEGUI", "Lopez-Arostegui"), ("M'BAYE", "M'Baye"),
                               ("O'SHAE J", "O'Shae J"), ("WILLIAMS-GOSS", "Williams-Goss")):
            with self.subTest(name=name):
                self.assertEqual(expected, self.formatter.capitalize_name(name))

    def test_keeps_the_capital_after_mc(self):
        for name, expected in (("MCKISSIC", "McKissic"), ("MILLER-MCINTYRE", "Miller-McIntyre"),
                               ("MCKINLEY", "McKinley"), ("MC", "Mc")):
            with self.subTest(name=name):
                self.assertEqual(expected, self.formatter.capitalize_name(name))

    def test_keeps_the_roman_numerals_in_capitals(self):
        for name, expected in (("WRIGHT IV", "Wright IV"), ("CLARK III", "Clark III"), ("FARIED-LEWIS II",
                                                                                       "Faried-Lewis II")):
            with self.subTest(name=name):
                self.assertEqual(expected, self.formatter.capitalize_name(name))

    def test_keeps_the_initials_of_given_names_in_capitals(self):
        for name, expected in (("TJ", "TJ"), ("PJ", "PJ"), ("AJ", "AJ"), ("JJ", "JJ"), ("DJ", "DJ"),
                               ("TJ PARKER", "TJ Parker"),
                               ("TJ-AJ", "TJ-AJ")):
            with self.subTest(name=name):
                self.assertEqual(expected, self.formatter.capitalize_name(name))

    def test_does_not_keep_in_capitals_the_names_that_only_look_like_initials(self):
        for name, expected in (("TJA", "Tja"), ("OZ", "Oz"), ("TOM", "Tom")):
            with self.subTest(name=name):
                self.assertEqual(expected, self.formatter.capitalize_name(name))

    def test_keeps_the_dots_commas_and_spaces_of_the_name(self):
        for name, expected in (("ALSTON JR.", "Alston Jr."), ("JOEL, JEAN MICHEL", "Joel, Jean Michel"),
                               ("EVAN , MEHDI", "Evan , Mehdi"), ("A  B", "A  B")):
            with self.subTest(name=name):
                self.assertEqual(expected, self.formatter.capitalize_name(name))

    def test_gives_the_given_name_and_the_surname_of_a_name_that_starts_with_the_surname(self):
        names = {
            "JACKSON, EDWIN": ("Edwin", "Jackson"),
            "DE COLO, NANDO": ("Nando", "De Colo"),
            "MCKISSIC, SHAQUIELLE": ("Shaquielle", "McKissic"),
            "WRIGHT IV, MCKINLEY": ("McKinley", "Wright IV"),
            "ALSTON JR. , DERRICK": ("Derrick", "Alston Jr."),
            "BRISSETT, O'SHAE J": ("O'Shae J", "Brissett"),
        }
        for name, expected in names.items():
            with self.subTest(name=name):
                self.assertEqual(expected, self.formatter.get_given_name_and_surname(name))

    def test_rejects_a_name_that_is_not_surname_comma_given_name(self):
        for name in ("JACKSON EDWIN", "JACKSON, EDWIN, PIERRE", ""):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    self.formatter.get_given_name_and_surname(name)

    def test_the_full_name_puts_the_given_name_first(self):
        self.assertEqual("Georgios Bartzokas", self.formatter.get_full_name("BARTZOKAS, GEORGIOS"))
        self.assertEqual("Nando De Colo", self.formatter.get_full_name("DE COLO, NANDO"))
        self.assertEqual("Derrick Alston Jr.", self.formatter.get_full_name("ALSTON JR. , DERRICK"))

    def test_rejects_a_full_name_that_is_not_surname_comma_given_name(self):
        with self.assertRaises(ValueError):
            self.formatter.get_full_name("BARTZOKAS GEORGIOS")


if __name__ == "__main__":
    unittest.main()
