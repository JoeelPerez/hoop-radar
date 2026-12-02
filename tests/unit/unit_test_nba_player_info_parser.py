import json
import unittest
from datetime import date

from common.config import PLAYERS_INFORMATION_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from silver.parser.nba.nba_silver_event_parser_dispatcher import NbaSilverEventParserDispatcher
from silver.parser.nba.nba_player_info_parser import NbaPlayerInfoParser
from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.player import Player
from model.position import Position

HEADERS = ["PERSON_ID", "FIRST_NAME", "LAST_NAME", "DISPLAY_FIRST_LAST", "BIRTHDATE", "SCHOOL", "COUNTRY", "HEIGHT",
           "WEIGHT", "POSITION", "ROSTERSTATUS", "TEAM_ID", "FROM_YEAR", "TO_YEAR", "DRAFT_YEAR", "DRAFT_ROUND",
           "DRAFT_NUMBER"]
PLAYER_ID = 101108
EVENT_DATE = 1700000000.5
EVENT_DAY = date(2023, 11, 14)


def information(**overrides):
    values = dict(PERSON_ID=PLAYER_ID, FIRST_NAME="Chris", LAST_NAME="Paul", DISPLAY_FIRST_LAST="Chris Paul",
                  BIRTHDATE="1985-05-06T00:00:00", SCHOOL="Wake Forest", COUNTRY="USA", HEIGHT="6-0", WEIGHT="175",
                  POSITION="Guard", ROSTERSTATUS="Active", TEAM_ID=1610612746, FROM_YEAR=2005, TO_YEAR=2025,
                  DRAFT_YEAR="2005", DRAFT_ROUND="1", DRAFT_NUMBER="4")
    return {**values, **overrides}


def result_set(headers=HEADERS, row=None, name="CommonPlayerInfo"):
    values = information()
    return {"name": name, "headers": headers, "rowSet": [[values[header] for header in headers]] if row is None else row}


def player_info_json(result_sets=None, **overrides):
    values = information(**overrides)
    common_player_info = {"name": "CommonPlayerInfo", "headers": HEADERS,
                          "rowSet": [[values[header] for header in HEADERS]]}
    other_sets = [{"name": "PlayerHeadlineStats", "headers": ["PLAYER_ID"], "rowSet": [[PLAYER_ID]]},
                  {"name": "AvailableSeasons", "headers": ["SEASON_ID"], "rowSet": [["22005"]]}]
    payload = {"resource": "commonplayerinfo", "parameters": [{"PlayerID": values["PERSON_ID"]}],
               "resultSets": [common_player_info] + other_sets if result_sets is None else result_sets}
    return json.dumps(payload)


