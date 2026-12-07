import json
import unittest
from datetime import date, datetime, timezone

from common.config import SEASON_MATCHES_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from ingestion.parser.nba.nba_season_matches_parser import NbaSeasonMatchesParser
from model.id.match_id import MatchId
from model.id.team_id import TeamId
from model.match import Match
from model.phase import Phase
from silver.parser.nba.nba_matches_parser import NbaMatchesParser
from silver.parser.nba.nba_silver_event_parser_dispatcher import NbaSilverEventParserDispatcher


def game(game_id="0022400001", status=3, **overrides):
    return {"gameId": game_id, "gameStatus": status, "gameDateEst": "2024-10-22T00:00:00Z",
            "gameDateTimeUTC": "2024-10-23T23:30:00Z", "gameLabel": "", "isNeutral": False,
            "arenaName": "TD Garden", "arenaCity": "Boston",
            "homeTeam": {"teamId": 1610612738, "teamName": "Celtics", "score": 107},
            "awayTeam": {"teamId": 1610612752, "teamName": "Knicks", "score": 109}, **overrides}


def schedule_json(*dates, **overrides):
    payload = {"meta": {"version": 1},
               "leagueSchedule": {"seasonYear": "2024-25", "leagueId": "00",
                                  "gameDates": [{"gameDate": "10/22/2024 00:00:00", "games": games} for games in dates]},
               **overrides}
    return json.dumps(payload)


def match(game_id="0022400001", **overrides):
    values = dict(match_id=MatchId("nba", 2025, game_id), phase=Phase.REGULAR_SEASON, match_date=date(2024, 10, 22),
                  home_team_id=TeamId("nba", "1610612738"), away_team_id=TeamId("nba", "1610612752"),
                  home_score=107, away_score=109, is_neutral_venue=False, arena_name="TD Garden",
                  arena_city="Boston", utc_tipoff_instant=datetime(2024, 10, 23, 23, 30, tzinfo=timezone.utc))
    return Match(**{**values, **overrides})


