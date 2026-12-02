import json
import unittest

from common.config import SEASON_MATCHES_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from ingestion.parser.nba.nba_ingestion_event_parser_dispatcher import NbaIngestionEventParserDispatcher
from ingestion.parser.nba.nba_season_matches_parser import NbaSeasonMatchesParser
from model.id.match_id import MatchId


def game(game_id, status=3):
    return {"gameId": game_id, "gameStatus": status}


def schedule_json(*dates, **overrides):
    payload = {"meta": {"version": 1},
               "leagueSchedule": {"seasonYear": "2024-25", "leagueId": "00",
                                  "gameDates": [{"gameDate": "10/22/2024 00:00:00", "games": games} for games in dates]},
               **overrides}
    return json.dumps(payload)


class TestNbaSeasonMatchesParser(unittest.TestCase):

    def setUp(self):
        self.parser = NbaSeasonMatchesParser()

    def build_event(self, payload, league="nba", season=2025):
        event_params = {} if season is None else {"season": season}
        metadata = EventMetadata(
            source_league=league, event_type=SEASON_MATCHES_EVENT_NAME, data_format="json", event_params=event_params)
        return Event(payload, metadata, event_date=1700000000.5)

    def parse(self, payload, league="nba", season=2025):
        return self.parser.parse_event(self.build_event(payload, league, season))

    def assert_rejected(self, regex, payload, season=2025):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(payload, season=season)

    def test_handles_season_matches_events(self):
        self.assertEqual(SEASON_MATCHES_EVENT_NAME, self.parser.event_type)

    def test_the_dispatcher_uses_it_for_season_matches_events(self):
        event = self.build_event(schedule_json([game("0022400001")]))

        self.assertEqual([MatchId("nba", 2025, "0022400001")], NbaIngestionEventParserDispatcher().parse_event(event))

    def test_parses_the_id_of_every_game_of_every_date_in_order(self):
        ids = self.parse(schedule_json([game("0022400001"), game("0022400002")], [game("0022400003")]))

        self.assertEqual([MatchId("nba", 2025, "0022400001"), MatchId("nba", 2025, "0022400002"),
                          MatchId("nba", 2025, "0022400003")], ids)

    def test_returns_no_ids_for_a_season_without_games(self):
        self.assertEqual([], self.parse(schedule_json()))
        self.assertEqual([], self.parse(schedule_json([])))

    def test_keeps_the_official_games_of_every_type(self):
        official = ["0022400001", "0042400101", "0052400101", "0062400001"]

        self.assertEqual([MatchId("nba", 2025, game_id) for game_id in official],
                         self.parse(schedule_json([game(game_id) for game_id in official])))

    def test_ignores_the_preseason_the_all_star_and_the_unknown_types(self):
        ignored = ["0012400001", "0032400001", "0072400001", "0002400001"]

        self.assertEqual([MatchId("nba", 2025, "0022400001")],
                         self.parse(schedule_json([game(game_id) for game_id in ignored], [game("0022400001")])))

    def test_ignores_the_games_that_are_not_finished(self):
        games = [game("0022400001", 1), game("0022400002", 2), game("0022400003", 3), game("0022400004", None)]

        self.assertEqual([MatchId("nba", 2025, "0022400003")], self.parse(schedule_json(games)))

    def test_the_league_of_the_ids_is_the_one_of_the_mapper_not_the_one_of_the_event(self):
        self.assertEqual([MatchId("nba", 2025, "0022400001")],
                         self.parse(schedule_json([game("0022400001")]), league="other"))

    def test_rejects_a_game_of_another_season(self):
        self.assert_rejected("not of the season 2025", schedule_json([game("0022400001"), game("0022300001")]))

    def test_rejects_the_games_of_another_season_even_if_they_are_ignored(self):
        self.assert_rejected("not of the season 2025", schedule_json([game("0012300001")]))

    def test_rejects_the_games_of_another_season_even_if_they_are_not_finished(self):
        self.assert_rejected("not of the season 2025", schedule_json([game("0022300001", 1)]))

    def test_rejects_payloads_that_are_not_the_expected_json(self):
        payloads = {
            "not json": ("{", "JSONDecodeError"),
            "a list": ("[]", "TypeError"),
            "no schedule": (json.dumps({"meta": {}}), "'leagueSchedule'"),
            "no game dates": (json.dumps({"leagueSchedule": {}}), "'gameDates'"),
            "a date without games": (json.dumps({"leagueSchedule": {"gameDates": [{}]}}), "'games'"),
            "game dates not a list": (json.dumps({"leagueSchedule": {"gameDates": 1}}), "TypeError"),
            "games not a list": (json.dumps({"leagueSchedule": {"gameDates": [{"games": 1}]}}), "TypeError"),
            "a game that is not an object": (schedule_json([1]), "TypeError"),
            "a game without id": (schedule_json([{"gameStatus": 3}]), "'gameId'"),
            "a game without status": (schedule_json([{"gameId": "0022400001"}]), "'gameStatus'"),
        }
        for name, (payload, regex) in payloads.items():
            with self.subTest(name=name):
                self.assert_rejected(regex, payload)

    def test_rejects_games_without_a_valid_id(self):
        cases = [
            ("a null id", None), ("an empty id", ""), ("a short id", "22400001"), ("a long id", "00224000011"),
            ("a numeric id", 22400001), ("an id with letters", "002240000a"), ("another format", "E2024_5"),
        ]
        for name, bad_game_id in cases:
            with self.subTest(name=name):
                self.assert_rejected("Invalid NBA match id", schedule_json([game("0022400001"), game(bad_game_id)]))

    def test_rejects_events_without_a_valid_season(self):
        for name, season in [("no season", None), ("a text season", "abc")]:
            with self.subTest(name=name):
                self.assert_rejected("KeyError|ValueError", schedule_json([game("0022400001")]), season=season)

    def test_the_error_carries_the_event(self):
        event = self.build_event("{")

        with self.assertRaises(EventParseError) as context:
            self.parser.parse_event(event)

        self.assertIs(event, context.exception.event)
