import unittest

from common.config import SEASON_TEAMS_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from ingestion.parser.euroleague.euroleague_season_teams_parser import EuroleagueSeasonTeamsParser
from model.id.team_id import TeamId
from model.team_season import TeamSeason
from silver.parser.euroleague.euroleague_silver_event_parser_dispatcher import EuroleagueSilverEventParserDispatcher
from silver.parser.euroleague.euroleague_team_seasons_parser import EuroleagueTeamSeasonsParser
from tests.unit.unit_test_euroleague_season_teams_parser import team, teams_json


def team_season(code, name, city):
    return TeamSeason(team_id=TeamId("euroleague", code), season_end_year=2024, name=name, city=city)


class TestEuroleagueTeamSeasonsParser(unittest.TestCase):

    def setUp(self):
        self.parser = EuroleagueTeamSeasonsParser()

    def build_event(self, payload, league="euroleague"):
        metadata = EventMetadata(
            source_league=league, event_type=SEASON_TEAMS_EVENT_NAME, data_format="json", event_params={"season": 2024})
        return Event(payload, metadata, event_date=1700000000.5)

    def parse(self, payload):
        return self.parser.parse_event(self.build_event(payload))

    def assert_rejected(self, regex, payload):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(payload)

    def test_handles_season_teams_events(self):
        self.assertEqual(SEASON_TEAMS_EVENT_NAME, self.parser.event_type)

    def test_the_dispatcher_uses_it_for_season_teams_events(self):
        payload = teams_json(team("MAD"))

        self.assertEqual(self.parse(payload),
                         EuroleagueSilverEventParserDispatcher().parse_event(self.build_event(payload)))

    def test_returns_every_team_of_the_season_in_order(self):
        team_seasons = self.parse(teams_json(
            team("MAD", name="Real Madrid", city="Madrid"), team("TEL", name="Hapoel IBI Tel Aviv", city="Tel Aviv")))

        self.assertEqual([team_season("MAD", "Real Madrid", "Madrid"),
                          team_season("TEL", "Hapoel IBI Tel Aviv", "Tel Aviv")], team_seasons)

    def test_the_season_is_the_one_of_the_event(self):
        self.assertEqual(2024, self.parse(teams_json(team("MAD")))[0].season_end_year)

    def test_the_city_is_capitalized(self):
        cities = [item.city for item in self.parse(teams_json(
            team("IST", city="ISTANBUL"), team("VIT", city="VITORIA-GASTEIZ"), team("DUB", city="Dubai")))]

        self.assertEqual(["Istanbul", "Vitoria-Gasteiz", "Dubai"], cities)

    def test_has_the_same_teams_as_the_ingestion_parser(self):
        payload = teams_json(team("RED"), team("BER"), team("MAD"))

        team_ids = EuroleagueSeasonTeamsParser().parse_event(self.build_event(payload))

        self.assertEqual(team_ids, [item.team_id for item in self.parse(payload)])

    def test_a_season_without_teams_has_none(self):
        self.assertEqual([], self.parse(teams_json()))

    def test_rejects_a_payload_that_announces_other_number_of_teams(self):
        self.assert_rejected("3.*2", teams_json(team("RED"), team("MAD"), total=3))

    def test_rejects_a_team_without_a_valid_code(self):
        for code in (None, "", "  ", 7):
            with self.subTest(code=code):
                self.assert_rejected("team #0", teams_json(team(code)))

    def test_rejects_a_team_without_name_or_city(self):
        for key in ("name", "city"):
            payload_team = team("MAD")
            del payload_team[key]
            with self.subTest(key=key):
                self.assert_rejected(key, teams_json(payload_team))


if __name__ == "__main__":
    unittest.main()