class TestNbaPlayerInfoParser(unittest.TestCase):

    def setUp(self):
        self.parser = NbaPlayerInfoParser()

    def build_event(self, payload, player_id="101108", league="nba", event_date=EVENT_DATE):
        event_params = {} if player_id is None else {"player_id": player_id}
        metadata = EventMetadata(
            source_league=league, event_type=PLAYERS_INFORMATION_EVENT_NAME, data_format="json",
            event_params=event_params)
        return Event(payload, metadata, event_date=event_date)

    def parse(self, payload=None, player_id="101108", league="nba", event_date=EVENT_DATE, **overrides):
        payload = player_info_json(**overrides) if payload is None else payload
        return self.parser.parse_event(self.build_event(payload, player_id, league, event_date))

    def assert_rejected(self, regex, payload=None, player_id="101108", **overrides):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(payload, player_id=player_id, **overrides)

    def test_handles_player_information_events(self):
        self.assertEqual(PLAYERS_INFORMATION_EVENT_NAME, self.parser.event_type)

    def test_the_dispatcher_uses_it_for_player_information_events(self):
        self.assertEqual(self.parse(), NbaSilverEventParserDispatcher().parse_event(self.build_event(player_info_json())))

    def test_parses_every_value_of_the_player(self):
        self.assertEqual(Player(
            player_id=PlayerId("nba", "101108"), first_name="Chris", last_name="Paul", display_name="Chris Paul",
            birth_date=date(1985, 5, 6), birth_country="USA", snapshot_date=EVENT_DAY, height_centimeters=182.88,
            weight_kilograms=79.38, position=Position.GUARD, current_team_id=TeamId("nba", "1610612746"),
            is_active=False, school="Wake Forest", draft_year=2005, draft_round=1, draft_pick=4, first_season=2006,
            last_season=2026), self.parse(ROSTERSTATUS="Inactive"))

    def test_the_values_the_nba_does_not_give_are_unknown(self):
        player = self.parse()

        self.assertIsNone(player.nationality)
        self.assertIsNone(player.legal_first_name)
        self.assertIsNone(player.legal_last_name)
        self.assertIsNone(player.secondary_position)

    def test_the_birth_date_is_the_day_of_the_birth_timestamp(self):
        self.assertEqual(date(1999, 12, 31), self.parse(BIRTHDATE="1999-12-31T00:00:00").birth_date)

    def test_rejects_a_birth_date_that_is_not_a_date(self):
        self.assert_rejected("ValueError", BIRTHDATE="unknown")

    def test_the_birth_country_is_the_iso3_code_of_the_country_name(self):
        for name, expected in (("USA", "USA"), ("Canada", "CAN"), ("DRC", "COD"), ("Turkey", "TUR"),
                               ("Czech Republic", "CZE")):
            with self.subTest(name=name):
                self.assertEqual(expected, self.parse(COUNTRY=name).birth_country)

    def test_rejects_a_country_it_does_not_know(self):
        for name in ("Atlantis", ""):
            with self.subTest(name=name):
                self.assert_rejected("ValueError", COUNTRY=name)

    def test_the_height_goes_from_feet_and_inches_to_centimeters_with_two_decimals(self):
        for height, expected in (("6-0", 182.88), ("6-11", 210.82), ("5-9", 175.26), ("7-4", 223.52)):
            with self.subTest(height=height):
                self.assertEqual(expected, self.parse(HEIGHT=height).height_centimeters)

    def test_rejects_a_height_that_is_not_feet_and_inches(self):
        for height in ("", "6", "tall", "6-x"):
            with self.subTest(height=height):
                self.assert_rejected("ValueError", HEIGHT=height)

    def test_the_weight_goes_from_pounds_to_kilograms_with_two_decimals(self):
        for weight, expected in (("175", 79.38), ("250", 113.4), ("190", 86.18)):
            with self.subTest(weight=weight):
                self.assertEqual(expected, self.parse(WEIGHT=weight).weight_kilograms)

    def test_a_missing_weight_is_an_unknown_value(self):
        for missing in ("", None):
            with self.subTest(missing=missing):
                self.assertIsNone(self.parse(WEIGHT=missing).weight_kilograms)

    def test_rejects_a_weight_that_is_not_a_number(self):
        self.assert_rejected("ValueError", WEIGHT="heavy")

    def test_a_single_position_leaves_the_secondary_position_unknown(self):
        for text, expected in (("Guard", Position.GUARD), ("Forward", Position.FORWARD), ("Center", Position.CENTER)):
            with self.subTest(text=text):
                player = self.parse(POSITION=text)
                self.assertEqual(expected, player.position)
                self.assertIsNone(player.secondary_position)

    def test_a_hybrid_position_gives_the_first_as_position_and_the_second_as_secondary_position(self):
        combinations = {"Guard-Forward": (Position.GUARD, Position.FORWARD),
                        "Forward-Guard": (Position.FORWARD, Position.GUARD),
                        "Forward-Center": (Position.FORWARD, Position.CENTER),
                        "Center-Forward": (Position.CENTER, Position.FORWARD)}
        for text, (position, secondary_position) in combinations.items():
            with self.subTest(text=text):
                player = self.parse(POSITION=text)
                self.assertEqual((position, secondary_position), (player.position, player.secondary_position))

    def test_rejects_a_position_it_does_not_know(self):
        for text in ("", "Wing", "Guard-Wing", "Guard-Forward-Center"):
            with self.subTest(text=text):
                self.assert_rejected("", POSITION=text)

    def test_the_current_team_is_the_one_of_the_player(self):
        self.assertEqual(TeamId("nba", "1610612737"), self.parse(TEAM_ID=1610612737).current_team_id)

    def test_a_player_without_team_has_no_current_team(self):
        self.assertIsNone(self.parse(TEAM_ID=0).current_team_id)

    def test_the_roster_status_tells_whether_the_player_is_active(self):
        self.assertIs(True, self.parse(ROSTERSTATUS="Active").is_active)
        self.assertIs(False, self.parse(ROSTERSTATUS="Inactive").is_active)

    def test_rejects_a_roster_status_it_does_not_know(self):
        self.assert_rejected("KeyError", ROSTERSTATUS="Retired")

    def test_an_empty_school_is_an_unknown_value(self):
        self.assertIsNone(self.parse(SCHOOL="").school)

    def test_the_draft_values_are_numbers(self):
        player = self.parse(DRAFT_YEAR="2019", DRAFT_ROUND="2", DRAFT_NUMBER="35")

        self.assertEqual((2019, 2, 35), (player.draft_year, player.draft_round, player.draft_pick))

    def test_an_undrafted_player_has_no_draft_values(self):
        player = self.parse(DRAFT_YEAR="Undrafted", DRAFT_ROUND="Undrafted", DRAFT_NUMBER="Undrafted")

        self.assertEqual((None, None, None), (player.draft_year, player.draft_round, player.draft_pick))

    def test_rejects_a_draft_value_that_is_not_a_number(self):
        for header in ("DRAFT_YEAR", "DRAFT_ROUND", "DRAFT_NUMBER"):
            with self.subTest(header=header):
                self.assert_rejected("ValueError", **{header: "early"})

    def test_the_seasons_are_the_year_the_season_ends(self):
        player = self.parse(ROSTERSTATUS="Inactive", FROM_YEAR=2005, TO_YEAR=2025)

        self.assertEqual((2006, 2026), (player.first_season, player.last_season))

    def test_an_active_player_has_no_last_season(self):
        player = self.parse(ROSTERSTATUS="Active", FROM_YEAR=2005, TO_YEAR=2026)

        self.assertEqual((2006, None), (player.first_season, player.last_season))

    def test_an_inactive_player_keeps_its_last_season(self):
        self.assertEqual(2027, self.parse(ROSTERSTATUS="Inactive", TO_YEAR=2026).last_season)

    def test_rejects_a_season_that_is_not_a_number(self):
        for header in ("FROM_YEAR", "TO_YEAR"):
            for status in ("Active", "Inactive"):
                with self.subTest(header=header, status=status):
                    self.assert_rejected("TypeError", ROSTERSTATUS=status, **{header: None})

    def test_the_snapshot_date_is_the_utc_day_of_the_event(self):
        for event_date, expected in ((1700006399.0, date(2023, 11, 14)), (1700006400.0, date(2023, 11, 15))):
            with self.subTest(event_date=event_date):
                self.assertEqual(expected, self.parse(event_date=event_date).snapshot_date)

    def test_the_league_of_the_id_is_the_one_of_the_mapper_not_the_one_of_the_event(self):
        self.assertEqual("nba", self.parse(league="other").player_id.league)

    def test_finds_the_player_among_other_result_sets_by_name(self):
        payload = player_info_json(result_sets=[
            {"name": "PlayerHeadlineStats", "headers": ["PLAYER_ID"], "rowSet": [[1]]}, result_set()])

        self.assertEqual("Chris Paul", self.parse(payload).display_name)

    def test_finds_every_column_by_its_header(self):
        shuffled = list(reversed(HEADERS))

        self.assertEqual(self.parse(), self.parse(player_info_json(result_sets=[result_set(shuffled)])))

    def test_rejects_payloads_that_are_not_the_expected_json(self):
        payloads = {
            "not json": ("{", "JSONDecodeError"),
            "a list": ("[]", "TypeError"),
            "no result sets": (json.dumps({"resource": "commonplayerinfo"}), "'resultSets'"),
            "no player information": (player_info_json(result_sets=[result_set(name="Other")]),
                                      "no 'CommonPlayerInfo' result set"),
            "a result set without name": (player_info_json(result_sets=[{"headers": [], "rowSet": []}]), "'name'"),
            "no headers": (player_info_json(result_sets=[{"name": "CommonPlayerInfo", "rowSet": [[1]]}]), "'headers'"),
            "no rows": (player_info_json(result_sets=[{"name": "CommonPlayerInfo", "headers": HEADERS}]), "'rowSet'"),
            "no player in the rows": (player_info_json(result_sets=[result_set(row=[])]), "IndexError"),
            "rows not a list": (player_info_json(result_sets=[result_set(row=1)]), "TypeError"),
            "a row that is not a list": (player_info_json(result_sets=[result_set(row=[1])]), "TypeError"),
            "a short row": (player_info_json(result_sets=[result_set(row=[[PLAYER_ID, "Chris"]])]), "KeyError"),
        }
        for name, (payload, regex) in payloads.items():
            with self.subTest(name=name):
                self.assert_rejected(regex, payload)

    def test_rejects_a_payload_without_any_of_the_columns(self):
        for header in HEADERS:
            kept = [other for other in HEADERS if other != header]
            with self.subTest(header=header):
                self.assert_rejected(header, player_info_json(result_sets=[result_set(kept)]))

    def test_rejects_the_information_of_another_player(self):
        self.assert_rejected("belongs to the player 101108, not to '201566'", player_id="201566")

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
