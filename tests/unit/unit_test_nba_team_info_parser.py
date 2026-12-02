import json
import unittest
from datetime import date

from common.config import TEAM_INFORMATION_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from silver.parser.nba.nba_silver_event_parser_dispatcher import NbaSilverEventParserDispatcher
from silver.parser.nba.nba_team_info_parser import NbaTeamInfoParser
from model.id.team_id import TeamId
from model.team import Team

HEADERS = ["TEAM_ID", "ABBREVIATION", "NICKNAME", "YEARFOUNDED", "CITY", "ARENA", "ARENACAPACITY", "OWNER",
           "GENERALMANAGER", "HEADCOACH", "DLEAGUEAFFILIATION"]
ATLANTA_ID = 1610612737
TORONTO_ID = 1610612761
EVENT_DATE = 1700000000.5
EVENT_DAY = date(2023, 11, 14)


def background(**overrides):
    values = dict(TEAM_ID=ATLANTA_ID, ABBREVIATION="ATL", NICKNAME="Hawks", YEARFOUNDED=1949, CITY="Atlanta",
                  ARENA="State Farm Arena", ARENACAPACITY="18729", OWNER="Tony Ressler",
                  GENERALMANAGER="Travis Schlenk", HEADCOACH="Quin Snyder",
                  DLEAGUEAFFILIATION="College Park Skyhawks")
    return {**values, **overrides}


def team_info_json(result_sets=None, **overrides):
    values = background(**overrides)
    other_sets = [{"name": "TeamHistory", "headers": ["TEAM_ID", "CITY"], "rowSet": [[ATLANTA_ID, "Tri-Cities"]]},
                  {"name": "TeamSocialSites", "headers": ["ACCOUNTTYPE", "WEBSITE_LINK"],
                   "rowSet": [["Twitter", "https://twitter.com/ATLHawks"]]}]
    team_background = {"name": "TeamBackground", "headers": HEADERS, "rowSet": [[values[header] for header in HEADERS]]}
    payload = {"resource": "teamdetails", "parameters": {"TeamID": values["TEAM_ID"]},
               "resultSets": [team_background] + other_sets if result_sets is None else result_sets}
    return json.dumps(payload)


