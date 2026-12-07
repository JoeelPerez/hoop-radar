import unittest

from common.config import TEAM_PLAYERS_EVENT_NAME
from common.events.event import Event, EventMetadata
from deserialization.parser.error.event_parse_error import EventParseError
from ingestion.parser.nba.nba_team_players_parser import NbaTeamPlayersParser
from model.id.player_id import PlayerId
from model.id.team_id import TeamId
from model.membership_basis import MembershipBasis
from model.team_season_player import TeamSeasonPlayer
from silver.parser.nba.nba_silver_event_parser_dispatcher import NbaSilverEventParserDispatcher
from silver.parser.nba.nba_team_season_players_parser import NbaTeamSeasonPlayersParser
from tests.unit.unit_test_nba_team_players_parser import TEAM_ID, game_log, game_logs_json


def membership(player_code):
    return TeamSeasonPlayer(team_id=TeamId("nba", str(TEAM_ID)), player_id=PlayerId("nba", str(player_code)),
                            season_end_year=2025, membership_basis=MembershipBasis.GAME_LOG)


class TestNbaTeamSeasonPlayersParser(unittest.TestCase):

    def setUp(self):
        self.parser = NbaTeamSeasonPlayersParser()

    def build_event(self, payload, league="nba"):
        metadata = EventMetadata(
            source_league=league, event_type=TEAM_PLAYERS_EVENT_NAME, data_format="json",
            event_params={"season": 2025, "team_id": str(TEAM_ID)})
        return Event(payload, metadata, event_date=1700000000.5)

    def parse(self, payload):
        return self.parser.parse_event(self.build_event(payload))

    def test_handles_team_players_events(self):
        self.assertEqual(TEAM_PLAYERS_EVENT_NAME, self.parser.event_type)

    def test_the_dispatcher_uses_it_for_team_players_events(self):
        event = self.build_event(game_logs_json(game_log(2544)))

        self.assertEqual(self.parse(game_logs_json(game_log(2544))), NbaSilverEventParserDispatcher().parse_event(event))

    def test_returns_a_game_log_membership_of_the_team_and_the_season_of_the_event_for_every_player(self):
        memberships = self.parse(game_logs_json(game_log(2544), game_log(1629029)))

        self.assertEqual([membership(2544), membership(1629029)], memberships)

    def test_the_nba_does_not_give_dates_or_activity(self):
        member = self.parse(game_logs_json(game_log(2544)))[0]

        self.assertIsNone(member.start_date)
        self.assertIsNone(member.end_date)
        self.assertIsNone(member.is_active)

    def test_a_player_appears_once_however_many_games_he_played(self):
        memberships = self.parse(game_logs_json(
            game_log(2544, "0022400001"), game_log(2544, "0022400002"), game_log(1629029, "0022400002")))

        self.assertEqual([membership(2544), membership(1629029)], memberships)

    def test_only_players_of_official_games_are_returned(self):
        memberships = self.parse(game_logs_json(game_log(1, "0012400001"), game_log(2, "0022400001")))

        self.assertEqual([membership(2)], memberships)

    def test_has_the_same_players_as_the_ingestion_parser(self):
        payload = game_logs_json(game_log(1, "0012400001"), game_log(2, "0042400407"), game_log(2, "0022400001"),
                                 game_log(3, "0052400101"))

        player_ids = NbaTeamPlayersParser().parse_event(self.build_event(payload))

        self.assertEqual(player_ids, [member.player_id for member in self.parse(payload)])

    def test_wraps_the_errors_of_the_event_in_an_event_parse_error(self):
        with self.assertRaises(EventParseError):
            self.parse("not a json")

    def test_a_team_without_players_has_no_memberships(self):
        self.assertEqual([], self.parse(game_logs_json()))


if __name__ == "__main__":
    unittest.main()
