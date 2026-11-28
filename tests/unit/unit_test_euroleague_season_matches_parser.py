import unittest
from datetime import datetime

from common.config import SEASON_MATCHES_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from deserialization.parser.euroleague.euroleague_event_parser_dispatcher import EuroleagueEventParserDispatcher
from deserialization.parser.euroleague.euroleague_season_matches_paser import EuroleagueSeasonMatchesParser
from model.match import Match
from model.match_id import MatchId

FIRST_GAME = {
    "round": "RS", "gameday": "11", "date": "Dec 01, 2023", "time": "20:00",
    "gamenumber": "97", "gamecode": "E2023_97", "group": "Regular Season",
    "hometeam": "CRVENA ZVEZDA MERIDIANBET BELGRADE", "homecode": "RED", "homescore": "97",
    "awayteam": "ANADOLU EFES ISTANBUL", "awaycode": "IST", "awayscore": "83", "played": "true"}

SECOND_GAME = {
    "round": "RS", "gameday": "14", "date": "Dec 14, 2023", "time": "20:05",
    "gamenumber": "122", "gamecode": "E2023_122", "group": "Regular Season",
    "hometeam": "MACCABI PLAYTIKA TEL AVIV", "homecode": "TEL", "homescore": "95",
    "awayteam": "ANADOLU EFES ISTANBUL", "awaycode": "IST", "awayscore": "86", "played": "true"}


def game_xml(base=FIRST_GAME, **overrides):
    fields = {**base, **overrides}
    elements = "".join(f"<{tag}>{value}</{tag}>" for tag, value in fields.items() if value is not None)
    return f"<game>{elements}</game>"


def results_xml(*games):
    return '<?xml version="1.0" encoding="UTF-8"?><results>' + "".join(games) + "</results>"


class TestEuroleagueSeasonMatchesParser(unittest.TestCase):

    def setUp(self):
        self.parser = EuroleagueSeasonMatchesParser()

    def build_event(self, payload, season=2024):
        metadata = EventMetadata(
            source_league="euroleague",
            event_type=SEASON_MATCHES_EVENT_NAME,
            data_format="xml",
            event_params={"season": season})
        return Event(payload, metadata, event_date=1700000000.5)

    def parse(self, *games, season=2024):
        return self.parser.parse_event(self.build_event(results_xml(*games), season))

    def parse_single(self, **overrides):
        return self.parse(game_xml(**overrides))[0]

    def assert_rejected(self, regex, *games):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(*games)

    def test_handles_season_matches_events(self):
        self.assertEqual(SEASON_MATCHES_EVENT_NAME, self.parser.event_type)

    def test_parses_a_played_game(self):
        match = self.parse_single()

        self.assertEqual(
            Match(source_league="euroleague", id=MatchId("euroleague", 2024, 97), season_end_year=2024,
                  home_team_id="RED", away_team_id="IST", played=True, competition_phase="RS",
                  scheduled_at=datetime(2023, 12, 1, 20, 0), home_score=97, away_score=83),
            match)

    def test_keeps_the_order_of_the_games(self):
        matches = self.parse(game_xml(), game_xml(SECOND_GAME))

        self.assertEqual([MatchId("euroleague", 2024, 97), MatchId("euroleague", 2024, 122)], [match.id for match in matches])

    def test_returns_no_matches_for_a_season_without_games(self):
        self.assertEqual([], self.parse())

    def test_season_year_is_the_year_the_season_ends(self):
        matches = self.parse(game_xml(gamecode="E2024_97"), season=2025)

        self.assertEqual(2025, matches[0].season_end_year)

    def test_parses_an_unplayed_game_without_scores(self):
        match = self.parse_single(played="false", homescore=None, awayscore=None)

        self.assertFalse(match.played)
        self.assertIsNone(match.home_score)
        self.assertIsNone(match.away_score)

    def test_parses_an_unplayed_game_with_empty_score_elements(self):
        match = self.parse_single(played="false", homescore="", awayscore="")

        self.assertIsNone(match.home_score)
        self.assertIsNone(match.away_score)

    def test_parses_scheduled_dates_of_every_month_independently_of_the_locale(self):
        months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        for number, name in enumerate(months, start=1):
            with self.subTest(month=name):
                match = self.parse_single(date=f"{name} 09, 2024", time="18:30")

                self.assertEqual(datetime(2024, number, 9, 18, 30), match.scheduled_at)

    def test_scheduled_at_is_none_when_the_game_has_no_date_or_no_time(self):
        for overrides in ({"date": None, "time": None}, {"date": None}, {"time": None}):
            with self.subTest(overrides=overrides):
                self.assertIsNone(self.parse_single(**overrides).scheduled_at)

    def test_competition_phase_is_none_when_missing(self):
        self.assertIsNone(self.parse_single(round=None).competition_phase)

    def test_trims_whitespace_around_values(self):
        match = self.parse_single(homecode="  RED ", gamecode=" E2023_97\n")

        self.assertEqual("RED", match.home_team_id)
        self.assertEqual(MatchId("euroleague", 2024, 97), match.id)

    def test_is_reachable_through_the_euroleague_dispatcher(self):
        event = self.build_event(results_xml(game_xml(), game_xml(SECOND_GAME)))

        matches = EuroleagueEventParserDispatcher().parse_event(event)

        self.assertEqual([MatchId("euroleague", 2024, 97), MatchId("euroleague", 2024, 122)], [match.id for match in matches])

    def test_rejects_an_unexpected_root_element(self):
        with self.assertRaisesRegex(EventParseError, "root element is 'games'"):
            self.parser.parse_event(self.build_event("<games></games>"))

    def test_rejects_games_with_missing_or_malformed_data(self):
        cases = [
            ("missing gamecode", game_xml(gamecode=None)),
            ("missing homecode", game_xml(homecode=None)),
            ("missing awaycode", game_xml(awaycode=None)),
            ("missing played", game_xml(played=None)),
            ("does not belong to the season", game_xml(gamecode="E2022_97")),
            ("does not belong to the season", game_xml(gamecode="E2024_97")),
            ("does not belong to the season", game_xml(gamecode="E20230_97")),
            ("does not belong to the season", game_xml(gamecode="U2023_97")),
            ("does not belong to the season", game_xml(gamecode="E2023")),
            ("played 'yes' is not", game_xml(played="yes")),
            ("invalid literal.*'abc'", game_xml(homescore="abc")),
            ("Foo", game_xml(date="Foo 01, 2023")),
        ]
        for regex, game in cases:
            with self.subTest(regex=regex, game=game):
                self.assert_rejected(regex, game)

    def test_names_the_game_that_failed(self):
        self.assert_rejected("game E2023_122: .*played 'maybe'", game_xml(), game_xml(SECOND_GAME, played="maybe"))

    def test_error_carries_the_event_and_the_reason(self):
        event = self.build_event(results_xml(game_xml(played="maybe")))

        with self.assertRaises(EventParseError) as context:
            self.parser.parse_event(event)

        self.assertIs(event, context.exception.event)
        self.assertIn("maybe", context.exception.reason)


if __name__ == "__main__":
    unittest.main()