class TestNbaTeamInfoParser(unittest.TestCase):

    def setUp(self):
        self.parser = NbaTeamInfoParser()

    def build_event(self, payload, team_id="1610612737", league="nba", event_date=EVENT_DATE):
        event_params = {} if team_id is None else {"team_id": team_id}
        metadata = EventMetadata(
            source_league=league, event_type=TEAM_INFORMATION_EVENT_NAME, data_format="json", event_params=event_params)
        return Event(payload, metadata, event_date=event_date)

    def parse(self, payload, team_id="1610612737", league="nba", event_date=EVENT_DATE):
        return self.parser.parse_event(self.build_event(payload, team_id, league, event_date))

    def assert_rejected(self, regex, payload, team_id="1610612737"):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(payload, team_id=team_id)

    def test_handles_team_information_events(self):
        self.assertEqual(TEAM_INFORMATION_EVENT_NAME, self.parser.event_type)

    def test_the_dispatcher_uses_it_for_team_information_events(self):
        self.assertEqual(self.parse(team_info_json()), NbaSilverEventParserDispatcher().parse_event(
            self.build_event(team_info_json())))

    def test_parses_every_value_of_the_team(self):
        team = self.parse(team_info_json())

        self.assertEqual(Team(
            team_id=TeamId("nba", "1610612737"), name="Atlanta Hawks", short_name="Hawks", abbreviation="ATL",
            city="Atlanta", country="USA", snapshot_date=EVENT_DAY, founded_year=1949, arena_name="State Farm Arena",
            arena_capacity=18729, owner="Tony Ressler", general_manager="Travis Schlenk", head_coach="Quin Snyder",
            development_league_affiliation="College Park Skyhawks"), team)

    def test_the_values_the_nba_does_not_give_are_unknown(self):
        team = self.parse(team_info_json())

        self.assertIsNone(team.arena_address)
        self.assertIsNone(team.website)
        self.assertIsNone(team.president)

    def test_the_name_joins_the_city_and_the_nickname(self):
        self.assertEqual("LA Clippers", self.parse(team_info_json(CITY="LA", NICKNAME="Clippers")).name)
        self.assertEqual("LA", self.parse(team_info_json(CITY="LA", NICKNAME="Clippers")).city)
        self.assertEqual("Clippers", self.parse(team_info_json(CITY="LA", NICKNAME="Clippers")).short_name)

    def test_the_snapshot_date_is_the_utc_day_of_the_event(self):
        for event_date, expected in ((1700006399.0, date(2023, 11, 14)), (1700006400.0, date(2023, 11, 15))):
            with self.subTest(event_date=event_date):
                self.assertEqual(expected, self.parse(team_info_json(), event_date=event_date).snapshot_date)

    def test_toronto_is_canadian_and_every_other_team_is_american(self):
        for team_id in range(1610612737, 1610612767):
            expected = "CAN" if team_id == TORONTO_ID else "USA"
            with self.subTest(team_id=team_id):
                self.assertEqual(expected, self.parse(team_info_json(TEAM_ID=team_id), team_id=str(team_id)).country)

    def test_rejects_a_team_it_does_not_know_the_country_of(self):
        for team_id in (1610612736, 1610612767, 1):
            with self.subTest(team_id=team_id):
                self.assert_rejected("unknown NBA team", team_info_json(TEAM_ID=team_id), team_id=str(team_id))

    def test_empty_texts_are_unknown_values(self):
        team = self.parse(team_info_json(GENERALMANAGER="", OWNER="", HEADCOACH="", DLEAGUEAFFILIATION="", ARENA=""))

        self.assertIsNone(team.general_manager)
        self.assertIsNone(team.owner)
        self.assertIsNone(team.head_coach)
        self.assertIsNone(team.development_league_affiliation)
        self.assertIsNone(team.arena_name)

    def test_a_missing_arena_capacity_is_an_unknown_value(self):
        for missing in (None, ""):
            with self.subTest(missing=missing):
                self.assertIsNone(self.parse(team_info_json(ARENACAPACITY=missing)).arena_capacity)

    def test_rejects_an_arena_capacity_that_is_not_a_number(self):
        self.assert_rejected("ValueError", team_info_json(ARENACAPACITY="a lot"))

    def test_finds_the_team_background_by_name_among_other_result_sets(self):
        payload = team_info_json(result_sets=[
            {"name": "TeamHistory", "headers": ["TEAM_ID"], "rowSet": [[1]]},
            {"name": "TeamBackground", "headers": HEADERS, "rowSet": [[background()[header] for header in HEADERS]]}])

        self.assertEqual("Atlanta Hawks", self.parse(payload).name)

    def test_finds_every_column_by_its_header(self):
        shuffled = list(reversed(HEADERS))
        payload = team_info_json(result_sets=[
            {"name": "TeamBackground", "headers": shuffled, "rowSet": [[background()[header] for header in shuffled]]}])

        self.assertEqual(self.parse(team_info_json()), self.parse(payload))

    def test_the_league_of_the_id_is_the_one_of_the_mapper_not_the_one_of_the_event(self):
        self.assertEqual("nba", self.parse(team_info_json(), league="other").team_id.league)

    def test_rejects_payloads_that_are_not_the_expected_json(self):
        payloads = {
            "not json": ("{", "JSONDecodeError"),
            "a list": ("[]", "TypeError"),
            "no result sets": (json.dumps({"resource": "teamdetails"}), "'resultSets'"),
            "no team background": (team_info_json(result_sets=[{"name": "Other", "headers": [], "rowSet": []}]),
                                   "no 'TeamBackground' result set"),
            "a result set without name": (team_info_json(result_sets=[{"headers": [], "rowSet": []}]), "'name'"),
            "no headers": (team_info_json(result_sets=[{"name": "TeamBackground", "rowSet": [[1]]}]), "'headers'"),
            "no rows": (team_info_json(result_sets=[{"name": "TeamBackground", "headers": HEADERS}]), "'rowSet'"),
            "no team in the rows": (team_info_json(result_sets=[
                {"name": "TeamBackground", "headers": HEADERS, "rowSet": []}]), "IndexError"),
            "rows not a list": (team_info_json(result_sets=[
                {"name": "TeamBackground", "headers": HEADERS, "rowSet": 1}]), "TypeError"),
            "a row that is not a list": (team_info_json(result_sets=[
                {"name": "TeamBackground", "headers": HEADERS, "rowSet": [1]}]), "TypeError"),
            "a short row": (team_info_json(result_sets=[
                {"name": "TeamBackground", "headers": HEADERS, "rowSet": [[ATLANTA_ID, "ATL"]]}]), "KeyError"),
        }
        for name, (payload, regex) in payloads.items():
            with self.subTest(name=name):
                self.assert_rejected(regex, payload)

    def test_rejects_a_payload_without_any_of_the_columns(self):
        for header in HEADERS:
            kept = [other for other in HEADERS if other != header]
            payload = team_info_json(result_sets=[
                {"name": "TeamBackground", "headers": kept, "rowSet": [[background()[other] for other in kept]]}])
            with self.subTest(header=header):
                self.assert_rejected(header, payload)

    def test_rejects_the_information_of_another_team(self):
        self.assert_rejected("belongs to the team 1610612737, not to '1610612738'", team_info_json(),
                             team_id="1610612738")

    def test_rejects_an_event_without_the_team(self):
        with self.assertRaisesRegex(EventParseError, "'team_id'"):
            self.parse(team_info_json(), team_id=None)

    def test_the_error_carries_the_event(self):
        event = self.build_event("{")

        with self.assertRaises(EventParseError) as context:
            self.parser.parse_event(event)

        self.assertIs(event, context.exception.event)


if __name__ == "__main__":
    unittest.main()
