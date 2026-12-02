import copy
import json
import unittest
from datetime import date

from common.config import PLAYERS_INFORMATION_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from silver.parser.euroleague.euroleague_silver_event_parser_dispatcher import EuroleagueSilverEventParserDispatcher
from silver.parser.euroleague.euroleague_player_info_parser import EuroleaguePlayerInfoParser
from model.id.player_id import PlayerId
from model.player import Player

EVENT_DATE = 1700000000.5
EVENT_DAY = date(2023, 11, 14)

PAYLOAD = {
    "code": "000229", "name": "JACKSON, EDWIN", "alias": "Jackson", "aliasRaw": "Jackson",
    "passportName": "EDWIN PIERRE", "passportSurname": "JACKSON", "jerseyName": "JACKSON",
    "abbreviatedName": "Jackson, E.", "country": {"code": "FRA", "name": "France"}, "height": 190, "weight": 92,
    "birthDate": "1989-09-18T00:00:00", "birthCountry": {"code": "USA", "name": "United States of America"},
    "twitterAccount": "edjacks", "instagramAccount": "edwinjackson11/", "facebookAccount": "", "isReferee": False,
    "images": {},
}
REQUIRED_PATHS = (("code",), ("name",), ("passportName",), ("passportSurname",), ("country",), ("country", "name"),
                  ("birthCountry",), ("birthCountry", "name"), ("birthDate",), ("height",), ("weight",),
                  ("isReferee",))


def payload_json(**overrides):
    return json.dumps({**copy.deepcopy(PAYLOAD), **overrides})


def payload_json_without(path):
    payload = copy.deepcopy(PAYLOAD)
    container = payload
    for key in path[:-1]:
        container = container[key]
    del container[path[-1]]
    return json.dumps(payload)