class TestNbaMatchesParser(unittest.TestCase):

    def setUp(self):
        self.parser = NbaMatchesParser()

    def build_event(self, payload, league="nba", season=2025):
        event_params = {} if season is None else {"season": season}
        metadata = EventMetadata(
            source_league=league, event_type=SEASON_MATCHES_EVENT_NAME, data_format="json", event_params=event_params)
        return Event(payload, metadata, event_date=1700000000.5)

    def parse(self, payload, season=2025):
        return self.parser.parse_event(self.build_event(payload, season=season))

    def assert_rejected(self, regex, payload, season=2025):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(payload, season=season)

    def test_handles_season_matches_events(self):
        self.assertEqual(SEASON_MATCHES_EVENT_NAME, self.parser.event_type)

    def test_the_dispatcher_uses_it_for_season_matches_events(self):
        payload = schedule_json([game()])

        self.assertEqual(self.parse(payload), NbaSilverEventParserDispatcher().parse_event(self.build_event(payload)))

    def test_returns_every_match_in_order_of_the_schedule(self):
        matches = self.parse(schedule_json([game("0022400001"), game("0022400002")], [game("0022400003")]))

        self.assertEqual([match("0022400001"), match("0022400002"), match("0022400003")], matches)

    def test_the_phase_is_given_by_the_type_of_the_game(self):
        for game_id, phase in (("0022400001", Phase.REGULAR_SEASON), ("0042400407", Phase.PLAYOFFS),
                               ("0052400101", Phase.PLAY_IN), ("0062400001", Phase.CUP_FINAL)):
            with self.subTest(game_id=game_id):
                self.assertIs(phase, self.parse(schedule_json([game(game_id)]))[0].phase)

    def test_only_finished_games_are_returned(self):
        matches = self.parse(schedule_json([game("0022400001", status=1), game("0022400002", status=2),
                                            game("0022400003", status=3)]))

        self.assertEqual([MatchId("nba", 2025, "0022400003")], [item.match_id for item in matches])

    def test_only_official_games_are_returned(self):
        matches = self.parse(schedule_json([game("0012400001"), game("0022400001"), game("0032400003")]))

        self.assertEqual([MatchId("nba", 2025, "0022400001")], [item.match_id for item in matches])

    def test_the_match_date_is_the_date_of_the_east_coast_of_the_united_states(self):
        item = self.parse(schedule_json([game(gameDateEst="2024-10-22T00:00:00Z",
                                              gameDateTimeUTC="2024-10-23T01:00:00Z")]))[0]

        self.assertEqual(date(2024, 10, 22), item.match_date)
        self.assertEqual(datetime(2024, 10, 23, 1, 0, tzinfo=timezone.utc), item.utc_tipoff_instant)

    def test_the_teams_and_the_scores_are_the_home_and_the_away_ones(self):
        item = self.parse(schedule_json([game()]))[0]

        self.assertEqual(TeamId("nba", "1610612738"), item.home_team_id)
        self.assertEqual(TeamId("nba", "1610612752"), item.away_team_id)
        self.assertEqual(107, item.home_score)
        self.assertEqual(109, item.away_score)

    def test_the_label_of_the_game_is_the_round_label_and_an_empty_one_is_unknown(self):
        labels = [item.round_label for item in self.parse(schedule_json([
            game("0042400101", gameLabel="East First Round"), game("0022400002", gameLabel="")]))]

        self.assertEqual(["East First Round", None], labels)

    def test_keeps_the_arena_and_whether_the_venue_is_neutral(self):
        item = self.parse(schedule_json([game(arenaName="Etihad Arena", arenaCity="Abu Dhabi", isNeutral=True)]))[0]

        self.assertEqual("Etihad Arena", item.arena_name)
        self.assertEqual("Abu Dhabi", item.arena_city)
        self.assertTrue(item.is_neutral_venue)

    def test_the_values_the_nba_does_not_give_are_unknown(self):
        item = self.parse(schedule_json([game()]))[0]

        self.assertIsNone(item.overtimes)
        self.assertIsNone(item.matchday)
        self.assertIsNone(item.local_tipoff_time)

    def test_has_the_same_matches_as_the_ingestion_parser(self):
        payload = schedule_json([game("0012400001"), game("0022400001", status=1), game("0042400101"),
                                 game("0052400101")], [game("0062400001")])

        match_ids = NbaSeasonMatchesParser().parse_event(self.build_event(payload))

        self.assertEqual(match_ids, [item.match_id for item in self.parse(payload)])

    def test_a_schedule_without_games_has_no_matches(self):
        self.assertEqual([], self.parse(schedule_json()))

    def test_rejects_a_game_of_another_season(self):
        self.assert_rejected("0022400001.*2026", schedule_json([game("0022400001")]), season=2026)

    def test_rejects_a_game_with_an_invalid_id(self):
        self.assert_rejected("Invalid NBA match id", schedule_json([game("22400001")]))

    def test_rejects_a_finished_game_without_a_valid_team_or_score(self):
        for key, value in (("homeTeam", {"teamId": 1610612738}), ("awayTeam", {"score": 100}),
                           ("homeTeam", {"teamId": 0, "score": 10})):
            with self.subTest(key=key, value=value):
                with self.assertRaises(EventParseError):
                    self.parse(schedule_json([game(**{key: value})]))

    def test_rejects_a_finished_game_without_a_needed_value(self):
        for key in ("gameDateEst", "gameDateTimeUTC", "gameLabel", "isNeutral", "arenaName", "arenaCity"):
            payload_game = game()
            del payload_game[key]
            with self.subTest(key=key):
                self.assert_rejected(key, schedule_json([payload_game]))

    def test_the_games_that_are_not_finished_need_nothing_but_the_id_and_the_status(self):
        self.assertEqual([], self.parse(schedule_json([{"gameId": "0022400001", "gameStatus": 1}])))

    def test_rejects_an_event_without_season_or_a_payload_without_schedule(self):
        with self.assertRaises(EventParseError):
            self.parse(schedule_json([game()]), season=None)
        with self.assertRaises(EventParseError):
            self.parse("{}")


if __name__ == "__main__":
    unittest.main()
