import json
import unittest

from common.config import TEAM_PLAYERS_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from ingestion.parser.euroleague.euroleague_ingestion_event_parser_dispatcher import EuroleagueIngestionEventParserDispatcher
from ingestion.parser.euroleague.euroleague_team_players_parser import EuroleagueTeamPlayersParser
from model.id.player_id import PlayerId

PLAYER_TYPE = "J"
NON_PLAYER_TYPES = {"Z": "Unified_Score_Crew", "U": "Team_Manager", "E": "Coach", "A": "Assitant coach",
                    "D": "Doctor", "F": "Team_Follower"}


def entry(code, entry_type=PLAYER_TYPE, **overrides):
    return {"person": {"code": code, "name": f"PLAYER {code}", "birthDate": "1998-05-19T00:00:00", "country": None},
            "type": entry_type, "typeName": "Player" if entry_type == PLAYER_TYPE else NON_PLAYER_TYPES[entry_type],
            "active": True, "startDate": "2023-10-03T00:00:00", "endDate": "2024-06-30T00:00:00", "order": 0,
            "dorsal": "11", "position": 1, "positionName": "Guard", "externalId": 47555,
            "club": {"code": "MAD", "name": "Real Madrid"}, "season": {"code": "E2023", "year": 2023},
            **overrides}


def players_json(*entries):
    return json.dumps(list(entries))


def player_id(code):
    return PlayerId("euroleague", code)


class TestEuroleagueTeamPlayersParser(unittest.TestCase):

    def setUp(self):
        self.parser = EuroleagueTeamPlayersParser()

    def build_event(self, payload, league="euroleague"):
        metadata = EventMetadata(
            source_league=league, event_type=TEAM_PLAYERS_EVENT_NAME, data_format="json",
            event_params={"season": 2024, "team_id": "MAD"})
        return Event(payload, metadata, event_date=1700000000.5)

    def parse(self, payload, league="euroleague"):
        return self.parser.parse_event(self.build_event(payload, league))

    def assert_rejected(self, regex, payload):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(payload)

    def test_handles_team_players_events(self):
        self.assertEqual(TEAM_PLAYERS_EVENT_NAME, self.parser.event_type)

    def test_parses_the_code_of_every_player_in_order(self):
        ids = self.parse(players_json(entry("010623"), entry("006540"), entry("009213")))

        self.assertEqual([player_id("010623"), player_id("006540"), player_id("009213")], ids)

    def test_ignores_everyone_who_is_not_a_player(self):
        entries = [entry(f"{number:06d}", entry_type) for number, entry_type in enumerate(NON_PLAYER_TYPES, start=1)]

        ids = self.parse(players_json(entries[0], entry("010623"), *entries[1:], entry("006540")))

        self.assertEqual([player_id("010623"), player_id("006540")], ids)

    def test_a_squad_without_players_has_no_ids(self):
        self.assertEqual([], self.parse(players_json(entry("000001", "E"), entry("000002", "D"))))

    def test_returns_no_ids_for_an_empty_response(self):
        self.assertEqual([], self.parse("[]"))

    def test_keeps_the_codes_as_text_with_their_leading_zeros_letters_and_case(self):
        ids = self.parse(players_json(entry("010541"), entry("TGB"), entry("aBc")))

        self.assertEqual([player_id("010541"), player_id("TGB"), player_id("aBc")], ids)

    def test_only_the_type_and_the_player_code_are_needed(self):
        self.assertEqual([player_id("010623")], self.parse('[{"type": "J", "person": {"code": "010623"}}]'))

    def test_the_league_of_the_ids_is_the_one_of_the_mapper_not_the_one_of_the_event(self):
        self.assertEqual([player_id("010623")], self.parse(players_json(entry("010623")), league="other"))

    def test_trims_whitespace_around_the_code(self):
        self.assertEqual([player_id("010623")], self.parse(players_json(entry(" 010623\n"))))

    def test_is_reachable_through_the_euroleague_dispatcher(self):
        ids = EuroleagueIngestionEventParserDispatcher().parse_event(
            self.build_event(players_json(entry("010623"), entry("000001", "E"))))

        self.assertEqual([player_id("010623")], ids)

    def test_rejects_payloads_that_are_not_a_list_of_entries(self):
        cases = [
            ("not json", "<people/>", "Expecting value"),
            ("an object", "{}", "expected a list of entries, got dict"),
            ("an envelope", '{"data": [], "total": 0}', "expected a list of entries, got dict"),
            ("a string", '"MAD"', "expected a list of entries, got str"),
            ("an entry that is not an object", '["J"]', "TypeError"),
        ]
        for name, payload, regex in cases:
            with self.subTest(name=name):
                self.assert_rejected(regex, payload)

    def test_rejects_entries_without_type(self):
        self.assert_rejected("'type'", players_json(entry("010623"), {"person": {"code": "000001"}}))

    def test_rejects_players_without_a_valid_code(self):
        cases = [
            ("a player without person", {"type": "J"}, "'person'"),
            ("a player without code", {"type": "J", "person": {"name": "NO CODE"}}, "'code'"),
            ("an empty code", entry(""), "entry #1 has no valid player code: ''"),
            ("a blank code", entry("  "), "entry #1 has no valid player code"),
            ("a numeric code", entry(12656), "entry #1 has no valid player code: 12656"),
            ("a null code", entry(None), "entry #1 has no valid player code: None"),
        ]
        for name, bad_entry, regex in cases:
            with self.subTest(name=name):
                self.assert_rejected(regex, players_json(entry("010623"), bad_entry))

    def test_does_not_validate_the_code_of_people_who_are_not_players(self):
        self.assertEqual([player_id("010623")],
                         self.parse(players_json(entry("010623"), entry("", "E"), entry(None, "D"))))

    def test_error_carries_the_event_and_the_reason(self):
        event = self.build_event(players_json(entry("010623"), entry(""), entry("006540")))

        with self.assertRaises(EventParseError) as context:
            self.parser.parse_event(event)

        self.assertIs(event, context.exception.event)
        self.assertIn("entry #1", context.exception.reason)


if __name__ == "__main__":
    unittest.main()
