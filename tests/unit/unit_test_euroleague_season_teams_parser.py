import json
import unittest

from common.config import SEASON_TEAMS_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from ingestion.parser.euroleague.euroleague_ingestion_event_parser_dispatcher import EuroleagueIngestionEventParserDispatcher
from ingestion.parser.euroleague.euroleague_season_teams_parser import EuroleagueSeasonTeamsParser
from model.id.team_id import TeamId


def team(code, **overrides):
    return {"code": code, "name": f"Team {code}", "abbreviatedName": code, "tvCode": code, "isVirtual": False,
            "images": {"crest": "https://example.org/crest.png"}, "country": {"code": "ESP", "name": "Spain"},
            "venueCode": "ASY", "city": "Madrid", **overrides}


def teams_json(*teams, total=None):
    return json.dumps({"data": list(teams), "total": len(teams) if total is None else total})


class TestEuroleagueSeasonTeamsParser(unittest.TestCase):

    def setUp(self):
        self.parser = EuroleagueSeasonTeamsParser()

    def build_event(self, payload, league="euroleague"):
        metadata = EventMetadata(
            source_league=league, event_type=SEASON_TEAMS_EVENT_NAME, data_format="json", event_params={"season": 2024})
        return Event(payload, metadata, event_date=1700000000.5)

    def parse(self, payload, league="euroleague"):
        return self.parser.parse_event(self.build_event(payload, league))

    def assert_rejected(self, regex, payload):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(payload)

    def test_handles_season_teams_events(self):
        self.assertEqual(SEASON_TEAMS_EVENT_NAME, self.parser.event_type)

    def test_parses_the_code_of_every_team_in_order(self):
        ids = self.parse(teams_json(team("RED"), team("BER"), team("MAD")))

        self.assertEqual([TeamId("euroleague", "RED"), TeamId("euroleague", "BER"), TeamId("euroleague", "MAD")], ids)

    def test_only_the_code_is_needed(self):
        self.assertEqual([TeamId("euroleague", "MAD")], self.parse('{"data": [{"code": "MAD"}], "total": 1}'))

    def test_returns_no_ids_for_a_season_without_teams(self):
        self.assertEqual([], self.parse(teams_json()))

    def test_the_league_of_the_ids_is_the_one_of_the_event(self):
        self.assertEqual([TeamId("other", "MAD")], self.parse(teams_json(team("MAD")), league="other"))

    def test_trims_whitespace_around_the_code(self):
        self.assertEqual([TeamId("euroleague", "MAD")], self.parse(teams_json(team(" MAD\n"))))

    def test_is_reachable_through_the_euroleague_dispatcher(self):
        ids = EuroleagueIngestionEventParserDispatcher().parse_event(self.build_event(teams_json(team("RED"), team("MAD"))))

        self.assertEqual([TeamId("euroleague", "RED"), TeamId("euroleague", "MAD")], ids)

    def test_rejects_payloads_that_are_not_the_expected_json(self):
        cases = [
            ("not json", "Expecting value"),
            ("a list", "TypeError"),
            ("no data", "'data'"),
            ("no total", "'total'"),
            ("data not a list", "TypeError"),
        ]
        payloads = {
            "not json": "<teams/>",
            "a list": "[]",
            "no data": '{"total": 0}',
            "no total": '{"data": []}',
            "data not a list": '{"data": {"code": "MAD"}, "total": 1}',
        }
        for name, regex in cases:
            with self.subTest(name=name):
                self.assert_rejected(regex, payloads[name])

    def test_rejects_a_payload_with_fewer_teams_than_announced(self):
        self.assert_rejected("announces 18 teams but contains 2", teams_json(team("RED"), team("MAD"), total=18))

    def test_rejects_a_payload_with_more_teams_than_announced(self):
        self.assert_rejected("announces 1 teams but contains 2", teams_json(team("RED"), team("MAD"), total=1))

    def test_rejects_teams_without_a_valid_code(self):
        cases = [
            ("a team without code", {"name": "No code"}, "'code'"),
            ("an empty code", team(""), "team #1 has no valid code: ''"),
            ("a blank code", team("  "), "team #1 has no valid code"),
            ("a numeric code", team(123), "team #1 has no valid code: 123"),
            ("a null code", team(None), "team #1 has no valid code: None"),
            ("a team that is not an object", "MAD", "TypeError"),
        ]
        for name, bad_team, regex in cases:
            with self.subTest(name=name):
                self.assert_rejected(regex, teams_json(team("RED"), bad_team))

    def test_error_carries_the_event_and_the_reason(self):
        event = self.build_event(teams_json(team("RED"), team(""), team("MAD")))

        with self.assertRaises(EventParseError) as context:
            self.parser.parse_event(event)

        self.assertIs(event, context.exception.event)
        self.assertIn("team #1", context.exception.reason)


if __name__ == "__main__":
    unittest.main()