class TestEuroleaguePlayerInfoParser(unittest.TestCase):

    def setUp(self):
        self.parser = EuroleaguePlayerInfoParser()

    def build_event(self, payload, player_id="000229", league="euroleague", event_date=EVENT_DATE):
        event_params = {} if player_id is None else {"player_id": player_id}
        metadata = EventMetadata(
            source_league=league, event_type=PLAYERS_INFORMATION_EVENT_NAME, data_format="json",
            event_params=event_params)
        return Event(payload, metadata, event_date=event_date)

    def parse(self, payload=None, player_id="000229", league="euroleague", event_date=EVENT_DATE, **overrides):
        payload = payload_json(**overrides) if payload is None else payload
        return self.parser.parse_event(self.build_event(payload, player_id, league, event_date))

    def assert_rejected(self, regex, payload=None, player_id="000229", **overrides):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(payload, player_id=player_id, **overrides)

    def test_handles_player_information_events(self):
        self.assertEqual(PLAYERS_INFORMATION_EVENT_NAME, self.parser.event_type)

    def test_the_dispatcher_uses_it_for_player_information_events(self):
        self.assertEqual(self.parse(), EuroleagueSilverEventParserDispatcher().parse_event(self.build_event(payload_json())))

    def test_parses_every_value_of_the_player(self):
        self.assertEqual(Player(
            player_id=PlayerId("euroleague", "000229"), first_name="Edwin", last_name="Jackson",
            display_name="Edwin Jackson", birth_date=date(1989, 9, 18), birth_country="USA", snapshot_date=EVENT_DAY,
            nationality="FRA", legal_first_name="Edwin Pierre", legal_last_name="Jackson", height_centimeters=190.0,
            weight_kilograms=92.0), self.parse())

    def test_the_values_euroleague_does_not_give_are_unknown(self):
        player = self.parse()

        self.assertIsNone(player.position)
        self.assertIsNone(player.secondary_position)
        self.assertIsNone(player.current_team_id)
        self.assertIsNone(player.is_active)
        self.assertIsNone(player.school)
        self.assertIsNone(player.draft_year)
        self.assertIsNone(player.draft_round)
        self.assertIsNone(player.draft_pick)
        self.assertIsNone(player.first_season)
        self.assertIsNone(player.last_season)

    def test_the_names_used_are_the_given_name_and_the_surname_of_the_name_capitalized(self):
        names = {
            "JACKSON, EDWIN": ("Edwin", "Jackson"),
            "DE COLO, NANDO": ("Nando", "De Colo"),
            "MCKISSIC, SHAQUIELLE": ("Shaquielle", "McKissic"),
            "MILLER-MCINTYRE, CODI": ("Codi", "Miller-McIntyre"),
            "M'BAYE, AMATH": ("Amath", "M'Baye"),
            "BRISSETT, O'SHAE J": ("O'Shae J", "Brissett"),
            "WRIGHT IV, MCKINLEY": ("McKinley", "Wright IV"),
            "ALSTON JR. , DERRICK": ("Derrick", "Alston Jr."),
        }
        for name, expected in names.items():
            with self.subTest(name=name):
                player = self.parse(name=name)
                self.assertEqual(expected, (player.first_name, player.last_name))

    def test_the_legal_names_are_the_ones_of_the_passport_capitalized(self):
        player = self.parse(passportName="NANDO BRUNO ALFRED ANDRE", passportSurname="DE COLO")

        self.assertEqual(("Nando Bruno Alfred Andre", "De Colo"), (player.legal_first_name, player.legal_last_name))

    def test_the_legal_names_are_capitalized_like_the_names_used(self):
        names = {"MCKISSIC": "McKissic", "MILLER-MCINTYRE": "Miller-McIntyre", "M'BAYE": "M'Baye",
                 "ALSTON JR.": "Alston Jr.", "WRIGHT IV": "Wright IV", "O'SHAE J": "O'Shae J",
                 "JOEL, JEAN MICHEL": "Joel, Jean Michel", "EVAN , MEHDI": "Evan , Mehdi"}
        for name, expected in names.items():
            with self.subTest(name=name):
                player = self.parse(passportName=name, passportSurname=name)
                self.assertEqual((expected, expected), (player.legal_first_name, player.legal_last_name))

    def test_the_legal_names_do_not_change_the_names_used(self):
        player = self.parse(passportName="X", passportSurname="Y")

        self.assertEqual(("Edwin", "Jackson", "Edwin Jackson"),
                         (player.first_name, player.last_name, player.display_name))

    def test_the_display_name_puts_the_given_name_first_and_capitalizes_it(self):
        names = {
            "JACKSON, EDWIN": "Edwin Jackson",
            "DE COLO, NANDO": "Nando De Colo",
            "MCKISSIC, SHAQUIELLE": "Shaquielle McKissic",
            "MILLER-MCINTYRE, CODI": "Codi Miller-McIntyre",
            "LOPEZ-AROSTEGUI, XABI": "Xabi Lopez-Arostegui",
            "M'BAYE, AMATH": "Amath M'Baye",
            "BRISSETT, O'SHAE J": "O'Shae J Brissett",
            "WRIGHT IV, MCKINLEY": "McKinley Wright IV",
            "CLARK III, JIMMY": "Jimmy Clark III",
            "BACOT JR., ARMANDO": "Armando Bacot Jr.",
            "ALSTON JR. , DERRICK": "Derrick Alston Jr.",
            "DOWTIN JR, JEFFREY": "Jeffrey Dowtin Jr",
        }
        for name, expected in names.items():
            with self.subTest(name=name):
                self.assertEqual(expected, self.parse(name=name).display_name)

    def test_rejects_a_name_that_is_not_surname_comma_given_name(self):
        for name in ("JACKSON EDWIN", "JACKSON, EDWIN, PIERRE", ""):
            with self.subTest(name=name):
                self.assert_rejected("ValueError", name=name)

    def test_the_birth_date_is_the_day_of_the_birth_timestamp(self):
        self.assertEqual(date(1999, 12, 31), self.parse(birthDate="1999-12-31T00:00:00").birth_date)

    def test_rejects_a_birth_date_that_is_not_a_date(self):
        for birth_date in ("unknown", "", None):
            with self.subTest(birth_date=birth_date):
                self.assert_rejected("Error", birthDate=birth_date)

    def test_the_countries_are_the_iso3_codes_of_the_country_names_not_the_codes_the_source_gives(self):
        player = self.parse(country={"code": "GER", "name": "Germany"},
                            birthCountry={"code": "UK ", "name": "United Kingdom"})

        self.assertEqual(("DEU", "GBR"), (player.nationality, player.birth_country))

    def test_rejects_a_country_it_does_not_know(self):
        for key in ("country", "birthCountry"):
            with self.subTest(key=key):
                self.assert_rejected("ValueError", **{key: {"code": "XXX", "name": "Atlantis"}})

    def test_the_height_and_the_weight_are_decimals(self):
        player = self.parse(height=206, weight=98)

        self.assertEqual((206.0, 98.0), (player.height_centimeters, player.weight_kilograms))
        self.assertIsInstance(player.height_centimeters, float)
        self.assertIsInstance(player.weight_kilograms, float)

    def test_a_zero_height_or_weight_is_an_unknown_value(self):
        player = self.parse(height=0, weight=0)

        self.assertIsNone(player.height_centimeters)
        self.assertIsNone(player.weight_kilograms)

    def test_rejects_a_referee(self):
        self.assert_rejected("referee", isReferee=True)

    def test_the_snapshot_date_is_the_utc_day_of_the_event(self):
        for event_date, expected in ((1700006399.0, date(2023, 11, 14)), (1700006400.0, date(2023, 11, 15))):
            with self.subTest(event_date=event_date):
                self.assertEqual(expected, self.parse(event_date=event_date).snapshot_date)

    def test_the_league_of_the_id_is_the_one_of_the_mapper_not_the_one_of_the_event(self):
        self.assertEqual("euroleague", self.parse(league="other").player_id.league)

    def test_keeps_the_player_code_as_it_is(self):
        self.assertEqual("P0a1", self.parse(code="P0a1", player_id="P0a1").player_id.player_code)

    def test_rejects_payloads_that_are_not_the_expected_json(self):
        payloads = {
            "not json": ("{", "JSONDecodeError"),
            "a list": ("[]", "TypeError"),
            "a country that is not an object": (payload_json(country="FRA"), "TypeError"),
            "no country": (payload_json(country=None), "TypeError"),
            "no birth country": (payload_json(birthCountry=None), "TypeError"),
            "a height that is not a number": (payload_json(height="tall"), "ValueError"),
        }
        for name, (payload, regex) in payloads.items():
            with self.subTest(name=name):
                self.assert_rejected(regex, payload)

    def test_rejects_a_payload_without_any_required_value(self):
        for path in REQUIRED_PATHS:
            with self.subTest(path=path):
                self.assert_rejected(rf"KeyError\('{path[-1]}'\)", payload_json_without(path))

    def test_rejects_the_information_of_another_player(self):
        self.assert_rejected("belongs to the player '000229', not to '000230'", player_id="000230")

    def test_rejects_an_event_without_the_player(self):
        with self.assertRaisesRegex(EventParseError, "'player_id'"):
            self.parse(player_id=None)

    def test_the_error_carries_the_event(self):
        event = self.build_event("{")

        with self.assertRaises(EventParseError) as context:
            self.parser.parse_event(event)

        self.assertIs(event, context.exception.event)


if __name__ == "__main__":
    unittest.main()
