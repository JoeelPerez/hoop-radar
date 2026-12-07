import unittest
from datetime import date

from common.config import TEAM_PLAYERS_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from ingestion.parser.euroleague.euroleague_team_players_parser import EuroleagueTeamPlayersParser
from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.membership_basis import MembershipBasis
from model.team_season_player import TeamSeasonPlayer
from silver.parser.euroleague.euroleague_silver_event_parser_dispatcher import EuroleagueSilverEventParserDispatcher
from silver.parser.euroleague.euroleague_team_season_players_parser import EuroleagueTeamSeasonPlayersParser
from tests.unit.unit_test_euroleague_team_players_parser import NON_PLAYER_TYPES, entry, players_json


def membership(code, **overrides):
    values = dict(team_id=TeamId("euroleague", "MAD"), player_id=PlayerId("euroleague", code), season_end_year=2024,
                  membership_basis=MembershipBasis.ROSTER, start_date=date(2023, 10, 3), end_date=date(2024, 6, 30),
                  is_active=True)
    return TeamSeasonPlayer(**{**values, **overrides})


class TestEuroleagueTeamSeasonPlayersParser(unittest.TestCase):

    def setUp(self):
        self.parser = EuroleagueTeamSeasonPlayersParser()

    def build_event(self, payload, league="euroleague"):
        metadata = EventMetadata(
            source_league=league, event_type=TEAM_PLAYERS_EVENT_NAME, data_format="json",
            event_params={"season": 2024, "team_id": "MAD"})
        return Event(payload, metadata, event_date=1700000000.5)

    def parse(self, payload):
        return self.parser.parse_event(self.build_event(payload))

    def assert_rejected(self, regex, payload):
        with self.assertRaisesRegex(EventParseError, regex):
            self.parse(payload)

    def test_handles_team_players_events(self):
        self.assertEqual(TEAM_PLAYERS_EVENT_NAME, self.parser.event_type)

    def test_the_dispatcher_uses_it_for_team_players_events(self):
        event = self.build_event(players_json(entry("010623")))

        self.assertEqual(self.parse(players_json(entry("010623"))), EuroleagueSilverEventParserDispatcher().parse_event(event))

    def test_returns_a_roster_membership_for_every_player_in_order(self):
        memberships = self.parse(players_json(entry("010623"), entry("006540")))

        self.assertEqual([membership("010623"), membership("006540")], memberships)

    def test_the_team_and_the_season_are_the_ones_of_the_event(self):
        member = self.parse(players_json(entry("010623")))[0]

        self.assertEqual(TeamId("euroleague", "MAD"), member.team_id)
        self.assertEqual(2024, member.season_end_year)

    def test_the_dates_keep_only_the_day_even_when_they_have_a_time_with_fractions(self):
        member = self.parse(players_json(
            entry("010623", startDate="2024-01-21T15:45:21.845", endDate="2024-06-30T00:00:00")))[0]

        self.assertEqual(date(2024, 1, 21), member.start_date)
        self.assertEqual(date(2024, 6, 30), member.end_date)

    def test_keeps_whether_the_player_is_still_active(self):
        memberships = self.parse(players_json(entry("1", active=True), entry("2", active=False)))

        self.assertEqual([True, False], [member.is_active for member in memberships])

    def test_ignores_everyone_who_is_not_a_player(self):
        entries = [entry(f"{number:06d}", entry_type) for number, entry_type in enumerate(NON_PLAYER_TYPES, start=1)]

        self.assertEqual([membership("010623")], self.parse(players_json(*entries, entry("010623"))))

    def test_has_the_same_players_as_the_ingestion_parser(self):
        payload = players_json(entry("010623"), entry("006540", "E"), entry("009213"))

        player_ids = EuroleagueTeamPlayersParser().parse_event(self.build_event(payload))

        self.assertEqual(player_ids, [member.player_id for member in self.parse(payload)])

    def test_rejects_a_player_of_another_club(self):
        self.assert_rejected("'RMB'.*'MAD'", players_json(entry("010623", club={"code": "RMB", "name": "Other"})))

    def test_rejects_a_player_of_another_season(self):
        self.assert_rejected("2023.*2024|2024.*2023", players_json(entry("010623", season={"code": "E2022", "year": 2022})))

    def test_rejects_a_player_without_dates_or_activity(self):
        for key in ("startDate", "endDate", "active"):
            payload_entry = entry("010623")
            del payload_entry[key]
            with self.subTest(key=key):
                self.assert_rejected(key, players_json(payload_entry))

    def test_rejects_a_payload_that_is_not_a_list(self):
        self.assert_rejected("list", "{}")

    def test_a_team_without_entries_has_no_memberships(self):
        self.assertEqual([], self.parse(players_json()))


if __name__ == "__main__":
    unittest.main()
