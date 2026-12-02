import json
import unittest

from common.config import MATCH_STATS_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from silver.parser.euroleague.euroleague_silver_event_parser_dispatcher import EuroleagueSilverEventParserDispatcher
from silver.parser.euroleague.euroleague_match_stats_parser import EuroleagueMatchStatsParser
from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.position import Position
from model.stats.player_match_stats import PlayerMatchStats
from model.stats.stat_line import StatLine
from model.stats.team_match_stats import TeamMatchStats

MATCH_ID = MatchId("euroleague", 2026, "100")
HOME_ID = TeamId("euroleague", "OLY")
AWAY_ID = TeamId("euroleague", "ZAL")

PLAYER_STATS = dict(
    timePlayed=1599.0, valuation=26.0, points=30.0, fieldGoalsMade2=6.0, fieldGoalsAttempted2=9.0,
    fieldGoalsMade3=5.0, fieldGoalsAttempted3=9.0, freeThrowsMade=3.0, freeThrowsAttempted=5.0,
    fieldGoalsMadeTotal=11.0, fieldGoalsAttemptedTotal=18.0, accuracyMade=30.0, accuracyAttempted=50.0,
    totalRebounds=2.0, defensiveRebounds=2.0, offensiveRebounds=0.0, assistances=1.0, steals=0.0, turnovers=0.0,
    blocksFavour=0.0, blocksAgainst=0.0, foulsCommited=3.0, foulsReceived=5.0, plusMinus=22.0, dorsal=22,
    startFive=True, startFive2=False)
TOTAL_STATS = dict(
    timePlayed=2400.0, valuation=116.0, points=95.0, fieldGoalsMade2=26.0, fieldGoalsAttempted2=42.0,
    fieldGoalsMade3=7.0, fieldGoalsAttempted3=22.0, freeThrowsMade=22.0, freeThrowsAttempted=30.0,
    fieldGoalsMadeTotal=33.0, fieldGoalsAttemptedTotal=64.0, accuracyMade=95.0, accuracyAttempted=180.0,
    totalRebounds=41.0, defensiveRebounds=30.0, offensiveRebounds=11.0, assistances=18.0, steals=4.0,
    turnovers=10.0, blocksFavour=3.0, blocksAgainst=1.0, foulsCommited=20.0, foulsReceived=25.0, plusMinus=85.0)
UNASSIGNED_STATS = {**{key: 0.0 for key in TOTAL_STATS}, "valuation": 1.0, "totalRebounds": 2.0,
                    "defensiveRebounds": 2.0, "turnovers": 1.0}
NOT_PLAYED_STATS = {**{key: 0.0 for key in PLAYER_STATS if key != "dorsal"}, "startFive": False,
                    "startFive2": False}
READ_STAT_KEYS = ("timePlayed", "valuation", "points", "fieldGoalsMade2", "fieldGoalsAttempted2", "fieldGoalsMade3",
                  "fieldGoalsAttempted3", "freeThrowsMade", "freeThrowsAttempted", "fieldGoalsMadeTotal",
                  "fieldGoalsAttemptedTotal", "totalRebounds", "defensiveRebounds", "offensiveRebounds",
                  "assistances", "steals", "turnovers", "blocksFavour", "blocksAgainst", "foulsCommited",
                  "foulsReceived")
IGNORED_STAT_KEYS = ("accuracyMade", "accuracyAttempted", "startFive2", "dorsal")
EXPECTED_PLAYER_STAT_LINE = StatLine(
    points=30, field_goals_made=11, field_goals_attempted=18, field_goals_percentage=0.611, two_points_made=6,
    two_points_attempted=9, two_points_percentage=0.667, three_points_made=5, three_points_attempted=9,
    three_points_percentage=0.556, free_throws_made=3, free_throws_attempted=5, free_throws_percentage=0.6,
    offensive_rebounds=0, defensive_rebounds=2, rebounds=2, assists=1, steals=0, blocks=0, turnovers=0,
    personal_fouls=3, valuation=26, blocks_against=0, fouls_received=5)
