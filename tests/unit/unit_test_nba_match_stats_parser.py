import json
import unittest

from common.config import MATCH_STATS_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from deserialization.parser.nba.nba_event_parser_dispatcher import NbaEventParserDispatcher
from deserialization.parser.nba.nba_match_stats_parser import NbaMatchStatsParser
from model.id.match_id import MatchId
from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.position import Position
from model.stats.match_stats import MatchStats
from model.stats.player_match_stats import PlayerMatchStats
from model.stats.stat_line import StatLine
from model.stats.team_match_stats import TeamMatchStats

GAME_ID = "0022500001"
HOME_TEAM_ID = 1610612760
AWAY_TEAM_ID = 1610612745
MATCH_ID = MatchId("nba", 2026, GAME_ID)
HOME_ID = TeamId("nba", str(HOME_TEAM_ID))
AWAY_ID = TeamId("nba", str(AWAY_TEAM_ID))

PLAYER_STATISTICS = dict(
    minutes="45:15", fieldGoalsMade=2, fieldGoalsAttempted=12, fieldGoalsPercentage=0.167, threePointersMade=0,
    threePointersAttempted=8, threePointersPercentage=0.0, freeThrowsMade=2, freeThrowsAttempted=2,
    freeThrowsPercentage=1.0, reboundsOffensive=2, reboundsDefensive=4, reboundsTotal=6, assists=5, steals=1,
    blocks=0, turnovers=1, foulsPersonal=4, points=6, plusMinusPoints=2.0)
TEAM_STATISTICS = dict(
    minutes="240:00", fieldGoalsMade=46, fieldGoalsAttempted=104, fieldGoalsPercentage=0.442, threePointersMade=13,
    threePointersAttempted=52, threePointersPercentage=0.25, freeThrowsMade=20, freeThrowsAttempted=25,
    freeThrowsPercentage=0.8, reboundsOffensive=11, reboundsDefensive=27, reboundsTotal=38, assists=29, steals=12,
    blocks=4, turnovers=11, foulsPersonal=27, points=125, plusMinusPoints=1.0)
NOT_PLAYED_STATISTICS = {**{key: 0 for key in PLAYER_STATISTICS}, "minutes": "", "fieldGoalsPercentage": 0.0,
                         "threePointersPercentage": 0.0, "freeThrowsPercentage": 0.0, "plusMinusPoints": 0.0}
PLAYER_KEYS = ("personId", "position", "comment", "jerseyNum", "statistics")
TEAM_KEYS = ("teamId", "players", "statistics")
EXPECTED_PLAYER_STAT_LINE = StatLine(
    points=6, field_goals_made=2, field_goals_attempted=12, field_goals_percentage=0.167, two_points_made=2,
    two_points_attempted=4, two_points_percentage=0.5, three_points_made=0, three_points_attempted=8,
    three_points_percentage=0.0, free_throws_made=2, free_throws_attempted=2, free_throws_percentage=1.0,
    offensive_rebounds=2, defensive_rebounds=4, rebounds=6, assists=5, steals=1, blocks=0, turnovers=1,
    personal_fouls=4)


def player(person_id=1629652, position="F", comment="", jersey_number="", **statistics):
    return {"personId": person_id, "firstName": "Luguentz", "familyName": "Dort", "nameI": "L. Dort",
            "playerSlug": "luguentz-dort", "position": position, "comment": comment, "jerseyNum": jersey_number,
            "statistics": {**PLAYER_STATISTICS, **statistics}}


def team(team_id, players, **statistics):
    return {"teamId": team_id, "teamCity": "City", "teamName": "Name", "teamTricode": "TRI", "teamSlug": "slug",
            "players": players, "statistics": {**TEAM_STATISTICS, **statistics},
            "starters": {"minutes": "209:28"}, "bench": {"minutes": "209:28"}}


def box_score(home_players=None, away_players=None, game_id=GAME_ID, **home_statistics):
    home_players = [player(1629652)] if home_players is None else home_players
    away_players = [player(1631095, position="G")] if away_players is None else away_players
    return {"meta": {"version": 1}, "boxScoreTraditional": {
        "gameId": game_id, "awayTeamId": AWAY_TEAM_ID, "homeTeamId": HOME_TEAM_ID,
        "homeTeam": team(HOME_TEAM_ID, home_players, **home_statistics),
        "awayTeam": team(AWAY_TEAM_ID, away_players)}}


def box_score_json(**kwargs):
    return json.dumps(box_score(**kwargs))


