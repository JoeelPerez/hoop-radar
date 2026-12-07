from common.events.event import Event
from common.id_mappers.nba_id_mapper import NbaIdMapper
from ingestion.parser.nba.nba_team_players_parser import NbaTeamPlayersParser
from model.membership_basis import MembershipBasis
from model.team_season_player import TeamSeasonPlayer
from silver.parser.interfaces.team_season_players_parser import TeamSeasonPlayersParser


class NbaTeamSeasonPlayersParser(TeamSeasonPlayersParser):

    _ID_MAPPER = NbaIdMapper()
    _PLAYER_IDS_PARSER = NbaTeamPlayersParser()

    def parse_event(self, event: Event) -> list[TeamSeasonPlayer]:
        player_ids = self._PLAYER_IDS_PARSER.parse_event(event)
        team_id = self._ID_MAPPER.get_generic_team_id(event.get_event_params()["team_id"])
        season_end_year = int(event.get_event_params()["season"])
        return [self._build_team_season_player(
            team_id=team_id,
            player_id=player_id,
            season_end_year=season_end_year,
            membership_basis=MembershipBasis.GAME_LOG) for player_id in player_ids]