EXPECTED_TEAM_STAT_LINE = StatLine(
    points=95, field_goals_made=33, field_goals_attempted=64, field_goals_percentage=0.516, two_points_made=26,
    two_points_attempted=42, two_points_percentage=0.619, three_points_made=7, three_points_attempted=22,
    three_points_percentage=0.318, free_throws_made=22, free_throws_attempted=30, free_throws_percentage=0.733,
    offensive_rebounds=11, defensive_rebounds=30, rebounds=41, assists=18, steals=4, blocks=3, turnovers=10,
    personal_fouls=20, valuation=116, blocks_against=1, fouls_received=25)


def player_entry(code="009849", club="OLY", position_name="Guard", dorsal="22", season_code="E2025", **stats):
    return {"player": {"person": {"code": code, "name": "DORSEY, TYLER", "isReferee": False},
                       "type": "J", "typeName": "Player", "dorsal": dorsal, "dorsalRaw": dorsal, "position": 1,
                       "positionName": position_name, "club": {"code": club, "name": "Club"},
                       "season": {"code": season_code, "year": 2025}},
            "stats": {**PLAYER_STATS, **stats}}


def side(players, club="OLY", coach=None, **total_stats):
    return {"coach": {"code": "001869", "name": "BARTZOKAS, GEORGIOS"} if coach is None else coach,
            "players": players, "team": dict(UNASSIGNED_STATS), "total": {**TOTAL_STATS, **total_stats}}


def match_payload(local_players=None, road_players=None, **local_total_stats):
    local_players = [player_entry()] if local_players is None else local_players
    road_players = [player_entry("005504", "ZAL", "Center", "15")] if road_players is None else road_players
    return {"local": side(local_players, **local_total_stats), "road": side(road_players)}


def match_json(**kwargs):
    return json.dumps(match_payload(**kwargs))