class TestNbaMatchStatsParser(unittest.TestCase):

    def setUp(self):
        self.parser = NbaMatchStatsParser()

    def build_event(self, payload, game_code=GAME_ID, league="nba"):
        event_params = {"season": 2026} if game_code is None else {"season": 2026, "game_code": game_code}
        metadata = EventMetadata(
            source_league=league, event_type=MATCH_STATS_EVENT_NAME, data_format="json", event_params=event_params)
        return Event(payload, metadata)

    def parse(self, payload=None, game_code=GAME_ID, league="nba", **kwargs):
        payload = box_score_json(**kwargs) if payload is None else payload
        return self.parser.parse_event(self.build_event(payload, game_code, league))

    def parse_player(self, **player_values):
        return self.parse(home_players=[player(**player_values)]).player_stats[0]

    def assert_rejected(self, regex, payload=None, game_code=GAME_ID, **kwargs):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(payload, game_code=game_code, **kwargs)

    def test_handles_match_statistics_events(self):
        self.assertEqual(MATCH_STATS_EVENT_NAME, self.parser.event_type)

    def test_the_dispatcher_uses_it_for_match_statistics_events(self):
        self.assertEqual(self.parse(), NbaEventParserDispatcher().parse_event(self.build_event(box_score_json())))

    def test_the_match_is_the_one_of_the_game_id(self):
        self.assertEqual(MATCH_ID, self.parse().match_id)

    def test_the_season_of_the_match_is_the_year_it_ends(self):
        match_stats = self.parse(box_score_json(game_id="0022400001"), game_code="0022400001")

        self.assertEqual(2025, match_stats.match_id.season_end_year)

    def test_the_league_of_the_ids_is_the_one_of_the_mapper_not_the_one_of_the_event(self):
        match_stats = self.parse(league="other")

        self.assertEqual("nba", match_stats.match_id.league)
        self.assertEqual("nba", match_stats.team_stats[0].team_id.league)
        self.assertEqual("nba", match_stats.player_stats[0].player_id.league)

    def test_gives_the_home_team_first_and_the_away_team_second(self):
        match_stats = self.parse()

        self.assertEqual([(HOME_ID, True), (AWAY_ID, False)],
                         [(stats.team_id, stats.is_home) for stats in match_stats.team_stats])
        self.assertTrue(all(stats.match_id == MATCH_ID for stats in match_stats.team_stats))

    def test_the_team_values_are_the_official_totals(self):
        home = self.parse().team_stats[0]

        self.assertEqual(TeamMatchStats(
            match_id=MATCH_ID, team_id=HOME_ID, is_home=True, seconds_played=14400, stat_line=StatLine(
                points=125, field_goals_made=46, field_goals_attempted=104, field_goals_percentage=0.442,
                two_points_made=33, two_points_attempted=52, two_points_percentage=0.635, three_points_made=13,
                three_points_attempted=52, three_points_percentage=0.25, free_throws_made=20,
                free_throws_attempted=25, free_throws_percentage=0.8, offensive_rebounds=11, defensive_rebounds=27,
                rebounds=38, assists=29, steals=12, blocks=4, turnovers=11, personal_fouls=27)), home)

    def test_the_values_the_nba_does_not_give_for_the_team_are_unknown(self):
        home = self.parse().team_stats[0]

        self.assertIsNone(home.coach_code)
        self.assertIsNone(home.coach_name)
        self.assertIsNone(home.unassigned_offensive_rebounds)
        self.assertIsNone(home.unassigned_defensive_rebounds)
        self.assertIsNone(home.unassigned_rebounds)
        self.assertIsNone(home.unassigned_turnovers)

    def test_the_team_seconds_include_the_overtimes(self):
        for minutes, seconds in (("240:00", 14400), ("265:00", 15900), ("290:00", 17400)):
            with self.subTest(minutes=minutes):
                self.assertEqual(seconds, self.parse(minutes=minutes).team_stats[0].seconds_played)

    def test_the_team_has_no_plus_minus_in_its_values(self):
        self.assertFalse(hasattr(self.parse().team_stats[0], "plus_minus"))

    def test_parses_every_value_of_a_player_who_started(self):
        self.assertEqual(PlayerMatchStats(
            match_id=MATCH_ID, player_id=PlayerId("nba", "1629652"), team_id=HOME_ID, played=True, started=True,
            stat_line=EXPECTED_PLAYER_STAT_LINE, seconds_played=2715, position=Position.FORWARD, plus_minus=2),
            self.parse_player())

    def test_a_player_who_played_without_starting_has_no_position(self):
        player_stats = self.parse_player(position="")

        self.assertTrue(player_stats.played)
        self.assertFalse(player_stats.started)
        self.assertIsNone(player_stats.position)

    def test_a_player_who_started_is_the_one_with_a_position(self):
        for letter, position in (("F", Position.FORWARD), ("G", Position.GUARD), ("C", Position.CENTER)):
            with self.subTest(letter=letter):
                player_stats = self.parse_player(position=letter)
                self.assertTrue(player_stats.started)
                self.assertEqual(position, player_stats.position)

    def test_rejects_a_position_it_does_not_know(self):
        for text in ("X", "F-C", "Forward"):
            with self.subTest(text=text):
                self.assert_rejected("KeyError", home_players=[player(position=text)])

    def test_the_jersey_number_is_unknown_when_it_is_empty_and_kept_as_text_otherwise(self):
        self.assertIsNone(self.parse_player(jersey_number="").jersey_number)
        self.assertEqual("00", self.parse_player(jersey_number="00").jersey_number)

    def test_the_players_come_with_their_team_home_first_and_in_the_order_of_the_source(self):
        match_stats = self.parse(home_players=[player(1), player(2, position="")],
                                 away_players=[player(3, position="G"), player(4, position="")])

        self.assertEqual([("1", HOME_ID), ("2", HOME_ID), ("3", AWAY_ID), ("4", AWAY_ID)],
                         [(stats.player_id.player_code, stats.team_id) for stats in match_stats.player_stats])

    def test_the_seconds_are_the_minutes_and_seconds_of_the_text(self):
        for minutes, seconds in (("45:15", 2715), ("5:07", 307), ("0:30", 30), ("05:00", 300), ("12:00", 720)):
            with self.subTest(minutes=minutes):
                self.assertEqual(seconds, self.parse_player(minutes=minutes).seconds_played)

    def test_rejects_minutes_that_are_not_minutes_and_seconds(self):
        for minutes in ("45", "a:15", "45:b", "1:2:3"):
            with self.subTest(minutes=minutes):
                self.assert_rejected("Error", home_players=[player(minutes=minutes)])

    def test_the_plus_minus_is_a_whole_number(self):
        for plus_minus, expected in ((2.0, 2), (-13.0, -13), (0.0, 0)):
            with self.subTest(plus_minus=plus_minus):
                self.assertEqual(expected, self.parse_player(plusMinusPoints=plus_minus).plus_minus)

    def test_rejects_a_plus_minus_with_decimals(self):
        self.assert_rejected("ValueError", home_players=[player(plusMinusPoints=2.5)])

    def test_the_two_points_are_the_field_goals_minus_the_three_points(self):
        stat_line = self.parse_player(fieldGoalsMade=7, fieldGoalsAttempted=15, threePointersMade=2,
                                      threePointersAttempted=6).stat_line

        self.assertEqual((5, 9), (stat_line.two_points_made, stat_line.two_points_attempted))

    def test_the_two_points_percentage_has_three_decimals(self):
        stat_line = self.parse_player(fieldGoalsMade=4, fieldGoalsAttempted=9, threePointersMade=2,
                                      threePointersAttempted=6).stat_line

        self.assertEqual(0.667, stat_line.two_points_percentage)

    def test_the_percentages_the_source_gives_are_kept(self):
        stat_line = self.parse_player(fieldGoalsPercentage=0.467, threePointersPercentage=0.333,
                                      freeThrowsPercentage=0.75).stat_line

        self.assertEqual((0.467, 0.333, 0.75), (stat_line.field_goals_percentage, stat_line.three_points_percentage,
                                                stat_line.free_throws_percentage))

    def test_a_percentage_without_attempts_is_unknown_not_zero(self):
        stat_line = self.parse_player(
            fieldGoalsMade=0, fieldGoalsAttempted=0, fieldGoalsPercentage=0.0, threePointersMade=0,
            threePointersAttempted=0, threePointersPercentage=0.0, freeThrowsMade=0, freeThrowsAttempted=0,
            freeThrowsPercentage=0.0).stat_line

        self.assertIsNone(stat_line.field_goals_percentage)
        self.assertIsNone(stat_line.two_points_percentage)
        self.assertIsNone(stat_line.three_points_percentage)
        self.assertIsNone(stat_line.free_throws_percentage)
        self.assertEqual((0, 0), (stat_line.two_points_made, stat_line.two_points_attempted))

    def test_a_percentage_of_zero_with_attempts_is_zero(self):
        stat_line = self.parse_player(threePointersMade=0, threePointersAttempted=3,
                                      threePointersPercentage=0.0).stat_line

        self.assertEqual(0.0, stat_line.three_points_percentage)

    def test_the_values_the_nba_does_not_give_are_unknown(self):
        stat_line = self.parse_player().stat_line

        self.assertIsNone(stat_line.valuation)
        self.assertIsNone(stat_line.blocks_against)
        self.assertIsNone(stat_line.fouls_received)

    def test_a_player_without_minutes_has_not_played_and_has_no_values(self):
        player_stats = self.parse(home_players=[player(position="", comment="DNP - Coach's Decision",
                                                       **NOT_PLAYED_STATISTICS)]).player_stats[0]

        self.assertEqual(PlayerMatchStats(
            match_id=MATCH_ID, player_id=PlayerId("nba", "1629652"), team_id=HOME_ID, played=False, started=False,
            stat_line=StatLine(), reason="DNP - Coach's Decision"), player_stats)

    def test_a_player_with_zero_minutes_has_not_played_even_if_the_source_gives_a_plus_minus(self):
        player_stats = self.parse_player(position="", minutes="0:00", plusMinusPoints=1.0)

        self.assertFalse(player_stats.played)
        self.assertIsNone(player_stats.seconds_played)
        self.assertIsNone(player_stats.plus_minus)
        self.assertEqual(StatLine(), player_stats.stat_line)

    def test_the_reason_is_unknown_when_the_source_gives_no_comment(self):
        self.assertIsNone(self.parse_player(position="", minutes="0:00", comment="").reason)

    def test_the_reason_is_the_comment_of_the_source_as_it_comes(self):
        for comment in ("DND - Injury/Illness", "NWT - Not With Team", "DND_LEAGUE_SUSPENSION"):
            with self.subTest(comment=comment):
                self.assertEqual(comment, self.parse_player(position="", minutes="", comment=comment).reason)

    def test_a_player_who_played_has_no_reason(self):
        self.assertIsNone(self.parse_player(comment="").reason)

    def test_rejects_payloads_that_are_not_the_expected_json(self):
        payloads = {
            "not json": ("{", "JSONDecodeError"),
            "a list": ("[]", "TypeError"),
            "no box score": (json.dumps({"meta": {}}), "'boxScoreTraditional'"),
            "no home team": (json.dumps({"boxScoreTraditional": {"gameId": GAME_ID, "awayTeam": {}}}), "'homeTeam'"),
            "players that are not a list": (json.dumps({"boxScoreTraditional": {
                "gameId": GAME_ID, "homeTeam": team(HOME_TEAM_ID, 1), "awayTeam": team(AWAY_TEAM_ID, [])}}),
                "TypeError"),
        }
        for name, (payload, regex) in payloads.items():
            with self.subTest(name=name):
                self.assert_rejected(regex, payload)

    def test_rejects_a_box_score_without_the_game_id_or_the_teams(self):
        for key in ("gameId", "homeTeam", "awayTeam"):
            payload = box_score()
            del payload["boxScoreTraditional"][key]
            with self.subTest(key=key):
                self.assert_rejected(rf"KeyError\('{key}'\)", json.dumps(payload))

    def test_rejects_a_team_without_any_required_value(self):
        for side in ("homeTeam", "awayTeam"):
            for key in TEAM_KEYS:
                payload = box_score()
                del payload["boxScoreTraditional"][side][key]
                with self.subTest(side=side, key=key):
                    self.assert_rejected(rf"KeyError\('{key}'\)", json.dumps(payload))

    def test_rejects_a_team_without_any_required_statistic(self):
        for key in PLAYER_STATISTICS:
            if key == "plusMinusPoints":
                continue
            payload = box_score()
            del payload["boxScoreTraditional"]["awayTeam"]["statistics"][key]
            with self.subTest(key=key):
                self.assert_rejected(rf"KeyError\('{key}'\)", json.dumps(payload))

    def test_rejects_a_player_without_any_required_value(self):
        for key in PLAYER_KEYS:
            payload = box_score()
            del payload["boxScoreTraditional"]["awayTeam"]["players"][0][key]
            with self.subTest(key=key):
                self.assert_rejected(rf"KeyError\('{key}'\)", json.dumps(payload))

    def test_rejects_a_player_who_played_without_any_required_statistic(self):
        for key in PLAYER_STATISTICS:
            payload = box_score()
            del payload["boxScoreTraditional"]["awayTeam"]["players"][0]["statistics"][key]
            with self.subTest(key=key):
                self.assert_rejected(rf"KeyError\('{key}'\)", json.dumps(payload))

    def test_rejects_the_statistics_of_another_match(self):
        self.assert_rejected("belongs to the match '0022500001', not to '0022500002'", game_code="0022500002")

    def test_rejects_a_game_id_that_is_not_a_match_id(self):
        self.assert_rejected("Invalid NBA match id", game_id="22500001", game_code="22500001")

    def test_rejects_an_event_without_the_game_code(self):
        with self.assertRaisesRegex(EventParseError, "'game_code'"):
            self.parse(game_code=None)

    def test_the_error_carries_the_event(self):
        event = self.build_event("{")

        with self.assertRaises(EventParseError) as context:
            self.parser.parse_event(event)

        self.assertIs(event, context.exception.event)


if __name__ == "__main__":
    unittest.main()
