import unittest
from datetime import date, time

from common.config import SEASON_MATCHES_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from ingestion.parser.euroleague.euroleague_season_matches_parser import EuroleagueSeasonMatchesParser
from model.id.match_id import MatchId
from model.id.team_id import TeamId
from model.match import Match
from model.phase import Phase
from silver.parser.euroleague.euroleague_matches_parser import EuroleagueMatchesParser
from silver.parser.euroleague.euroleague_silver_event_parser_dispatcher import EuroleagueSilverEventParserDispatcher
from tests.unit.unit_test_euroleague_season_matches_parser import FIRST_GAME, SECOND_GAME, game_xml, results_xml

FIRST_MATCH = Match(
    match_id=MatchId("euroleague", 2024, "97"), phase=Phase.REGULAR_SEASON, match_date=date(2023, 12, 1),
    home_team_id=TeamId("euroleague", "RED"), away_team_id=TeamId("euroleague", "IST"), home_score=97, away_score=83,
    round_label="Regular Season", matchday=11, local_tipoff_time=time(20, 0))


class TestEuroleagueMatchesParser(unittest.TestCase):

    def setUp(self):
        self.parser = EuroleagueMatchesParser()

    def build_event(self, payload, season=2024):
        metadata = EventMetadata(
            source_league="euroleague", event_type=SEASON_MATCHES_EVENT_NAME, data_format="xml",
            event_params={"season": season})
        return Event(payload, metadata, event_date=1700000000.5)

    def parse(self, *games, season=2024):
        return self.parser.parse_event(self.build_event(results_xml(*games), season))

    def assert_rejected(self, regex, *games):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(*games)

    def test_handles_season_matches_events(self):
        self.assertEqual(SEASON_MATCHES_EVENT_NAME, self.parser.event_type)

    def test_the_dispatcher_uses_it_for_season_matches_events(self):
        event = self.build_event(results_xml(game_xml()))

        self.assertEqual(self.parse(game_xml()), EuroleagueSilverEventParserDispatcher().parse_event(event))

    def test_parses_every_value_of_the_match(self):
        self.assertEqual([FIRST_MATCH], self.parse(game_xml()))

    def test_returns_every_match_in_order(self):
        matches = self.parse(game_xml(FIRST_GAME), game_xml(SECOND_GAME))

        self.assertEqual([MatchId("euroleague", 2024, "97"), MatchId("euroleague", 2024, "122")],
                         [item.match_id for item in matches])

    def test_the_phase_is_given_by_the_round(self):
        for round_code, phase in (("RS", Phase.REGULAR_SEASON), ("PO", Phase.PLAYOFFS), ("PI", Phase.PLAY_IN),
                                  ("FF", Phase.FINAL_FOUR)):
            with self.subTest(round_code=round_code):
                self.assertIs(phase, self.parse(game_xml(round=round_code))[0].phase)

    def test_rejects_an_unknown_round(self):
        self.assert_rejected("'XX'", game_xml(round="XX"))

    def test_understands_the_english_abbreviation_of_every_month(self):
        months = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
        for number, month in enumerate(months, start=1):
            with self.subTest(month=month):
                self.assertEqual(date(2024, number, 9), self.parse(game_xml(date=f"{month} 09, 2024"))[0].match_date)

    def test_rejects_an_unknown_month(self):
        self.assert_rejected("Ene", game_xml(date="Ene 09, 2024"))

    def test_the_label_of_the_round_is_the_group_without_surrounding_spaces(self):
        self.assertEqual("PLAYOFF A", self.parse(game_xml(round="PO", group="PLAYOFF A "))[0].round_label)

    def test_a_game_without_group_or_time_has_them_unknown(self):
        item = self.parse(game_xml(group=None, time=None))[0]

        self.assertIsNone(item.round_label)
        self.assertIsNone(item.local_tipoff_time)

    def test_the_values_euroleague_does_not_give_are_unknown(self):
        item = self.parse(game_xml())[0]

        self.assertIsNone(item.overtimes)
        self.assertIsNone(item.utc_tipoff_instant)
        self.assertIsNone(item.is_neutral_venue)
        self.assertIsNone(item.arena_name)
        self.assertIsNone(item.arena_city)

    def test_only_played_games_are_returned(self):
        matches = self.parse(game_xml(FIRST_GAME, played="false", homescore="0", awayscore="0"), game_xml(SECOND_GAME))

        self.assertEqual([MatchId("euroleague", 2024, "122")], [item.match_id for item in matches])

    def test_has_the_same_matches_as_the_ingestion_parser(self):
        payload = results_xml(game_xml(FIRST_GAME), game_xml(FIRST_GAME, played="false"), game_xml(SECOND_GAME))

        match_ids = EuroleagueSeasonMatchesParser().parse_event(self.build_event(payload))

        self.assertEqual(match_ids, [item.match_id for item in self.parser.parse_event(self.build_event(payload))])

    def test_a_calendar_without_games_has_no_matches(self):
        self.assertEqual([], self.parse())

    def test_rejects_a_game_of_another_season(self):
        self.assert_rejected("E2022_97", game_xml(gamecode="E2022_97"))

    def test_rejects_a_played_game_without_a_needed_value(self):
        for tag in ("round", "gameday", "date", "gamecode", "homecode", "awaycode", "homescore", "awayscore"):
            with self.subTest(tag=tag):
                self.assert_rejected(tag, game_xml(**{tag: None}))

    def test_rejects_scores_that_are_not_numbers(self):
        self.assert_rejected("abc", game_xml(homescore="abc"))

    def test_rejects_a_calendar_with_another_root(self):
        with self.assertRaisesRegex(EventParseError, "root"):
            self.parser.parse_event(self.build_event("<other></other>"))


if __name__ == "__main__":
    unittest.main()
