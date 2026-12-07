import json
import unittest

from common.config import SEASON_TEAMS_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from ingestion.parser.nba.nba_season_teams_parser import NbaSeasonTeamsParser
from model.id.team_id import TeamId
from model.team_season import TeamSeason
from silver.parser.nba.nba_silver_event_parser_dispatcher import NbaSilverEventParserDispatcher
from silver.parser.nba.nba_team_seasons_parser import NbaTeamSeasonsParser

HEADERS = ["LeagueID", "SeasonID", "TeamID", "TeamCity", "TeamName"]


def row(team_id, city="Oklahoma City", name="Thunder"):
    return ["00", "22024", team_id, city, name]


def standings_json(*rows, season="2024-25", result_sets=None, headers=HEADERS):
    standings = {"name": "Standings", "headers": headers, "rowSet": list(rows)}
    return json.dumps({"resource": "leaguestandingsv3",
                       "parameters": {"LeagueID": "00", "SeasonYear": season, "SeasonType": "Regular Season"},
                       "resultSets": [standings] if result_sets is None else result_sets})


def team_season(team_id, name, city):
    return TeamSeason(team_id=TeamId("nba", str(team_id)), season_end_year=2025, name=name, city=city)


class TestNbaTeamSeasonsParser(unittest.TestCase):

    def setUp(self):
        self.parser = NbaTeamSeasonsParser()

    def build_event(self, payload, league="nba", season=2025):
        event_params = {} if season is None else {"season": season}
        metadata = EventMetadata(
            source_league=league, event_type=SEASON_TEAMS_EVENT_NAME, data_format="json", event_params=event_params)
        return Event(payload, metadata, event_date=1700000000.5)

    def parse(self, payload, season=2025):
        return self.parser.parse_event(self.build_event(payload, season=season))

    def assert_rejected(self, regex, payload, season=2025):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(payload, season=season)

    def test_handles_season_teams_events(self):
        self.assertEqual(SEASON_TEAMS_EVENT_NAME, self.parser.event_type)

    def test_the_dispatcher_uses_it_for_season_teams_events(self):
        payload = standings_json(row(1610612760))

        self.assertEqual(self.parse(payload), NbaSilverEventParserDispatcher().parse_event(self.build_event(payload)))

    def test_returns_every_team_of_the_season_in_order(self):
        team_seasons = self.parse(standings_json(
            row(1610612760, "Oklahoma City", "Thunder"), row(1610612747, "Los Angeles", "Lakers")))

        self.assertEqual([team_season(1610612760, "Oklahoma City Thunder", "Oklahoma City"),
                          team_season(1610612747, "Los Angeles Lakers", "Los Angeles")], team_seasons)

    def test_the_season_is_the_one_of_the_event(self):
        self.assertEqual(2025, self.parse(standings_json(row(1610612760)))[0].season_end_year)

    def test_the_name_is_the_city_and_the_nickname_as_in_the_team_information(self):
        team = self.parse(standings_json(row(1610612746, "LA", "Clippers")))[0]

        self.assertEqual("LA Clippers", team.name)
        self.assertEqual("LA", team.city)

    def test_has_the_same_teams_as_the_ingestion_parser(self):
        payload = standings_json(row(1610612760), row(1610612747), row(1610612738))

        team_ids = NbaSeasonTeamsParser().parse_event(self.build_event(payload))

        self.assertEqual(team_ids, [team.team_id for team in self.parse(payload)])

    def test_a_season_without_teams_has_none(self):
        self.assertEqual([], self.parse(standings_json()))

    def test_rejects_standings_of_another_season(self):
        self.assert_rejected("2024-25.*2025-26", standings_json(row(1610612760)), season=2026)

    def test_rejects_a_team_without_a_valid_id(self):
        for team_id in (None, "1610612760", 0, -1, True):
            with self.subTest(team_id=team_id):
                self.assert_rejected("team #0", standings_json(row(team_id)))

    def test_rejects_standings_without_the_needed_columns(self):
        for header in ("TeamID", "TeamCity", "TeamName"):
            headers = [name for name in HEADERS if name != header]
            with self.subTest(header=header):
                self.assert_rejected(header, standings_json(*[[value for value, name in zip(row(1), HEADERS) if name != header]],
                                                            headers=headers))

    def test_rejects_a_payload_without_standings(self):
        self.assert_rejected("Standings", standings_json(result_sets=[]))

    def test_rejects_an_event_without_season(self):
        with self.assertRaises(EventParseError):
            self.parse(standings_json(row(1610612760)), season=None)


if __name__ == "__main__":
    unittest.main()
