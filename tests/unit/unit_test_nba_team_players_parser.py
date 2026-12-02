import json
import unittest

from common.config import TEAM_PLAYERS_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from ingestion.parser.nba.nba_ingestion_event_parser_dispatcher import NbaIngestionEventParserDispatcher
from ingestion.parser.nba.nba_team_players_parser import NbaTeamPlayersParser
from model.id.player_id import PlayerId

TEAM_ID = 1610612742
HEADERS = ["SEASON_YEAR", "PLAYER_ID", "PLAYER_NAME", "TEAM_ID", "GAME_ID", "GAME_DATE", "MIN"]
REGULAR_GAME = "0022400001"


def game_log(player_id, game_id=REGULAR_GAME, team_id=TEAM_ID):
    return ["2024-25", player_id, f"Player {player_id}", team_id, game_id, "2024-10-22T00:00:00", 30.5]


def game_logs_json(*rows, result_sets=None, headers=HEADERS, **overrides):
    game_logs = {"name": "PlayerGameLogs", "headers": headers, "rowSet": list(rows)}
    payload = {"resource": "playergamelogs", "resultSets": [game_logs] if result_sets is None else result_sets,
               **overrides}
    return json.dumps(payload)


class TestNbaTeamPlayersParser(unittest.TestCase):

    def setUp(self):
        self.parser = NbaTeamPlayersParser()

    def build_event(self, payload, league="nba", **params):
        event_params = {"season": 2025, "team_id": str(TEAM_ID), **params}
        event_params = {key: value for key, value in event_params.items() if value is not None}
        metadata = EventMetadata(
            source_league=league, event_type=TEAM_PLAYERS_EVENT_NAME, data_format="json", event_params=event_params)
        return Event(payload, metadata, event_date=1700000000.5)

    def parse(self, payload, league="nba", **params):
        return self.parser.parse_event(self.build_event(payload, league, **params))

    def assert_rejected(self, regex, payload, **params):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(payload, **params)

    def test_handles_team_players_events(self):
        self.assertEqual(TEAM_PLAYERS_EVENT_NAME, self.parser.event_type)

    def test_parses_the_id_of_every_player_in_order_of_appearance(self):
        ids = self.parse(game_logs_json(game_log(2544), game_log(1629029), game_log(203999)))

        self.assertEqual([PlayerId("nba", "2544"), PlayerId("nba", "1629029"), PlayerId("nba", "203999")], ids)

    def test_a_player_appears_once_however_many_games_he_played(self):
        ids = self.parse(game_logs_json(
            game_log(2544, "0022400001"), game_log(1629029, "0022400001"),
            game_log(2544, "0022400002"), game_log(1629029, "0022400002"), game_log(2544, "0022400003")))

        self.assertEqual([PlayerId("nba", "2544"), PlayerId("nba", "1629029")], ids)

    def test_players_of_regular_season_playoffs_play_in_and_the_cup_final_are_returned(self):
        ids = self.parse(game_logs_json(
            game_log(1, "0022400001"), game_log(2, "0042400407"), game_log(3, "0052400101"), game_log(4, "0062400001")))

        self.assertEqual([PlayerId("nba", code) for code in ("1", "2", "3", "4")], ids)

    def test_ignores_the_games_of_the_preseason_and_the_all_star_weekend(self):
        ids = self.parse(game_logs_json(
            game_log(1, "0012400001"), game_log(2, "0022400001"), game_log(3, "0032400003"), game_log(4, "0012400002")))

        self.assertEqual([PlayerId("nba", "2")], ids)

    def test_ignores_the_games_of_unknown_types(self):
        ids = self.parse(game_logs_json(
            game_log(1, "0002400001"), game_log(2, "0072400001"), game_log(3, "0102400001"), game_log(4, "9992400001"),
            game_log(5, "0022400001")))

        self.assertEqual([PlayerId("nba", "5")], ids)

    def test_only_the_type_of_the_game_decides_if_it_is_official(self):
        ids = self.parse(game_logs_json(game_log(1, "0022499999"), game_log(2, "0012499999")))

        self.assertEqual([PlayerId("nba", "1")], ids)

    def test_a_player_who_also_played_the_preseason_is_returned_once(self):
        ids = self.parse(game_logs_json(game_log(1, "0012400001"), game_log(1, "0022400001"), game_log(2, "0012400001")))

        self.assertEqual([PlayerId("nba", "1")], ids)

    def test_returns_no_ids_when_every_game_is_unofficial(self):
        self.assertEqual([], self.parse(game_logs_json(game_log(1, "0012400001"), game_log(2, "0032400003"))))

    def test_returns_no_ids_for_a_team_without_games(self):
        self.assertEqual([], self.parse(game_logs_json()))

    def test_finds_the_columns_by_their_header(self):
        payload = game_logs_json([REGULAR_GAME, 2544, TEAM_ID], [REGULAR_GAME, 1629029, TEAM_ID],
                                 headers=["GAME_ID", "PLAYER_ID", "TEAM_ID"])

        self.assertEqual([PlayerId("nba", "2544"), PlayerId("nba", "1629029")], self.parse(payload))

    def test_finds_the_game_logs_by_name_among_other_result_sets(self):
        headers = ["PLAYER_ID", "TEAM_ID", "GAME_ID"]
        payload = game_logs_json(result_sets=[
            {"name": "Other", "headers": headers, "rowSet": [[1, TEAM_ID, REGULAR_GAME]]},
            {"name": "PlayerGameLogs", "headers": headers, "rowSet": [[2544, TEAM_ID, REGULAR_GAME]]}])

        self.assertEqual([PlayerId("nba", "2544")], self.parse(payload))

    def test_the_league_of_the_ids_is_the_one_of_the_mapper_not_the_one_of_the_event(self):
        self.assertEqual([PlayerId("nba", "2544")], self.parse(game_logs_json(game_log(2544)), league="other"))

    def test_is_reachable_through_the_nba_dispatcher(self):
        ids = NbaIngestionEventParserDispatcher().parse_event(self.build_event(game_logs_json(game_log(2544), game_log(1629029))))

        self.assertEqual([PlayerId("nba", "2544"), PlayerId("nba", "1629029")], ids)

    def test_the_games_must_be_of_the_season_of_the_event(self):
        for season_end_year, game_id in ((2025, "0022400001"), (2022, "0022100001"), (2010, "0020900001")):
            with self.subTest(season_end_year=season_end_year):
                payload = game_logs_json(game_log(2544, game_id))
                self.assertEqual([PlayerId("nba", "2544")], self.parse(payload, season=season_end_year))

    def test_rejects_the_games_of_another_season_even_if_they_are_not_official(self):
        self.assert_rejected("row #1 is a game of another season: '0012300001'",
                             game_logs_json(game_log(1), game_log(2, "0012300001")))
        self.assert_rejected("row #1 is a game of another season: '0022300001'",
                             game_logs_json(game_log(1), game_log(2, "0022300001")))
        self.assert_rejected("row #0 is a game of another season: '0022400001'",
                             game_logs_json(game_log(1), game_log(2)), season=2026)

    def test_every_row_must_belong_to_the_team_of_the_event(self):
        self.assertEqual([PlayerId("nba", "2544")], self.parse(game_logs_json(game_log(2544, team_id=str(TEAM_ID)))))

    def test_rejects_rows_of_another_team(self):
        self.assert_rejected(f"row #1 belongs to the team 1610612747, not to '{TEAM_ID}'",
                             game_logs_json(game_log(1), game_log(2, team_id=1610612747)))

    def test_rejects_rows_without_a_team(self):
        self.assert_rejected("row #1 belongs to the team None", game_logs_json(game_log(1), game_log(2, team_id=None)))

    def test_rejects_the_rows_of_another_team_even_if_the_game_is_not_official(self):
        self.assert_rejected("row #1 belongs to the team 1610612747",
                             game_logs_json(game_log(1), game_log(2, "0012400001", team_id=1610612747)))

    def test_rejects_an_event_without_season_or_team(self):
        self.assert_rejected("'season'", game_logs_json(game_log(2544)), season=None)
        self.assert_rejected("'team_id'", game_logs_json(game_log(2544)), team_id=None)

    def test_rejects_payloads_that_are_not_the_expected_json(self):
        payloads = {
            "not json": ("<logs/>", "Expecting value"),
            "a list": ("[]", "TypeError"),
            "no result sets": ("{}", "'resultSets'"),
            "result sets not a list": ('{"resultSets": 1}', "TypeError"),
            "no game logs": (game_logs_json(result_sets=[{"name": "Other", "headers": [], "rowSet": []}]),
                             "no 'PlayerGameLogs' result set"),
            "a result set without name": (game_logs_json(result_sets=[{"headers": [], "rowSet": []}]), "'name'"),
            "no player id header": (game_logs_json(headers=["TEAM_ID", "GAME_ID"]), "'PLAYER_ID' is not in list"),
            "no team id header": (game_logs_json(headers=["PLAYER_ID", "GAME_ID"]), "'TEAM_ID' is not in list"),
            "no game id header": (game_logs_json(headers=["PLAYER_ID", "TEAM_ID"]), "'GAME_ID' is not in list"),
            "no headers": (game_logs_json(result_sets=[{"name": "PlayerGameLogs", "rowSet": []}]), "'headers'"),
            "no rows": (game_logs_json(result_sets=[{"name": "PlayerGameLogs", "headers": HEADERS}]), "'rowSet'"),
            "rows not a list": (game_logs_json(result_sets=[
                {"name": "PlayerGameLogs", "headers": HEADERS, "rowSet": 1}]), "TypeError"),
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
                self.assert_rejected("Invalid NBA match id", game_logs_json(game_log(1), game_log(2, bad_game_id)))

    def test_rejects_players_without_a_valid_id(self):
        cases = [
            ("a null id", None, "row #1 has no valid player id: None"),
            ("a zero id", 0, "row #1 has no valid player id: 0"),
            ("a negative id", -5, "row #1 has no valid player id: -5"),
            ("a text id", "2544", "row #1 has no valid player id: '2544'"),
            ("a boolean id", True, "row #1 has no valid player id: True"),
            ("a decimal id", 1.5, "row #1 has no valid player id: 1.5"),
        ]
        for name, bad_id, regex in cases:
            with self.subTest(name=name):
                self.assert_rejected(regex, game_logs_json(game_log(2544), game_log(bad_id)))

    def test_rejects_rows_that_are_too_short_or_not_a_list(self):
        cases = [
            ("a short row", ["2024-25"], "IndexError"),
            ("an empty row", [], "IndexError"),
            ("a row that is not a list", 5, "TypeError"),
        ]
        for name, bad_row, regex in cases:
            with self.subTest(name=name):
                self.assert_rejected(regex, game_logs_json(game_log(2544), bad_row))

    def test_error_carries_the_event_and_the_reason(self):
        event = self.build_event(game_logs_json(game_log(2544), game_log(None), game_log(1629029)))

        with self.assertRaises(EventParseError) as context:
            self.parser.parse_event(event)

        self.assertIs(event, context.exception.event)
        self.assertIn("row #1", context.exception.reason)


if __name__ == "__main__":
    unittest.main()
