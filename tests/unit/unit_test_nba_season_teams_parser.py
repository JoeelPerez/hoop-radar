import json
import unittest

from common.config import SEASON_TEAMS_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from ingestion.parser.nba.nba_ingestion_event_parser_dispatcher import NbaIngestionEventParserDispatcher
from ingestion.parser.nba.nba_season_teams_parser import NbaSeasonTeamsParser
from model.id.team_id import TeamId

HEADERS = ["LeagueID", "SeasonID", "TeamID", "TeamCity", "TeamName"]


def row(team_id):
    return ["00", "22024", team_id, "City", f"Team {team_id}"]


def standings_json(*team_ids, season="2024-25", result_sets=None, headers=HEADERS, **overrides):
    standings = {"name": "Standings", "headers": headers, "rowSet": [row(team_id) for team_id in team_ids]}
    payload = {"resource": "leaguestandingsv3",
               "parameters": {"LeagueID": "00", "SeasonYear": season, "SeasonType": "Regular Season"},
               "resultSets": [standings] if result_sets is None else result_sets, **overrides}
    return json.dumps(payload)


class TestNbaSeasonTeamsParser(unittest.TestCase):

    def setUp(self):
        self.parser = NbaSeasonTeamsParser()

    def build_event(self, payload, league="nba", season=2025):
        event_params = {} if season is None else {"season": season}
        metadata = EventMetadata(
            source_league=league, event_type=SEASON_TEAMS_EVENT_NAME, data_format="json", event_params=event_params)
        return Event(payload, metadata, event_date=1700000000.5)

    def parse(self, payload, league="nba", season=2025):
        return self.parser.parse_event(self.build_event(payload, league, season))

    def assert_rejected(self, regex, payload, season=2025):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(payload, season=season)

    def test_handles_season_teams_events(self):
        self.assertEqual(SEASON_TEAMS_EVENT_NAME, self.parser.event_type)

    def test_parses_the_id_of_every_team_in_order(self):
        ids = self.parse(standings_json(1610612760, 1610612738, 1610612747))

        self.assertEqual([TeamId("nba", "1610612760"), TeamId("nba", "1610612738"), TeamId("nba", "1610612747")], ids)

    def test_finds_the_team_id_column_by_its_header(self):
        payload = standings_json(result_sets=[
            {"name": "Standings", "headers": ["TeamID"], "rowSet": [[1610612747], [1610612738]]}])

        self.assertEqual([TeamId("nba", "1610612747"), TeamId("nba", "1610612738")], self.parse(payload))

    def test_finds_the_standings_by_name_among_other_result_sets(self):
        payload = standings_json(result_sets=[
            {"name": "Other", "headers": ["TeamID"], "rowSet": [[1]]},
            {"name": "Standings", "headers": ["TeamID"], "rowSet": [[1610612747]]}])

        self.assertEqual([TeamId("nba", "1610612747")], self.parse(payload))

    def test_returns_no_ids_for_a_season_without_teams(self):
        self.assertEqual([], self.parse(standings_json()))

    def test_the_league_of_the_ids_is_the_one_of_the_mapper_not_the_one_of_the_event(self):
        self.assertEqual([TeamId("nba", "1610612747")], self.parse(standings_json(1610612747), league="other"))

    def test_is_reachable_through_the_nba_dispatcher(self):
        ids = NbaIngestionEventParserDispatcher().parse_event(self.build_event(standings_json(1610612760, 1610612747)))

        self.assertEqual([TeamId("nba", "1610612760"), TeamId("nba", "1610612747")], ids)

    def test_the_standings_must_be_of_the_season_of_the_event(self):
        for season_end_year, season in ((2025, "2024-25"), (2022, "2021-22"), (2010, "2009-10"), (2000, "1999-00")):
            with self.subTest(season=season):
                self.assertEqual([TeamId("nba", "1610612747")],
                                 self.parse(standings_json(1610612747, season=season), season=season_end_year))

    def test_rejects_standings_of_another_season(self):
        self.assert_rejected("standings are of the season '2023-24', not '2024-25'",
                             standings_json(1610612747, season="2023-24"))
        self.assert_rejected("standings are of the season '2024-25', not '2025-26'",
                             standings_json(1610612747, season="2024-25"), season=2026)

    def test_rejects_an_event_without_season(self):
        self.assert_rejected("'season'", standings_json(1610612747), season=None)

    def test_rejects_payloads_that_are_not_the_expected_json(self):
        valid_parameters = {"SeasonYear": "2024-25"}
        payloads = {
            "not json": ("<standings/>", "Expecting value"),
            "a list": ("[]", "TypeError"),
            "no parameters": ('{"resultSets": []}', "'parameters'"),
            "no season in the parameters": ('{"parameters": {}, "resultSets": []}', "'SeasonYear'"),
            "no result sets": (json.dumps({"parameters": valid_parameters}), "'resultSets'"),
            "result sets not a list": (json.dumps({"parameters": valid_parameters, "resultSets": 1}), "TypeError"),
            "no standings": (standings_json(result_sets=[{"name": "Other", "headers": [], "rowSet": []}]),
                             "no 'Standings' result set"),
            "no result sets at all": (standings_json(result_sets=[]), "no 'Standings' result set"),
            "a result set without name": (standings_json(result_sets=[{"headers": [], "rowSet": []}]), "'name'"),
            "no team id header": (standings_json(1610612747, headers=["LeagueID"]), "'TeamID' is not in list"),
            "no headers": (standings_json(result_sets=[{"name": "Standings", "rowSet": []}]), "'headers'"),
            "no rows": (standings_json(result_sets=[{"name": "Standings", "headers": ["TeamID"]}]), "'rowSet'"),
            "rows not a list": (standings_json(result_sets=[
                {"name": "Standings", "headers": ["TeamID"], "rowSet": 1}]), "TypeError"),
        }
        for name, (payload, regex) in payloads.items():
            with self.subTest(name=name):
                self.assert_rejected(regex, payload)

    def test_rejects_teams_without_a_valid_id(self):
        cases = [
            ("a null id", None, "team #1 has no valid id: None"),
            ("a zero id", 0, "team #1 has no valid id: 0"),
            ("a negative id", -5, "team #1 has no valid id: -5"),
            ("a text id", "1610612747", "team #1 has no valid id: '1610612747'"),
            ("a boolean id", True, "team #1 has no valid id: True"),
            ("a decimal id", 1.5, "team #1 has no valid id: 1.5"),
        ]
        for name, bad_id, regex in cases:
            with self.subTest(name=name):
                self.assert_rejected(regex, standings_json(1610612738, bad_id))

    def test_rejects_rows_that_are_too_short_or_not_a_list(self):
        cases = [
            ("a short row", ["00"], "IndexError"),
            ("an empty row", [], "IndexError"),
            ("a row that is not a list", 5, "TypeError"),
        ]
        for name, bad_row, regex in cases:
            with self.subTest(name=name):
                payload = json.loads(standings_json(1610612738))
                payload["resultSets"][0]["rowSet"].append(bad_row)
                self.assert_rejected(regex, json.dumps(payload))

    def test_error_carries_the_event_and_the_reason(self):
        event = self.build_event(standings_json(1610612738, None, 1610612747))

        with self.assertRaises(EventParseError) as context:
            self.parser.parse_event(event)

        self.assertIs(event, context.exception.event)
        self.assertIn("team #1", context.exception.reason)


if __name__ == "__main__":
    unittest.main()
