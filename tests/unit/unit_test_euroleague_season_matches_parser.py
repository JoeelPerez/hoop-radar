import unittest

from common.config import SEASON_MATCHES_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from ingestion.parser.euroleague.euroleague_ingestion_event_parser_dispatcher import EuroleagueIngestionEventParserDispatcher
from ingestion.parser.euroleague.euroleague_season_matches_parser import EuroleagueSeasonMatchesParser
from model.id.match_id import MatchId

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

    def assert_rejected(self, regex, *games):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(*games)

    def test_handles_season_matches_events(self):
        self.assertEqual(SEASON_MATCHES_EVENT_NAME, self.parser.event_type)

    def test_parses_the_id_of_a_game(self):
        self.assertEqual([MatchId("euroleague", 2024, "97")], self.parse(game_xml()))

    def test_keeps_the_order_of_the_games(self):
        ids = self.parse(game_xml(SECOND_GAME), game_xml())

        self.assertEqual([MatchId("euroleague", 2024, "122"), MatchId("euroleague", 2024, "97")], ids)

    def test_returns_no_ids_for_a_season_without_games(self):
        self.assertEqual([], self.parse())

    def test_season_year_is_the_year_the_season_ends(self):
        self.assertEqual([MatchId("euroleague", 2025, "97")],
                         self.parse(game_xml(gamecode="E2024_97"), season=2025))

    def test_trims_whitespace_around_the_game_code(self):
        self.assertEqual([MatchId("euroleague", 2024, "97")], self.parse(game_xml(gamecode=" E2023_97\n")))

    def test_only_the_game_code_and_whether_it_was_played_are_needed(self):
        self.assertEqual([MatchId("euroleague", 2024, "97")],
                         self.parse("<game><gamecode>E2023_97</gamecode><played>true</played></game>"))

    def test_only_the_games_already_played_are_returned(self):
        ids = self.parse(game_xml(FIRST_GAME, played="false"), game_xml(SECOND_GAME))

        self.assertEqual([MatchId("euroleague", 2024, "122")], ids)

    def test_a_game_not_played_needs_nothing_but_the_played_flag(self):
        self.assertEqual([], self.parse("<game><played>false</played></game>"))

    def test_rejects_a_game_without_the_played_flag_or_with_an_unexpected_one(self):
        for played in (None, "", "True", "yes", "1"):
            with self.subTest(played=played):
                self.assert_rejected("played", game_xml(played=played))

    def test_is_reachable_through_the_euroleague_dispatcher(self):
        event = self.build_event(results_xml(game_xml(), game_xml(SECOND_GAME)))

        ids = EuroleagueIngestionEventParserDispatcher().parse_event(event)

        self.assertEqual([MatchId("euroleague", 2024, "97"), MatchId("euroleague", 2024, "122")], ids)

    def test_rejects_an_unexpected_root_element(self):
        with self.assertRaisesRegex(EventParseError, "root element is 'games'"):
            self.parser.parse_event(self.build_event("<games></games>"))

    def test_rejects_games_with_a_missing_or_malformed_game_code(self):
        cases = [
            ("missing gamecode", game_xml(gamecode=None)),
            ("does not belong to the season", game_xml(gamecode="E2022_97")),
            ("does not belong to the season", game_xml(gamecode="E2024_97")),
            ("does not belong to the season", game_xml(gamecode="E20230_97")),
            ("invalid literal.*'U2023'", game_xml(gamecode="U2023_97")),
            ("not enough values to unpack", game_xml(gamecode="E2023")),
            ("too many values to unpack", game_xml(gamecode="E2023_97_1")),
        ]
        for regex, game in cases:
            with self.subTest(regex=regex, game=game):
                self.assert_rejected(regex, game)

    def test_names_the_game_that_failed(self):
        self.assert_rejected("game E2022_122: .*does not belong", game_xml(), game_xml(SECOND_GAME, gamecode="E2022_122"))

    def test_names_an_unknown_game_when_the_game_code_is_missing(self):
        self.assert_rejected("game <unknown>: ", game_xml(gamecode=None))

    def test_error_carries_the_event_and_the_reason(self):
        event = self.build_event(results_xml(game_xml(gamecode="E2022_97")))

        with self.assertRaises(EventParseError) as context:
            self.parser.parse_event(event)

        self.assertIs(event, context.exception.event)
        self.assertIn("E2022_97", context.exception.reason)


if __name__ == "__main__":
    unittest.main()