class TestEuroleagueMatchStatsParser(unittest.TestCase):

    def setUp(self):
        self.parser = EuroleagueMatchStatsParser()

    def build_event(self, payload, game_code=100, season=2026, league="euroleague"):
        event_params = {}
        if season is not None:
            event_params["season"] = season
        if game_code is not None:
            event_params["game_code"] = game_code
        metadata = EventMetadata(
            source_league=league, event_type=MATCH_STATS_EVENT_NAME, data_format="json", event_params=event_params)
        return Event(payload, metadata)

    def parse(self, payload=None, game_code=100, season=2026, league="euroleague", **kwargs):
        payload = match_json(**kwargs) if payload is None else payload
        return self.parser.parse_event(self.build_event(payload, game_code, season, league))

    def parse_player(self, **entry_values):
        return self.parse(local_players=[player_entry(**entry_values)]).player_stats[0]

    def assert_rejected(self, regex, payload=None, **kwargs):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(payload, **kwargs)

    def test_handles_match_statistics_events(self):
        self.assertEqual(MATCH_STATS_EVENT_NAME, self.parser.event_type)

    def test_the_dispatcher_uses_it_for_match_statistics_events(self):
        self.assertEqual(self.parse(), EuroleagueSilverEventParserDispatcher().parse_event(
            self.build_event(match_json())))

    def test_the_match_is_the_one_of_the_season_and_the_game_code_of_the_event(self):
        self.assertEqual(MATCH_ID, self.parse().match_id)

    def test_the_game_code_is_the_same_match_as_a_number_or_as_text(self):
        for game_code in (100, "100", " 100 "):
            with self.subTest(game_code=game_code):
                self.assertEqual(MATCH_ID, self.parse(game_code=game_code).match_id)

    def test_the_league_of_the_ids_is_the_one_of_the_mapper_not_the_one_of_the_event(self):
        match_stats = self.parse(league="other")

        self.assertEqual("euroleague", match_stats.match_id.league)
        self.assertEqual("euroleague", match_stats.team_stats[0].team_id.league)
        self.assertEqual("euroleague", match_stats.player_stats[0].player_id.league)

    def test_rejects_a_game_code_that_is_not_a_number(self):
        self.assert_rejected("ValueError", game_code="final")

    def test_rejects_an_event_without_the_season_or_the_game_code(self):
        for name, kwargs in (("season", dict(season=None)), ("game_code", dict(game_code=None))):
            with self.subTest(name=name):
                self.assert_rejected(rf"KeyError\('{name}'\)", **kwargs)

    def test_gives_the_local_team_first_as_home_and_the_road_team_second(self):
        match_stats = self.parse()

        self.assertEqual([(HOME_ID, True), (AWAY_ID, False)],
                         [(stats.team_id, stats.is_home) for stats in match_stats.team_stats])
        self.assertTrue(all(stats.match_id == MATCH_ID for stats in match_stats.team_stats))

    def test_the_team_values_are_the_official_totals_of_the_source(self):
        home = self.parse().team_stats[0]

        self.assertEqual(TeamMatchStats(
            match_id=MATCH_ID, team_id=HOME_ID, is_home=True, stat_line=EXPECTED_TEAM_STAT_LINE, seconds_played=2400,
            coach_code="001869", coach_name="Georgios Bartzokas", unassigned_offensive_rebounds=0,
            unassigned_defensive_rebounds=2, unassigned_rebounds=2, unassigned_turnovers=1), home)

    def test_the_team_seconds_are_the_official_ones_of_the_source_including_overtimes(self):
        for seconds in (2400.0, 2700.0, 3000.0, 3300.0):
            with self.subTest(seconds=seconds):
                self.assertEqual(int(seconds), self.parse(timePlayed=seconds).team_stats[0].seconds_played)

    def test_the_team_has_no_plus_minus_in_its_values(self):
        self.assertFalse(hasattr(self.parse().team_stats[0], "plus_minus"))

    def test_the_coach_of_each_team_is_the_one_of_its_side(self):
        payload = match_payload()
        payload["road"]["coach"] = {"code": "ACX", "name": "MASIULIS, TOMAS"}

        match_stats = self.parse(json.dumps(payload))

        self.assertEqual([("001869", "Georgios Bartzokas"), ("ACX", "Tomas Masiulis")],
                         [(stats.coach_code, stats.coach_name) for stats in match_stats.team_stats])

    def test_the_coach_name_has_the_given_name_first_and_is_capitalized_like_the_players(self):
        names = {"DE COLO, NANDO": "Nando De Colo", "MCKISSIC, SHAQUIELLE": "Shaquielle McKissic",
                 "ALSTON JR. , DERRICK": "Derrick Alston Jr.", "PARKER, TJ": "TJ Parker"}
        for name, expected in names.items():
            payload = match_payload()
            payload["local"]["coach"] = {"code": "001869", "name": name}
            with self.subTest(name=name):
                self.assertEqual(expected, self.parse(json.dumps(payload)).team_stats[0].coach_name)

    def test_rejects_a_coach_name_that_is_not_surname_comma_given_name(self):
        payload = match_payload()
        payload["local"]["coach"] = {"code": "001869", "name": "BARTZOKAS GEORGIOS"}

        self.assert_rejected("ValueError", json.dumps(payload))

    def test_an_empty_coach_is_an_unknown_value(self):
        payload = match_payload()
        payload["local"]["coach"] = {"code": "", "name": ""}

        home = self.parse(json.dumps(payload)).team_stats[0]

        self.assertIsNone(home.coach_code)
        self.assertIsNone(home.coach_name)

    def test_the_team_is_the_club_of_its_players(self):
        match_stats = self.parse(local_players=[player_entry(club="BAR"), player_entry("2", club="BAR")],
                                 road_players=[player_entry("3", club="MAD")])

        self.assertEqual([TeamId("euroleague", "BAR"), TeamId("euroleague", "MAD")],
                         [stats.team_id for stats in match_stats.team_stats])
        self.assertEqual([TeamId("euroleague", "BAR")] * 2 + [TeamId("euroleague", "MAD")],
                         [stats.team_id for stats in match_stats.player_stats])

    def test_rejects_a_side_whose_players_belong_to_different_clubs(self):
        self.assert_rejected("ValueError", local_players=[player_entry(club="BAR"), player_entry("2", club="MAD")])

    def test_rejects_a_side_without_players(self):
        self.assert_rejected("ValueError", local_players=[])

    def test_rejects_players_of_another_season(self):
        self.assert_rejected("ValueError", local_players=[player_entry(season_code="E2024")])

    def test_parses_every_value_of_a_player_who_started(self):
        self.assertEqual(PlayerMatchStats(
            match_id=MATCH_ID, player_id=PlayerId("euroleague", "009849"), team_id=HOME_ID, played=True,
            started=True, stat_line=EXPECTED_PLAYER_STAT_LINE, seconds_played=1599, position=Position.GUARD,
            jersey_number="22", plus_minus=22), self.parse_player())

    def test_a_player_who_did_not_start_is_the_one_without_the_start_five_flag(self):
        player_stats = self.parse_player(startFive=False)

        self.assertTrue(player_stats.played)
        self.assertFalse(player_stats.started)
        self.assertEqual(Position.GUARD, player_stats.position)

    def test_the_position_is_the_position_name_of_every_player(self):
        for name, position in (("Guard", Position.GUARD), ("Forward", Position.FORWARD), ("Center", Position.CENTER)):
            with self.subTest(name=name):
                self.assertEqual(position, self.parse_player(position_name=name).position)

    def test_rejects_a_position_it_does_not_know(self):
        for name in ("", "Wing", "Guard-Forward"):
            with self.subTest(name=name):
                self.assert_rejected("KeyError", local_players=[player_entry(position_name=name)])

    def test_the_jersey_number_is_the_text_of_the_player_and_keeps_its_zeros(self):
        entry = player_entry(dorsal="00")
        entry["stats"]["dorsal"] = 0

        self.assertEqual("00", self.parse(local_players=[entry]).player_stats[0].jersey_number)

    def test_an_empty_jersey_number_is_an_unknown_value(self):
        self.assertIsNone(self.parse_player(dorsal="").jersey_number)

    def test_the_players_come_with_their_team_local_first_and_in_the_order_of_the_source(self):
        match_stats = self.parse(local_players=[player_entry("1"), player_entry("2")],
                                 road_players=[player_entry("3", "ZAL"), player_entry("4", "ZAL")])

        self.assertEqual([("1", HOME_ID), ("2", HOME_ID), ("3", AWAY_ID), ("4", AWAY_ID)],
                         [(stats.player_id.player_code, stats.team_id) for stats in match_stats.player_stats])

    def test_the_seconds_and_the_plus_minus_are_whole_numbers(self):
        player_stats = self.parse_player(timePlayed=583.0, plusMinus=-3.0)

        self.assertEqual((583, -3), (player_stats.seconds_played, player_stats.plus_minus))
        self.assertIsInstance(player_stats.seconds_played, int)
        self.assertIsInstance(player_stats.plus_minus, int)

    def test_the_counts_are_integers(self):
        stat_line = self.parse_player().stat_line

        for name in ("points", "field_goals_made", "two_points_attempted", "rebounds", "assists", "valuation"):
            with self.subTest(name=name):
                self.assertIsInstance(getattr(stat_line, name), int)

    def test_rejects_a_count_with_decimals(self):
        for key in ("points", "valuation", "timePlayed", "plusMinus"):
            with self.subTest(key=key):
                self.assert_rejected("not a whole number", local_players=[player_entry(**{key: 2.5})])

    def test_the_percentages_are_calculated_with_three_decimals(self):
        stat_line = self.parse_player(fieldGoalsMadeTotal=7.0, fieldGoalsAttemptedTotal=9.0, fieldGoalsMade2=4.0,
                                      fieldGoalsAttempted2=6.0, fieldGoalsMade3=3.0, fieldGoalsAttempted3=3.0,
                                      freeThrowsMade=1.0, freeThrowsAttempted=3.0).stat_line

        self.assertEqual((0.778, 0.667, 1.0, 0.333), (
            stat_line.field_goals_percentage, stat_line.two_points_percentage, stat_line.three_points_percentage,
            stat_line.free_throws_percentage))

    def test_a_percentage_without_attempts_is_unknown_not_zero(self):
        stat_line = self.parse_player(fieldGoalsMadeTotal=0.0, fieldGoalsAttemptedTotal=0.0, fieldGoalsMade2=0.0,
                                      fieldGoalsAttempted2=0.0, fieldGoalsMade3=0.0, fieldGoalsAttempted3=0.0,
                                      freeThrowsMade=0.0, freeThrowsAttempted=0.0).stat_line

        self.assertIsNone(stat_line.field_goals_percentage)
        self.assertIsNone(stat_line.two_points_percentage)
        self.assertIsNone(stat_line.three_points_percentage)
        self.assertIsNone(stat_line.free_throws_percentage)

    def test_a_percentage_of_zero_with_attempts_is_zero(self):
        stat_line = self.parse_player(freeThrowsMade=0.0, freeThrowsAttempted=2.0).stat_line

        self.assertEqual(0.0, stat_line.free_throws_percentage)

    def test_the_values_the_source_discards_are_not_needed(self):
        entry = player_entry()
        payload = match_payload(local_players=[entry])
        for key in IGNORED_STAT_KEYS:
            del payload["local"]["players"][0]["stats"][key]
            payload["road"]["players"][0]["stats"].pop(key)
            payload["local"]["total"].pop(key, None)

        self.assertEqual(self.parse().player_stats[0].stat_line,
                         self.parse(json.dumps(payload)).player_stats[0].stat_line)

    def test_a_player_without_time_has_not_played_and_has_no_values(self):
        player_stats = self.parse_player(dorsal="5", **NOT_PLAYED_STATS)

        self.assertEqual(PlayerMatchStats(
            match_id=MATCH_ID, player_id=PlayerId("euroleague", "009849"), team_id=HOME_ID, played=False,
            started=False, stat_line=StatLine(), position=Position.GUARD, jersey_number="5"), player_stats)

    def test_a_player_who_did_not_play_has_no_reason(self):
        self.assertIsNone(self.parse_player(**NOT_PLAYED_STATS).reason)

    def test_rejects_payloads_that_are_not_the_expected_json(self):
        payloads = {
            "not json": ("{", "JSONDecodeError"),
            "a list": ("[]", "TypeError"),
            "no local team": (json.dumps({"road": side([player_entry()])}), "'local'"),
            "no road team": (json.dumps({"local": side([player_entry()])}), "'road'"),
            "players that are not a list": (json.dumps({"local": {**side([]), "players": 1},
                                                        "road": side([player_entry()])}), "TypeError"),
        }
        for name, (payload, regex) in payloads.items():
            with self.subTest(name=name):
                self.assert_rejected(regex, payload)

    def test_rejects_a_side_without_any_required_value(self):
        for side_name in ("local", "road"):
            for key in ("coach", "players", "team", "total"):
                payload = match_payload()
                del payload[side_name][key]
                with self.subTest(side=side_name, key=key):
                    self.assert_rejected(rf"KeyError\('{key}'\)", json.dumps(payload))

    def test_rejects_a_coach_without_any_required_value(self):
        for key in ("code", "name"):
            payload = match_payload()
            del payload["road"]["coach"][key]
            with self.subTest(key=key):
                self.assert_rejected(rf"KeyError\('{key}'\)", json.dumps(payload))

    def test_rejects_a_side_without_any_unassigned_value(self):
        for key in ("offensiveRebounds", "defensiveRebounds", "totalRebounds", "turnovers"):
            payload = match_payload()
            del payload["road"]["team"][key]
            with self.subTest(key=key):
                self.assert_rejected(rf"KeyError\('{key}'\)", json.dumps(payload))

    def test_rejects_a_side_without_any_total(self):
        for key in READ_STAT_KEYS:
            payload = match_payload()
            del payload["road"]["total"][key]
            with self.subTest(key=key):
                self.assert_rejected(rf"KeyError\('{key}'\)", json.dumps(payload))

    def test_rejects_a_player_without_any_required_value(self):
        for key in ("player", "stats"):
            payload = match_payload()
            del payload["road"]["players"][0][key]
            with self.subTest(key=key):
                self.assert_rejected(rf"KeyError\('{key}'\)", json.dumps(payload))

    def test_rejects_a_person_without_any_required_value(self):
        for key in ("person", "dorsal", "positionName", "club", "season"):
            payload = match_payload()
            del payload["road"]["players"][0]["player"][key]
            with self.subTest(key=key):
                self.assert_rejected(rf"KeyError\('{key}'\)", json.dumps(payload))

    def test_rejects_a_player_without_code(self):
        payload = match_payload()
        del payload["road"]["players"][0]["player"]["person"]["code"]

        self.assert_rejected(r"KeyError\('code'\)", json.dumps(payload))

    def test_rejects_a_player_without_any_required_statistic(self):
        for key in READ_STAT_KEYS + ("plusMinus", "startFive"):
            payload = match_payload()
            del payload["road"]["players"][0]["stats"][key]
            with self.subTest(key=key):
                self.assert_rejected(rf"KeyError\('{key}'\)", json.dumps(payload))

    def test_the_error_carries_the_event(self):
        event = self.build_event("{")

        with self.assertRaises(EventParseError) as context:
            self.parser.parse_event(event)

        self.assertIs(event, context.exception.event)


if __name__ == "__main__":
    unittest.main()
