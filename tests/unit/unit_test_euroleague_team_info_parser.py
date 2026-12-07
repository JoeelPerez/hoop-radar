import copy
import json
import unittest
from datetime import date

from common.config import TEAM_INFORMATION_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from silver.parser.euroleague.euroleague_silver_event_parser_dispatcher import EuroleagueSilverEventParserDispatcher
from silver.parser.euroleague.euroleague_team_info_parser import EuroleagueTeamInfoParser
from model.id.team_id import TeamId
from model.team import Team

EVENT_DATE = 1700000000.5
EVENT_DAY = date(2023, 11, 14)

PAYLOAD = {
    "code": "ASV", "name": "LDLC ASVEL Villeurbanne", "alias": "ASVEL", "isVirtual": False,
    "country": {"code": "FRA", "name": "France"}, "address": "Cours Emile Zola 451, 69100 Villeurbanne, France",
    "website": "https://ldlcasvel.com/", "ticketsUrl": "", "twitterAccount": "LDLCASVEL",
    "venue": {"name": "LDLC ARENA", "code": "AUZ1", "capacity": 12523,
              "address": "Avenue Simone Veil 5, 69150 Decines-Charpieu - France", "active": True},
    "venueBackup": None, "city": "Lyon", "president": "Tony Parker", "phone": "+33 472141717",
}
REQUIRED_PATHS = (("code",), ("name",), ("alias",), ("city",), ("country",), ("country", "name"), ("venue",),
                  ("venue", "name"), ("venue", "capacity"), ("venue", "address"), ("website",), ("president",))


def payload_json(**overrides):
    return json.dumps({**copy.deepcopy(PAYLOAD), **overrides})


def payload_json_without(path):
    payload = copy.deepcopy(PAYLOAD)
    container = payload
    for key in path[:-1]:
        container = container[key]
    del container[path[-1]]
    return json.dumps(payload)


class TestEuroleagueTeamInfoParser(unittest.TestCase):

    def setUp(self):
        self.parser = EuroleagueTeamInfoParser()

    def build_event(self, payload, team_id="ASV", league="euroleague", event_date=EVENT_DATE):
        event_params = {} if team_id is None else {"team_id": team_id}
        metadata = EventMetadata(
            source_league=league, event_type=TEAM_INFORMATION_EVENT_NAME, data_format="json", event_params=event_params)
        return Event(payload, metadata, event_date=event_date)

    def parse(self, payload, team_id="ASV", league="euroleague", event_date=EVENT_DATE):
        return self.parser.parse_event(self.build_event(payload, team_id, league, event_date))

    def assert_rejected(self, regex, payload, team_id="ASV"):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(payload, team_id=team_id)

    def test_handles_team_information_events(self):
        self.assertEqual(TEAM_INFORMATION_EVENT_NAME, self.parser.event_type)

    def test_the_dispatcher_uses_it_for_team_information_events(self):
        event = self.build_event(payload_json())

        self.assertEqual(self.parse(payload_json()), EuroleagueSilverEventParserDispatcher().parse_event(event))

    def test_parses_every_value_of_the_team(self):
        self.assertEqual(Team(
            team_id=TeamId("euroleague", "ASV"), name="LDLC ASVEL Villeurbanne", short_name="ASVEL",
            abbreviation="ASV", city="Lyon", country="FRA", snapshot_date=EVENT_DAY, arena_name="LDLC ARENA",
            arena_capacity=12523, arena_address="Avenue Simone Veil 5, 69150 Decines-Charpieu - France",
            website="https://ldlcasvel.com/", president="Tony Parker"), self.parse(payload_json()))

    def test_the_values_euroleague_does_not_give_are_unknown(self):
        team = self.parse(payload_json())

        self.assertIsNone(team.founded_year)
        self.assertIsNone(team.owner)
        self.assertIsNone(team.general_manager)
        self.assertIsNone(team.head_coach)
        self.assertIsNone(team.development_league_affiliation)

    def test_the_country_is_the_iso3_code_of_the_country_name_not_the_code_the_source_gives(self):
        for name, expected in (("Germany", "DEU"), ("Greece", "GRC"), ("United Arab Emirates", "ARE")):
            with self.subTest(name=name):
                self.assertEqual(expected, self.parse(payload_json(country={"code": "XXX", "name": name})).country)

    def test_the_city_is_capitalized_when_the_source_gives_it_in_capitals(self):
        for city, expected in (("ISTANBUL", "Istanbul"), ("VITORIA-GASTEIZ", "Vitoria-Gasteiz"), ("Lyon", "Lyon")):
            with self.subTest(city=city):
                self.assertEqual(expected, self.parse(payload_json(city=city)).city)

    def test_empty_texts_are_unknown_values(self):
        venue = {"name": "", "capacity": 12523, "address": ""}

        team = self.parse(payload_json(website="", president="", venue=venue))

        self.assertIsNone(team.website)
        self.assertIsNone(team.president)
        self.assertIsNone(team.arena_name)
        self.assertIsNone(team.arena_address)

    def test_the_snapshot_date_is_the_utc_day_of_the_event(self):
        for event_date, expected in ((1700006399.0, date(2023, 11, 14)), (1700006400.0, date(2023, 11, 15))):
            with self.subTest(event_date=event_date):
                self.assertEqual(expected, self.parse(payload_json(), event_date=event_date).snapshot_date)

    def test_the_league_of_the_id_is_the_one_of_the_mapper_not_the_one_of_the_event(self):
        self.assertEqual("euroleague", self.parse(payload_json(), league="other").team_id.league)

    def test_keeps_the_team_code_as_it_is(self):
        self.assertEqual("tGb", self.parse(payload_json(code="tGb"), team_id="tGb").team_id.team_code)

    def test_rejects_payloads_that_are_not_the_expected_json(self):
        payloads = {
            "not json": ("{", "JSONDecodeError"),
            "a list": ("[]", "TypeError"),
            "a country that is not an object": (payload_json(country="FRA"), "TypeError"),
            "no country": (payload_json(country=None), "TypeError"),
            "a country with an unknown name": (payload_json(country={"code": "FRA", "name": "Atlantis"}), "ValueError"),
            "no venue": (payload_json(venue=None), "TypeError"),
        }
        for name, (payload, regex) in payloads.items():
            with self.subTest(name=name):
                self.assert_rejected(regex, payload)

    def test_rejects_a_payload_without_any_required_value(self):
        for path in REQUIRED_PATHS:
            with self.subTest(path=path):
                self.assert_rejected(rf"KeyError\('{path[-1]}'\)", payload_json_without(path))

    def test_rejects_the_information_of_another_team(self):
        self.assert_rejected("belongs to the team 'ASV', not to 'BAR'", payload_json(), team_id="BAR")

    def test_rejects_an_event_without_the_team(self):
        with self.assertRaisesRegex(EventParseError, "'team_id'"):
            self.parse(payload_json(), team_id=None)

    def test_the_error_carries_the_event(self):
        event = self.build_event("{")

        with self.assertRaises(EventParseError) as context:
            self.parser.parse_event(event)

        self.assertIs(event, context.exception.event)


if __name__ == "__main__":
    unittest.main()
