import unittest

from common.country.country_name_iso3_converter import CountryNameToIso3Converter

EUROLEAGUE_COUNTRY_NAMES = (
    "Albania", "Angola", "Argentina", "Australia", "Bahamas", "Belarus", "Belgium", "Benin", "Bosnia and Herzegovina",
    "Brazil", "Bulgaria", "Burkina Faso", "Cabo Verde", "Cameroon", "Canada", "Chile", "Colombia", "Croatia", "Cuba",
    "Cyprus", "Czech Republic", "Denmark", "Dominican Republic", "Finland", "France", "Gabon", "Georgia", "Germany",
    "Greece", "Guinea", "Hungary", "Ireland", "Israel", "Italy", "Ivory Coast", "Latvia", "Lithuania", "Mali", "Monaco",
    "Montenegro", "Nigeria", "North Macedonia", "Russian Federation", "Senegal", "Serbia", "Slovakia", "Slovenia",
    "South Sudan", "Spain", "Sudan", "Turkiye", "Ukraine", "United Arab Emirates", "United Kingdom",
    "United States of America")
NBA_COUNTRY_NAMES = (
    "Australia", "Austria", "Bahamas", "Belgium", "Bosnia and Herzegovina", "Brazil", "Cameroon", "Canada", "China",
    "Croatia", "Czech Republic", "DRC", "Dominican Republic", "Finland", "France", "Georgia", "Germany", "Greece",
    "Guinea", "Haiti", "Israel", "Italy", "Jamaica", "Japan", "Latvia", "Lithuania", "Mali", "Montenegro",
    "Netherlands", "New Zealand", "Nicaragua", "Nigeria", "Poland", "Portugal", "Puerto Rico", "Russia", "Saint Lucia",
    "Senegal", "Serbia", "Slovenia", "South Sudan", "Spain", "Sweden", "Switzerland", "Turkey", "USA", "Ukraine",
    "United Kingdom")


class TestCountryNameToIso3Converter(unittest.TestCase):

    def setUp(self):
        self.converter = CountryNameToIso3Converter()

    def test_a_standard_name_becomes_its_iso3_code(self):
        self.assertEqual("DEU", self.converter.get_iso3_from_name("Germany"))

    def test_the_names_each_league_uses_for_the_same_country_give_the_same_code(self):
        for names in (("USA", "United States of America"), ("Russia", "Russian Federation"), ("Turkey", "Turkiye")):
            with self.subTest(names=names):
                self.assertEqual(1, len({self.converter.get_iso3_from_name(name) for name in names}))

    def test_a_name_in_the_exceptions_uses_the_exception_code(self):
        self.assertEqual("COD", self.converter.get_iso3_from_name("DRC"))

    def test_every_euroleague_country_name_has_an_iso3_code(self):
        for name in EUROLEAGUE_COUNTRY_NAMES:
            with self.subTest(name=name):
                self.assertRegex(self.converter.get_iso3_from_name(name), r"^[A-Z]{3}$")

    def test_every_nba_country_name_has_an_iso3_code(self):
        for name in NBA_COUNTRY_NAMES:
            with self.subTest(name=name):
                self.assertRegex(self.converter.get_iso3_from_name(name), r"^[A-Z]{3}$")

    def test_an_unknown_name_fails_naming_it(self):
        with self.assertRaisesRegex(ValueError, "Atlantis"):
            self.converter.get_iso3_from_name("Atlantis")

    def test_an_iso3_code_becomes_its_name(self):
        self.assertEqual("Germany", self.converter.get_name_from_iso3("DEU"))

    def test_the_name_of_a_code_converts_back_to_the_same_code(self):
        for code in ("DEU", "USA", "COD", "CIV", "GBR", "TUR", "CZE", "RUS"):
            with self.subTest(code=code):
                self.assertEqual(code, self.converter.get_iso3_from_name(self.converter.get_name_from_iso3(code)))

    def test_an_unknown_iso3_code_fails_naming_it(self):
        with self.assertRaisesRegex(ValueError, "XXX"):
            self.converter.get_name_from_iso3("XXX")


if __name__ == "__main__":
    unittest.main()
